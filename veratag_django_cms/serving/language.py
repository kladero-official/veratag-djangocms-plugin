import re
from typing import TYPE_CHECKING

from ..dto import LanguageMode, LanguageSettings

if TYPE_CHECKING:
    from django.http import HttpRequest


def select_language(requested: str, available: tuple[str, ...]) -> str | None:
    requested = requested.strip()
    if not requested:
        return None
    if requested in available:
        return requested
    normalized = requested.lower().replace("_", "-")
    for language in available:
        if language.lower().replace("_", "-") == normalized:
            return language
    base = normalized.split("-")[0]
    if base != normalized:
        return select_language(base, available)
    return None


def preferred_languages(header: str) -> tuple[str, ...]:
    weighted: list[tuple[float, int, str]] = []
    for index, value in enumerate(header.split(",")):
        match = re.fullmatch(
            r"\s*([A-Za-z]{2,8}(?:[-_][A-Za-z0-9]{1,8})*)(?:\s*;\s*q=(0(?:\.\d{1,3})?|1(?:\.0{1,3})?))?\s*",
            value,
            re.IGNORECASE,
        )
        if match:
            quality = float(match[2]) if match[2] else 1.0
            if quality > 0:
                weighted.append((-quality, index, match[1]))
    return tuple(dict.fromkeys(item[2] for item in sorted(weighted)))


class LanguageResolver:
    def choose(
        self, request: "HttpRequest", settings: LanguageSettings, available: tuple[str, ...]
    ) -> str | None:
        fallback = select_language(settings.fallback_language_bcp47, available)
        if fallback is None:
            return None
        candidates = (
            (getattr(request, "LANGUAGE_CODE", ""),)
            if settings.preferred_mode == LanguageMode.SERVER_PREFERRED
            else preferred_languages(request.headers.get("Accept-Language", ""))
        )
        for language in candidates:
            selected = select_language(language, available)
            if selected is not None:
                return selected
        return fallback
