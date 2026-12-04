from dataclasses import dataclass


class IntegrationError(Exception):
    """Base for failures safe to expose at an integration boundary."""


@dataclass
class DecodeError(IntegrationError):
    path: str
    expected: str
    found: str

    def __str__(self) -> str:
        return f"{self.path}: expected {self.expected}, found {self.found}"


@dataclass
class BackendTransportError(IntegrationError):
    endpoint: str
    reason: str

    def __str__(self) -> str:
        return f"Backend request to {self.endpoint} failed: {self.reason}"


@dataclass
class BackendResponseError(IntegrationError):
    status: int
    code: str
    message: str

    def __str__(self) -> str:
        return f"Backend HTTP {self.status}: {self.message}"


@dataclass
class PushEnvelopeError(IntegrationError):
    code: str
    message: str


@dataclass
class CredentialError(IntegrationError):
    kind: str


@dataclass
class AuthorizationError(IntegrationError):
    kind: str


@dataclass
class RendererFetchError(IntegrationError):
    filename: str
    reason: str


@dataclass
class ConfigurationError(IntegrationError):
    setting: str


@dataclass
class ConsistencyError(IntegrationError):
    invariant: str
