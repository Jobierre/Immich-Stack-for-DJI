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
