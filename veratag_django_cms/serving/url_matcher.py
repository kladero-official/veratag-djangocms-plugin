from urllib.parse import urlsplit

from django.contrib.sites.shortcuts import get_current_site
from django.http import HttpRequest

from ..models import DisclosureContentItem


def canonical(value: str) -> str:
    url = urlsplit(value.strip())
    path = url.path.rstrip("/") or "/"
    return f"{url.scheme.lower()}://{url.netloc.lower()}{path}" if url.netloc else path


class DomainMatcher:
    def canonical_candidates(self, request: HttpRequest) -> tuple[str, ...]:
        site = get_current_site(request)
        if request.get_host().lower() != site.domain.lower():
            return ()
        return (
            canonical(f"{request.scheme}://{site.domain}{request.get_full_path()}"),
            canonical(request.path),
        )

    def matching_entries(
        self, site_id: int, candidates: tuple[str, ...]
    ) -> tuple[DisclosureContentItem, ...]:
        if not candidates:
            return ()
        rows = (
            DisclosureContentItem.objects.filter(page__site_id=site_id, should_be_disclosed=True)
            .select_related("page")
            .order_by("added_order", "pk")
        )
        return tuple(row for row in rows if canonical(row.page.page_url) in candidates)
