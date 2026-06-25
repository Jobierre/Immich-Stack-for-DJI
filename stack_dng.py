import os
import sys
import argparse
from pathlib import Path
from collections import defaultdict

import requests
from dotenv import load_dotenv


def load_config() -> dict:
    load_dotenv()
    url = os.environ.get("IMMICH_URL")
    api_key = os.environ.get("IMMICH_API_KEY")
    missing = [name for name, val in [("IMMICH_URL", url), ("IMMICH_API_KEY", api_key)] if not val]
    if missing:
        print(f"Erreur : variables manquantes dans .env : {', '.join(missing)}", file=sys.stderr)
        sys.exit(1)
    return {"url": url.rstrip("/"), "api_key": api_key}


def fetch_all_assets(url: str, api_key: str) -> list[dict]:
    headers = {"x-api-key": api_key, "Content-Type": "application/json"}
    assets = []
    page = 1

    while True:
        resp = requests.post(
            f"{url}/api/search/metadata",
            headers=headers,
            json={"type": "IMAGE", "withStacked": True, "page": page, "size": 1000},
        )
        resp.raise_for_status()
        data = resp.json()
        batch = data.get("assets", {}).get("items", [])
        assets.extend(batch)

        if not data.get("assets", {}).get("nextPage"):
            break
        page += 1

    return assets


def is_stacked(asset: dict) -> bool:
    return asset.get("stackCount", 0) > 0 or asset.get("stack") is not None


def find_pairs(assets: list[dict]) -> list[tuple[str, dict, dict]]:
    by_base: dict[str, dict] = defaultdict(dict)

    for asset in assets:
        name = asset["originalFileName"]
        base = Path(name).stem.upper()
        ext = Path(name).suffix.upper()

        if ext in (".JPG", ".JPEG"):
            by_base[base]["jpg"] = asset
        elif ext == ".DNG":
            by_base[base]["dng"] = asset

    return [
        (base, group["jpg"], group["dng"])
        for base, group in by_base.items()
        if "jpg" in group and "dng" in group
    ]


def create_stack(url: str, api_key: str, jpeg_id: str, dng_id: str) -> dict:
    headers = {"x-api-key": api_key, "Content-Type": "application/json"}
    resp = requests.post(
        f"{url}/api/stacks",
        headers=headers,
        json={"assetIds": [jpeg_id, dng_id]},
    )
    resp.raise_for_status()
    return resp.json()
