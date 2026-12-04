import math
import re
from collections.abc import Mapping
from datetime import UTC, datetime
from types import MappingProxyType
from urllib.parse import urlsplit

from .dto import (
    ContentItem,
    ContentQuery,
    DisclosureConfiguration,
    DisclosureIssue,
    DisclosurePage,
    DisclosurePlacement,
    JsonValue,
    LanguageMode,
    LanguageSettings,
    PullSnapshot,
    PushEnvelope,
    PushInstruction,
    PushStatus,
    RenderScriptReference,
    TextTemplate,
)
from .errors import DecodeError, PushEnvelopeError

LANGUAGES = frozenset(
    [
        "bg",
        "hr",
        "cs",
        "da",
        "nl",
        "en",
        "et",
        "fi",
        "fr",
        "de",
        "el",
        "hu",
        "ga",
        "it",
        "lv",
        "lt",
        "mt",
        "pl",
        "pt",
        "ro",
        "sk",
        "sl",
        "es",
        "sv",
    ]
)
CHANNEL_PATHS = (
    "channelDashboardPath",
    "channelDisclosureConfigurationsPath",
    "channelDisclosureTextTemplatesPath",
    "channelDisclosurePlacementsPath",
    "channelContentManagementPath",
    "channelSettingsPath",
)
# Release file names carry the version, such as "renderer_v1.0.0.js". No separators, no "..".
RENDER_NAME = re.compile(r"(?!.*\.\.)[A-Za-z0-9][A-Za-z0-9._-]{0,180}\.js\Z")
RENDER_VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}\Z")


def invalid(path: str, expected: str, value: object) -> DecodeError:
    return DecodeError(path, expected, type(value).__name__)


def record(value: object, path: str) -> Mapping[str, object]:
    if not isinstance(value, dict) and not isinstance(value, MappingProxyType):
        raise invalid(path, "object", value)
    result: dict[str, object] = {}
    for key, item in value.items():
        if not isinstance(key, str):
            raise invalid(path, "string key", key)
        result[key] = item
    return MappingProxyType(result)


def field(value: Mapping[str, object], key: str, path: str) -> object:
    if key not in value:
        raise DecodeError(f"{path}.{key}", "present field", "missing")
    return value[key]


def string(value: object, path: str, *, empty: bool = False) -> str:
    if not isinstance(value, str) or (not empty and not value.strip()):
        raise invalid(path, "string" if empty else "nonempty string", value)
    return value


def nullable_string(value: object, path: str) -> str | None:
    return None if value is None else string(value, path, empty=True)


def boolean(value: object, path: str) -> bool:
    if not isinstance(value, bool):
        raise invalid(path, "boolean", value)
    return value


def integer(value: object, path: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise invalid(path, "integer", value)
    return value


def array(value: object, path: str) -> tuple[object, ...]:
    if not isinstance(value, (list, tuple)):
        raise invalid(path, "array", value)
    return tuple(value)


def json_value(value: object, path: str) -> JsonValue:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float) and math.isfinite(value):
        return value
    if isinstance(value, (list, tuple)):
        return tuple(json_value(item, f"{path}[{index}]") for index, item in enumerate(value))
    if isinstance(value, (dict, MappingProxyType)):
        return MappingProxyType(
            {key: json_value(item, f"{path}.{key}") for key, item in record(value, path).items()}
        )
    raise invalid(path, "finite JSON value", value)


