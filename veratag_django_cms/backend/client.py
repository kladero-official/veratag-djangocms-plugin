import json
import ssl
from collections.abc import Mapping
from dataclasses import dataclass
from http.client import HTTPException
from typing import IO
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, ProxyHandler, Request, build_opener

from .._version import __version__
from ..decoders import decode_language_settings, decode_pull_snapshot, decode_push_status
from ..dto import LanguageSettings, PullSnapshot, PushStatus
from ..errors import BackendResponseError, BackendTransportError, CredentialError
from .config import GeneratedBuildConfig
from .endpoints import Endpoint


@dataclass(frozen=True, slots=True)
class Response:
    status: int
    content_type: str
    body: bytes


class RejectRedirects(HTTPRedirectHandler):
    def redirect_request(
        self, req: Request, fp: IO[bytes], code: int, msg: str, headers: object, newurl: str
    ) -> None:
        # Never forward an authenticated backend request to another URL.
        return None


class BackendClient:
    def __init__(self, config: GeneratedBuildConfig) -> None:
        self.config = config

    def request(
        self,
        endpoint: Endpoint,
        key: str,
        *,
        method: str = "GET",
        data: Mapping[str, object] | None = None,
        query: Mapping[str, str] | None = None,
        limit: int = 16 * 1024 * 1024,
    ) -> Response:
        if not key.strip() or any(ord(c) < 33 or ord(c) > 126 for c in key):
            raise CredentialError("invalid pull credential")
        origin = urlsplit(self.config.backend_base_url)
        host = origin.hostname
        if origin.scheme != "https" or host is None or host not in self.config.allowed_hosts:
            raise BackendTransportError(endpoint, "invalid backend origin")
        target = origin.path.rstrip("/") + endpoint + ("?" + urlencode(query) if query else "")
        headers = {
            "Authorization": f"Bearer {key}",
            "X-Cms-Plugin-Channel-Type": self.config.channel_type,
            "X-Cms-Plugin-Version": __version__,
            "Accept": "application/javascript"
            if endpoint == Endpoint.RENDERER
            else "application/json",
        }
        body = None
        if data is not None:
            body = json.dumps(dict(data), ensure_ascii=False, allow_nan=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        opener = build_opener(
            ProxyHandler({}), HTTPSHandler(context=ssl.create_default_context()), RejectRedirects()
        )
        request = Request(f"https://{host}{target}", data=body, headers=headers, method=method)
        try:
            try:
                response = opener.open(request, timeout=20)
            except HTTPError as error:
                # HTTP errors still carry an ordinary backend response; redirects are not followed.
                response = error
            with response:
                status = response.getcode()
                content_type = (
                    response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
                )
                payload = response.read(limit + 1)
                length = response.headers.get("Content-Length")
                if len(payload) > limit or (
                    length is not None and (not length.isdecimal() or int(length) != len(payload))
                ):
                    raise BackendTransportError(endpoint, "oversized or incomplete response")
                return Response(status, content_type, payload)
        except (OSError, URLError, HTTPException) as error:
            raise BackendTransportError(endpoint, type(error).__name__) from None

    def describe_error(
        self, status: int, response_body: object, sensitive: tuple[str, ...] = ()
    ) -> BackendResponseError:
        code = "BACKEND_HTTP_ERROR"
        if isinstance(response_body, dict):
            candidate = response_body.get("status")
            if candidate in ("CMS_PLUGIN_DISABLED", "CMS_PLUGIN_UPDATE_REQUIRED"):
                code = candidate
        message = {
            400: "The backend rejected the request.",
            401: "The backend rejected the credential.",
            403: "The backend denied access.",
            409: "The backend reported a conflict.",
            426: "The integration requires an update.",
            500: "The backend encountered an error.",
            502: "The backend gateway failed.",
        }.get(status, "Unexpected backend HTTP status.")
        if isinstance(response_body, dict):
            backend_message = response_body.get("message")
            if isinstance(backend_message, str) and backend_message.strip():
                message = backend_message.strip()
        for secret in sensitive:
            if secret:
                message = message.replace(secret, "[redacted]")
        return BackendResponseError(status, code, message)

    def json_request(
        self,
        endpoint: Endpoint,
        key: str,
        *,
        method: str = "GET",
        data: Mapping[str, object] | None = None,
    ) -> object:
        response = self.request(endpoint, key, method=method, data=data)
        if (
            endpoint == Endpoint.PUSH
            and method == "DELETE"
            and 200 <= response.status < 300
            and not response.body.strip()
        ):
            return {
                "configured": False,
                "enabled": False,
                "endpointUrl": None,
                "hasCredential": False,
                "secretStub": None,
                "lastPushAttemptAt": None,
                "lastPushAttemptStatus": None,
                "lastPushAttemptStatusMessage": None,
                "lastSuccessfulPushAt": None,
                "lastSuccessfulPushMessage": None,
            }
        try:
            raw: object = (
                json.loads(response.body) if response.content_type == "application/json" else None
            )
        except (UnicodeError, json.JSONDecodeError):
            if not 200 <= response.status < 300:
                raise self.describe_error(response.status, None) from None
            raise BackendTransportError(endpoint, "invalid JSON") from None
        if not 200 <= response.status < 300:
            secret = data.get("secret") if data is not None else None
            sensitive = (key, secret) if isinstance(secret, str) else (key,)
            raise self.describe_error(response.status, raw, sensitive)
        if response.content_type != "application/json":
            raise BackendTransportError(endpoint, "expected application/json")
        return raw

    def fetch_disclosures(self, pull_api_key: str) -> PullSnapshot:
        return decode_pull_snapshot(self.json_request(Endpoint.PULL, pull_api_key))

    def configure_push(
        self, pull_api_key: str, callback_url: str, bearer_secret: str
    ) -> PushStatus:
        return decode_push_status(
            self.json_request(
                Endpoint.PUSH,
                pull_api_key,
                method="PUT",
                data={"endpointUrl": callback_url, "secret": bearer_secret},
            )
        )

    def push_status(self, pull_api_key: str) -> PushStatus:
        return decode_push_status(self.json_request(Endpoint.PUSH, pull_api_key))

    def enable_push(self, pull_api_key: str) -> PushStatus:
        return self.set_push_enabled(pull_api_key, True)

    def disable_push(self, pull_api_key: str) -> PushStatus:
        return self.set_push_enabled(pull_api_key, False)

    def set_push_enabled(self, pull_api_key: str, enabled: bool) -> PushStatus:
        return decode_push_status(
            self.json_request(
                Endpoint.PUSH_ENABLED, pull_api_key, method="PATCH", data={"enabled": enabled}
            )
        )

    def remove_push(self, pull_api_key: str) -> PushStatus:
        return decode_push_status(self.json_request(Endpoint.PUSH, pull_api_key, method="DELETE"))

    def update_language(self, pull_api_key: str, settings: LanguageSettings) -> LanguageSettings:
        return decode_language_settings(
            self.json_request(
                Endpoint.LANGUAGE,
                pull_api_key,
                method="PUT",
                data={
                    "preferredMode": settings.preferred_mode.value,
                    "fallbackLanguageBcp47": settings.fallback_language_bcp47,
                },
            )
        )

    def fetch_renderer(self, pull_api_key: str, version: str) -> bytes:
        response = self.request(
            Endpoint.RENDERER, pull_api_key, query={"version": version}, limit=1048576
        )
        if response.status != 200:
            raise self.describe_error(response.status, None)
        if (
            response.content_type
            not in {"application/javascript", "text/javascript", "application/x-javascript"}
            or not response.body.strip()
        ):
            raise BackendTransportError(Endpoint.RENDERER, "invalid JavaScript response")
        return response.body
