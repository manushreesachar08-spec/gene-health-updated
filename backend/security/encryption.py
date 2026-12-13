"""Phase 8: Field-level AES-256-GCM authenticated encryption for sensitive fields.

Uses `cryptography.hazmat.primitives.ciphers.aead.AESGCM` with a 256-bit key
read from `GENEBRIDGE_ENCRYPTION_KEY` (or an explicit dev-only fallback when
ENVIRONMENT != 'production'). Transparently handles legacy plaintext seeded rows
while encrypting all newly persisted sensitive fields with `aes256gcm:<nonce>:<ct>`.
"""

import base64
import hashlib
import os
from typing import Optional

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

PREFIX = "aes256gcm:"


def _get_aes_key() -> bytes:
    env_key = os.environ.get("GENEBRIDGE_ENCRYPTION_KEY", "").strip()
    if env_key:
        try:
            raw = base64.urlsafe_b64decode(env_key.encode("utf-8"))
            if len(raw) == 32:
                return raw
        except Exception:
            pass
        return hashlib.sha256(env_key.encode("utf-8")).digest()

    if os.environ.get("ENVIRONMENT", "development").lower() == "production":
        raise RuntimeError(
            "GENEBRIDGE_ENCRYPTION_KEY must be configured when ENVIRONMENT=production."
        )
    return hashlib.sha256(b"genebridge-academic-dev-aes256-key-2026").digest()


def encrypt_field(plaintext: Optional[str]) -> str:
    """Encrypt a sensitive string using AES-256-GCM with a random 96-bit nonce."""
    if not plaintext:
        return ""
    if plaintext.startswith(PREFIX):
        return plaintext
    aesgcm = AESGCM(_get_aes_key())
    nonce = os.urandom(12)
    ct = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    return (
        f"{PREFIX}"
        f"{base64.urlsafe_b64encode(nonce).decode('ascii')}:"
        f"{base64.urlsafe_b64encode(ct).decode('ascii')}"
    )


def decrypt_field(stored: Optional[str]) -> str:
    """Decrypt an AES-256-GCM field; pass through legacy unencrypted strings safely."""
    if not stored:
        return ""
    if not stored.startswith(PREFIX):
        return stored
    try:
        _, nonce_b64, ct_b64 = stored.split(":", 2)
        nonce = base64.urlsafe_b64decode(nonce_b64.encode("ascii"))
        ct = base64.urlsafe_b64decode(ct_b64.encode("ascii"))
        aesgcm = AESGCM(_get_aes_key())
        return aesgcm.decrypt(nonce, ct, None).decode("utf-8")
    except Exception:
        return "[DECRYPTION_ERROR]"
