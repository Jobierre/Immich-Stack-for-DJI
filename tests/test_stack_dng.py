import os
import pytest
from stack_dng import load_config

def test_load_config_ok(monkeypatch):
    monkeypatch.setenv("IMMICH_URL", "https://immich.test")
    monkeypatch.setenv("IMMICH_API_KEY", "my-key")
    config = load_config()
    assert config["url"] == "https://immich.test"
    assert config["api_key"] == "my-key"

def test_load_config_trailing_slash(monkeypatch):
    monkeypatch.setenv("IMMICH_URL", "https://immich.test/")
    monkeypatch.setenv("IMMICH_API_KEY", "my-key")
    config = load_config()
    assert config["url"] == "https://immich.test"

def test_load_config_missing_url(monkeypatch):
    monkeypatch.delenv("IMMICH_URL", raising=False)
    monkeypatch.setenv("IMMICH_API_KEY", "my-key")
    with pytest.raises(SystemExit):
        load_config()

def test_load_config_missing_key(monkeypatch):
    monkeypatch.setenv("IMMICH_URL", "https://immich.test")
    monkeypatch.delenv("IMMICH_API_KEY", raising=False)
    with pytest.raises(SystemExit):
        load_config()
