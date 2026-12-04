from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = (("sites", "0002_alter_domain_unique"),)
    operations = (
        migrations.CreateModel(
            name="IntegrationState",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("site", models.OneToOneField("sites.Site", on_delete=models.CASCADE)),
                ("encrypted_pull_key", models.TextField(default="", blank=True)),
                ("encrypted_push_secret", models.TextField(default="", blank=True)),
                ("push_enabled", models.BooleanField(default=False)),
                ("verification_token", models.CharField(max_length=255, default="", blank=True)),
                ("channel_display_name", models.TextField(default="", blank=True)),
                ("channel_paths", models.JSONField(default=dict)),
                ("language_settings", models.JSONField(default=dict)),
                ("channel_push_status", models.JSONField(null=True, default=None)),
                ("last_pull_status", models.JSONField(default=dict)),
                ("last_tick_at", models.DateTimeField(null=True, blank=True)),
                ("next_pull_at", models.DateTimeField(null=True, blank=True)),
                ("last_successful_pull_at", models.DateTimeField(null=True, blank=True)),
                ("has_connected", models.BooleanField(default=False)),
                ("lease_until", models.DateTimeField(null=True, blank=True)),
                (
                    "authorization_probe_digest",
                    models.CharField(max_length=64, default="", blank=True),
                ),
                ("authorization_probe_expires_at", models.DateTimeField(null=True, blank=True)),
                ("authorization_probe_verified_at", models.DateTimeField(null=True, blank=True)),
                ("authorization_probe_failed", models.BooleanField(default=False)),
            ],
            options={
                "verbose_name": "Disclosure integration",
                "verbose_name_plural": "Disclosure integration",
                "permissions": (("manage_integration", "Can manage vera[tag] integration"),),
            },
        ),
        migrations.CreateModel(
            name="DisclosureBatch",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("site", models.ForeignKey("sites.Site", on_delete=models.CASCADE)),
                ("fetched_at", models.DateTimeField()),
                ("content_count", models.PositiveIntegerField()),
            ],
            options={
                "indexes": [models.Index(fields=["site", "fetched_at"], name="vt_i_6051c4bd7ec3")],
            },
        ),
        migrations.CreateModel(
            name="DisclosurePage",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("site", models.ForeignKey("sites.Site", on_delete=models.CASCADE)),
                (
                    "batch",
                    models.ForeignKey(
                        "veratag_django_cms.disclosurebatch",
                        on_delete=models.CASCADE,
                        related_name="pages",
                        null=True,
                        blank=True,
                    ),
                ),
                ("page_url", models.TextField()),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=["site", "page_url"], name="vt_u_1d63e1d8a90e")
                ],
            },
        ),
        migrations.CreateModel(
            name="DisclosureContentItem",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "page",
                    models.ForeignKey(
                        "veratag_django_cms.disclosurepage",
                        on_delete=models.CASCADE,
                        related_name="content",
                    ),
                ),
                ("content_id", models.CharField(max_length=255)),
                ("content_type", models.CharField(max_length=100)),
                ("content_html_tag", models.CharField(max_length=100)),
                ("content_display", models.JSONField(blank=True, null=True)),
                ("disclosure_type", models.CharField(max_length=255, null=True, blank=True)),
                ("configuration_ref", models.CharField(max_length=255, null=True, blank=True)),
                ("should_be_disclosed", models.BooleanField(null=True)),
                ("added_order", models.PositiveIntegerField()),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=["page", "content_id"], name="vt_u_cf1ce9a2caed")
                ],
                "indexes": [
                    models.Index(fields=["content_type"], name="vt_i_6a904f388d50"),
                    models.Index(fields=["disclosure_type"], name="vt_i_74f930a350f1"),
                    models.Index(fields=["configuration_ref"], name="vt_i_30bec7058268"),
                ],
            },
        ),
        migrations.CreateModel(
            name="DisclosureContentIssue",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "content",
                    models.ForeignKey(
                        "veratag_django_cms.disclosurecontentitem",
                        on_delete=models.CASCADE,
                        related_name="issues",
                    ),
                ),
                ("external_id", models.BigIntegerField(null=True)),
                ("reason", models.CharField(max_length=255)),
                ("impact", models.CharField(max_length=50)),
                ("message", models.TextField()),
                ("detected_at", models.DateTimeField(null=True, blank=True)),
            ],
            options={
                "indexes": [models.Index(fields=["impact"], name="vt_i_b3abde4d39fb")],
            },
        ),
        migrations.CreateModel(
            name="DisclosureConfiguration",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("site", models.ForeignKey("sites.Site", on_delete=models.CASCADE)),
                ("ref", models.CharField(max_length=255)),
                ("name", models.TextField()),
                ("placement_refs", models.JSONField(default=list)),
                ("slots", models.JSONField(default=dict)),
                ("issues", models.JSONField(default=list)),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=["site", "ref"], name="vt_u_7c59c44d4196")
                ],
            },
        ),
        migrations.CreateModel(
            name="DisclosurePlacement",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("site", models.ForeignKey("sites.Site", on_delete=models.CASCADE)),
                ("ref", models.CharField(max_length=255)),
                ("name", models.TextField()),
                ("schema_name", models.CharField(max_length=255)),
                ("schema_version", models.CharField(max_length=255)),
                ("renderer_filename", models.CharField(max_length=255)),
                ("renderer_version", models.CharField(max_length=255)),
                ("raw_params", models.JSONField(default=dict)),
                ("slot_bindings", models.JSONField(default=dict)),
                ("issues", models.JSONField(default=list)),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=["site", "ref"], name="vt_u_eed6a3efd17d")
                ],
            },
        ),
        migrations.CreateModel(
            name="DisclosureTextTemplate",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("site", models.ForeignKey("sites.Site", on_delete=models.CASCADE)),
                ("ref", models.CharField(max_length=255)),
                ("name", models.TextField()),
                ("texts", models.JSONField(default=dict)),
                ("issues", models.JSONField(default=list)),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=["site", "ref"], name="vt_u_1494de88984e")
                ],
            },
        ),
        migrations.CreateModel(
            name="DisclosureContentOverview",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("site", models.ForeignKey("sites.Site", on_delete=models.CASCADE)),
                (
                    "content",
                    models.OneToOneField(
                        "veratag_django_cms.disclosurecontentitem", on_delete=models.CASCADE
                    ),
                ),
                ("page_url", models.TextField()),
                ("search_text", models.TextField(default="", blank=True)),
                ("configuration_name", models.TextField(null=True)),
                ("issues", models.JSONField(default=list)),
            ],
            options={
                "indexes": [models.Index(fields=["site", "page_url"], name="vt_i_571bc54574c2")],
            },
        ),
        migrations.CreateModel(
            name="RenderScript",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("site", models.ForeignKey("sites.Site", on_delete=models.CASCADE)),
                ("filename", models.CharField(max_length=255)),
                ("required_version", models.CharField(max_length=255)),
                ("cached_version", models.CharField(max_length=255, null=True, blank=True)),
                ("cache_name", models.CharField(max_length=255, null=True, blank=True)),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=["site", "filename"], name="vt_u_9dce98b36c05")
                ],
            },
        ),
        migrations.CreateModel(
            name="RenderScriptFetchStatus",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "script",
                    models.OneToOneField(
                        "veratag_django_cms.renderscript", on_delete=models.CASCADE
                    ),
                ),
                ("last_fetch_ok", models.BooleanField(default=False)),
                ("last_fetch_error", models.TextField(null=True)),
                ("last_fetch_at", models.DateTimeField(null=True, blank=True)),
            ],
        ),
        migrations.CreateModel(
            name="PushReceivedLog",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("site", models.ForeignKey("sites.Site", on_delete=models.CASCADE)),
                ("received_at", models.DateTimeField()),
                ("instruction", models.CharField(max_length=255)),
                ("ref", models.CharField(max_length=255, null=True, blank=True)),
                ("applied_successfully", models.BooleanField()),
                ("error_message", models.TextField(null=True)),
            ],
            options={
                "indexes": [models.Index(fields=["site", "received_at"], name="vt_i_4dced708b542")],
            },
        ),
    )
