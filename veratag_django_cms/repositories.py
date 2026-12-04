from datetime import datetime

from django.db import transaction
from django.db.models import Count, Q

from . import models as m
from .decoders import array, mutable_json, record, string
from .dto import (
    ContentItem,
    ContentQuery,
    DisclosureConfiguration,
    DisclosureIssue,
    DisclosurePlacement,
    PullSnapshot,
    RenderScriptReference,
    TextTemplate,
)
from .errors import ConsistencyError
from .security import SecretsCodec


def iso(value: datetime | None) -> str | None:
    return value.isoformat().replace("+00:00", "Z") if value else None


def issue_json(issue: DisclosureIssue) -> dict[str, object]:
    return {
        "id": issue.external_id,
        "reason": issue.reason,
        "impact": issue.impact,
        "message": issue.message,
        "detectedAt": iso(issue.detected_at),
    }


class SettingsRepository:
    def for_site(self, site_id: int) -> m.IntegrationState:
        state, _ = m.IntegrationState.objects.get_or_create(site_id=site_id)
        return state

    def locked(self, site_id: int) -> m.IntegrationState:
        self.for_site(site_id)
        return m.IntegrationState.objects.select_for_update().get(site_id=site_id)

    def key(self, state: m.IntegrationState) -> str:
        return SecretsCodec().decrypt(state.encrypted_pull_key) if state.encrypted_pull_key else ""

    @transaction.atomic
    def save_pull_api_key(self, site_id: int, plaintext: str) -> bool:
        state = self.locked(site_id)
        if self.key(state) == plaintext:
            return False
        state.encrypted_pull_key = SecretsCodec().encrypt(plaintext) if plaintext else ""
        state.last_pull_status = {}
        state.next_pull_at = None
        state.save(update_fields=["encrypted_pull_key", "last_pull_status", "next_pull_at"])
        return True

    @transaction.atomic
    def set_push_credentials(self, site_id: int, secret: str, enabled: bool) -> None:
        state = self.locked(site_id)
        state.encrypted_push_secret = SecretsCodec().encrypt(secret) if secret else ""
        state.push_enabled = enabled
        state.save(update_fields=["encrypted_push_secret", "push_enabled"])

    def clear_connection(self, site_id: int) -> None:
        state = self.locked(site_id)
        initial = m.IntegrationState(site_id=site_id)
        fields = [
            field.name
            for field in state._meta.concrete_fields
            if not field.primary_key and field.name != "site"
        ]
        for field in fields:
            setattr(state, field, getattr(initial, field))
        state.save(update_fields=fields)


