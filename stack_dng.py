import os
import re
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


def filter_pairs(pairs: list[tuple], pattern: str) -> list[tuple]:
    compiled = re.compile(pattern, re.IGNORECASE)
    return [(base, jpg, dng) for base, jpg, dng in pairs if compiled.fullmatch(base)]


def fetch_all_stacks(url: str, api_key: str) -> list[dict]:
    headers = {"x-api-key": api_key, "Content-Type": "application/json"}
    resp = requests.get(f"{url}/api/stacks", headers=headers)
    resp.raise_for_status()
    return resp.json()


def delete_stack(url: str, api_key: str, stack_id: str) -> None:
    headers = {"x-api-key": api_key, "Content-Type": "application/json"}
    resp = requests.delete(f"{url}/api/stacks/{stack_id}", headers=headers)
    resp.raise_for_status()


def _primary_base(stack: dict) -> str:
    primary_id = stack.get("primaryAssetId", "")
    for asset in stack.get("assets", []):
        if asset["id"] == primary_id:
            return Path(asset["originalFileName"]).stem.upper()
    return ""


def create_stack(url: str, api_key: str, jpeg_id: str, dng_id: str) -> dict:
    headers = {"x-api-key": api_key, "Content-Type": "application/json"}
    resp = requests.post(
        f"{url}/api/stacks",
        headers=headers,
        json={"assetIds": [jpeg_id, dng_id]},
    )
    resp.raise_for_status()
    return resp.json()


def main():
    parser = argparse.ArgumentParser(description="Empile les paires DJI JPG/DNG sur Immich.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dry-run", action="store_true", help="Lister les paires sans agir")
    group.add_argument("--test-one", action="store_true", help="Empiler une seule paire")
    group.add_argument("--run", action="store_true", help="Empiler toutes les paires")
    group.add_argument("--unstack", action="store_true", help="Supprimer les stacks dont le primary correspond au filtre")
    parser.add_argument("--filter", default="DJI_.*", metavar="REGEX",
                        help="Regex sur le nom de base des fichiers (défaut: DJI_.*)")
    args = parser.parse_args()

    config = load_config()
    url, api_key = config["url"], config["api_key"]

    try:
        compiled = re.compile(args.filter, re.IGNORECASE)
    except re.error as e:
        print(f"Erreur : regex invalide '{args.filter}' : {e}", file=sys.stderr)
        sys.exit(1)

    if args.unstack:
        print("Récupération des stacks Immich...")
        stacks = fetch_all_stacks(url, api_key)
        matching = [s for s in stacks if compiled.fullmatch(_primary_base(s))]
        print(f"  {len(stacks)} stacks trouvés, {len(matching)} correspondent au filtre '{args.filter}'")
        errors = 0
        for stack in matching:
            base = _primary_base(stack)
            try:
                delete_stack(url, api_key, stack["id"])
                print(f"  Déstacké : {base}")
            except requests.HTTPError as e:
                print(f"  ERREUR {base} : {e}", file=sys.stderr)
                errors += 1
        print("\nTerminé.")
        if errors:
            print(f"  {errors} erreur(s) — voir les messages ci-dessus", file=sys.stderr)
            sys.exit(1)
        return

    print("Récupération des assets Immich...")
    assets = fetch_all_assets(url, api_key)
    print(f"  {len(assets)} images trouvées")

    pairs = find_pairs(assets)
    pairs = filter_pairs(pairs, args.filter)
    print(f"  {len(pairs)} paires JPG/DNG détectées (filtre: {args.filter})")

    to_stack = [
        (base, jpg, dng)
        for base, jpg, dng in pairs
        if not is_stacked(jpg) and not is_stacked(dng)
    ]
    skipped = len(pairs) - len(to_stack)
    print(f"  {skipped} paires déjà stackées (ignorées)")
    print(f"  {len(to_stack)} paires à empiler")

    if args.test_one:
        to_stack = to_stack[:1]
        if to_stack:
            print("\nMode test-one : traitement d'une seule paire")

    errors = 0
    for base, jpg, dng in to_stack:
        label = f"{jpg['originalFileName']} + {dng['originalFileName']}"
        if args.dry_run:
            print(f"[DRY-RUN] Stack : {label}")
        else:
            try:
                create_stack(url, api_key, jpg["id"], dng["id"])
                print(f"  Stacké : {label}")
            except requests.HTTPError as e:
                print(f"  ERREUR {label} : {e}", file=sys.stderr)
                errors += 1

    print("\nTerminé.")
    if errors:
        print(f"  {errors} erreur(s) — voir les messages ci-dessus", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
