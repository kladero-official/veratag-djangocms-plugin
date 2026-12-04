from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

type JsonValue = None | bool | int | float | str | tuple[JsonValue, ...] | Mapping[str, JsonValue]


class LanguageMode(StrEnum):
    VISITOR_PREFERRED = "visitor_preferred"
    SERVER_PREFERRED = "server_preferred"


class CompatibilityMode(StrEnum):
    OK = "ok"
    UPDATE_REQUIRED = "update_required"
    DISABLED = "disabled"


class PushInstruction(StrEnum):
    WEB_CONTENT_UPSERT = "WEB_CONTENT_UPSERT"
    WEB_CONTENT_DELETE = "WEB_CONTENT_DELETE"
    WEB_CONFIGURATION_UPSERT = "WEB_CONFIGURATION_UPSERT"
    WEB_CONFIGURATION_DELETE = "WEB_CONFIGURATION_DELETE"
    WEB_PLACEMENT_UPSERT = "WEB_PLACEMENT_UPSERT"
    WEB_PLACEMENT_DELETE = "WEB_PLACEMENT_DELETE"
    WEB_TEXT_TEMPLATE_UPSERT = "WEB_TEXT_TEMPLATE_UPSERT"
    WEB_TEXT_TEMPLATE_DELETE = "WEB_TEXT_TEMPLATE_DELETE"
    CHANNEL_UPSERT = "CHANNEL_UPSERT"
    CHANNEL_DELETE = "CHANNEL_DELETE"


class PullReason(StrEnum):
    INITIAL = "initial"
    MANUAL = "manual"
    SCHEDULED = "scheduled"


@dataclass(frozen=True, slots=True)
class LanguageSettings:
    preferred_mode: LanguageMode
    fallback_language_bcp47: str
    has_been_synced: bool


@dataclass(frozen=True, slots=True)
class DisclosureIssue:
    external_id: int | None
    reason: str
    impact: str
    message: str
    detected_at: datetime | None


@dataclass(frozen=True, slots=True)
class ContentItem:
    content_id: str
    content_type: str
    content_html_tag: str
    content_display: JsonValue
    disclosure_type: str | None
    configuration_ref: str | None
    should_be_disclosed: bool | None
    issues: tuple[DisclosureIssue, ...]


@dataclass(frozen=True, slots=True)
class DisclosurePage:
    page_url: str
    content: tuple[ContentItem, ...]


@dataclass(frozen=True, slots=True)
class RenderScriptReference:
    file_name: str
    version: str


@dataclass(frozen=True, slots=True)
class DisclosurePlacement:
    ref: str
    name: str
    schema_name: str
    schema_version: str
    render_script: RenderScriptReference
    raw_params: JsonValue
    slot_bindings: Mapping[str, str]
    issues: tuple[DisclosureIssue, ...]


@dataclass(frozen=True, slots=True)
class DisclosureConfiguration:
    ref: str
    name: str
    placement_refs: tuple[str, ...]
    slots: Mapping[str, Mapping[str, JsonValue]]
    issues: tuple[DisclosureIssue, ...]


@dataclass(frozen=True, slots=True)
class TextTemplate:
    ref: str
    name: str
    texts: Mapping[str, str]
    issues: tuple[DisclosureIssue, ...]


@dataclass(frozen=True, slots=True)
class PullSnapshot:
    channel_display_name: str
    language_settings: LanguageSettings
    pages: tuple[DisclosurePage, ...]
    configurations: Mapping[str, DisclosureConfiguration]
    placements: Mapping[str, DisclosurePlacement]
    text_templates: Mapping[str, TextTemplate]
    fetched_at: datetime
    channel_paths: Mapping[str, str]
    channel_push_status: Mapping[str, JsonValue] | None


@dataclass(frozen=True, slots=True)
class PushEnvelope:
    instruction: str
    data: Mapping[str, JsonValue]
    ref: str | None


@dataclass(frozen=True, slots=True)
class PushMessage:
    instruction: PushInstruction
    data: Mapping[str, JsonValue]
    ref: str | None


@dataclass(frozen=True, slots=True)
class ContentQuery:
    search_text: str
    content_types: tuple[str, ...]
    disclosure_types: tuple[str, ...]
    page_urls: tuple[str, ...]
    issue_impacts: tuple[str, ...]
    is_disclosed: bool | None
    sort_by: str
    sort_dir: str
    page_number: int
    page_size: int


@dataclass(frozen=True, slots=True)
class PushStatus:
    configured: bool
    enabled: bool
    endpoint_url: str | None
    has_credential: bool
    secret_stub: str | None
    last_push_attempt_at: str | None
    last_push_attempt_status: str | None
    last_push_attempt_status_message: str | None
    last_successful_push_at: str | None
    last_successful_push_message: str | None


@dataclass(frozen=True, slots=True)
class PullAttemptStatus:
    http_response_code: int
    http_status_text: str
    message: str
    ok: bool
    received_disclosure_entry_count: int | None
    status_source: str
    updated_at: str


@dataclass(frozen=True, slots=True)
class PullRunResult:
    batch_id: int | None
    message: str
    ok: bool


@dataclass(frozen=True, slots=True)
class PushReceipt:
    ok: bool
    instruction: str
    ref: str | None
    message: str | None = None
    status: int = 200


@dataclass(frozen=True, slots=True)
class UnregisterResult:
    ok: bool
    backend_removal_warning: str | None


@dataclass(frozen=True, slots=True)
class RendererFetchStatus:
    file_name: str
    required_version: str
    cached_version: str | None
    last_fetch_ok: bool
    last_fetch_error_message: str | None
    last_fetch_at: str | None


@dataclass(frozen=True, slots=True)
class RenderSyncResult:
    ok: bool
    message: str
    statuses: tuple[RendererFetchStatus, ...]
