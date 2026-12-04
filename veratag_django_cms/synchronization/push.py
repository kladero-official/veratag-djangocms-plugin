import json
from datetime import datetime

from django.contrib.sites.models import Site
from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from .. import models as m
from ..backend.factory import client_for
from ..decoders import (
    decode_configuration,
    decode_content_item,
    decode_language_settings,
    decode_placement,
    decode_push_envelope,
    decode_text_template,
    field,
    record,
    string,
)
from ..dto import PushInstruction, PushMessage, PushReceipt, PushStatus
from ..errors import (
    AuthorizationError,
    ConsistencyError,
    CredentialError,
    DecodeError,
    PushEnvelopeError,
)
from ..repositories import ContentOverviewRepository, SettingsRepository, SnapshotRepository
from ..reset import reset_local
from ..security import SecretsCodec, bearer_matches, new_push_secret
from .render import RendererCache


def apply_dictionaries(site_id: int, data: object) -> None:
    values = record(data, "push data")
    repo = SnapshotRepository()
    if "textTemplates" in values:
        for ref, value in record(values["textTemplates"], "textTemplates").items():
            repo.upsert_template(site_id, decode_text_template(value, ref))
    if "placements" in values:
        for ref, value in record(values["placements"], "placements").items():
            repo.upsert_placement(site_id, decode_placement(value, ref))
    if "configurations" in values:
        for ref, value in record(values["configurations"], "configurations").items():
            repo.replace_configuration(site_id, decode_configuration(value, ref))


@transaction.atomic
def apply_push(site_id: int, message: PushMessage, now: datetime) -> PushReceipt:
    state = SettingsRepository().locked(site_id)
    repo = SnapshotRepository()
    data = message.data

    def read(key: str) -> object:
        return field(data, key, "push.data")

    instruction = message.instruction
    if instruction == PushInstruction.CHANNEL_DELETE:
        reset_local(site_id)
        return PushReceipt(True, instruction, message.ref)
    if instruction == PushInstruction.CHANNEL_UPSERT:
        if "displayName" in data:
            state.channel_display_name = string(data["displayName"], "displayName", empty=True)
        lang_fields = {
            "visitorPreferredDisclosureLanguageMode",
            "visitorFallbackDisclosureLanguageBcp47",
        }
        if lang_fields.intersection(data):
            lang = decode_language_settings(
                {
                    "preferredMode": read("visitorPreferredDisclosureLanguageMode"),
                    "fallbackLanguageBcp47": read("visitorFallbackDisclosureLanguageBcp47"),
                }
            )
            state.language_settings = {
                "preferredMode": lang.preferred_mode.value,
                "fallbackLanguageBcp47": lang.fallback_language_bcp47,
                "hasBeenSynced": True,
            }
        state.save(update_fields=["channel_display_name", "language_settings"])
    elif instruction == PushInstruction.WEB_CONTENT_UPSERT:
        item = decode_content_item(read("content"), "content")
        apply_dictionaries(site_id, data)
        page_url = string(read("pageUrl"), "pageUrl")
        batch = m.DisclosureBatch.objects.filter(site_id=site_id).order_by("-pk").first()
        page, _ = m.DisclosurePage.objects.get_or_create(
            site_id=site_id, page_url=page_url, defaults={"batch": batch}
        )
        order = m.DisclosureContentItem.objects.filter(page__site_id=site_id).aggregate(
            value=Max("added_order")
        )["value"]
        existing = m.DisclosureContentItem.objects.filter(
            page=page, content_id=item.content_id
        ).first()
        old = existing.configuration_ref if existing else None
        repo.upsert_content(page, item, (order or 0) + 1)
        if old and old != item.configuration_ref:
            repo.collect_configuration(site_id, old)
    elif instruction == PushInstruction.WEB_CONTENT_DELETE:
        stored = m.DisclosureContentItem.objects.filter(
            page__site_id=site_id,
            page__page_url=string(read("pageUrl"), "pageUrl"),
            content_id=string(read("contentId"), "contentId"),
        ).first()
        if stored is not None:
            old = stored.configuration_ref
            stored.delete()
            if old:
                repo.collect_configuration(site_id, old)
    elif instruction == PushInstruction.WEB_CONFIGURATION_UPSERT:
        ref = string(read("configurationRef"), "configurationRef")
        apply_dictionaries(site_id, data)
        repo.replace_configuration(site_id, decode_configuration(read("configuration"), ref))
    elif instruction == PushInstruction.WEB_CONFIGURATION_DELETE:
        repo.delete_configuration(site_id, string(read("configurationRef"), "configurationRef"))
    elif instruction == PushInstruction.WEB_PLACEMENT_UPSERT:
        repo.upsert_placement(
            site_id,
            decode_placement(read("placement"), string(read("placementRef"), "placementRef")),
        )
    elif instruction == PushInstruction.WEB_PLACEMENT_DELETE:
        m.DisclosurePlacement.objects.filter(
            site_id=site_id, ref=string(read("placementRef"), "placementRef")
        ).delete()
    elif instruction == PushInstruction.WEB_TEXT_TEMPLATE_UPSERT:
        repo.upsert_template(
            site_id,
            decode_text_template(
                read("textTemplate"), string(read("textTemplateRef"), "textTemplateRef")
            ),
        )
    elif instruction == PushInstruction.WEB_TEXT_TEMPLATE_DELETE:
        m.DisclosureTextTemplate.objects.filter(
            site_id=site_id, ref=string(read("textTemplateRef"), "textTemplateRef")
        ).delete()
    ContentOverviewRepository().reconcile_issues(site_id)
    m.PushReceivedLog.objects.create(
        site_id=site_id,
        received_at=now,
        instruction=instruction.value,
        ref=message.ref,
        applied_successfully=True,
        error_message=None,
    )
    RendererCache().reconcile(site_id)
    return PushReceipt(True, instruction, message.ref)


