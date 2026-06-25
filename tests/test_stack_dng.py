import os
import pytest
import responses as responses_lib
from stack_dng import load_config, fetch_all_assets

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

@responses_lib.activate
def test_fetch_all_assets_single_page():
    responses_lib.add(
        responses_lib.POST,
        "https://immich.test/api/search/metadata",
        json={
            "assets": {
                "items": [
                    {"id": "1", "originalFileName": "DJI_0763.JPG", "stackCount": 0},
                    {"id": "2", "originalFileName": "DJI_0763.DNG", "stackCount": 0},
                ],
                "nextPage": None,
            }
        },
        status=200,
    )
    assets = fetch_all_assets("https://immich.test", "test-key")
    assert len(assets) == 2
    assert assets[0]["id"] == "1"

@responses_lib.activate
def test_fetch_all_assets_two_pages():
    responses_lib.add(
        responses_lib.POST,
        "https://immich.test/api/search/metadata",
        json={"assets": {"items": [{"id": "1", "originalFileName": "A.JPG", "stackCount": 0}], "nextPage": 2}},
        status=200,
    )
    responses_lib.add(
        responses_lib.POST,
        "https://immich.test/api/search/metadata",
        json={"assets": {"items": [{"id": "2", "originalFileName": "A.DNG", "stackCount": 0}], "nextPage": None}},
        status=200,
    )
    assets = fetch_all_assets("https://immich.test", "test-key")
    assert len(assets) == 2
