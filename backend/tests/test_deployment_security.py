import pytest

from app.config import Settings, _DEFAULT_SECRET


@pytest.fixture
def production_settings():
    return {
        "APP_ENV": "production",
        "DEBUG": False,
        "FRONTEND_URL": "https://portal.fuelos.com/",
        "SECRET_KEY": "a" * 64,
        "PII_ENCRYPTION_KEY": "b" * 64,
        "SEED_DEMO_DATA": False,
    }


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"DEBUG": True}, "DEBUG"),
        ({"SECRET_KEY": _DEFAULT_SECRET}, "SECRET_KEY"),
        ({"SECRET_KEY": ""}, "SECRET_KEY"),
        ({"SECRET_KEY": "short"}, "SECRET_KEY"),
        ({"PII_ENCRYPTION_KEY": ""}, "PII_ENCRYPTION_KEY"),
        ({"PII_ENCRYPTION_KEY": "a" * 64}, "PII_ENCRYPTION_KEY"),
        ({"SEED_DEMO_DATA": True}, "SEED_DEMO_DATA"),
        ({"FRONTEND_URL": "http://portal.fuelos.com"}, "FRONTEND_URL"),
        ({"FRONTEND_URL": "https://portal.fuelos.com/login"}, "FRONTEND_URL"),
    ],
)
def test_production_rejects_unsafe_configuration(production_settings, overrides, message):
    settings = Settings(_env_file=None, **(production_settings | overrides))
    with pytest.raises(RuntimeError, match=message):
        settings.validate_security()


def test_production_uses_only_configured_origin(production_settings):
    settings = Settings(_env_file=None, **production_settings)
    settings.validate_security()
    assert settings.cors_origins == ["https://portal.fuelos.com"]
    assert not settings.simulator_enabled
    assert not settings.demo_seed_enabled


def test_development_can_keep_existing_debug_workflow():
    settings = Settings(
        _env_file=None,
        APP_ENV="development",
        DEBUG=True,
        FRONTEND_URL="http://localhost:5174/",
        SEED_DEMO_DATA=None,
    )
    settings.validate_security()
    assert "http://localhost:5174" in settings.cors_origins
    assert "http://127.0.0.1:5188" in settings.cors_origins
    assert settings.simulator_enabled
    assert settings.demo_seed_enabled


def test_development_demo_seed_can_be_disabled_with_debug():
    settings = Settings(_env_file=None, APP_ENV="development", DEBUG=True, SEED_DEMO_DATA=False)
    assert settings.simulator_enabled
    assert not settings.demo_seed_enabled