class SnapshotRepository:
    def upsert_configuration(self, site_id: int, config: DisclosureConfiguration) -> None:
        m.DisclosureConfiguration.objects.update_or_create(
            site_id=site_id,
            ref=config.ref,
            defaults={
                "name": config.name,
                "placement_refs": list(config.placement_refs),
                "slots": mutable_json(config.slots),
                "issues": [issue_json(i) for i in config.issues],
            },
        )

    def upsert_placement(self, site_id: int, placement: DisclosurePlacement) -> None:
        m.DisclosurePlacement.objects.update_or_create(
            site_id=site_id,
            ref=placement.ref,
            defaults={
                "name": placement.name,
                "schema_name": placement.schema_name,
                "schema_version": placement.schema_version,
                "renderer_filename": placement.render_script.file_name,
                "renderer_version": placement.render_script.version,
                "raw_params": mutable_json(placement.raw_params),
                "slot_bindings": dict(placement.slot_bindings),
                "issues": [issue_json(i) for i in placement.issues],
            },
        )

    def upsert_template(self, site_id: int, template: TextTemplate) -> None:
        m.DisclosureTextTemplate.objects.update_or_create(
            site_id=site_id,
            ref=template.ref,
            defaults={
                "name": template.name,
                "texts": dict(template.texts),
                "issues": [issue_json(i) for i in template.issues],
            },
        )

    def upsert_content(self, page: m.DisclosurePage, item: ContentItem, added_order: int) -> None:
        existing = m.DisclosureContentItem.objects.filter(
            page=page, content_id=item.content_id
        ).first()
        order = existing.added_order if existing is not None else added_order
        row, _ = m.DisclosureContentItem.objects.update_or_create(
            page=page,
            content_id=item.content_id,
            defaults={
                "content_type": item.content_type,
                "content_html_tag": item.content_html_tag,
                "content_display": mutable_json(item.content_display),
                "disclosure_type": item.disclosure_type,
                "configuration_ref": item.configuration_ref,
                "should_be_disclosed": item.should_be_disclosed,
                "added_order": order,
            },
        )
        row.issues.all().delete()
        m.DisclosureContentIssue.objects.bulk_create(
            [
                m.DisclosureContentIssue(
                    content=row,
                    external_id=i.external_id,
                    reason=i.reason,
                    impact=i.impact,
                    message=i.message,
                    detected_at=i.detected_at,
                )
                for i in item.issues
            ]
        )
        ContentOverviewRepository().reconcile_content(page.site_id, row)

    @transaction.atomic
    def replace_snapshot(self, site_id: int, snapshot: PullSnapshot) -> int:
        state = SettingsRepository().locked(site_id)
        count = sum(len(page.content) for page in snapshot.pages)
        batch = m.DisclosureBatch.objects.create(
            site_id=site_id, fetched_at=snapshot.fetched_at, content_count=count
        )
        m.DisclosurePage.objects.filter(site_id=site_id).delete()
        m.DisclosureConfiguration.objects.filter(site_id=site_id).delete()
        m.DisclosurePlacement.objects.filter(site_id=site_id).delete()
        m.DisclosureTextTemplate.objects.filter(site_id=site_id).delete()
        for configuration in snapshot.configurations.values():
            self.upsert_configuration(site_id, configuration)
        for placement in snapshot.placements.values():
            self.upsert_placement(site_id, placement)
        for template in snapshot.text_templates.values():
            self.upsert_template(site_id, template)
        order = 0
        for page in snapshot.pages:
            row = m.DisclosurePage.objects.create(
                site_id=site_id, batch=batch, page_url=page.page_url
            )
            for item in page.content:
                order += 1
                self.upsert_content(row, item, order)
        m.DisclosureBatch.objects.filter(site_id=site_id).exclude(pk=batch.pk).delete()
        state.channel_display_name = snapshot.channel_display_name
        state.channel_paths = dict(snapshot.channel_paths)
        state.language_settings = {
            "preferredMode": snapshot.language_settings.preferred_mode.value,
            "fallbackLanguageBcp47": snapshot.language_settings.fallback_language_bcp47,
            "hasBeenSynced": True,
        }
        state.channel_push_status = (
            mutable_json(snapshot.channel_push_status)
            if snapshot.channel_push_status is not None
            else None
        )
        state.has_connected = True
        state.last_successful_pull_at = snapshot.fetched_at
        state.save(
            update_fields=[
                "channel_display_name",
                "channel_paths",
                "language_settings",
                "channel_push_status",
                "has_connected",
                "last_successful_pull_at",
            ]
        )
        return batch.pk

    def stored_content_count(self, site_id: int) -> int:
        return m.DisclosureContentItem.objects.filter(page__site_id=site_id).count()

    def raw_snapshot(self, site_id: int) -> dict[str, object]:
        state = SettingsRepository().for_site(site_id)
        paths = state.channel_paths
        if not paths:
            from .decoders import CHANNEL_PATHS

            paths = {name: "" for name in CHANNEL_PATHS}
        configs = {
            r.ref: {
                "name": r.name,
                "issues": r.issues,
                "placementRefs": r.placement_refs,
                "slots": r.slots,
            }
            for r in m.DisclosureConfiguration.objects.filter(site_id=site_id).order_by("ref")
        }
        placements = {
            r.ref: {
                "name": r.name,
                "issues": r.issues,
                "schema": {"schemaName": r.schema_name, "schemaVersion": r.schema_version},
                "renderScript": {
                    "fileName": r.renderer_filename,
                    "scriptReleaseVersion": r.renderer_version,
                },
                "rawParams": r.raw_params,
                "slotBindings": r.slot_bindings,
            }
            for r in m.DisclosurePlacement.objects.filter(site_id=site_id).order_by("ref")
        }
        templates = {
            r.ref: {"name": r.name, "issues": r.issues, "texts": r.texts}
            for r in m.DisclosureTextTemplate.objects.filter(site_id=site_id).order_by("ref")
        }
        pages = [
            {
                "pageUrl": page.page_url,
                "content": [
                    self.content_json(item)
                    for item in page.content.all().order_by("added_order", "pk")
                ],
            }
            for page in m.DisclosurePage.objects.filter(site_id=site_id).order_by("pk")
        ]
        return {
            "channelDetails": {
                "displayName": state.channel_display_name or None,
                "paths": paths,
                "pushApiStatus": state.channel_push_status or None,
            },
            "configurations": configs,
            "placements": placements,
            "textTemplates": templates,
            "pages": pages,
        }

    def content_json(self, item: m.DisclosureContentItem) -> dict[str, object]:
        return {
            "contentId": item.content_id,
            "contentType": item.content_type,
            "contentHtmlTag": item.content_html_tag,
            "contentDisplay": item.content_display,
            "disclosureType": item.disclosure_type,
            "configurationRef": item.configuration_ref,
            "shouldBeDisclosed": item.should_be_disclosed,
            "issues": [
                {
                    "id": i.external_id,
                    "reason": i.reason,
                    "impact": i.impact,
                    "message": i.message,
                    "detectedAt": iso(i.detected_at),
                }
                for i in item.issues.all().order_by("pk")
            ],
        }

    def configuration_dependencies(
        self, config: m.DisclosureConfiguration
    ) -> tuple[set[str], set[str]]:
        placements = {
            string(ref, "placement ref") for ref in array(config.placement_refs, "placement refs")
        }
        templates: set[str] = set()
        for languages in record(config.slots, "slots").values():
            for slot in record(languages, "languages").values():
                entry = record(slot, "slot")
                if "templateRef" in entry:
                    templates.add(string(entry["templateRef"], "template ref"))
        return placements, templates

    def collect_detached(self, site_id: int, placements: set[str], templates: set[str]) -> None:
        for config in m.DisclosureConfiguration.objects.filter(site_id=site_id):
            used_placements, used_templates = self.configuration_dependencies(config)
            placements = placements - used_placements
            templates = templates - used_templates
        m.DisclosurePlacement.objects.filter(site_id=site_id, ref__in=placements).delete()
        m.DisclosureTextTemplate.objects.filter(site_id=site_id, ref__in=templates).delete()

    def delete_configuration(self, site_id: int, ref: str) -> None:
        config = m.DisclosureConfiguration.objects.filter(site_id=site_id, ref=ref).first()
        if config is not None:
            placements, templates = self.configuration_dependencies(config)
            config.delete()
            self.collect_detached(site_id, placements, templates)

    def collect_configuration(self, site_id: int, ref: str) -> None:
        if not m.DisclosureContentItem.objects.filter(
            page__site_id=site_id, configuration_ref=ref
        ).exists():
            self.delete_configuration(site_id, ref)

    def replace_configuration(self, site_id: int, config: DisclosureConfiguration) -> None:
        previous = m.DisclosureConfiguration.objects.filter(site_id=site_id, ref=config.ref).first()
        detached = (
            self.configuration_dependencies(previous) if previous is not None else (set(), set())
        )
        self.upsert_configuration(site_id, config)
        self.collect_detached(site_id, *detached)


