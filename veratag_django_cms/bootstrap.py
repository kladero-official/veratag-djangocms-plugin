from django.contrib.staticfiles.storage import staticfiles_storage
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest
from django.middleware.csrf import get_token
from django.urls import reverse

from .admin_api import dashboard_url
from .repositories import SettingsRepository

PAGES = ("general", "disclosures", "synchronization", "settings")


def build_admin_config(request: HttpRequest, site_id: int, page: str) -> dict[str, object]:
    if page not in PAGES:
        raise ValueError("Unknown integration page")
    user = request.user
    if user.is_anonymous:
        raise PermissionDenied

    def asset(path: str) -> str:
        return staticfiles_storage.url("veratag_django_cms/" + path)

    shell = reverse("admin:veratag_django_cms_integration")
    return {
        "currentPage": page,
        "cmsDisplayName": "django CMS",
        "kindWord": "extension",
        "restApiBaseUrl": reverse("admin:veratag_django_cms_integration_api_root"),
        "authHeaderName": "X-CSRFToken",
        "authToken": get_token(request),
        "assetBaseUrl": asset("admin/"),
        "userLanguage": request.LANGUAGE_CODE,
        "channelDashboardUrl": dashboard_url(SettingsRepository().for_site(site_id)),
        "currentUserDisplayName": user.get_full_name() or user.get_username(),
        "settingsPageUrl": shell + "?page=settings",
        "iconsBaseUrl": asset("icons/"),
        "statusIcons": {
            "success": asset("icons/l/circle-check-big.svg"),
            "failure": asset("icons/l/circle-x.svg"),
        },
        "formIcons": {
            "selectChevron": asset("icons/l/chevron-down.svg"),
            "server": asset("icons/l/server.svg"),
            "userRound": asset("icons/l/user-round.svg"),
        },
        "wordmarkUrl": asset("marks/vera-tag-wordmark.svg"),
    }
