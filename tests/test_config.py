from magic_api.utils import config


def test_defaults_load():
    config.get_config.cache_clear()
    assert config.get("ui", "port") == 8000
    assert config.get("backend", "port") == 8001
    assert config.get("ai", "provider") == "rules"
    assert config.get("database", "url").startswith("sqlite:///")
    assert config.service_url("backend") == "http://127.0.0.1:8001"


def test_env_overrides(monkeypatch):
    monkeypatch.setenv("MAGIC_BACKEND_PORT", "9001")
    monkeypatch.setenv("MAGIC_BACKEND_CORS_ORIGINS", "http://a, http://b")
    config.get_config.cache_clear()
    try:
        assert config.get("backend", "port") == 9001
        assert config.get("backend", "cors_origins") == ["http://a", "http://b"]
    finally:
        config.get_config.cache_clear()
