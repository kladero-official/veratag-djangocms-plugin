from dataclasses import dataclass
from urllib.parse import urlsplit

from ..errors import ConfigurationError


@dataclass(frozen=True, slots=True)
class GeneratedBuildConfig:
    backend_base_url: str
    dashboard_base_url: str
    allowed_hosts: tuple[str, ...]
    error_logging_enabled: bool
    channel_type: str

    def __post_init__(self) -> None:
        for url in (self.backend_base_url, self.dashboard_base_url):
            parsed = urlsplit(url)
            if (
                parsed.scheme != "https"
                or parsed.hostname not in self.allowed_hosts
                or parsed.username
                or parsed.password
                or parsed.query
                or parsed.fragment
                or parsed.port not in (None, 443)
            ):
                raise ConfigurationError("build origin")
        if self.channel_type != "channel:type:cms:djangocms":
            raise ConfigurationError("channel identity")
