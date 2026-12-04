from typing import TYPE_CHECKING

from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import URLPattern, path

from .admin_api import authorized_admin_user, dispatch_admin_api
from .bootstrap import PAGES, build_admin_config
from .current_site import current_site_id
from .models import IntegrationState

# ModelAdmin is generic for the type checker only; Django cannot subscript it at runtime.
if TYPE_CHECKING:
    IntegrationModelAdmin = admin.ModelAdmin[IntegrationState]
else:
    IntegrationModelAdmin = admin.ModelAdmin


@admin.register(IntegrationState)
class IntegrationAdmin(IntegrationModelAdmin):
    def has_module_permission(self, request: HttpRequest) -> bool:
        return authorized_admin_user(request)

    def has_view_permission(
        self, request: HttpRequest, obj: IntegrationState | None = None
    ) -> bool:
        return authorized_admin_user(request)

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(
        self, request: HttpRequest, obj: IntegrationState | None = None
    ) -> bool:
        return False

    def has_delete_permission(
        self, request: HttpRequest, obj: IntegrationState | None = None
    ) -> bool:
        return False

    def get_urls(self) -> list[URLPattern]:
        return [
            path(
                "integration/",
                self.admin_site.admin_view(self.admin_shell),
                name="veratag_django_cms_integration",
            ),
            path(
                "integration/api/",
                dispatch_admin_api,
                name="veratag_django_cms_integration_api_root",
            ),
            path(
                "integration/api/<path:endpoint>",
                dispatch_admin_api,
                name="veratag_django_cms_integration_api",
            ),
            *super().get_urls(),
        ]

    def changelist_view(
        self, request: HttpRequest, extra_context: dict[str, object] | None = None
    ) -> HttpResponse:
        if not authorized_admin_user(request):
            raise PermissionDenied
        return redirect("admin:veratag_django_cms_integration")

    def admin_shell(self, request: HttpRequest) -> HttpResponse:
        if not authorized_admin_user(request):
            raise PermissionDenied
        page = request.GET.get("page", "general")
        if page not in PAGES:
            return HttpResponse(status=404)
        return render(
            request,
            "veratag_django_cms/admin_shell.html",
            {
                **self.admin_site.each_context(request),
                "title": "vera[tag]",
                "config": build_admin_config(request, current_site_id(request), page),
                "tabs": [
                    (name, label)
                    for name, label in zip(
                        PAGES, ("General", "Content", "Synchronization", "Settings"), strict=True
                    )
                ],
                "page": page,
            },
        )
