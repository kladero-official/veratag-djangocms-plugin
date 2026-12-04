from django.urls import path, re_path

from . import views

app_name = "veratag"
urlpatterns = [
    re_path(
        r"^\.well-known/veratag-verify-(?P<token>[A-Za-z0-9_-]+)\.txt$",
        views.verification_file,
        name="verification_file",
    ),
    path("veratag/v1/push-api/receive", views.push_receive, name="push_receive"),
    path("veratag/render-scripts/<str:file_name>", views.render_script, name="render_script"),
    path("veratag/authorization-probe", views.authorization_probe, name="authorization_probe"),
]
