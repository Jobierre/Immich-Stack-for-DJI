# Design : Empilement automatique DJI JPEG/DNG sur Immich

**Date :** 2026-06-25  
**Auteur :** Jobierre  

---

## Contexte

Les photos DJI Mini produisent des paires de fichiers avec le même nom de base :
- `DJI_0763.JPG` — aperçu JPEG
- `DJI_0763.DNG` — RAW brut

Ces paires sont déjà uploadées sur Immich. Le but est de les empiler automatiquement (Immich Stack) avec le JPEG comme photo principale (affichée dans le feed).

Des stacks ont déjà été créés manuellement — le script doit les ignorer.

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
python stack_dng.py --dry-run   # liste les paires sans agir
python stack_dng.py --test-one  # empile une seule paire (validation)
python stack_dng.py --run       # traite toutes les paires
```

---

## Algorithme

1. Charger `IMMICH_API_KEY` et `IMMICH_URL` depuis `.env` → exit avec message clair si l'un est absent
2. Paginer sur `POST /api/search/metadata` :
   - `type=IMAGE`, `withStacked=true`, `size=1000`, `page=1..N`
   - Continuer tant que la réponse contient une `nextPage`
3. Grouper les assets par base de nom de fichier (sans extension, insensible à la casse)
4. Garder uniquement les groupes avec **exactement un JPG/JPEG et un DNG**
5. Ignorer les paires où l'un des assets a `stackCount > 0` (déjà stacké)
6. Selon le mode :
   - `--dry-run` : afficher sans appel API
   - `--test-one` : traiter uniquement la première paire éligible
   - `--run` : traiter toutes les paires éligibles

---

## API Immich utilisée

### Lister les assets
```
POST /api/search/metadata
Body: { "type": "IMAGE", "withStacked": true, "page": N, "size": 1000 }
```

Réponse :
```json
{
  "assets": {
    "items": [ { "id": "uuid", "originalFileName": "DJI_0763.JPG", "stackCount": 0, ... } ],
    "nextPage": 2
  }
}
```

### Créer un stack
```
POST /api/stacks
Body: { "assetIds": ["jpeg_uuid", "dng_uuid"] }
```
Le **premier ID devient la photo principale** → JPEG toujours en premier.

---

## Sortie console attendue

```
Récupération des assets Immich...
  1842 images trouvées
  312 paires JPG/DNG détectées
  48 paires déjà stackées (ignorées)
  264 paires à empiler

[DRY-RUN] Stack: DJI_0763.JPG + DJI_0763.DNG
[DRY-RUN] Stack: DJI_0764.JPG + DJI_0764.DNG
...

Terminé.
```

---

## Gestion des erreurs

- Clé API ou URL absente → `SystemExit` avec message explicite
- Erreur HTTP sur un stack → log du nom de fichier + continuation (pas d'arrêt total)
- Réponse inattendue de l'API → exception levée avec détail

---

## Hors scope

- Upload de nouvelles photos
- Désempilement / modification de stacks existants
- Gestion des vidéos DJI
- Interface graphique
