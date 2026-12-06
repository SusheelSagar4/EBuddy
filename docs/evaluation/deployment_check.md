# Deployment Verification Report (`linux/amd64` & `linux/arm64`)

- **Date:** 2026-12-06
- **Verified Archive Layout:** Extracted `prototype/` from an AES-256 encrypted test ZIP built by `scripts/package_submission.py`.

## 1. Clean One-Command Start (`linux/amd64`, extracted `prototype/`, no `.env`)

- **Command:** `docker compose up -d --build` (no arguments, no `.env`, clean `prototype_pgdata` volume)
- **Time to `GET /health` HTTP 200:** `28.97 s`
- **Health response:** `status=healthy`, `database=connected`, `llm_configured=false`, `configured_llm_model=openai/gpt-5.4-mini`, `configured_embedding_model=openai/text-embedding-3-small`, `telemetry_disabled=true`, `local_cost_map=true`
- **Endpoints verified:**
  - Web App (`GET /app/`): HTTP `200`
  - API Docs (`GET /docs`): HTTP `200`
  - Adminer (`GET http://localhost:8080`): HTTP `200`
  - Seed loader: `15,631` total rows seeded in one transaction (`ops.seed_state = completed`)
- **Reset command verified:** `docker compose exec -T app python scripts/seed_loader.py --reset` completed cleanly with `0` FK orphans.

## 2. `linux/arm64` Platform Verification

- **App image build:** `docker buildx build --platform linux/arm64 -f docker/Dockerfile -t ebuddy-arm64 --load .` succeeded.
- **In-container `arm64` check (`--network none`):**
  - `platform.machine()` = `aarch64`
  - `GET /health` (with `EBUDDY_DB_SYNC=off`) returned HTTP `200` (`app.main` imported and served without outbound network access).
- **Base & supporting images `arm64` manifests (`docker manifest inspect`):**
  - `postgres:16-alpine`: `architecture: arm64` present
  - `adminer:4.8.1`: `architecture: arm64` present

## 3. Image & Data Footprint

| Component | Measured Size | Limit |
|---|---:|---|
| `ebuddy-app:latest` (`linux/amd64`) | `964 MB` | — |
| `ebuddy-arm64:latest` (`linux/arm64`) | `990 MB` | — |
| `postgres:16-alpine` | `420 MB` | — |
| `adminer:4.8.1` | `374 MB` | — |
| **Total stack images (`amd64` / `arm64`)** | **`1,758 MB` / `1,784 MB`** | **`< 5 GB`** |
| `prototype/seed_data/` | `5.95 MB` (`123` files) | — |
| PostgreSQL volume (`ebuddy-main_pgdata`) | `133.7 MB` | — |
| **Seed data + DB volume** | **`~139.7 MB`** | **`~2 GB` soft limit** |

## 4. Network Isolation & Live-Key Verification

- **Offline startup (`--network none`):** App imports, serves `/health` (`200`), and uses LiteLLM's bundled cost map (`LITELLM_LOCAL_MODEL_COST_MAP=True`, `LITELLM_TELEMETRY=False`) with zero outbound calls.
- **With `.env` (`LLM_MODEL=openai/gpt-5.4-mini`, `EMBEDDING_MODEL=openai/text-embedding-3-small`):**
  - `GET /health` reports `llm_configured=true`.
  - Live `POST /api/chat` (`"what is a Fourier transform?"`) returned `llm_used=true` and `[General Concept Explanation]`.
  - Live `POST /api/admin/courses` embedded only the new course (`emb_added=True`) and stored unmapped courses (`status=unmapped`).
