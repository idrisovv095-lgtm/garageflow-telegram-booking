from app.core.config import get_settings
from app.web.auth import valid_credentials


def test_admin_credentials(monkeypatch):
    monkeypatch.setenv("ADMIN_USERNAME", "owner")
    monkeypatch.setenv("ADMIN_PASSWORD", "safe-password")
    get_settings.cache_clear()
    assert valid_credentials("owner", "safe-password")
    assert not valid_credentials("owner", "wrong")
    get_settings.cache_clear()
