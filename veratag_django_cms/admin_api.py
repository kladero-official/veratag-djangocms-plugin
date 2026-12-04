import json
from urllib.parse import urljoin

from django.db import transaction
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.middleware.csrf import CsrfViewMiddleware
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .backend.endpoints import Endpoint
from .backend.factory import client_for
from .current_site import current_site_id
from .decoders import (
    boolean,
    decode_admin_body,
    decode_content_query,
    decode_language_settings,
    positive_page,
    string,
)
from .dto import PullReason
from .errors import (
    BackendResponseError,
    BackendTransportError,
    CredentialError,
    DecodeError,
    IntegrationError,
)
from .generated_build_config import CONFIG
from .host_setup import initiate_probe, inspect_host_setup, perform_safe_host_setup
from .repositories import (
    ContentOverviewRepository,
    PushHistoryRepository,
    SettingsRepository,
    SnapshotRepository,
    iso,
)
from .reset import remove_connection
from .synchronization.pull import EMPTY_STATUS, pull_status, run_pull, save_key_and_pull
from .synchronization.push import configure_push, push_status, remove_push, set_push_enabled
from .synchronization.render import RendererCache
from .views import error_response

METHODS = {
    "settings": {"GET", "POST"},
    "visitor-disclosure-language-settings": {"PUT"},
    "host-setup": {"POST"},
    "host-setup/probe-authorization": {"POST"},
    "verification-file": {"GET", "POST", "DELETE"},
    "pull-synchronization/status": {"GET"},
    "pull-synchronization/run": {"POST"},
    "raw-disclosures": {"GET"},
    "content-overview": {"GET"},
    "content-overview/page-urls": {"GET"},
    "render-script-sync/status": {"GET"},
    "render-script-sync/pull": {"POST"},
    "push-api": {"GET", "PUT", "DELETE"},
    "push-api/enabled": {"PATCH"},
    "push-api/recent": {"GET"},
    "unregister-from-channel": {"POST"},
}


def authorized_admin_user(request: HttpRequest) -> bool:
    return (
        request.user.is_authenticated
        and request.user.is_staff
        and request.user.has_perm("veratag_django_cms.manage_integration")
    )


def dashboard_url(state: object) -> str:
    from .models import IntegrationState

    if not isinstance(state, IntegrationState):
        raise DecodeError("state", "IntegrationState", type(state).__name__)
    if not state.channel_paths:
        return ""
    return urljoin(
        CONFIG.dashboard_base_url.rstrip("/") + "/",
        string(state.channel_paths["channelDashboardPath"], "dashboard path").lstrip("/"),
    )


def compatibility(state: object) -> dict[str, object]:
    from .models import IntegrationState

    if not isinstance(state, IntegrationState):
        raise DecodeError("state", "IntegrationState", type(state).__name__)
    key = SettingsRepository().key(state)
    if key:
        try:
            client_for(state).push_status(key)
        except BackendResponseError as error:
            if error.code == "CMS_PLUGIN_DISABLED":
                return {"status": "disabled", "message": error.message}
            if error.code == "CMS_PLUGIN_UPDATE_REQUIRED":
                return {"status": "update_required", "message": error.message}
        except (BackendTransportError, DecodeError, CredentialError):
            # Compatibility is not a connectivity check. Actual operations surface network failures.
            return {"status": "ok", "message": None}
    return {"status": "ok", "message": None}


def settings_response(site_id: int, request: HttpRequest) -> dict[str, object]:
    repo = SettingsRepository()
    state = repo.for_site(site_id)
    result = {
        "apiKey": repo.key(state),
        "channelDashboardUrl": dashboard_url(state),
        "channelDisplayName": state.channel_display_name,
        "channelVisitorDisclosureLanguageSettings": state.language_settings
        or {"preferredMode": "", "fallbackLanguageBcp47": "", "hasBeenSynced": False},
        "compatibility": compatibility(state),
        "hasConnectedSuccessfullyAtLeastOnce": state.has_connected,
        "hostSetup": inspect_host_setup(site_id=site_id, request=request),
        "lastPullSynchronizationStatus": state.last_pull_status or EMPTY_STATUS,
        "veratagDashboardBaseUrl": CONFIG.dashboard_base_url,
    }
    return result


def renderer_response(site_id: int, run: bool) -> dict[str, object]:
    cache = RendererCache()
    result = cache.reconcile(site_id) if run else cache.status(site_id)
    return {
        "ok": result.ok,
        "message": result.message,
        "statuses": [
            {
                "fileName": x.file_name,
                "requiredVersion": x.required_version,
                "cachedVersion": x.cached_version,
                "lastFetchOk": x.last_fetch_ok,
                "lastFetchErrorMessage": x.last_fetch_error_message,
                "lastFetchAt": x.last_fetch_at,
            }
            for x in result.statuses
        ],
    }


def csrf_check(request: HttpRequest) -> bool:
    def accepted(req: HttpRequest) -> HttpResponse:
        return HttpResponse()

    return CsrfViewMiddleware(accepted).process_view(request, accepted, (), {}) is None


