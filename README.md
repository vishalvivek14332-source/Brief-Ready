# BriefReady

**Transform unclear client requests into structured, actionable project briefs.**

**Live Deployment:** https://briefready-sltr.onrender.com

BriefReady is an AI-powered requirements analysis platform that converts informal, incomplete, or contradictory client messages into structured, evidence-backed project briefs.

Client project requests are often vague, omit critical delivery constraints (such as budget, timeline, or hosting), or contain hidden technical contradictions. When developers commit to scope without resolving these gaps, projects suffer from scope creep and rework. BriefReady solves this by extracting individual requirements, attaching **exact verbatim phrase evidence** from the original client text, flagging contradictions and vague language, and generating editable briefs, deliverables checklists, and prioritised clarification questions for human review before any commitment is made.

---

## Table of Contents

- [Key Features](#key-features)
- [How It Works](#how-it-works)
- [Requirement Classification](#requirement-classification)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Deploying to Render](#deploying-to-render)
- [Environment Variables](#environment-variables)
- [API Documentation](#api-documentation)
- [Security and Responsible AI](#security-and-responsible-ai)
- [Testing and Quality Assurance](#testing-and-quality-assurance)
- [Limitations and Future Improvements](#limitations-and-future-improvements)
- [Roadmap](#roadmap)
- [Competition Project Description](#competition-project-description)
- [License](#license)

---

## Key Features

1. **AI-Powered Requirement Analysis**: Parses raw client requests into structured requirements using Google Gemini (`google-genai`).
2. **Three Analysis Modes**: Supports **Quick**, **Standard** (default), and **Deep** analysis modes with distinct prompt guidance and output token budgets.
3. **Confirmed, Unclear, and Missing Classification**: Separates verifiable commitments from ambiguous items and absent project context.
4. **Original-Phrase Evidence Traceability**: Deterministic backend validation verifies that every Confirmed, Unclear, and Vague-term quote appears verbatim in the original client request.
5. **Vague Requirement Detection**: Flags subjective terms (such as `"fast"`, `"modern"`, `"simple"`, `"user-friendly"`) that lack measurable criteria.
6. **Contradiction Detection and Safeguards**: Identifies incompatible requirements (e.g., static HTML-only alongside PostgreSQL), represents them explicitly, and prevents contradictory items from entering confirmed requirements or deliverables.
7. **Context-Aware Missing Requirement Identification**: Highlights omitted decisions (budget, timeline, target users, hosting, authentication) without inventing client claims.
8. **Editable Project Brief**: Structured brief with inline editing, reset, copy, and Markdown (`.md`) export, keeping unresolved sections marked `"To be confirmed"`.
9. **Deliverables Checklist with Progress Tracking**: Interactive checklist derived strictly from confirmed requirements, with JSON and Markdown export.
10. **Prioritised Clarification Questions**: High, Medium, and Low priority questions with status/priority filters, answer recording, and copy support.
11. **User Authentication and Account Management**: SQLite-backed signup, login, Remember Me sessions, profile editing, password change, and account deletion.
12. **User-Specific Analysis History with Pagination**: Multi-page history (`GET /api/analyses` with `Load More` pagination) and single-record or bulk deletion.
13. **Persistent Analysis Storage Using SQLite**: Stores client requests, AI results, edited briefs, deliverable states, and question answers per authenticated `user_id`.
14. **Notification Feed and Preferences**: TopBar notification bell driven by real analysis events, with category toggles, unread badge, mark-as-read, and dismiss actions.
15. **Responsive Interface**: Fixed sidebar/topbar shell on desktop with mobile drawer navigation and verified layouts across desktop, tablet, and mobile viewports.
16. **Secure Backend-Only Gemini Integration**: All Gemini API calls run on the Flask server; the API key is never sent to or bundled in the frontend.

> **Human-in-the-Loop Notice:** BriefReady assists requirement review and scoping. All generated requirements, briefs, and deliverables require human review before being treated as an agreed project scope.

---

## How It Works

1. User creates an account or logs in.
2. User pastes a client project request (or uploads a `.txt`/`.md` file).
3. User selects **Quick**, **Standard**, or **Deep** analysis.
4. Backend sends the request and mode configuration to Google Gemini.
5. AI extracts and classifies requirements, contradictions, vague terms, deliverables, and questions.
6. Deterministic backend validation verifies Pydantic schemas, verbatim source evidence, and contradiction safeguards (with one controlled correction retry on validation failure).
7. Results display **Confirmed**, **Unclear**, and **Missing** requirements alongside exact source quotes.
8. User reviews and edits the generated Project Brief.
9. User tracks completion on the Deliverables Checklist.
10. User reviews, filters, and records answers to prioritised Clarification Questions.

```mermaid
flowchart LR
    A["1. Sign Up / Log In"] --> B["2. Paste Text or Upload .txt/.md"]
    B --> C["3. Select Quick / Standard / Deep"]
    C --> D["4. Flask API -> Gemini AI"]
    D --> E["5. Pydantic + Evidence & Contradiction Validation"]
    E --> F["6. Confirmed / Unclear / Missing Results"]
    F --> G["7. Edit Project Brief"]
    F --> H["8. Track Deliverables"]
    F --> I["9. Resolve Clarification Questions"]
```

---

## Requirement Classification

| Category | Meaning | Rules Enforced |
|---|---|---|
| **Confirmed** | Explicitly, unambiguously, and consistently stated in the client request. | Must include an exact verbatim `evidence` quote from the source text. |
| **Unclear** | Mentioned by the client, but vague, underspecified, or contradictory. | Includes `ambiguity` explanation, `clarification_needed`, verbatim `evidence`, and structured contradiction metadata when incompatible. |
| **Missing** | Important contextual information not supplied by the client (e.g., budget, timeline, hosting). | Never invents source quotes or describes missing items as client-requested. |

- Unresolved project brief sections remain `"To be confirmed"`.
- Conflicting or contradictory requirements cannot be marked Confirmed or turned into Deliverables.

---

## Technology Stack

- **Frontend**: React 19, Vite 7, Tailwind CSS 3.4, React Router 7, Axios, Lucide React
- **Backend**: Python 3.12, Flask 3.1, Flask-CORS, Flask-Limiter, Pydantic v2, SQLite (`sqlite3`), Werkzeug security utilities
- **AI**: Google Gemini API via the `google-genai` Python SDK
- **Testing & QA**: Pytest, Vitest, React Testing Library (`jsdom`), Playwright Chrome end-to-end verification

---

## System Architecture

```mermaid
flowchart LR
    UI["React + Vite Frontend<br/>(Axios + CSRF + Route Chunks)"] -->|HTTP + Cookie + X-CSRF-Token| API["Flask REST API<br/>(Auth, Rate Limit, CSRF Guard)"]
    API -->|Auth & Analysis CRUD| DB[("SQLite<br/>users + analyses")]
    API -->|POST /api/analyze| SVC["AnalysisService<br/>(Mode Config + Deadline)"]
    SVC -->|"google-genai SDK (Backend Key Only)"| GEM["Google Gemini API"]
    GEM -->|Raw JSON| VAL["Evidence & Contradiction Validator<br/>(Pydantic v2 + Verbatim + Contradiction Checks)"]
    VAL -->|Validated JSON| UI
```

All Gemini API requests are executed exclusively by the Flask backend. The `GEMINI_API_KEY` is read from `backend/.env` and is never exposed in API responses or frontend JavaScript bundles.

---

## Project Structure

```text
BriefReady/
├── .gitignore
├── FINAL_RELEASE_AUDIT.md
├── README.md
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── run.py
│   ├── app/
│   │   ├── __init__.py                  # Flask app factory, CORS, Limiter, CSRF guard
│   │   ├── prompts/
│   │   │   ├── __init__.py
│   │   │   └── requirement_analysis.py  # System prompt, mode configs, correction prompt
│   │   ├── routes/
│   │   │   ├── __init__.py
│   │   │   ├── analyses.py              # User-scoped analysis CRUD & pagination
│   │   │   ├── analyze.py               # POST /api/analyze endpoint
│   │   │   ├── auth.py                  # Signup, login, CSRF, logout, profile, password, delete
│   │   │   └── health.py                # Health & Gemini connectivity endpoints
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── analysis.py              # Pydantic models for requests, results, contradictions
│   │   │   └── auth.py                  # Auth request validation schemas
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── analyses_service.py      # SQLite analyses persistence
│   │   │   ├── analysis_service.py      # Gemini + validation + correction retry orchestration
│   │   │   ├── auth_service.py          # SQLite users & password hashing
│   │   │   └── gemini_client.py         # google-genai wrapper with timeout & transient retries
│   │   └── validators/
│   │       ├── __init__.py
│   │       └── evidence_validator.py    # Verbatim quote, deliverable, & contradiction safeguards
│   ├── config/
│   │   └── settings.py                  # Environment-based settings
│   └── tests/
│       ├── conftest.py
│       ├── test_analyses_isolation.py
│       ├── test_analysis_modes.py
│       ├── test_analysis_service.py
│       ├── test_api.py
│       ├── test_auth.py
│       ├── test_auth_security.py
│       ├── test_banking_extraction.py
│       ├── test_contradiction_safeguards.py
│       ├── test_contradictions.py
│       ├── test_csrf.py
│       ├── test_gemini_client.py
│       └── test_validator.py
└── frontend/
    ├── index.html
    ├── package.json
    ├── postcss.config.js
    ├── tailwind.config.js
    ├── vite.config.js
    └── src/
        ├── App.jsx                      # React.lazy route code-splitting & Suspense
        ├── index.css
        ├── main.jsx                     # StrictMode root mount
        ├── __tests__/
        │   ├── br006_br007.test.jsx
        │   └── pr005_dedup.test.jsx
        ├── components/                  # AppShell, Sidebar, TopBar, StatCard, EmptyState, etc.
        ├── hooks/                       # useAuth.jsx, useAnalysis.jsx
        ├── pages/                       # Dashboard, NewAnalysis, MyAnalyses, Results, Brief, etc.
        ├── services/                    # api.js (Axios + CSRF + GET deduplication)
        └── utils/                       # notifications.js, sampleRequests.js, storage.js
```

---

## Getting Started

Both the **Flask backend** and **Vite frontend** must be running locally.

### Prerequisites

- **Python** 3.10+ (tested on Python 3.12)
- **Node.js** 18+ and **npm**
- **Google Gemini API Key**

### 1. Backend Setup (Windows PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit backend\.env and set GEMINI_API_KEY
.\.venv\Scripts\python.exe run.py
```

The Flask API runs on `http://127.0.0.1:5001`.

<details>
<summary>Linux / macOS virtual environment setup</summary>

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit backend/.env and set GEMINI_API_KEY
python run.py
```

</details>

### 2. Frontend Setup (New Terminal)

```powershell
cd frontend
npm install
npm run dev
```

The React app runs on `http://localhost:5173` (Vite proxies `/api/*` requests to `http://127.0.0.1:5001`).

---

## Deploying to Render

**Live Application:** https://briefready-sltr.onrender.com

This repository includes a [`render.yaml`](render.yaml) Blueprint for a **single full-stack Render Web Service** (Flask serves both `/api/*` and the production-built `frontend/dist` React SPA from the same origin):

1. **`briefready-db` (Render PostgreSQL)** — Managed PostgreSQL database (`DATABASE_URL` injected automatically).
2. **`briefready` (Python Web Service, Repository Root)**
   - **Build Command**: `pip install -r backend/requirements.txt && npm --prefix frontend install && npm --prefix frontend run build`
   - **Start Command**: `gunicorn run:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120`
   - **Health Check Path**: `/api/health`

### Manual Render Dashboard Steps

1. In Render, choose **New → Blueprint** and connect your GitHub repository.
2. Set **`GEMINI_API_KEY`** on the `briefready` Web Service (secret, `sync: false`).
3. *(Optional)* Attach a Render Redis instance and set `RATELIMIT_STORAGE_URI` for shared rate limiting across multiple Gunicorn workers.

Because the React frontend and Flask API are served from the **same origin**, no `VITE_API_BASE_URL` or cross-origin `CORS_ORIGINS` configuration is required in production, and `SESSION_COOKIE_SAMESITE=Lax` works natively.

---

## Environment Variables

Configure `backend/.env` from `backend/.env.example`. Never commit `backend/.env` or expose real keys (it is excluded by `.gitignore`).

| Variable | Default / Example | Description |
|---|---|---|
| `GEMINI_API_KEY` | *(required, keep secret)* | Google Gemini API key used exclusively on the backend |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Gemini model identifier |
| `GEMINI_TIMEOUT_MS` | `20000` | Per-call Gemini HTTP timeout in milliseconds |
| `ANALYSIS_DEADLINE_SECONDS` | `45` | Total time budget across initial call and correction retry |
| `RATELIMIT_ENABLED` | `true` | Enable/disable Flask-Limiter |
| `RATELIMIT_STORAGE_URI` | `memory://` | Rate-limit backend (use `redis://...` for multi-worker prod) |
| `ANALYZE_RATE_LIMIT` | `10 per minute` | Rate limit for `POST /api/analyze` |
| `AUTH_LOGIN_RATE_LIMIT` | `10 per minute` | Rate limit for `POST /api/auth/login` |
| `AUTH_SIGNUP_RATE_LIMIT` | `5 per minute` | Rate limit for `POST /api/auth/signup` |
| `AUTH_PASSWORD_RATE_LIMIT` | `5 per minute` | Rate limit for `POST /api/auth/password` |
| `FLASK_ENV` | `development` | `development` or `production` (`debug` disabled in production) |
| `FLASK_SECRET_KEY` | *(empty in dev; 32+ chars required in prod)* | Flask session signing key (startup fails in prod if missing/weak) |
| `SESSION_COOKIE_SECURE` | `true` in prod, `false` in dev | Marks session cookie `Secure` for HTTPS |
| `SESSION_COOKIE_SAMESITE` | `None` in prod (HTTPS), `Lax` in dev | Enables cross-origin session cookies between Render frontend & backend |
| `AUTH_REQUIRED` | `true` | Requires authenticated session for analysis endpoints |
| `DATABASE_URL` | *(empty locally; set in prod)* | PostgreSQL connection URL (Render injects this from `briefready-db`) |
| `AUTH_DB_PATH` | `data/briefready.db` | Local SQLite database path when `DATABASE_URL` is unset |
| `VITE_API_BASE_URL` | *(frontend; empty locally)* | Deployed backend API URL (e.g., `https://<backend>.onrender.com/api`) |
| `PORT` | `5001` | Flask server port |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed CORS origins for `/api/*` |
| `MIN_REQUEST_CHARS` | `15` | Minimum client request length |
| `MAX_REQUEST_CHARS` | `20000` | Maximum client request length |
| `DEMO_ACCOUNT_ENABLED` | `false` | Set `true` to enable the Judge Demo Account and Login page demo card |
| `DEMO_ACCOUNT_EMAIL` | *(empty; required when enabled)* | Email address for the Judge Demo Account |
| `DEMO_ACCOUNT_PASSWORD` | *(empty; required when enabled)* | Password for the Judge Demo Account (never commit real passwords) |
| `DEMO_ACCOUNT_NAME` | `Competition Judge (Demo)` | Display name for the provisioned demo user |

---

## Judge Demo Account

BriefReady includes an optional, environment-configured **Judge Demo Account** so competition judges can explore the application immediately without registering.

### How Judges Access the Demo Account

1. Open the `/login` page.
2. Click the **Continue as Guest (Demo)** button below **Sign In** (*"Explore BriefReady without creating an account."*).
3. BriefReady authenticates the preconfigured demo session through the standard login and CSRF flow without displaying credentials in the UI.
4. Explore the pre-seeded `[Demo Sample]` analyses (including a standard portal request and a deep-analysis request containing requirement conflicts), edit briefs, toggle deliverables, or run new Standard/Deep analyses.

### Provisioning & Sample Data

- **Automatic idempotent provisioning:** When `DEMO_ACCOUNT_ENABLED=true` and both `DEMO_ACCOUNT_EMAIL` and `DEMO_ACCOUNT_PASSWORD` are set, `DemoService.ensure_demo_account_and_samples()` runs safely at application startup against the configured database (`DATABASE_URL` PostgreSQL in production or `AUTH_DB_PATH` SQLite locally).
- **Manual CLI provisioning:** You can also run provisioning explicitly from `backend/`:

  ```powershell
  .\.venv\Scripts\python.exe -m app.services.demo_service
  ```

- **Non-destructive seeding:** Sample analyses are seeded only when the demo account has zero existing records. Restarts and redeploys never duplicate sample data or overwrite a judge's edits or newly created analyses.

### Security Considerations

- **No hardcoded credentials:** Demo credentials are read exclusively from environment variables (`DEMO_ACCOUNT_EMAIL`, `DEMO_ACCOUNT_PASSWORD`) and hashed with Werkzeug (`generate_password_hash`) in the `users` table.
- **No account overwrites:** If an existing non-demo account already uses `DEMO_ACCOUNT_EMAIL` with a different password, provisioning skips without modifying that user's password or data.
- **Strict isolation & protection:** The demo user uses the standard session/CSRF/rate-limited `/api/auth/login` flow, sees only its own `analyses` rows, cannot access other users' records, and cannot modify or delete the shared demo account (`403` on profile/password/account-delete mutations) so concurrent judges do not lock each other out.

---

## API Documentation

Cookie-authenticated `POST`, `PUT`, `PATCH`, and `DELETE` requests (except pre-authentication `/api/auth/login` and `/api/auth/signup`) require the `X-CSRF-Token` header obtained from `GET /api/auth/csrf` or login/signup responses.

### Health

| Method | Path | Auth | Purpose & Key Responses |
|---|---|---|---|
| `GET` | `/api/health` | Public | Returns `{ status, service, gemini_configured, ai_provider, gemini_model, database_backend }` (`200`). |
| `POST` | `/api/health/gemini` | Session + CSRF | Performs live Gemini model metadata check (`200` connected, `503` unconfigured, `502` unreachable). |

### Authentication & Account

| Method | Path | Auth | Purpose & Key Responses |
|---|---|---|---|
| `POST` | `/api/auth/signup` | Public (Rate-limited) | Body: `{ full_name, email, password, accept_terms }`. Returns `{ user, csrf_token }` (`201`, `400`, `409` duplicate email, `429`). |
| `POST` | `/api/auth/login` | Public (Rate-limited) | Body: `{ email, password, remember_me }`. Returns `{ user, csrf_token }` (`200`, `401`, `429`). |
| `GET` | `/api/auth/demo` | Public | Returns `{ enabled: false }` or `{ enabled: true, email, password, full_name }` when Judge Demo Account is enabled (`200`, `Cache-Control: no-store`). |
| `GET` | `/api/auth/csrf` | Session cookie | Returns `{ csrf_token }` with `Cache-Control: no-store` (`200`). |
| `POST` | `/api/auth/logout` | Session + CSRF | Clears session cookie and invalidates CSRF token (`200`). |
| `GET` | `/api/auth/me` | Session | Returns `{ authenticated: true, user }` (`200`) or `401`. |
| `PATCH` | `/api/auth/profile` | Session + CSRF | Body: `{ full_name, email }`. Updates user profile (`200`, `400`, `409`). |
| `POST` | `/api/auth/password` | Session + CSRF (Rate-limited) | Body: `{ current_password, new_password }`. Updates password hash (`200`, `401`, `429`). |
| `DELETE` | `/api/auth/account` | Session + CSRF | Body: `{ password }`. Deletes user and cascades user's `analyses` (`200`, `401`). |

### Requirement Analysis & History

| Method | Path | Auth | Purpose & Key Responses |
|---|---|---|---|
| `POST` | `/api/analyze` | Session + CSRF (Rate-limited) | Body: `{ request_text, analysis_type?: "quick" \| "standard" \| "deep" }`. Returns validated `AnalysisResult` JSON (`200`, `400` text validation, `413` oversized JSON, `422` unsupported `analysis_type` or evidence failure, `502`/`503`/`504`). |
| `POST` | `/api/documents/extract` | Session + CSRF (Rate-limited) | Multipart `file` (`.pdf` or `.docx`, up to `5 MB`). Extracts text in memory (`200`, `400` invalid/oversized, `422` encrypted/corrupted/empty). |
| `GET` | `/api/analyses` | Session | Query: `?limit=50&offset=0`. Returns `{ analyses, total, limit, offset }` scoped strictly to `session["user_id"]` (`200`). |
| `POST` | `/api/analyses` | Session + CSRF | Body: `{ sourceText, analysis, analysisType?, editedBrief?, deliverables?, questionStates?, conflictStates? }`. Persists record (`201`). |
| `GET` | `/api/analyses/<analysis_id>` | Session | Returns `{ record }` if owned by current user, else `404`. |
| `PATCH` | `/api/analyses/<analysis_id>` | Session + CSRF | Updates `editedBrief`, `deliverables`, `questionStates`, or `conflictStates` if owned by current user (`200`, `400`, `404`). |
| `POST` | `/api/analyses/<analysis_id>/export` | Session + CSRF (Rate-limited) | Body: `{ format: "pdf" \| "docx", client_name? }`. Downloads formatted Project Brief (`200`, `400`, `404`). |
| `DELETE` | `/api/analyses/<analysis_id>` | Session + CSRF | Deletes single owned analysis (`200`, `404`). |
| `DELETE` | `/api/analyses` | Session + CSRF | Deletes all analyses owned by current user (`200`). |

---

## Security and Responsible AI

BriefReady implements layered defences while clearly acknowledging its operational boundaries:

- **Authentication & Password Hashing**: Passwords are hashed with `werkzeug.security.generate_password_hash` and verified with `check_password_hash`; sessions use `HttpOnly` and `SameSite=Lax` cookies (`Secure=True` in production).
- **User-Scoped Data Isolation**: All `/api/analyses` SQLite queries filter strictly by `user_id` from the server-side session; unauthorized cross-user access returns `404`.
- **CSRF Protection**: Synchronizer token validation (`X-CSRF-Token` checked via `hmac.compare_digest` before mutations) with token rotation on login/signup/logout.
- **Rate Limiting**: `Flask-Limiter` protects `/api/analyze`, `/api/documents/extract`, `/api/analyses/<id>/export`, `/api/auth/login`, `/api/auth/signup`, and `/api/auth/password`.
- **Input & Upload Validation**: Client requests are bounded to `15`–`20,000` characters (`256 KB` JSON body limit); document uploads support `.pdf` and `.docx` up to `5 MB` (plus UTF-8 `.txt`/`.md` up to `100 KB`) with signature/MIME checks and in-memory extraction.
- **Production Secret Guard**: Application startup fails with `RuntimeError` if `FLASK_ENV=production` and `FLASK_SECRET_KEY` is missing, weak, or a placeholder.
- **Evidence & Contradiction Safeguards**: Deterministic Python + Pydantic validation rejects fabricated quotations, ungrounded deliverables, and confirmed contradictory requirements.
- **Security Headers & Proxy Support**: Flask applies `ProxyFix` for reverse-proxy IP/TLS forwarding and sets `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Strict-Transport-Security` (in production).
- **Production Rate-Limit Store**: Single-worker threaded Gunicorn (`--workers 1 --threads 4`) uses `memory://`; horizontal multi-instance deployments should configure a shared store (`RATELIMIT_STORAGE_URI=redis://...`).

---

## Testing and Quality Assurance

The metrics below reflect the **latest verified pre-deployment results** (`BRIEFREADY_FINAL_VERIFICATION_REPORT.md`):

- **Backend (`cd backend; .\.venv\Scripts\pytest.exe -q`)**: **147 passed**, 0 failed, 0 skipped.
- **Frontend (`cd frontend; npm test`)**: **22 Vitest tests passed** across 5 test files, 0 failed.
- **Production Build (`cd frontend; npm run build`)**: Succeeded with **zero Vite chunk-size warnings**. Entry JavaScript chunk: **247.42 kB** (**77.99 kB** gzipped).

---

## Limitations and Future Improvements

- **Password Reset**: A password-reset / forgot-password email workflow is not implemented.
- **HTTP Security Headers**: Must be configured at the reverse proxy (or via Flask middleware) before public production deployment.
- **Health Check Caching**: Sequential mounts of components calling `checkHealth()` trigger a fresh `GET /api/health` request (only concurrent in-flight GETs are deduplicated).
- **Browser-Local Notification & UI Preferences**: Notification preference toggles and read/dismissed IDs are scoped per `user_id` in browser `localStorage` rather than synced across devices in SQLite.
- **AI & Human Review**: Gemini can still misclassify nuanced phrasing; human review remains essential before committing to project scope.

---

## Roadmap

Potential future enhancements (not currently implemented):

- Self-service password reset via email verification tokens.
- Public production deployment guide with reverse-proxy TLS and HTTP security headers.
- Cross-device synchronisation of notification and UI preferences in SQLite.
- Expanded frontend E2E and component integration test coverage.
- Improved multilingual requirement analysis support.

---

## Competition Project Description

BriefReady introduces three focused innovations for early-stage software scoping:

- **Evidence Traceability Engine**: Links extracted requirements, ambiguities, and vague terms back to exact verbatim substrings in the client's original request, rejecting unsupported AI claims.
- **Context-Aware Missing Requirement Detection**: Identifies critical missing operational and business decisions (budget, timeline, hosting, authentication) without fabricating client commitments.
- **Interactive Brief Refinement**: Provides an editable project brief, evidence-backed deliverables checklist, and prioritised clarification questions so teams can resolve ambiguities with clients before writing code.

---

## License

No license has been specified for this repository.