def mutable_json(value: JsonValue) -> object:
    if isinstance(value, Mapping):
        return {key: mutable_json(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [mutable_json(item) for item in value]
    return value


def strings(value: object, path: str) -> Mapping[str, str]:
    return MappingProxyType(
        {
            key: string(item, f"{path}.{key}", empty=True)
            for key, item in record(value, path).items()
        }
    )


def timestamp(value: object, path: str) -> datetime | None:
    if value is None:
        return None
    text = string(value, path)
    if not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})", text
    ):
        raise invalid(path, "ISO timestamp", value)
    # datetime also validates calendar ranges.
    year, month, day = map(int, text[:10].split("-"))
    if not 1 <= year <= 9999 or not 1 <= month <= 12:
        raise invalid(path, "valid calendar date", value)
    from calendar import monthrange

    if (
        not 1 <= day <= monthrange(year, month)[1]
        or int(text[11:13]) > 23
        or int(text[14:16]) > 59
        or int(text[17:19]) > 59
    ):
        raise invalid(path, "valid calendar date and time", value)
    if text[-1] != "Z" and (int(text[-5:-3]) > 23 or int(text[-2:]) > 59):
        raise invalid(path, "valid UTC offset", value)
    return datetime.fromisoformat(text)


def issues(value: object, path: str) -> tuple[DisclosureIssue, ...]:
    result = []
    for index, item in enumerate(array(value, path)):
        p = f"{path}[{index}]"
        row = record(item, p)
        id_value = field(row, "id", p)
        impact = string(field(row, "impact", p), f"{p}.impact")
        if impact not in {"action_required", "action_recommended", "information", "informational"}:
            raise invalid(f"{p}.impact", "supported impact", impact)
        result.append(
            DisclosureIssue(
                None if id_value is None else integer(id_value, f"{p}.id"),
                string(field(row, "reason", p), f"{p}.reason"),
                impact,
                string(field(row, "message", p), f"{p}.message", empty=True),
                timestamp(field(row, "detectedAt", p), f"{p}.detectedAt"),
            )
        )
    return tuple(result)


def decode_language_settings(raw: object) -> LanguageSettings:
    row = record(raw, "languageSettings")
    mode = string(field(row, "preferredMode", "languageSettings"), "preferredMode")
    language = string(
        field(row, "fallbackLanguageBcp47", "languageSettings"), "fallbackLanguageBcp47"
    )
    if mode not in {item.value for item in LanguageMode} or language not in LANGUAGES:
        raise invalid("languageSettings", "supported mode and language", raw)
    return LanguageSettings(LanguageMode(mode), language, True)


def decode_content_item(raw: object, path: str) -> ContentItem:
    row = record(raw, path)

    def read(key: str) -> object:
        return field(row, key, path)

    disclosed = read("shouldBeDisclosed")
    return ContentItem(
        string(read("contentId"), f"{path}.contentId"),
        string(read("contentType"), f"{path}.contentType"),
        string(read("contentHtmlTag"), f"{path}.contentHtmlTag"),
        json_value(read("contentDisplay"), f"{path}.contentDisplay"),
        nullable_string(read("disclosureType"), f"{path}.disclosureType"),
        nullable_string(read("configurationRef"), f"{path}.configurationRef"),
        None if disclosed is None else boolean(disclosed, f"{path}.shouldBeDisclosed"),
        issues(read("issues"), f"{path}.issues"),
    )


def decode_configuration(raw: object, ref: str) -> DisclosureConfiguration:
    path = f"configurations.{ref}"
    row = record(raw, path)
    slots: dict[str, Mapping[str, JsonValue]] = {}
    for slot, languages in record(field(row, "slots", path), f"{path}.slots").items():
        entries: dict[str, JsonValue] = {}
        for lang, item in record(languages, f"{path}.slots.{slot}").items():
            entry = record(item, f"{path}.slots.{slot}.{lang}")
            if lang not in LANGUAGES or set(entry) not in ({"custom"}, {"templateRef"}):
                raise invalid(
                    f"{path}.slots.{slot}.{lang}", "supported language and slot value", item
                )
            entries[lang] = MappingProxyType(
                {
                    key: string(value, f"{path}.{key}", empty=key == "custom")
                    for key, value in entry.items()
                }
            )
        slots[slot] = MappingProxyType(entries)
    refs = tuple(
        string(item, f"{path}.placementRefs")
        for item in array(field(row, "placementRefs", path), f"{path}.placementRefs")
    )
    return DisclosureConfiguration(
        ref,
        string(field(row, "name", path), f"{path}.name"),
        refs,
        MappingProxyType(slots),
        issues(field(row, "issues", path), f"{path}.issues"),
    )


