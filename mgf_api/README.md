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

## Routes principales (`/api/v1`)

| Vitrine (public) | Back-office (admin) |
| --- | --- |
| `GET /artists`, `GET /releases`, `GET /events/upcoming` | `POST/PATCH/DELETE` sur ces mêmes ressources |
| `GET /releases/featured` (sortie à la une ou `null`) | `PUT/DELETE /releases/{id}/featured` |
| `GET /news`, `GET /news/{id}` (publiées uniquement) | `/admin/news` : liste, création, modification, suppression, `POST /{id}/publish`, `POST /{id}/unpublish` |
| `POST /contact` (202, pot de miel `website`) | `/admin/contact-messages` : liste, détail, `POST /{id}/read`, suppression |
