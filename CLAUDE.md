# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commandes essentielles

```bash
# Tests
pytest tests/ -v                        # tous les tests
pytest tests/test_stack_dng.py::nom -v  # un test précis

# Script principal
python3 stack_dng.py --dry-run          # prévisualiser les paires à empiler
python3 stack_dng.py --test-one         # empiler une seule paire
python3 stack_dng.py --run              # empiler toutes les paires
python3 stack_dng.py --unstack --filter "IMG_.*"  # désempiler par regex
```

Toutes les commandes nécessitent un fichier `.env` avec `IMMICH_URL` et `IMMICH_API_KEY`.

## Architecture

Tout le code est dans `stack_dng.py` — un script CLI Python sans classes, structuré en fonctions pures + un `main()`.

**Flux stacking :**
`fetch_all_assets` → `find_pairs` → `filter_pairs` → skip si `is_stacked` → `create_stack`

**Flux unstack :**
`fetch_all_stacks` → filtre regex sur `_primary_base` → `delete_stack`

**Fonctions clés et leurs interfaces :**
- `fetch_all_assets(url, api_key) -> list[dict]` — pagine `POST /api/search/metadata` avec `withStacked=true`
- `find_pairs(assets) -> list[tuple[str, dict, dict]]` — retourne `(base_upper, jpg_asset, dng_asset)`
- `filter_pairs(pairs, pattern) -> list[tuple]` — `re.fullmatch` insensible à la casse sur le nom de base
- `is_stacked(asset) -> bool` — vérifie `stackCount > 0` ou champ `stack` non-null
- `create_stack(url, api_key, jpeg_id, dng_id)` — `POST /api/stacks`, JPEG **toujours en index 0** (= primary)
- `fetch_all_stacks(url, api_key) -> list[dict]` — `GET /api/stacks`
- `delete_stack(url, api_key, stack_id)` — `DELETE /api/stacks/{id}`
- `_primary_base(stack) -> str` — nom de base (majuscules) de l'asset `primaryAssetId` dans un stack

**Filtre regex :** `--filter` (défaut `DJI_.*`) s'applique dans les deux modes (stacking et unstack). La validation du regex se fait une seule fois en début de `main()` avant toute requête API.

## Tests

Les tests dans `tests/test_stack_dng.py` sont tous unitaires — aucun appel réseau réel.

- Les appels HTTP sont mockés avec la bibliothèque `responses` (`@responses_lib.activate`)
- Les tests `load_config` mockent `stack_dng.load_dotenv` pour ne pas être affectés par un `.env` réel présent sur le disque
- `_asset(id, name, stack_count, stack)` et `_stack(stack_id, primary_id, ...)` sont des helpers locaux de construction de fixtures

## Contraintes importantes

- `IMMICH_URL` et `IMMICH_API_KEY` : obligatoires depuis `.env`, aucune valeur par défaut dans le code
- Le JPEG doit toujours être en position 0 dans `assetIds` lors de la création d'un stack (sinon le DNG devient le primary)
- Les noms de base sont stockés et comparés en **majuscules** (`Path(name).stem.upper()`)
