from enum import StrEnum


class Endpoint(StrEnum):
    PULL = "/cms-integrations/pull-synchronization"
    PUSH = "/cms-integrations/push-api"
    PUSH_ENABLED = "/cms-integrations/push-api/enabled"
    LANGUAGE = "/cms-integrations/visitor-disclosure-language-settings"
    RENDERER = "/cms-integrations/render-script"
