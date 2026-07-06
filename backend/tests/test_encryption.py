from cryptography.fernet import Fernet

from app.config import get_settings
from app.core import encryption


def test_encrypt_decrypt_roundtrip(monkeypatch):
    key = Fernet.generate_key().decode()
    monkeypatch.setenv("ENCRYPTION_KEY", key)
    get_settings.cache_clear()
    encryption._fernet = None

    original = "secret-token-value"
    encrypted = encryption.encrypt(original)
    assert encrypted != original
    assert encryption.decrypt(encrypted) == original

    get_settings.cache_clear()
    encryption._fernet = None
