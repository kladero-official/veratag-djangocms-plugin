from django.db import transaction

from . import models as m
from .backend.factory import client_for
from .dto import UnregisterResult
from .errors import BackendResponseError, BackendTransportError, CredentialError, DecodeError
from .repositories import SettingsRepository
from .synchronization.render import RendererCache


@transaction.atomic
def reset_local(site_id: int) -> None:
    SettingsRepository().locked(site_id)
    RendererCache().remove_all(site_id)
    for model in (
        m.DisclosurePage,
        m.DisclosureBatch,
        m.DisclosureConfiguration,
        m.DisclosurePlacement,
        m.DisclosureTextTemplate,
        m.PushReceivedLog,
        m.DisclosureContentOverview,
    ):
        model.objects.filter(site_id=site_id).delete()
    SettingsRepository().clear_connection(site_id)


@transaction.atomic
def remove_connection(site_id: int) -> UnregisterResult:
    repository = SettingsRepository()
    state = repository.locked(site_id)
    warning = None
    try:
        key = repository.key(state)
        if key:
            status = client_for(state).remove_push(key)
            if status.configured or status.enabled or status.has_credential:
                warning = "The backend did not confirm push registration removal."
    except (BackendResponseError, BackendTransportError, CredentialError, DecodeError) as error:
        warning = str(error)
    reset_local(site_id)
    return UnregisterResult(True, warning)
