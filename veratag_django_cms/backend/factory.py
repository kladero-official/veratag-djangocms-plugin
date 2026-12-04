from ..generated_build_config import CONFIG
from ..models import IntegrationState
from .client import BackendClient


def client_for(state: IntegrationState) -> BackendClient:
    return BackendClient(CONFIG)
