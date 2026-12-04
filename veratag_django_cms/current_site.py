from django.contrib.sites.models import Site
from django.contrib.sites.shortcuts import get_current_site
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpRequest


def current_site_id(request: HttpRequest) -> int:
    site = get_current_site(request)
    if not isinstance(site, Site):
        raise ImproperlyConfigured("vera[tag] requires django.contrib.sites.")
    return site.pk