def receive_push(site_id: int, authorization: str | None, raw_body: bytes) -> PushReceipt:
    with transaction.atomic():
        state = SettingsRepository().locked(site_id)
        if not state.push_enabled:
            raise AuthorizationError("disabled")
        if (
            not state.encrypted_push_secret
            or not authorization
            or not bearer_matches(
                SecretsCodec().decrypt(state.encrypted_push_secret), authorization
            )
        ):
            raise AuthorizationError("unauthorized")
        # The header arrived and matched, which is what the setup check asks for.
        state.authorization_probe_failed = False
        state.authorization_probe_verified_at = timezone.now()
        state.save(update_fields=["authorization_probe_failed", "authorization_probe_verified_at"])
        try:
            raw: object = json.loads(raw_body)
        except (json.JSONDecodeError, UnicodeError):
            raise PushEnvelopeError(
                "veratag_push_api_invalid_payload",
                "Push payload must contain string instruction and object data.",
            ) from None
        envelope = decode_push_envelope(raw)
        now = timezone.now()
        failure_status = 400
        if envelope.instruction not in {instruction.value for instruction in PushInstruction}:
            failure = f"Unsupported push instruction: {envelope.instruction}."
        else:
            message = PushMessage(
                PushInstruction(envelope.instruction), envelope.data, envelope.ref
            )
            try:
                return apply_push(site_id, message, now)
            except DecodeError as error:
                failure = str(error)
            except ConsistencyError as error:
                failure = str(error)
                failure_status = 500
        m.PushReceivedLog.objects.create(
            site_id=site_id,
            received_at=now,
            instruction=envelope.instruction,
            ref=envelope.ref,
            applied_successfully=False,
            error_message=failure,
        )
        return PushReceipt(False, envelope.instruction, envelope.ref, failure, failure_status)


def callback_url(site_id: int) -> str:
    from django.conf import settings
    from django.urls import reverse

    domain = Site.objects.get(pk=site_id).domain
    scheme = "http" if settings.DEBUG else "https"
    return f"{scheme}://{domain}" + reverse("veratag:push_receive")


def status_dict(site_id: int, status: PushStatus | None) -> dict[str, object]:
    if status is None:
        status = PushStatus(False, False, None, False, None, None, None, None, None, None)
    return {
        "configured": status.configured,
        "enabled": status.enabled,
        "endpointUrl": status.endpoint_url,
        "hasCredential": status.has_credential,
        "secretStub": status.secret_stub,
        "lastPushAttemptAt": status.last_push_attempt_at,
        "lastPushAttemptStatus": status.last_push_attempt_status,
        "lastPushAttemptStatusMessage": status.last_push_attempt_status_message,
        "lastSuccessfulPushAt": status.last_successful_push_at,
        "lastSuccessfulPushMessage": status.last_successful_push_message,
        "receivingUrl": callback_url(site_id),
    }


def push_status(site_id: int) -> dict[str, object]:
    repo = SettingsRepository()
    state = repo.for_site(site_id)
    key = repo.key(state)
    return status_dict(site_id, client_for(state).push_status(key) if key else None)


@transaction.atomic
def configure_push(site_id: int) -> dict[str, object]:
    repo = SettingsRepository()
    state = repo.locked(site_id)
    secret = new_push_secret()
    status = client_for(state).configure_push(repo.key(state), callback_url(site_id), secret)
    if not status.configured or not status.has_credential:
        raise CredentialError("backend did not acknowledge push credential")
    repo.set_push_credentials(site_id, secret, status.enabled)
    return status_dict(site_id, status)


@transaction.atomic
def set_push_enabled(site_id: int, enabled: bool) -> dict[str, object]:
    repo = SettingsRepository()
    state = repo.locked(site_id)
    if not state.encrypted_push_secret:
        raise CredentialError("push is not configured")
    status = client_for(state).set_push_enabled(repo.key(state), enabled)
    if status.enabled != enabled:
        raise CredentialError("backend did not acknowledge enabled state")
    state.push_enabled = enabled
    state.save(update_fields=["push_enabled"])
    return status_dict(site_id, status)


@transaction.atomic
def remove_push(site_id: int) -> dict[str, object]:
    repo = SettingsRepository()
    state = repo.locked(site_id)
    status = client_for(state).remove_push(repo.key(state))
    if status.configured:
        raise CredentialError("backend did not acknowledge removal")
    repo.set_push_credentials(site_id, "", False)
    return status_dict(site_id, status)