def decode_placement(raw: object, ref: str) -> DisclosurePlacement:
    path = f"placements.{ref}"
    row = record(raw, path)
    schema = record(field(row, "schema", path), f"{path}.schema")
    renderer = record(field(row, "renderScript", path), f"{path}.renderScript")
    filename = string(field(renderer, "fileName", path), f"{path}.fileName")
    version = string(field(renderer, "scriptReleaseVersion", path), f"{path}.scriptReleaseVersion")
    if not RENDER_NAME.fullmatch(filename) or not RENDER_VERSION.fullmatch(version):
        raise invalid(f"{path}.renderScript", "safe renderer name and version", renderer)
    return DisclosurePlacement(
        ref,
        string(field(row, "name", path), f"{path}.name"),
        string(field(schema, "schemaName", path), f"{path}.schemaName"),
        string(field(schema, "schemaVersion", path), f"{path}.schemaVersion"),
        RenderScriptReference(filename, version),
        json_value(field(row, "rawParams", path), f"{path}.rawParams"),
        strings(field(row, "slotBindings", path), f"{path}.slotBindings"),
        issues(field(row, "issues", path), f"{path}.issues"),
    )


def decode_text_template(raw: object, ref: str) -> TextTemplate:
    path = f"textTemplates.{ref}"
    row = record(raw, path)
    texts = strings(field(row, "texts", path), f"{path}.texts")
    if not set(texts) <= LANGUAGES:
        raise invalid(f"{path}.texts", "supported languages", texts)
    return TextTemplate(
        ref,
        string(field(row, "name", path), f"{path}.name"),
        texts,
        issues(field(row, "issues", path), f"{path}.issues"),
    )


def decode_pull_snapshot(raw: object) -> PullSnapshot:
    row = record(raw, "snapshot")
    channel = record(field(row, "channelDetails", "snapshot"), "channelDetails")
    paths = strings(field(channel, "paths", "channelDetails"), "channelDetails.paths")
    for key in CHANNEL_PATHS:
        path = field(paths, key, "channelDetails.paths")
        if (
            not isinstance(path, str)
            or not path.startswith("/")
            or path.startswith("//")
            or "\\" in path
        ):
            raise invalid(f"channelDetails.paths.{key}", "relative dashboard path", path)
    lang = decode_language_settings(
        {
            "preferredMode": field(
                channel, "visitorPreferredDisclosureLanguageMode", "channelDetails"
            ),
            "fallbackLanguageBcp47": field(
                channel, "visitorFallbackDisclosureLanguageBcp47", "channelDetails"
            ),
        }
    )
    pages = []
    seen: set[str] = set()
    for index, item in enumerate(array(field(row, "pages", "snapshot"), "pages")):
        p = f"pages[{index}]"
        page = record(item, p)
        url = string(field(page, "pageUrl", p), f"{p}.pageUrl")
        parsed = urlsplit(url)
        absolute = (
            parsed.scheme in {"https", "http"}
            and bool(parsed.hostname)
            and not parsed.username
            and not parsed.password
        )
        local = (
            not parsed.scheme
            and not parsed.netloc
            and url.startswith("/")
            and not url.startswith("//")
        )
        if not (absolute or local) or parsed.fragment or url in seen:
            raise invalid(f"{p}.pageUrl", "unique HTTP page URL or root-relative path", url)
        seen.add(url)
        content = tuple(
            decode_content_item(value, f"{p}.content[{i}]")
            for i, value in enumerate(array(field(page, "content", p), f"{p}.content"))
        )
        if len({x.content_id for x in content}) != len(content):
            raise DecodeError(f"{p}.content", "unique content IDs", "duplicate")
        pages.append(DisclosurePage(url, content))
    placements = {
        ref: decode_placement(value, ref)
        for ref, value in record(field(row, "placements", "snapshot"), "placements").items()
    }
    renderer_versions: dict[str, str] = {}
    for placement in placements.values():
        renderer = placement.render_script
        if (
            renderer.file_name in renderer_versions
            and renderer_versions[renderer.file_name] != renderer.version
        ):
            raise DecodeError(
                "placements.renderScript",
                "one version per renderer filename",
                "conflicting versions",
            )
        renderer_versions[renderer.file_name] = renderer.version
    status = field(channel, "pushApiStatus", "channelDetails")
    push = None if status is None else decode_embedded_push_status(status)
    return PullSnapshot(
        string(field(channel, "displayName", "channelDetails"), "channelDetails.displayName"),
        lang,
        tuple(pages),
        MappingProxyType(
            {
                ref: decode_configuration(value, ref)
                for ref, value in record(
                    field(row, "configurations", "snapshot"), "configurations"
                ).items()
            }
        ),
        MappingProxyType(placements),
        MappingProxyType(
            {
                ref: decode_text_template(value, ref)
                for ref, value in record(
                    field(row, "textTemplates", "snapshot"), "textTemplates"
                ).items()
            }
        ),
        datetime.now(UTC),
        paths,
        push,
    )


