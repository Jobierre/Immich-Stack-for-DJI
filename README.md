# immich-stack-dng

Script Python qui empile automatiquement les paires **JPEG + DNG** déjà uploadées sur un serveur [Immich](https://immich.app/), avec le JPEG comme photo principale dans le feed.

Conçu pour les photos DJI Mini (nommage `DJI_XXXX.JPG` / `DJI_XXXX.DNG`), mais fonctionne avec tout appareil produisant des paires de même nom de base.

---

## Prérequis

- Python 3.10+
- Un serveur Immich accessible
- Une clé API Immich (Paramètres → Clés API)

---

## Installation

```bash
# Cloner le dépôt
git clone https://github.com/ton-user/immich-stack-dng.git
cd immich-stack-dng

# Installer les dépendances
pip install -r requirements.txt

# Configurer les accès
cp .env.example .env
```

Éditer `.env` :

```env
IMMICH_URL=https://immich.mondomaine.fr
IMMICH_API_KEY=ta_cle_api_ici
```

La clé API se trouve dans Immich → **Paramètres du compte → Clés API → Nouvelle clé**.

---

## Utilisation

### Prévisualiser sans rien modifier

Liste les paires JPEG/DNG qui seraient empilées, sans toucher à Immich.

```bash
python3 stack_dng.py --dry-run
```

```
Récupération des assets Immich...
  1842 images trouvées
  264 paires JPG/DNG détectées (filtre: DJI_.*)
  48 paires déjà stackées (ignorées)
  216 paires à empiler

[DRY-RUN] Stack : DJI_0763.JPG + DJI_0763.DNG
[DRY-RUN] Stack : DJI_0764.JPG + DJI_0764.DNG
...

Terminé.
```

### Tester sur une seule paire

Empile uniquement la première paire éligible — utile pour valider avant de tout traiter.

```bash
python3 stack_dng.py --test-one
```

Vérifier ensuite dans Immich que le JPEG est bien le primary (visible dans le feed) et que le DNG est accessible via l'icône stack.

### Empiler toutes les paires

```bash
python3 stack_dng.py --run
```

Les paires déjà dans un stack sont automatiquement ignorées.

---

## Filtre par regex

Par défaut, seuls les fichiers dont le nom de base correspond à `DJI_.*` sont traités. Ce filtre est configurable avec `--filter`.

```bash
# Traiter tous les fichiers sans restriction
python3 stack_dng.py --run --filter ".*"

# Restreindre à une plage de numéros
python3 stack_dng.py --run --filter "DJI_076[0-9]"

# Traiter les fichiers IMG
python3 stack_dng.py --run --filter "IMG_.*"
```

Le filtre est insensible à la casse.

---

## Désempiler des stacks

Supprime les stacks dont la photo principale correspond au filtre regex.

```bash
# Désempiler tous les stacks dont le primary est une photo IMG
python3 stack_dng.py --unstack --filter "IMG_.*"

# Désempiler tous les stacks DJI (pour repartir de zéro)
python3 stack_dng.py --unstack --filter "DJI_.*"
```

> **Attention :** `--unstack` supprime les stacks immédiatement, sans confirmation. Les photos elles-mêmes ne sont pas supprimées — seul le groupement est retiré.

---

## Récapitulatif des commandes

| Commande | Description |
|---|---|
| `--dry-run` | Prévisualiser sans modifier |
| `--test-one` | Empiler une seule paire (test) |
| `--run` | Empiler toutes les paires éligibles |
| `--unstack` | Supprimer les stacks correspondants |
| `--filter REGEX` | Filtrer par regex sur le nom de base (défaut : `DJI_.*`) |

---

## Lancer les tests

```bash
pytest tests/ -v
```

---

## Variables d'environnement

| Variable | Obligatoire | Description |
|---|---|---|
| `IMMICH_URL` | Oui | URL de l'instance Immich (sans slash final) |
| `IMMICH_API_KEY` | Oui | Clé API Immich |
