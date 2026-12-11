# Magnify Music API

API FastAPI de Magnify Music. Le cœur métier vit dans
[mgf_core](https://github.com/dls94/mgf_core) (dépendance git, voir
`pyproject.toml`). Après un changement dans mgf_core :
`uv lock --upgrade-package mgf-core`.

## Démarrer en local

```bash
cp .env.example .env        # puis adapter DATABASE_URL, JWT_SECRET_KEY...
uv sync
uv run alembic upgrade head
uv run uvicorn magnify_api.main:app --reload --app-dir src
```

Documentation interactive : http://localhost:8000/docs

## Tests

Les tests lisent `.env.test` (non versionné) et exigent une base dont le nom
finit par `/magnify_test` :

```bash
uv run pytest
uv run ruff check .
```

## Configuration

Toutes les variables sont décrites dans [`.env.example`](.env.example).
Avec `APP_ENV=production`, l'API refuse de démarrer si `JWT_SECRET_KEY` fait
moins de 32 caractères, si `CORS_ALLOWED_ORIGINS` est absent ou contient
`localhost`/`*`, ou si `DATABASE_URL` manque.

## Déploiement

Image Docker : `Dockerfile` (migrations Alembic appliquées au démarrage, sonde
`GET /api/v1/health`). Préprod et prod sur le VPS : voir [`deploy/README.md`](../deploy/README.md).

## Routes principales (`/api/v1`)

| Vitrine (public) | Back-office (admin) |
| --- | --- |
| `GET /artists`, `GET /releases`, `GET /events`, `GET /events/upcoming` (sorties et événements publiés uniquement) | `POST/PATCH/DELETE` sur ces mêmes ressources |
| | `/admin/releases` : liste et détail (brouillons compris), `POST /{id}/publish`, `POST /{id}/unpublish`, `PUT /{id}/tracks` (remplace la liste des morceaux) |
| | `/admin/events` : liste et détail (brouillons compris), `POST /{id}/publish`, `POST /{id}/unpublish` |
| `GET /releases/featured` (sortie publiée à la une ou `null`) | `PUT/DELETE /releases/{id}/featured` (sortie publiée uniquement, sinon 409) |
| | `/users` : liste, création, modification (rôle, artiste lié, actif), suppression |
| `GET /news`, `GET /news/{id}` (publiées uniquement) | `/admin/news` : liste, création, modification, suppression, `POST /{id}/publish`, `POST /{id}/unpublish` |
| `POST /contact` (202, pot de miel `website`) | `/admin/contact-messages` : liste, détail, `POST /{id}/read`, suppression |
| | `/admin/royalties` : `POST /imports?filename=…` (corps = CSV DistroKid brut), `GET /imports`, `GET /dashboard`, `GET /export` (filtres `start`, `end` en AAAA-MM, `artist`, `upc`, `isrc`, `store`, `country`) |

Une sortie se publie seulement si elle a une pochette et au moins un morceau.
La dépublier la retire aussi de la une.

### Revenus (DistroKid, iMusician)

Le back-office importe l'export « Excruciating detail » de DistroKid et les relevés de ventes iMusician (format reconnu automatiquement).
Anti-doublon, par distributeur : chaque « Date Inserted » DistroKid (ou mois de relevé iMusician) du fichier remplace les lignes déjà
importées avec cette date, on peut donc réimporter tout l'historique.
Les montants DistroKid restent en USD et sont convertis en euros au taux moyen mensuel
de la BCE du mois de vente (`data-api.ecb.europa.eu`, appelé à l'import, taux
mis en cache dans `exchange_rates`). Un mois pas encore publié par la BCE
reprend le dernier taux connu, marqué « estimé », et sera corrigé au prochain import.
Les relevés iMusician sont déjà en euros : ils sont gardés tels quels (`earnings_eur`),
et l'équivalent en dollars est calculé avec le même taux.
