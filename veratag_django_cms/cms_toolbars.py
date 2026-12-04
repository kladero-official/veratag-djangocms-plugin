from cms.toolbar_base import CMSToolbar
from cms.toolbar_pool import toolbar_pool
from django.urls import reverse

from .admin_api import authorized_admin_user


@toolbar_pool.register
class VeratagToolbar(CMSToolbar):
    def populate(self) -> None:
        if authorized_admin_user(self.request):
            menu = self.toolbar.get_or_create_menu("veratag", "vera[tag]")
            menu.add_link_item(
                "vera[tag]",
                url=reverse("admin:veratag_django_cms_integration"),
                extra_classes=["veratag-toolbar-mark"],
            )
