# Security Audit and Publication Checklist

Audit date: **4 December 2026** (2.0 security additions reviewed 5 December 2026)

Repository: `https://github.com/Sanskarmetri/ai-travel-itinerary-generator`

Scope: all files intended for the public GitHub repository, the n8n workflow export, evidence JSON and screenshots.

## 1. Result

**No API keys, passwords, tokens, private keys or private credentials are present in the files intended for publication.** The public repository contains only placeholders in `.env.example`; the real local `.env` files are ignored by Git.

A pattern scan of the publishable tree found **0** matches for common credential formats:

- Google API keys (`AIza…`)
- GitHub tokens (`ghp_…`, `gho_…`, etc.)
- OpenAI-style keys (`sk-…`)
- Slack tokens (`xox…`)
- JWT bearer tokens
- AWS access key IDs (`AKIA…`)
- PEM private-key headers

The n8n workflow JSON uses `$env` references and contains no credential values or n8n credential IDs. The credentials screenshot shows the empty credentials page; the variables screenshot shows placeholders only.

## 2. What is intentionally excluded

| Excluded item | Reason |
| --- | --- |
| `backend/.env` | Local runtime configuration; contains a local-only internal token and may contain future keys |
| `frontend/.env.local` | Machine-specific API port configuration |
| any `.env` file | Never publish secrets |
| `backend/.venv/`, `frontend/node_modules/` | Generated dependencies |
| `backend/data/travel.db*` | Local database containing private demo history |
| `frontend/dist/`, `.pytest_cache/`, `__pycache__/`, `*.pyc` | Generated build/test artifacts |
| `submission_backup_before_v2/` … `_v5/` | Local working backups; preserved on disk but not published |
| older report PDFs, `v2/`, `v3/`, `v4/`, `main.pdf` and LaTeX build auxiliaries | Duplicate/older drafts; the final 25-page PDF and v5 source are published |
| `submission/video/*.mov` and `*.previous*.mp4/.mov` | Large local masters and earlier takes; the 1.8 MB final MP4 is published |
| `submission/evidence/screenshots/_previous/` | Earlier duplicate captures |
| `submission/evidence/screenshots/_rejected/` | Rejected ChatGPT conversation captures; never used as project evidence |
| `.DS_Store`, editor and OS metadata | Machine-specific clutter |

## 3. `.env.example` policy

`.env.example` contains placeholders only:

- Gemini, Places, SMTP and auth values are blank.
- `INTERNAL_API_TOKEN` is blank. The backend fails closed until an operator sets it.
- `AUTH_SECRET` is blank. Accounts stay disabled until an operator generates one.
- `N8N_ENCRYPTION_KEY` is a placeholder and must be replaced.
- No working credential is shipped.

Anyone cloning the repository must create their own `backend/.env` and `frontend/.env.local`; the application does not ship working credentials.

## 4. Integration truthfulness

| Integration | Published status | Evidence |
| --- | --- | --- |
| n8n workflow | **Configured and verified locally** | Published workflow ID `MEbay6fZGP8J3FDb`; webhook path `travel-itinerary`; execution #18/#19 screenshots; callback to FastAPI verified |
| Open-Meteo weather | **Live and keyless** | `weather.available: true` in evidence JSON and `/api/config` |
| Google Gemini | **Not configured** | `ai_source: local_estimate`; warning in API response; `/api/config` shows `gemini: false` |
| Google Places | **Not configured** | `places: []`; `data_quality.places: unavailable`; `/api/config` shows `places: false` |
| SMTP / email | **Not configured** | Email endpoint returns HTTP 503; `/api/config` shows `email: false` |
| Gmail OAuth | **Not configured** | No OAuth credential is stored in the workflow export |
| Accounts | **Optional / disabled by default** | Enabled only when `AUTH_SECRET` is set; PBKDF2 + HMAC bearer tokens |
| Modular n8n exports | **Statically validated** | Tests check JSON, connections, node names, stage coverage and secret patterns; not claimed as live-executed |

Nothing in the README claims that Gemini, Google Places or SMTP work without credentials.

## 5. Report integrity

- `submission/report/final_report.pdf` is the final corrected report.
- PDF metadata reports **25 pages**.
- Text extraction confirms the cover contains **24CIL57 - MACHINE LEARNING LABORATORY**, faculty **Hemavathi**, and the three students with USNs **1MS24CI106**, **1MS24CI139** and **1MS24CI127**.
- The report audit is published as `submission/report/REPORT_AUDIT.md`.
- The final PDF and the versioned copy are byte-identical (same SHA-256), so no stale report can be mistaken for the final one.

## 6. Residual security notes

These are academic-demo limitations, not leaked credentials:

- CORS is restricted to `CORS_ORIGINS`; the default allowlist contains only local Vite origins. Review it before public deployment.
- Low-risk security headers are added by FastAPI and by the nginx production image.
- n8n is bound to `127.0.0.1:5678` and must not be exposed publicly.
- Accounts are optional, backwards compatible and fail closed when `AUTH_SECRET` is empty. There is no general request rate limiting, email verification, password reset or refresh-token rotation yet.
- `fresh_11_backend_config.png` is a historical v1 screenshot that shows a local absolute database path. The current `/api/config` no longer exposes that path; the screenshot is retained because it is genuine evidence used in the submitted report.
- If a real key is ever placed in `backend/.env`, rotate it before sharing that machine or its files.
