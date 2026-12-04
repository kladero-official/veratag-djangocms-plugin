import hashlib
import hmac

from django.db import transaction
from django.http import FileResponse, HttpRequest, HttpResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET

from .current_site import current_site_id
from .errors import AuthorizationError, CredentialError, DecodeError, PushEnvelopeError
from .repositories import SettingsRepository
from .synchronization.push import receive_push
from .synchronization.render import RendererCache


def error_response(code: str, message: str, status: int) -> JsonResponse:
    return JsonResponse(
        {"code": code, "message": message, "data": {"status": status}},
        status=status,
        json_dumps_params={"separators": (",", ":")},
    )


@csrf_exempt
def push_receive(request: HttpRequest) -> HttpResponse:
    if request.method != "POST":
        return error_response("veratag_method_not_allowed", "POST is required.", 405)
    try:
        receipt = receive_push(
            current_site_id(request), request.headers.get("Authorization"), request.body
        )
    except AuthorizationError as error:
        if error.kind == "disabled":
            return error_response(
                "veratag_push_api_disabled", "Push API receiving is disabled.", 403
            )
        return error_response("veratag_push_api_unauthorized", "Invalid push API credential.", 401)
    except PushEnvelopeError as error:
        return error_response(error.code, error.message, 400)
    except DecodeError:
        return error_response(
            "veratag_push_api_invalid_payload",
            "Push payload must contain string instruction and object data.",
            400,
        )
    except CredentialError:
        return error_response(
            "veratag_push_api_credential_error", "Stored push credential cannot be read.", 500
        )
    result = {"ok": receipt.ok, "instruction": receipt.instruction, "ref": receipt.ref}
    if not receipt.ok:
        result["message"] = receipt.message
    return JsonResponse(result, status=receipt.status, json_dumps_params={"separators": (",", ":")})


@require_GET
def verification_file(request: HttpRequest, token: str) -> HttpResponse:
    state = SettingsRepository().for_site(current_site_id(request))
    if not state.verification_token or token != state.verification_token:
        return HttpResponse(status=404)
    return HttpResponse(
        token,
        content_type="text/plain; charset=utf-8",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


@require_GET
def render_script(request: HttpRequest, file_name: str) -> HttpResponse | FileResponse:
    path = RendererCache().open_verified(current_site_id(request), file_name)
    if path is None:
        return HttpResponse(status=404)
    return FileResponse(
        path.open("rb"),
        content_type="application/javascript",
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-cache"},
    )


@require_GET
@transaction.atomic
def authorization_probe(request: HttpRequest) -> HttpResponse:
    state = SettingsRepository().locked(current_site_id(request))
    if (
        not state.authorization_probe_digest
        or not state.authorization_probe_expires_at
        or state.authorization_probe_expires_at < timezone.now()
    ):
        return HttpResponse(status=404)
    header = request.headers.get("Authorization", "")
    digest = hashlib.sha256(header.encode()).hexdigest()
    valid = hmac.compare_digest(state.authorization_probe_digest, digest)
    state.authorization_probe_digest = ""
    state.authorization_probe_expires_at = None
    state.authorization_probe_failed = not valid
    state.authorization_probe_verified_at = timezone.now() if valid else None
    state.save(
        update_fields=[
            "authorization_probe_digest",
            "authorization_probe_expires_at",
            "authorization_probe_failed",
            "authorization_probe_verified_at",
        ]
    )
    return HttpResponse(status=204 if valid else 401)
