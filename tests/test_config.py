from app.core.config import Settings


def test_settings_accept_valid_values():
    settings = Settings(session_secret="a-secure-test-secret", reminder_hours_before=12)
    assert settings.reminder_hours_before == 12
    assert str(settings.timezone) == "Europe/Moscow"
