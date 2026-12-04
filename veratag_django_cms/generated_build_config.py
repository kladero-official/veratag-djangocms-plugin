from .backend.config import GeneratedBuildConfig

CONFIG = GeneratedBuildConfig(
    backend_base_url="https://vera-tag.kladero.com/api",
    dashboard_base_url="https://vera-tag.kladero.com/app/",
    allowed_hosts=("vera-tag.kladero.com",),
    error_logging_enabled=False,
    channel_type="channel:type:cms:djangocms",
)
