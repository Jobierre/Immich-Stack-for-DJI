# Design : Empilement automatique JPEG/DNG sur Immich

**Date :** 2026-06-25 — mis à jour 2026-06-25
**Auteur :** Jobierre

---

## Contexte

Les photos DJI Mini produisent des paires de fichiers avec le même nom de base :
- `DJI_0763.JPG` — aperçu JPEG
- `DJI_0763.DNG` — RAW brut

Ces paires sont déjà uploadées sur Immich. Le but est de les empiler automatiquement (Immich Stack) avec le JPEG comme photo principale (affichée dans le feed).

Des stacks ont déjà été créés manuellement — le script les ignore. Un filtre regex permet de cibler uniquement les fichiers voulus (ex : `DJI_.*` par défaut).

---

## Architecture

**Fichier unique :** `stack_dng.py`

**Dépendances Python :**
- `requests` — appels API Immich
- `python-dotenv` — chargement `.env`

**Configuration via `.env` (obligatoire, aucune valeur par défaut) :**
```
IMMICH_API_KEY=ta_clé_ici
IMMICH_URL=https://immich.jobierre.fr
```

**Usage :**
```bash
python3 stack_dng.py --dry-run                        # prévisualiser les paires sans agir
python3 stack_dng.py --test-one                       # empiler une seule paire (validation)
python3 stack_dng.py --run                            # empiler toutes les paires
python3 stack_dng.py --unstack --filter "IMG_.*"      # supprimer les stacks correspondants
python3 stack_dng.py --run --filter "DJI_076[0-9]"   # restreindre à un sous-ensemble
```

---

## Algorithme — mode stacking

1. Charger `IMMICH_API_KEY` et `IMMICH_URL` depuis `.env` → exit avec message clair si l'un est absent
2. Valider le regex `--filter` → exit si invalide
3. Paginer sur `POST /api/search/metadata` :
   - `type=IMAGE`, `withStacked=true`, `size=1000`, `page=1..N`
   - Continuer tant que la réponse contient une `nextPage`
4. Grouper les assets par base de nom de fichier (sans extension, insensible à la casse)
5. Garder uniquement les groupes avec **un JPG/JPEG et un DNG**
6. Appliquer le filtre regex sur le nom de base (défaut : `DJI_.*`, insensible à la casse)
7. Ignorer les paires où l'un des assets a `stackCount > 0` ou un champ `stack` non-null
8. Selon le mode :
   - `--dry-run` : afficher sans appel API
   - `--test-one` : traiter uniquement la première paire éligible
   - `--run` : traiter toutes les paires éligibles

## Algorithme — mode unstack

1. Charger config + valider regex
2. `GET /api/stacks` → liste de tous les stacks existants
3. Pour chaque stack, identifier l'asset primary (via `primaryAssetId`)
4. Filtrer les stacks dont le nom de base du primary correspond au regex `--filter`
5. `DELETE /api/stacks/{id}` pour chaque stack correspondant

---

## API Immich utilisée

### Lister les assets (stacking)
```
POST /api/search/metadata
Body: { "type": "IMAGE", "withStacked": true, "page": N, "size": 1000 }
```

### Créer un stack
```
POST /api/stacks
Body: { "assetIds": ["jpeg_uuid", "dng_uuid"] }
```
Le **premier ID devient la photo principale** → JPEG toujours en premier.

### Lister les stacks (unstack)
```
GET /api/stacks
```
Réponse : `[ { "id": "...", "primaryAssetId": "...", "assets": [...] } ]`

### Supprimer un stack
```
DELETE /api/stacks/{id}
```

---

## Fonctions exposées

| Fonction | Signature | Rôle |
|---|---|---|
| `load_config` | `() -> dict` | Charge URL + clé API depuis `.env` |
| `fetch_all_assets` | `(url, api_key) -> list[dict]` | Fetch paginé des assets image |
| `find_pairs` | `(assets) -> list[tuple]` | Groupe les paires (base, jpg, dng) |
| `filter_pairs` | `(pairs, pattern) -> list[tuple]` | Filtre par regex sur le nom de base |
| `is_stacked` | `(asset) -> bool` | Détecte si un asset est déjà dans un stack |
| `create_stack` | `(url, api_key, jpeg_id, dng_id) -> dict` | Crée un stack JPEG+DNG |
| `fetch_all_stacks` | `(url, api_key) -> list[dict]` | Récupère tous les stacks existants |
| `delete_stack` | `(url, api_key, stack_id) -> None` | Supprime un stack |

---

## Gestion des erreurs

- Clé API ou URL absente → `SystemExit` avec message explicite
- Regex invalide → `SystemExit` avec message explicite
- Erreur HTTP sur un stack/unstack individuel → log stderr + continuation (pas d'arrêt total)
- Exit code 1 si au moins une erreur HTTP

---

## Hors scope

- Upload de nouvelles photos
- Gestion des vidéos DJI
- Interface graphique
