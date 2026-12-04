import re
from collections.abc import Callable

from django.http import HttpRequest, HttpResponse
from django.utils.cache import patch_vary_headers

from .current_site import current_site_id
from .serving.payload import DisclosureDocumentBuilder
from .serving.url_matcher import DomainMatcher


class DisclosureInjectionMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        match = request.resolver_match
        # Set by the CMS toolbar middleware when a staff member is browsing.
        toolbar = getattr(request, "toolbar", None)
        if (
            request.method != "GET"
            or response.streaming
            or response.status_code != 200
            or response.headers.get("Content-Type", "").split(";")[0].strip().lower() != "text/html"
            or response.headers.get("Content-Encoding")
            or request.path.startswith(("/veratag/", "/.well-known/"))
            or match is None
            or match.namespace.startswith("admin")
            or match.namespace == "veratag"
            or getattr(toolbar, "edit_mode_active", False)
            or getattr(toolbar, "preview_mode_active", False)
        ):
            return response
        if request.headers.get("Accept", "").split(";")[0].strip().lower() == "application/json":
            return response
        html = response.content.decode(response.charset)
        if (
            not re.search(r"<html\b", html, re.I)
            or not re.search(r"</head\s*>", html, re.I)
            or not re.search(r"</body\s*>", html, re.I)
            or 'id="disclosure-data"' in html
        ):
            return response
        site_id = current_site_id(request)
        matcher = DomainMatcher()
        entries = matcher.matching_entries(site_id, matcher.canonical_candidates(request))
        patch_vary_headers(response, ["Accept-Language"])
        if not entries:
            return response
        builder = DisclosureDocumentBuilder()
        document = builder.build(site_id, request, entries)
        if not document.payload:
            return response
        html = re.sub(
            r"</head\s*>",
            lambda match: builder.to_json_script(document) + match[0],
            html,
            count=1,
            flags=re.I,
        )
        html = re.sub(
            r"</body\s*>",
            lambda match: builder.renderer_tags(document) + match[0],
            html,
            count=1,
            flags=re.I,
        )
        response.content = html.encode(response.charset)
        if "Content-Length" in response:
            response["Content-Length"] = str(len(response.content))
        if "ETag" in response:
            del response["ETag"]
        response["Cache-Control"] = "private, no-store"
        return response
