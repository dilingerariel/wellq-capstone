from fastapi.testclient import TestClient

from app.config import settings
from app.main import app


def test_vercel_preview_overrides_a_production_scoped_custom_value(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setenv("VERCEL_ENV", "preview")
    assert not settings.is_production

    monkeypatch.setenv("VERCEL_ENV", "production")
    assert settings.is_production


def test_health_stays_live_when_startup_dependencies_are_unavailable(monkeypatch):
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "ACCOUNT_AUTH_ENABLED", False)
    monkeypatch.setattr(settings, "DEMO_AUTH_ENABLED", False)
    monkeypatch.setattr(
        type(settings),
        "validate_clinical_services",
        lambda self: (_ for _ in ()).throw(RuntimeError("missing service configuration")),
    )

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 503
