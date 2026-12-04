import json
from dataclasses import dataclass

from django.http import HttpRequest
from django.urls import reverse

from ..decoders import array, decode_language_settings, json_value, mutable_json, record, string
from ..models import (
    DisclosureConfiguration,
    DisclosureContentItem,
    DisclosurePlacement,
    DisclosureTextTemplate,
)
from ..repositories import SettingsRepository
from ..synchronization.render import RendererCache
from .language import LanguageResolver

FIXED = {
    "disclosure_acronym": "disclosureAcronym",
    "disclosure_label": "disclosureLabel",
    "disclosure_message": "disclosureGeneralMessage",
}


@dataclass(frozen=True, slots=True)
class PageDisclosure:
    payload: dict[str, object]
    scripts: tuple[str, ...]


def bound_params(raw: object, bindings: object, slots: dict[str, str]) -> dict[str, object] | None:
    result = mutable_json(json_value(raw, "params"))
    if not isinstance(result, dict):
        return None
    for path, slot in record(bindings, "slotBindings").items():
        if not isinstance(slot, str) or slot not in slots:
            return None
        keys = path.split(".")
        if any(not key or key in {"__proto__", "constructor", "prototype"} for key in keys):
            return None
        cursor = result
        for key in keys[:-1]:
            if key not in cursor:
                cursor[key] = {}
            node = cursor[key]
            if not isinstance(node, dict):
                return None
            cursor = node
        cursor[keys[-1]] = slots[slot]
    return result


class DisclosureDocumentBuilder:
    def build(
        self, site_id: int, request: HttpRequest, entries: tuple[DisclosureContentItem, ...]
    ) -> PageDisclosure:
        state = SettingsRepository().for_site(site_id)
        if not state.language_settings:
            return PageDisclosure({}, ())
        settings = decode_language_settings(state.language_settings)
        records = []
        scripts = []
        for entry in entries:
            config = DisclosureConfiguration.objects.filter(
                site_id=site_id, ref=entry.configuration_ref
            ).first()
            if not config or not entry.disclosure_type:
                continue
            by_language: dict[str, dict[str, str]] = {}
            for slot, languages in record(config.slots, "slots").items():
                for lang, value in record(languages, "languages").items():
                    item = record(value, "slot")
                    text = None
                    if "custom" in item:
                        text = string(item["custom"], "custom", empty=True)
                    elif "templateRef" in item:
                        template = DisclosureTextTemplate.objects.filter(
                            site_id=site_id, ref=string(item["templateRef"], "templateRef")
                        ).first()
                        if template and lang in template.texts:
                            text = string(template.texts[lang], "template text", empty=True)
                    if text and text.strip():
                        by_language.setdefault(lang, {})[slot] = text.strip()
            available = tuple(
                lang for lang, slots in by_language.items() if all(key in slots for key in FIXED)
            )
            language = LanguageResolver().choose(request, settings, available)
            if language is None:
                continue
            slots = by_language[language]
            placements = []
            for ref in array(config.placement_refs, "placement refs"):
                placement = DisclosurePlacement.objects.filter(
                    site_id=site_id, ref=string(ref, "placement ref")
                ).first()
                if placement is None:
                    continue
                params = bound_params(placement.raw_params, placement.slot_bindings, slots)
                if params is None:
                    continue
                placements.append(
                    {
                        "placementName": placement.name,
                        "placementConfigSchema": {
                            "schemaName": placement.schema_name,
                            "schemaVersion": placement.schema_version,
                        },
                        "params": params,
                    }
                )
                if (
                    placement.renderer_filename not in scripts
                    and RendererCache().open_verified(
                        site_id, placement.renderer_filename, placement.renderer_version
                    )
                    is not None
                ):
                    scripts.append(placement.renderer_filename)
            if not placements:
                continue
            info = {value: slots[key] for key, value in FIXED.items()}
            info["disclosureLanguage"] = language
            records.append(
                {
                    "contentIdentification": {
                        "contentId": entry.content_id,
                        "contentType": entry.content_type,
                        "contentHtmlTag": entry.content_html_tag,
                    },
                    "disclosure": {
                        "type": entry.disclosure_type,
                        "disclosureInformation": info,
                        "disclosurePlacements": placements,
                    },
                }
            )
        if not records:
            return PageDisclosure({}, ())
        return PageDisclosure(
            {
                "site": f"{request.scheme}://{request.get_host()}",
                "page": request.build_absolute_uri(),
                "contentRecords": records,
            },
            tuple(scripts),
        )

    def to_json_script(self, document: PageDisclosure) -> str:
        text = json.dumps(
            document.payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).translate(
            {ord("<"): "\\u003c", ord(">"): "\\u003e", ord("&"): "\\u0026", ord("'"): "\\u0027"}
        )
        return f'<script type="application/json" id="disclosure-data">{text}</script>\n'

    def renderer_tags(self, document: PageDisclosure) -> str:
        from html import escape

        urls = (
            reverse("veratag:render_script", kwargs={"file_name": name})
            for name in document.scripts
        )
        return "".join(f'<script src="{escape(url, quote=True)}" defer></script>\n' for url in urls)
