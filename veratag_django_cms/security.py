import base64
import hmac
import os
import re
import secrets

from cryptography.fernet import Fernet, InvalidToken

from .errors import ConfigurationError, CredentialError


class SecretsCodec:
    def __init__(self) -> None:
        key = os.environ.get("VERATAG_ENCRYPTION_KEY", "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{43}=", key):
            raise ConfigurationError("VERATAG_ENCRYPTION_KEY")
        raw = base64.urlsafe_b64decode(key)
        if len(raw) != 32 or base64.urlsafe_b64encode(raw).decode("ascii") != key:
            raise ConfigurationError("VERATAG_ENCRYPTION_KEY")
        self._fernet = Fernet(key.encode("ascii"))

    def encrypt(self, plaintext: str) -> str:
        if not plaintext.strip():
            raise CredentialError("empty credential")
        return self._fernet.encrypt(plaintext.encode("utf-8")).decode("ascii")

    def decrypt(self, encrypted: str) -> str:
        try:
            return self._fernet.decrypt(encrypted.encode("ascii")).decode("utf-8")
        except (InvalidToken, UnicodeError):
            raise CredentialError("stored credential cannot be decrypted") from None


def new_push_secret() -> str:
    return secrets.token_urlsafe(48)


def bearer_matches(expected: str, header: str) -> bool:
    parts = header.strip().split()
    return (
        len(parts) == 2
        and parts[0].lower() == "bearer"
        and hmac.compare_digest(expected.encode("utf-8"), parts[1].encode("utf-8"))
    )
