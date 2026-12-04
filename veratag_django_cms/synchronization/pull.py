from datetime import datetime, timedelta

from django.db import transaction
from django.utils import timezone

from ..backend.factory import client_for
from ..dto import PullReason, PullRunResult
from ..errors import BackendResponseError, BackendTransportError, CredentialError, DecodeError
from ..repositories import SettingsRepository, SnapshotRepository, iso

EMPTY_STATUS = {
    "httpResponseCode": 0,
    "httpStatusText": "",
    "message": "",
    "ok": False,
    "receivedDisclosureEntryCount": None,
    "statusSource": "local-plugin",
    "updated_at": "",
}


def pull_status(site_id: int) -> dict[str, object]:
    state = SettingsRepository().for_site(site_id)
    status = state.last_pull_status or dict(EMPTY_STATUS)
    return {
        "entryCount": status["receivedDisclosureEntryCount"],
        "lastPullSynchronizationStatus": status,
        "nextPullSynchronizationAt": iso(state.next_pull_at),
        "storedContentCount": SnapshotRepository().stored_content_count(site_id),
        "storedContentSynchronizedAt": iso(state.last_successful_pull_at),
    }


@transaction.atomic
def run_pull(site_id: int, *, reason: PullReason, now: datetime) -> PullRunResult:
    settings = SettingsRepository()
    state = settings.locked(site_id)
    key = settings.key(state)
    if not key:
        return PullRunResult(None, "No connected channel.", False)
    if reason == PullReason.SCHEDULED and state.next_pull_at and state.next_pull_at > now:
        return PullRunResult(None, "Pull not due.", False)
    state.next_pull_at = now + timedelta(minutes=45)
    state.save(update_fields=["next_pull_at"])
    try:
        snapshot = client_for(state).fetch_disclosures(key)
        batch_id = SnapshotRepository().replace_snapshot(site_id, snapshot)
    except (BackendTransportError, BackendResponseError, DecodeError, CredentialError) as error:
        status_code = error.status if isinstance(error, BackendResponseError) else 0
        message = str(error)
        state.last_pull_status = {
            "httpResponseCode": status_code,
            "httpStatusText": "Request failed",
            "message": message,
            "ok": False,
            "receivedDisclosureEntryCount": None,
            "statusSource": "remote-backend-response" if status_code else "remote-http-protocol",
            "updated_at": iso(now),
        }
        state.save(update_fields=["last_pull_status"])
        return PullRunResult(None, message, False)
    count = sum(len(page.content) for page in snapshot.pages)
    message = f"{count} disclosure entries synchronized."
    state.last_pull_status = {
        "httpResponseCode": 200,
        "httpStatusText": "OK",
        "message": message,
        "ok": True,
        "receivedDisclosureEntryCount": count,
        "statusSource": "remote-backend-response",
        "updated_at": iso(now),
    }
    state.save(update_fields=["last_pull_status"])
    from .render import RendererCache

    RendererCache().reconcile(site_id)
    return PullRunResult(batch_id, message, True)


@transaction.atomic
def save_key_and_pull(site_id: int, api_key: str, *, actor_id: int) -> PullRunResult:
    changed = SettingsRepository().save_pull_api_key(site_id, api_key.strip())
    if changed and api_key.strip():
        return run_pull(site_id, reason=PullReason.INITIAL, now=timezone.now())
    return PullRunResult(
        None, "Credential unchanged." if not changed else "Credential cleared.", True
    )


@transaction.atomic
def run_due_pull(site_id: int, *, now: datetime) -> PullRunResult | None:
    state = SettingsRepository().locked(site_id)
    state.last_tick_at = now
    state.save(update_fields=["last_tick_at"])
    if not state.encrypted_pull_key or (state.next_pull_at and state.next_pull_at > now):
        return None
    return run_pull(site_id, reason=PullReason.SCHEDULED, now=now)
