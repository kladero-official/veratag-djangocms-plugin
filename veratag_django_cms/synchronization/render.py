import hashlib
import os
from datetime import timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .. import models as m
from ..backend.factory import client_for
from ..decoders import RENDER_NAME, RENDER_VERSION
from ..dto import RendererFetchStatus, RenderScriptReference, RenderSyncResult
from ..errors import (
    BackendResponseError,
    BackendTransportError,
    ConfigurationError,
    CredentialError,
    RendererFetchError,
)
from ..repositories import RendererRepository, SettingsRepository, iso


def private_cache_root() -> Path:
    raw = getattr(settings, "VERATAG_RENDER_CACHE_ROOT", None)
    if not isinstance(raw, (str, Path)) or not Path(raw).is_absolute():
        raise ConfigurationError("VERATAG_RENDER_CACHE_ROOT must be absolute")
    path = Path(raw).resolve()
    forbidden = [Path(__file__).resolve().parents[1]]
    for key in ("STATIC_ROOT", "MEDIA_ROOT"):
        value = getattr(settings, key, None)
        if value:
            forbidden.append(Path(value).resolve())
    if any(path == x or path.is_relative_to(x) or x.is_relative_to(path) for x in forbidden):
        raise ConfigurationError("VERATAG_RENDER_CACHE_ROOT must be private")
    return path


class RendererCache:
    def _directory(self, site_id: int) -> Path:
        return private_cache_root() / f"site-{site_id}"

    def _name(self, ref: RenderScriptReference) -> str:
        if not RENDER_NAME.fullmatch(ref.file_name) or not RENDER_VERSION.fullmatch(ref.version):
            raise RendererFetchError(ref.file_name, "invalid renderer reference")
        digest = hashlib.sha256(ref.version.encode()).hexdigest()
        return f"{ref.file_name[:-3]}-{digest}.js"

    def open_verified(
        self, site_id: int, file_name: str, required_version: str | None = None
    ) -> Path | None:
        if not RENDER_NAME.fullmatch(file_name):
            return None
        row = m.RenderScript.objects.filter(site_id=site_id, filename=file_name).first()
        if row is None or row.cached_version != row.required_version or row.cache_name is None:
            return None
        if required_version is not None and row.required_version != required_version:
            return None
        name = self._name(RenderScriptReference(file_name, row.required_version))
        if name != row.cache_name:
            return None
        directory = self._directory(site_id)
        path = directory / name
        if (
            directory.is_symlink()
            or path.is_symlink()
            or not path.is_file()
            or not 0 < path.stat().st_size <= 1048576
        ):
            return None
        return path

    def _status(self, row: m.RenderScript) -> RendererFetchStatus:
        status = m.RenderScriptFetchStatus.objects.filter(script=row).first()
        return RendererFetchStatus(
            row.filename,
            row.required_version,
            row.cached_version,
            status.last_fetch_ok if status else False,
            status.last_fetch_error if status else None,
            iso(status.last_fetch_at) if status else None,
        )

    def status(self, site_id: int) -> RenderSyncResult:
        statuses = tuple(
            self._status(row)
            for row in m.RenderScript.objects.filter(site_id=site_id).order_by("pk")
        )
        ok = all(
            x.cached_version == x.required_version
            and x.last_fetch_ok
            and self.open_verified(site_id, x.file_name, x.required_version) is not None
            for x in statuses
        )
        return RenderSyncResult(
            ok,
            "Renderer cache is current." if ok else "One or more renderer scripts are unavailable.",
            statuses,
        )

    def download_one(self, site_id: int, ref: RenderScriptReference) -> RendererFetchStatus:
        row, _ = m.RenderScript.objects.update_or_create(
            site_id=site_id, filename=ref.file_name, defaults={"required_version": ref.version}
        )
        tmp: Path | None = None
        previous = row.cache_name
        try:
            directory = self._directory(site_id)
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            if directory.is_symlink():
                raise RendererFetchError(ref.file_name, "unsafe cache directory")
            state = SettingsRepository().for_site(site_id)
            body = client_for(state).fetch_renderer(SettingsRepository().key(state), ref.version)
            target = directory / self._name(ref)
            with NamedTemporaryFile(dir=directory, prefix=".download-", delete=False) as out:
                tmp = Path(out.name)
                out.write(body)
                out.flush()
                os.fsync(out.fileno())
            os.replace(tmp, target)
            tmp = None
            row.cached_version = ref.version
            row.cache_name = target.name
            row.save(update_fields=["cached_version", "cache_name"])
            m.RenderScriptFetchStatus.objects.update_or_create(
                script=row,
                defaults={
                    "last_fetch_ok": True,
                    "last_fetch_error": None,
                    "last_fetch_at": timezone.now(),
                },
            )
            if previous and previous != target.name and Path(previous).name == previous:
                (directory / previous).unlink(missing_ok=True)
        except (
            OSError,
            BackendResponseError,
            BackendTransportError,
            CredentialError,
            RendererFetchError,
            ConfigurationError,
        ) as error:
            m.RenderScriptFetchStatus.objects.update_or_create(
                script=row,
                defaults={
                    "last_fetch_ok": False,
                    "last_fetch_error": str(error)
                    if not isinstance(error, OSError)
                    else type(error).__name__,
                    "last_fetch_at": timezone.now(),
                },
            )
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
        return self._status(row)

    @transaction.atomic
    def reconcile(
        self,
        site_id: int,
        required: tuple[RenderScriptReference, ...] | None = None,
        *,
        due_only: bool = False,
    ) -> RenderSyncResult:
        SettingsRepository().locked(site_id)
        refs = RendererRepository().required_scripts(site_id) if required is None else required
        names = {ref.file_name for ref in refs}
        for row in m.RenderScript.objects.filter(site_id=site_id).exclude(filename__in=names):
            self._remove_row_file(site_id, row)
            row.delete()
        for ref in refs:
            cached = m.RenderScript.objects.filter(site_id=site_id, filename=ref.file_name).first()
            if (
                cached is not None
                and cached.required_version == ref.version
                and self.open_verified(site_id, ref.file_name) is not None
            ):
                continue
            if due_only and cached is not None and cached.required_version == ref.version:
                status = m.RenderScriptFetchStatus.objects.filter(script=cached).first()
                if (
                    status is not None
                    and status.last_fetch_at is not None
                    and timezone.now() - status.last_fetch_at < timedelta(minutes=45)
                ):
                    continue
            self.download_one(site_id, ref)
        return self.status(site_id)

    def _remove_row_file(self, site_id: int, row: m.RenderScript) -> None:
        if row.cache_name and row.cached_version:
            expected = self._name(RenderScriptReference(row.filename, row.cached_version))
            if row.cache_name == expected:
                directory = self._directory(site_id)
                if not directory.is_symlink():
                    (directory / expected).unlink(missing_ok=True)

    def remove_all(self, site_id: int) -> None:
        for row in m.RenderScript.objects.filter(site_id=site_id):
            self._remove_row_file(site_id, row)
        m.RenderScript.objects.filter(site_id=site_id).delete()