@csrf_exempt
def dispatch_admin_api(request: HttpRequest, endpoint: str = "") -> HttpResponse:
    if not request.user.is_authenticated:
        return error_response("veratag_unauthenticated", "Authentication required.", 401)
    if not authorized_admin_user(request):
        return error_response("veratag_forbidden", "Integration permission required.", 403)
    if endpoint not in METHODS:
        return error_response("veratag_unknown_endpoint", "Unknown integration endpoint.", 404)
    if request.method not in METHODS[endpoint]:
        return error_response("veratag_method_not_allowed", "Method not allowed.", 405)
    if request.method != "GET" and not csrf_check(request):
        return error_response("veratag_csrf", "Invalid CSRF token.", 403)
    site_id = current_site_id(request)
    repo = SettingsRepository()
    try:
        if request.method in {"POST", "PUT", "PATCH"}:
            if request.content_type != "application/json":
                raise DecodeError("body", "application/json", str(request.content_type))
            body = decode_admin_body(json.loads(request.body), endpoint)
        else:
            body = {}
        state = repo.for_site(site_id)
        if (
            request.method != "GET"
            and endpoint
            not in {
                "settings",
                "host-setup",
                "host-setup/probe-authorization",
                "unregister-from-channel",
            }
            and compatibility(state)["status"] != "ok"
        ):
            return error_response(
                "veratag_integration_disabled", "Integration writes are disabled.", 403
            )
        result: object
        if endpoint == "settings":
            if request.method == "POST":
                if "apiKey" in body:
                    save_key_and_pull(
                        site_id,
                        string(body["apiKey"], "apiKey", empty=True),
                        actor_id=request.user.pk,
                    )
            result = settings_response(site_id, request)
        elif endpoint == "visitor-disclosure-language-settings":
            lang = client_for(state).update_language(
                repo.key(state), decode_language_settings(dict(body))
            )
            result = {
                "preferredMode": lang.preferred_mode.value,
                "fallbackLanguageBcp47": lang.fallback_language_bcp47,
                "hasBeenSynced": True,
            }
            state.language_settings = result
            state.save(update_fields=["language_settings"])
        elif endpoint == "host-setup":
            result = perform_safe_host_setup(site_id=site_id, request=request)
        elif endpoint == "host-setup/probe-authorization":
            result = {
                "probeToken": initiate_probe(site_id),
                "url": request.build_absolute_uri(reverse("veratag:authorization_probe")),
                "expiresInSeconds": 300,
            }
        elif endpoint == "verification-file":
            with transaction.atomic():
                state = repo.locked(site_id)
                if request.method == "POST":
                    token = string(body["verificationFileToken"], "verificationFileToken").strip()
                    if state.verification_token and state.verification_token != token:
                        return error_response(
                            "veratag_verification_conflict", "Remove the existing token first.", 409
                        )
                    state.verification_token = token
                    state.save(update_fields=["verification_token"])
                elif request.method == "DELETE":
                    state.verification_token = ""
                    state.save(update_fields=["verification_token"])
                token = state.verification_token
            result = {
                "verificationFile": {
                    "exists": bool(token),
                    "token": token,
                    "url": request.build_absolute_uri(
                        reverse("veratag:verification_file", kwargs={"token": token})
                    )
                    if token
                    else "",
                }
            }
        elif endpoint == "pull-synchronization/status":
            result = pull_status(site_id)
        elif endpoint == "pull-synchronization/run":
            run = run_pull(site_id, reason=PullReason.MANUAL, now=timezone.now())
            result = {
                **pull_status(site_id),
                "batchId": run.batch_id,
                "message": run.message,
                "ok": run.ok,
            }
        elif endpoint == "raw-disclosures":
            result = SnapshotRepository().raw_snapshot(site_id)
        elif endpoint == "content-overview":
            result = ContentOverviewRepository().search(site_id, decode_content_query(request))
        elif endpoint == "content-overview/page-urls":
            result = {"pageUrls": ContentOverviewRepository().page_url_counts(site_id)}
        elif endpoint.startswith("render-script-sync/"):
            result = renderer_response(site_id, request.method == "POST")
        elif endpoint == "push-api":
            result = (
                push_status(site_id)
                if request.method == "GET"
                else configure_push(site_id)
                if request.method == "PUT"
                else remove_push(site_id)
            )
        elif endpoint == "push-api/enabled":
            result = set_push_enabled(site_id, boolean(body["enabled"], "enabled"))
        elif endpoint == "push-api/recent":
            result = PushHistoryRepository().page(
                site_id,
                positive_page(request.GET.get("pageNumber", "1"), 999999999, "pageNumber"),
                positive_page(request.GET.get("pageSize", "5"), 200, "pageSize"),
            )
        elif endpoint == "unregister-from-channel":
            outcome = remove_connection(site_id)
            result = {"ok": outcome.ok, "backendRemovalWarning": outcome.backend_removal_warning}
        else:
            raise DecodeError("endpoint", "recognized endpoint", endpoint)
        return JsonResponse(
            result,
            safe=True,
            headers={"Cache-Control": "no-store"},
            content_type="application/json; charset=utf-8",
        )
    except (DecodeError, json.JSONDecodeError, UnicodeError) as error:
        return error_response(
            "veratag_invalid_request",
            str(error) if isinstance(error, DecodeError) else "Invalid JSON.",
            400,
        )
    except IntegrationError as error:
        return error_response(
            "veratag_operation_failed",
            str(error),
            502 if isinstance(error, (BackendResponseError, BackendTransportError)) else 500,
        )