def decode_push_envelope(raw: object) -> PushEnvelope:
    if (
        not isinstance(raw, dict)
        or not isinstance(raw.get("instruction"), str)
        or not isinstance(raw.get("data"), dict)
    ):
        raise PushEnvelopeError(
            "veratag_push_api_invalid_payload",
            "Push payload must contain string instruction and object data.",
        )
    instruction = string(raw["instruction"], "push.instruction", empty=True).strip()
    if not instruction:
        raise PushEnvelopeError(
            "veratag_push_api_invalid_instruction", "Push instruction is required."
        )
    raw_data = record(raw["data"], "push.data")
    data = MappingProxyType(
        {key: json_value(value, f"push.data.{key}") for key, value in raw_data.items()}
    )
    ref = None
    for key in (
        "configurationRef",
        "placementRef",
        "textTemplateRef",
        "contentId",
        "channelPublicId",
    ):
        candidate = data.get(key)
        if isinstance(candidate, str) and candidate.strip():
            ref = candidate.strip()
            break
    if ref is None and instruction == PushInstruction.WEB_CONTENT_UPSERT:
        content = data.get("content")
        if isinstance(content, Mapping):
            candidate = content.get("contentId")
            if isinstance(candidate, str) and candidate.strip():
                ref = candidate.strip()
    return PushEnvelope(instruction, data, ref)


def decode_embedded_push_status(raw: object) -> Mapping[str, JsonValue]:
    row = record(raw, "channelDetails.pushApiStatus")
    result: dict[str, JsonValue] = {}
    for key in ("configured", "enabled", "hasSecret"):
        result[key] = boolean(field(row, key, "pushApiStatus"), key)
    for key in (
        "secretStub",
        "lastPushAttemptAt",
        "lastPushAttemptStatus",
        "lastPushAttemptStatusMessage",
        "lastSuccessfulPushAt",
        "lastSuccessfulPushMessage",
    ):
        result[key] = nullable_string(field(row, key, "pushApiStatus"), key)
    if result["lastPushAttemptStatus"] not in (None, "SUCCESS", "FAILURE"):
        raise invalid(
            "lastPushAttemptStatus", "SUCCESS, FAILURE or null", result["lastPushAttemptStatus"]
        )
    return MappingProxyType(result)


