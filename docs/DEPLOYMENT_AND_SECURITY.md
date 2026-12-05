# Deployment, Authentication and Security

This document describes how to run and harden **Wanderly · AI Travel Companion 2.0**.
The repository keeps SQLite as its persistence layer for the academic demonstration.
The code is deliberately explicit about what is and is not enabled.

## 1. Local development

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp ../.env.example ../backend/.env      # then fill optional values
.venv/bin/uvicorn app.main:app --reload --port 8000
```

```bash
cd frontend
npm install
npm run dev
```

The frontend production build and backend test suite are the two required local
checks:

```bash
cd backend && .venv/bin/python -m pytest ../tests -q
cd frontend && npm run build
```

## 2. Docker Compose

The included `docker-compose.yml` starts the backend, frontend development server
and n8n. Create a local `.env` from `.env.example`; never commit it.

```bash
docker compose up --build
```

- Frontend: <http://localhost:5173>
- Backend: <http://localhost:8000/api/health>
- n8n: <http://localhost:5678>

The backend data volume is `backend_data:/app/data`. The service is intentionally
bound to localhost by docker-compose defaults; do not publish n8n on a public
interface without TLS, authentication and a reverse proxy.

## 3. Production-style local stack

The development compose file mounts source code and runs Vite. The production-style
stack builds two immutable images and serves the React bundle through nginx, which
also proxies `/api` to the backend:

```bash
cp .env.example backend/.env
docker compose -f docker-compose.prod.yml up --build
```

Open <http://localhost:8080>. The frontend image is built with an empty
`VITE_API_BASE_URL`, so browser requests stay same-origin and nginx proxies them.
The backend image runs as a non-root user and is published only on loopback.
The n8n service is behind the `automation` profile:

```bash
docker compose -f docker-compose.prod.yml --profile automation up -d
```

This is still a single-host SQLite deployment. Do not run multiple backend
replicas against one SQLite file. Before horizontal scaling, migrate persistence
to PostgreSQL, move rate-limit/upload state to shared storage, and terminate TLS
at a managed reverse proxy.

## 4. Environment variables

| Variable | Default | Meaning |
| --- | --- | --- |
| `GEMINI_API_KEY` | empty | Enables direct Gemini generation |
| `GEMINI_MODEL` | `gemini-2.0-flash` | Gemini model id |
| `GOOGLE_PLACES_API_KEY` | empty | Enables Places enrichment |
| `N8N_WEBHOOK_URL` | empty | Preferred generation pipeline |
| `INTERNAL_API_TOKEN` | empty | Shared n8n → backend callback secret; fail-closed |
| `AUTH_SECRET` | empty | Enables account registration/login when at least 16 characters; fail-closed |
| `AUTH_TOKEN_TTL_HOURS` | `168` | Access-token lifetime, clamped to 1–720 hours |
| `DATABASE_PATH` | `backend/data/travel.db` | SQLite file |
| `CORS_ORIGINS` | localhost Vite origins | Comma-separated allowlist |
| `MAX_REQUEST_BYTES` | `2000000` | Maximum accepted request body size |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM` | empty | Optional PDF email delivery |

Generate the two shared secrets independently:

```bash
openssl rand -hex 32   # INTERNAL_API_TOKEN
openssl rand -hex 32   # AUTH_SECRET
```

Empty secrets disable the associated feature rather than enabling an insecure
default. The browser never receives either secret.

## 5. Authentication model

- Accounts are optional. Anonymous planning still works exactly as before.
- Passwords are hashed with PBKDF2-HMAC-SHA256, 260,000 iterations and a per-user
  16-byte random salt.
- Tokens are HMAC-SHA256 signed compact payloads with an expiry. They are stored
  in `localStorage` as `wanderly-token` and sent as `Authorization: Bearer ...`.
- New itineraries generated while signed in are associated with that account.
- `GET /api/itineraries` returns only the caller's trips. Anonymous callers see
  only anonymous trips; account-owned trips are never exposed by omitting a header.
- Reading or mutating another account's trip returns HTTP 404 to avoid confirming
  that the identifier exists.
- A supplied but invalid/expired token returns HTTP 401; it is never downgraded to
  anonymous access.
- Shared-link endpoints remain public by design: the owner must explicitly create
  a share token.

There is no email verification, password reset, refresh-token rotation, account
deletion UI or OAuth provider in this version. Those are explicit future work,
not hidden claims. For a multi-node production deployment, replace SQLite with
PostgreSQL and move token/rate-limit state to shared infrastructure.

## 6. n8n security

- Keep n8n private. Use localhost or an authenticated reverse proxy.
- Set `INTERNAL_API_TOKEN` identically in n8n and the backend.
- The backend callback routes (`/api/n8n/itineraries` and `/api/n8n/errors`) reject
  missing or incorrect tokens.
- Gemini is called with the `x-goog-api-key` header by the exported workflow; keys
  are not placed in query strings or committed JSON.
- Import either the compatibility workflow or the modular exports in
  [`n8n/workflows`](../n8n/workflows/README.md).

## 7. Data, backups and migrations

The schema is applied idempotently at startup. Existing databases receive an
additive `user_id` migration and the new indexes; existing rows are preserved.
WAL mode and `synchronous=NORMAL` are enabled in `init_db()`.

Make an online backup without deleting data:

```bash
sqlite3 backend/data/travel.db ".backup 'backend/data/travel-$(date +%F).db'"
```

Do not commit database files, WAL files, `.env` files or logs. They are ignored by
`.gitignore`.

## 8. Security headers and CORS

FastAPI adds `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`,
`Permissions-Policy` and `Cache-Control: no-store`, and rejects bodies larger than
`MAX_REQUEST_BYTES`. CORS is restricted to the configured origins and allows only
the headers the app uses. The nginx image adds the same static headers and limits
client bodies to 2 MB. Production should terminate TLS at a reverse proxy and set
an HSTS header there.

## 9. CI/CD

`.github/workflows/ci.yml` runs:

1. backend installation and the full Pytest suite;
2. frontend `npm ci` and a production Vite build.

The workflow requires no production secrets. It does not deploy automatically;
add a protected deployment job separate from the test workflow when a hosting
target and credentials are actually available.

## 10. Verification checklist

```bash
# Backend
cd backend && .venv/bin/python -m pytest ../tests -q

# Frontend
cd frontend && npm run build

# n8n JSON structure and secret scan
cd .. && python3 -m pytest tests/test_n8n_workflows.py -q

# Migration against a copy of an existing database
cp backend/data/travel.db /tmp/travel-migration-copy.db
DATABASE_PATH=/tmp/travel-migration-copy.db PYTHONPATH=backend \
  backend/.venv/bin/python -c "from app import database; database.init_db(); print('migrated')"
```