def paginate(rows: list[dict[str, object]], page: int, size: int) -> dict[str, object]:
    total = len(rows)
    pages = (total + size - 1) // size
    content = rows[(page - 1) * size : page * size]
    return {
        "content": content,
        "totalPages": pages,
        "totalElements": total,
        "pageNumber": page - 1,
        "pageSize": size,
        "first": page == 1,
        "last": page >= pages,
        "numberOfElements": len(content),
        "empty": not content,
    }


class ContentOverviewRepository:
    def reconcile_content(self, site_id: int, content: m.DisclosureContentItem) -> None:
        import json

        raw = SnapshotRepository().content_json(content)
        aggregated = list(array(raw["issues"], "content issues"))
        name = None
        config = m.DisclosureConfiguration.objects.filter(
            site_id=site_id, ref=content.configuration_ref
        ).first()
        if config is not None:
            name = config.name
            aggregated.extend(array(config.issues, "configuration issues"))
            for placement in m.DisclosurePlacement.objects.filter(
                site_id=site_id, ref__in=config.placement_refs
            ):
                aggregated.extend(array(placement.issues, "placement issues"))
            template_refs = set()
            for languages in record(config.slots, "slots").values():
                for slot in record(languages, "languages").values():
                    entry = record(slot, "slot")
                    if "templateRef" in entry:
                        template_refs.add(string(entry["templateRef"], "templateRef"))
            for template in m.DisclosureTextTemplate.objects.filter(
                site_id=site_id, ref__in=template_refs
            ):
                aggregated.extend(array(template.issues, "template issues"))
        unique = {
            json.dumps(value, sort_keys=True, ensure_ascii=False): value for value in aggregated
        }
        m.DisclosureContentOverview.objects.update_or_create(
            site_id=site_id,
            content=content,
            defaults={
                "page_url": content.page.page_url,
                "search_text": " ".join(
                    (
                        content.content_id,
                        content.content_type,
                        content.page.page_url,
                        json.dumps(content.content_display, ensure_ascii=False),
                        name or "",
                    )
                ),
                "configuration_name": name,
                "issues": list(unique.values()),
            },
        )

    def reconcile_issues(self, site_id: int, configuration_ref: str | None = None) -> None:
        rows = m.DisclosureContentItem.objects.filter(page__site_id=site_id)
        if configuration_ref is not None:
            rows = rows.filter(configuration_ref=configuration_ref)
        for row in rows:
            self.reconcile_content(site_id, row)

    def search(self, site_id: int, query: ContentQuery) -> dict[str, object]:
        rows = m.DisclosureContentOverview.objects.filter(site_id=site_id).select_related("content")
        if query.search_text.strip():
            rows = rows.filter(search_text__icontains=query.search_text.strip())
        if query.content_types:
            rows = rows.filter(content__content_type__in=query.content_types)
        if query.disclosure_types:
            rows = rows.filter(content__disclosure_type__in=query.disclosure_types)
        if query.page_urls:
            rows = rows.filter(page_url__in=query.page_urls)
        if query.is_disclosed is True:
            rows = rows.filter(content__should_be_disclosed=True)
        elif query.is_disclosed is False:
            rows = rows.filter(
                Q(content__should_be_disclosed=False) | Q(content__should_be_disclosed__isnull=True)
            )
        field_name = {
            "ADDED_ORDER": "content__added_order",
            "CONTENT_TYPE": "content__content_type",
            "DISCLOSURE_TYPE": "content__disclosure_type",
            "PAGE_URL": "page_url",
        }[query.sort_by]
        prefix = "-" if query.sort_dir == "desc" else ""
        result = []
        for row in rows.order_by(prefix + field_name, "pk"):
            issues = array(row.issues, "issues")
            if query.issue_impacts and not (
                (not issues and "none" in query.issue_impacts)
                or any(record(issue, "issue")["impact"] in query.issue_impacts for issue in issues)
            ):
                continue
            item = row.content
            result.append(
                {
                    "id": str(item.pk),
                    "pageUrl": row.page_url,
                    "contentType": item.content_type,
                    "contentHtmlTag": item.content_html_tag,
                    "contentDisplay": item.content_display,
                    "disclosureType": item.disclosure_type,
                    "configurationRef": item.configuration_ref,
                    "configurationName": row.configuration_name,
                    "isDisclosed": item.should_be_disclosed is True
                    if item.configuration_ref
                    else None,
                    "issues": row.issues,
                }
            )
        return paginate(result, query.page_number, query.page_size)

    def page_url_counts(self, site_id: int) -> tuple[dict[str, object], ...]:
        return tuple(
            {"pageUrl": x["page_url"], "contentCount": x["count"]}
            for x in m.DisclosureContentOverview.objects.filter(site_id=site_id)
            .values("page_url")
            .annotate(count=Count("pk"))
            .order_by("page_url")
        )


class RendererRepository:
    def required_scripts(self, site_id: int) -> tuple[RenderScriptReference, ...]:
        versions: dict[str, str] = {}
        for row in m.DisclosurePlacement.objects.filter(site_id=site_id).order_by("pk"):
            if (
                row.renderer_filename in versions
                and versions[row.renderer_filename] != row.renderer_version
            ):
                raise ConsistencyError("conflicting renderer versions")
            versions[row.renderer_filename] = row.renderer_version
        return tuple(RenderScriptReference(name, version) for name, version in versions.items())


class PushHistoryRepository:
    def page(self, site_id: int, page: int, size: int) -> dict[str, object]:
        return paginate(
            [
                {
                    "id": row.pk,
                    "receivedAt": iso(row.received_at),
                    "instruction": row.instruction,
                    "ref": row.ref,
                    "appliedSuccessfully": row.applied_successfully,
                    "errorMessage": row.error_message,
                }
                for row in m.PushReceivedLog.objects.filter(site_id=site_id).order_by("-pk")
            ],
            page,
            size,
        )