def decode_push_status(raw: object) -> PushStatus:
    row = record(raw, "pushStatus")

    def read(key: str) -> object:
        return field(row, key, "pushStatus")

    attempt = nullable_string(read("lastPushAttemptStatus"), "lastPushAttemptStatus")
    if attempt not in (None, "SUCCESS", "FAILURE"):
        raise invalid("lastPushAttemptStatus", "SUCCESS, FAILURE or null", attempt)
    return PushStatus(
        boolean(read("configured"), "configured"),
        boolean(read("enabled"), "enabled"),
        nullable_string(read("endpointUrl"), "endpointUrl"),
        boolean(read("hasCredential"), "hasCredential"),
        nullable_string(read("secretStub"), "secretStub"),
        nullable_string(read("lastPushAttemptAt"), "lastPushAttemptAt"),
        nullable_string(read("lastPushAttemptStatus"), "lastPushAttemptStatus"),
        nullable_string(read("lastPushAttemptStatusMessage"), "lastPushAttemptStatusMessage"),
        nullable_string(read("lastSuccessfulPushAt"), "lastSuccessfulPushAt"),
        nullable_string(read("lastSuccessfulPushMessage"), "lastSuccessfulPushMessage"),
    )


def decode_admin_body(raw: object, endpoint: str) -> Mapping[str, JsonValue]:
    row = record(raw, endpoint)
    expected = {
        "settings": {"apiKey"},
        "visitor-disclosure-language-settings": {"preferredMode", "fallbackLanguageBcp47"},
        "verification-file": {"verificationFileToken"},
        "push-api/enabled": {"enabled"},
    }
    allowed = expected.get(endpoint, set())
    if not set(row) <= allowed:
        raise invalid(endpoint, "recognized fields", row)
    if endpoint != "settings" and set(row) != allowed:
        raise invalid(endpoint, "required fields", row)
    if "apiKey" in row:
        string(row["apiKey"], "apiKey", empty=True)
    if "enabled" in row:
        boolean(row["enabled"], "enabled")
    if "verificationFileToken" in row:
        value = string(row["verificationFileToken"], "verificationFileToken").strip()
        if len(value) > 255 or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
            raise invalid("verificationFileToken", "valid verification token", value)
    if endpoint == "visitor-disclosure-language-settings":
        decode_language_settings(dict(row))
    return MappingProxyType(
        {key: json_value(value, f"{endpoint}.{key}") for key, value in row.items()}
    )


def positive_page(value: str, maximum: int, path: str) -> int:
    if not re.fullmatch(r"[1-9][0-9]{0,8}", value) or int(value) > maximum:
        raise invalid(path, f"integer from 1 to {maximum}", value)
    return int(value)


def decode_content_query(request: object) -> ContentQuery:
    # Django HTTP boundary; avoid a dependency on Django for pure backend decoders.
    from django.http import HttpRequest

    if not isinstance(request, HttpRequest):
        raise invalid("request", "HttpRequest", request)
    query = request.GET
    sort = query.get("sortBy", "ADDED_ORDER")
    direction = query.get("sortDir", "desc")
    if sort not in {
        "ADDED_ORDER",
        "CONTENT_TYPE",
        "DISCLOSURE_TYPE",
        "PAGE_URL",
    } or direction not in {"asc", "desc"}:
        raise invalid("sort", "valid sort field and direction", sort)
    disclosed = query.get("isDisclosed")
    if disclosed not in (None, "true", "false"):
        raise invalid("isDisclosed", "boolean string", disclosed)

    def values(key: str) -> tuple[str, ...]:
        result = tuple(query.getlist(key))
        if len(result) > 100 or any(not x.strip() for x in result):
            raise invalid(key, "up to 100 nonempty values", result)
        return result

    return ContentQuery(
        query.get("searchText", ""),
        values("contentType[]"),
        values("disclosureType[]"),
        values("pageUrl[]"),
        values("issueImpact[]"),
        None if disclosed is None else disclosed == "true",
        sort,
        direction,
        positive_page(query.get("pageNumber", "1"), 999999999, "pageNumber"),
        positive_page(query.get("pageSize", "15"), 100, "pageSize"),
    )
