from django.contrib.sites.models import Site
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from ...errors import IntegrationError
from ...repositories import SettingsRepository
from ...synchronization.pull import run_due_pull
from ...synchronization.render import RendererCache


class Command(BaseCommand):
    help = "Process due vera[tag] synchronization work for configured sites."

    def handle(self, *args: object, **options: object) -> None:
        failed = False
        for site in Site.objects.order_by("pk"):
            try:
                result = run_due_pull(site.pk, now=timezone.now())
                state = SettingsRepository().for_site(site.pk)
                if result is None:
                    self.stdout.write(
                        "veratag_tick: pull not due"
                        if state.encrypted_pull_key
                        else "veratag_tick: no connected channel"
                    )
                else:
                    self.stdout.write(f"veratag_tick: {result.message}")
                    failed = failed or not result.ok
                if state.encrypted_pull_key and (result is None or not result.ok):
                    render = RendererCache().reconcile(site.pk, due_only=True)
                    if not render.ok:
                        failed = True
            except IntegrationError as error:
                self.stderr.write(f"veratag_tick: {error}")
                failed = True
        if failed:
            raise CommandError("One or more integration operations failed.")
