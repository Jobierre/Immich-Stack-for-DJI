import os
import re
import json
import pytest
import responses as responses_lib
from pathlib import Path
from unittest.mock import patch
from stack_dng import (
    load_config, fetch_all_assets, is_stacked, find_pairs, filter_pairs,
    fetch_all_stacks, delete_stack, _primary_base, create_stack,
)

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
    with patch("stack_dng.load_dotenv"):  # empêche le .env réel de restaurer les vars
        with pytest.raises(SystemExit):
            load_config()

def test_load_config_missing_key(monkeypatch):
    monkeypatch.setenv("IMMICH_URL", "https://immich.test")
    monkeypatch.delenv("IMMICH_API_KEY", raising=False)
    with patch("stack_dng.load_dotenv"):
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


def _asset(id_, name, stack_count=0, stack=None):
    return {"id": id_, "originalFileName": name, "stackCount": stack_count, "stack": stack}


def test_is_stacked_false():
    assert is_stacked(_asset("1", "A.JPG")) is False


def test_is_stacked_true_by_count():
    assert is_stacked(_asset("1", "A.JPG", stack_count=1)) is True


def test_is_stacked_true_by_stack_field():
    assert is_stacked(_asset("1", "A.JPG", stack={"id": "s1", "assetCount": 2})) is True


def test_find_pairs_basic():
    assets = [
        _asset("1", "DJI_0763.JPG"),
        _asset("2", "DJI_0763.DNG"),
        _asset("3", "DJI_0764.JPG"),
        _asset("4", "DJI_0764.DNG"),
    ]
    pairs = find_pairs(assets)
    assert len(pairs) == 2
    bases = {p[0] for p in pairs}
    assert "DJI_0763" in bases
    assert "DJI_0764" in bases


def test_find_pairs_jpeg_extension():
    assets = [_asset("1", "DJI_0763.JPEG"), _asset("2", "DJI_0763.DNG")]
    pairs = find_pairs(assets)
    assert len(pairs) == 1
    _, jpg, dng = pairs[0]
    assert jpg["id"] == "1"
    assert dng["id"] == "2"


def test_find_pairs_case_insensitive():
    assets = [_asset("1", "dji_0763.jpg"), _asset("2", "DJI_0763.DNG")]
    pairs = find_pairs(assets)
    assert len(pairs) == 1


def test_find_pairs_no_dng():
    assert find_pairs([_asset("1", "DJI_0763.JPG")]) == []


def test_find_pairs_no_jpg():
    assert find_pairs([_asset("1", "DJI_0763.DNG")]) == []


def test_find_pairs_jpg_is_first():
    assets = [_asset("1", "DJI_0763.JPG"), _asset("2", "DJI_0763.DNG")]
    _, jpg, dng = find_pairs(assets)[0]
    assert Path(jpg["originalFileName"]).suffix.upper() in (".JPG", ".JPEG")
    assert Path(dng["originalFileName"]).suffix.upper() == ".DNG"


def _pairs_from_names(*names):
    """Construit des paires fictives à partir de noms de base."""
    return [(name, _asset("j", f"{name}.JPG"), _asset("d", f"{name}.DNG")) for name in names]


def test_filter_pairs_default_dji():
    pairs = _pairs_from_names("DJI_0763", "IMG_1234", "DJI_0764")
    result = filter_pairs(pairs, "DJI_.*")
    assert [p[0] for p in result] == ["DJI_0763", "DJI_0764"]

def test_filter_pairs_all():
    pairs = _pairs_from_names("DJI_0763", "IMG_1234")
    result = filter_pairs(pairs, ".*")
    assert len(result) == 2

def test_filter_pairs_case_insensitive():
    pairs = _pairs_from_names("dji_0763")
    result = filter_pairs(pairs, "DJI_.*")
    assert len(result) == 1

def test_filter_pairs_no_match():
    pairs = _pairs_from_names("IMG_1234", "HERO_001")
    result = filter_pairs(pairs, "DJI_.*")
    assert result == []

def test_filter_pairs_specific_range():
    pairs = _pairs_from_names("DJI_0760", "DJI_0763", "DJI_0770")
    result = filter_pairs(pairs, r"DJI_076\d")
    assert [p[0] for p in result] == ["DJI_0760", "DJI_0763"]


def _stack(stack_id, primary_id, primary_name, other_name):
    return {
        "id": stack_id,
        "primaryAssetId": primary_id,
        "assets": [
            {"id": primary_id, "originalFileName": primary_name},
            {"id": "other", "originalFileName": other_name},
        ],
    }


def test_primary_base_found():
    stack = _stack("s1", "p1", "IMG_1234.JPG", "IMG_1234.DNG")
    assert _primary_base(stack) == "IMG_1234"

def test_primary_base_not_found():
    stack = {"id": "s1", "primaryAssetId": "missing", "assets": []}
    assert _primary_base(stack) == ""


@responses_lib.activate
def test_fetch_all_stacks():
    responses_lib.add(
        responses_lib.GET,
        "https://immich.test/api/stacks",
        json=[_stack("s1", "p1", "IMG_1234.JPG", "IMG_1234.DNG")],
        status=200,
    )
    stacks = fetch_all_stacks("https://immich.test", "test-key")
    assert len(stacks) == 1
    assert stacks[0]["id"] == "s1"


@responses_lib.activate
def test_delete_stack():
    responses_lib.add(responses_lib.DELETE, "https://immich.test/api/stacks/s1", status=200)
    delete_stack("https://immich.test", "test-key", "s1")
    assert len(responses_lib.calls) == 1
    assert "/api/stacks/s1" in responses_lib.calls[0].request.url


@responses_lib.activate
def test_create_stack_jpeg_is_primary():
    responses_lib.add(
        responses_lib.POST,
        "https://immich.test/api/stacks",
        json={"id": "stack-1", "primaryAssetId": "jpeg-1"},
        status=200,
    )
    result = create_stack("https://immich.test", "test-key", "jpeg-1", "dng-1")
    assert result["primaryAssetId"] == "jpeg-1"
    payload = json.loads(responses_lib.calls[0].request.body)
    assert payload["assetIds"] == ["jpeg-1", "dng-1"]
