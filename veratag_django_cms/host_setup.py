import hashlib
import os
from datetime import timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile

from django.contrib.sites.models import Site
from django.http import HttpRequest
from django.utils import timezone

from .errors import ConfigurationError, CredentialError
from .repositories import SettingsRepository
from .security import SecretsCodec, new_push_secret
from .synchronization.render import private_cache_root


def inspect_host_setup(*, site_id: int, request: HttpRequest) -> dict[str, object]:
    checks = []

    def add(id_: str, label: str, ok: bool, detail: str, warning: bool = False) -> None:
        checks.append(
            {
                "id": id_,
                "label": label,
                "state": "ok" if ok else "warning" if warning else "action_required",
                "detail": "Configured." if ok else detail,
            }
        )

    state = SettingsRepository().for_site(site_id)
    domain = Site.objects.get(pk=site_id).domain
    add(
        "site-domain",
        "Public Django Site domain",
        domain != "example.com" and domain.lower() == request.get_host().lower(),
        "Set the Django Sites entry to the public canonical host and set SITE_ID in host "
        "settings; ensure the generated callback and verification URLs use that host.",
    )
    try:
        codec = SecretsCodec()
        if state.encrypted_pull_key:
            codec.decrypt(state.encrypted_pull_key)
        if state.encrypted_push_secret:
            codec.decrypt(state.encrypted_push_secret)
        encryption = True
    except (ConfigurationError, CredentialError, ValueError):
        encryption = False
    add(
        "encryption-secret",
        "Credential encryption secret",
        encryption,
        "Set a persistent VERATAG_ENCRYPTION_KEY in every Django process; preserve it "
        "across deployments.",
    )
    try:
        root = private_cache_root()
        cache = root.is_dir() and os.access(root, os.W_OK | os.X_OK)
        if cache:
            with NamedTemporaryFile(dir=root, delete=False) as temp:
                source = Path(temp.name)
            target = source.with_suffix(".probe")
            try:
                os.replace(source, target)
            finally:
                source.unlink(missing_ok=True)
                target.unlink(missing_ok=True)
    except (ConfigurationError, OSError):
        cache = False
    add(
        "render-cache",
        "Private render-script cache",
        cache,
        "Mount a persistent writable private directory for downloaded .js renderer files.",
    )
    tick = bool(
        state.last_tick_at and timezone.now() - state.last_tick_at <= timedelta(seconds=120)
    )
    add(
        "cron-worker",
        "Recurring synchronization command",
        tick,
        "Register a system cron or scheduler to run python manage.py veratag_tick every "
        "minute as the site service user.",
    )
    # While push is disabled nothing sends an authenticated request, so the row could not change.
    if state.push_enabled:
        add(
            "authorization-forwarding",
            "Push Authorization header",
            bool(state.authorization_probe_verified_at),
            "Ensure the reverse proxy passes Authorization to Django on "
            "/veratag/v1/push-api/receive.",
            not state.authorization_probe_failed,
        )
    return {
        "title": "django CMS extension setup",
        "checks": checks,
        "actionLabel": "Recheck server setup",
        "actionRequired": any(check["state"] == "action_required" for check in checks),
    }


def perform_safe_host_setup(*, site_id: int, request: HttpRequest) -> dict[str, object]:
    try:
        root = private_cache_root()
        if not root.exists() and root.parent.is_dir() and os.access(root.parent, os.W_OK | os.X_OK):
            root.mkdir(mode=0o700)
    except (ConfigurationError, OSError):
        # Inspection reports the actual state after the permitted operation.
        return inspect_host_setup(site_id=site_id, request=request)
    return inspect_host_setup(site_id=site_id, request=request)


def initiate_probe(site_id: int) -> str:
    state = SettingsRepository().for_site(site_id)
    secret = new_push_secret()
    state.authorization_probe_digest = hashlib.sha256(f"Bearer {secret}".encode()).hexdigest()
    state.authorization_probe_expires_at = timezone.now() + timedelta(minutes=5)
    state.save(update_fields=["authorization_probe_digest", "authorization_probe_expires_at"])
    return secret
