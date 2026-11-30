# TODO API

A full-stack TODO application with a React and TypeScript frontend, a typed FastAPI REST API, and PostgreSQL persistence. The frontend communicates with the backend over HTTP; it never connects directly to PostgreSQL.

## Contents

- [Live application](#live-application)
- [Features](#features)
- [Technology stack](#technology-stack)
- [System architecture](#system-architecture)
- [Architectural decisions and rationale](#architectural-decisions-and-rationale)
- [Repository structure](#repository-structure)
- [Getting started](#getting-started)
- [Configuration](#configuration)
- [API overview](#api-overview)
- [Testing and code quality](#testing-and-code-quality)
- [Continuous integration](#continuous-integration)
- [Cloud deployment](#cloud-deployment)
- [Logging and operational visibility](#logging-and-operational-visibility)
- [Assumptions, limitations and trade-offs](#assumptions-limitations-and-trade-offs)
- [Detailed documentation](#detailed-documentation)

## Live application

| Service | URL |
| --- | --- |
| Frontend | <https://hiring-python-todo.vercel.app> |
| Backend | <https://hiring-python-todo.onrender.com> |
| Swagger UI | <https://hiring-python-todo.onrender.com/docs> |
| Health endpoint | <https://hiring-python-todo.onrender.com/health> |

These URLs identify the current hosted services. Availability depends on the hosting environment. The backend may respond more slowly after inactivity because the current hosting tier can suspend idle services. The public demo has no authentication, so visitors use the shared TODO dataset.

## Features

### Application functionality

- Create, list, view, update, complete, and delete TODOs.
- UUID identifiers and UTC-aware timestamps.
- Completion-status filtering, literal search, pagination, and sorting.
- Persistent PostgreSQL storage managed through Alembic migrations.
- Request and form validation with consistent success and error envelopes.

### Frontend and user experience

- Responsive React interface with Tailwind CSS styling.
- View and edit modals plus delete confirmation.
- Debounced search and status filtering.
- Loading, background-refresh, empty, and error states.
- Toast notifications and visual completion states.
- Optimistic completion and deletion with cache rollback on failure.
- Transitions, hover states, and responsive layouts where implemented.

### Backend engineering

- Layered routers, services, repositories, schemas, and ORM models.
- Strictly typed Pydantic request and response contracts.
- SQLAlchemy sessions with transaction and cleanup handling.
- Atomic completion toggle operation.
- Centralized exception handling and validation responses.
- Structured logging with request ID correlation and duration tracking.
- Configurable CORS and baseline security headers.
- Startup database connectivity verification and health endpoint.
- Interactive OpenAPI documentation through FastAPI.

### Development and infrastructure

- Automated API unit and integration tests, including failure scenarios.
- Isolated PostgreSQL test database with transaction-based test isolation.
- Ruff linting and formatting, strict mypy, ESLint, and TypeScript checks.
- Root Husky and lint-staged pre-commit checks.
- Locked uv and npm dependency installation.
- Dockerized backend and PostgreSQL with one-command local startup.
- Independent backend and frontend GitHub Actions jobs.
- Render, Supabase, and Vercel deployment configuration.

## Technology stack

| Area | Technology | Responsibility |
| --- | --- | --- |
| Frontend | React 19, TypeScript 6, Vite 8 | Typed browser UI and production bundling |
| Styling | Tailwind CSS 4 | Utility-based responsive styling |
| Frontend state | TanStack Query 5 | Server-state caching, mutations, and invalidation |
| Frontend support | Axios, Yup, React Toastify | HTTP requests, form validation, and notifications |
| Backend | Python 3.13, FastAPI 0.165, Uvicorn 0.55 | REST API and ASGI serving |
| Persistence | SQLAlchemy 2.1, Psycopg 3.3 | ORM and PostgreSQL access |
| Migrations | Alembic 1.20 | Versioned database schema changes |
| Configuration | Pydantic Settings 2.16 | Typed environment configuration |
| Logging | structlog 26.1 | Structured application logging |
| Testing | pytest 9.2, pytest-cov 7.1, HTTPX 0.29 | Backend tests and coverage reporting |
| Quality | Ruff 0.17, mypy 2.4, ESLint 10 | Linting, formatting, and static analysis |
| Dependencies | uv and npm lockfiles | Reproducible environment installation |
| Infrastructure | Docker Compose, PostgreSQL 17 | Local backend and database runtime |
| CI | GitHub Actions | Independent backend and frontend checks |
| Hosting | Render, Supabase, Vercel | Backend, database, and frontend hosting |

Frontend, backend, and root tooling use independent dependency management. Exact constraints are maintained in the manifests and lockfiles in each project directory.

## System architecture

~~~mermaid
flowchart LR
    Browser[Browser] --> React[React application]
    React --> Query[TanStack Query]
    Query --> Axios[Axios API client]
    Axios -->|REST API over HTTP / HTTPS| API[FastAPI REST API]
    API --> Routers[HTTP routers]
    Routers --> Services[Application services]
    Services --> Repositories[Repositories]
    Repositories --> SQLAlchemy[SQLAlchemy engine and sessions]
    SQLAlchemy --> PostgreSQL[(PostgreSQL)]
~~~

Routers translate HTTP requests and responses, services coordinate application rules and transaction ownership, repositories handle persistence, and SQLAlchemy manages PostgreSQL sessions. Pydantic schemas define the API boundary separately from ORM models.

## Architectural decisions and rationale

- **Monorepo organization:** frontend, backend, infrastructure, and shared Git tooling remain in one repository while dependency management stays independent.
- **FastAPI and Pydantic:** provide typed HTTP contracts, validation, OpenAPI generation, and dependency injection.
- **PostgreSQL, SQLAlchemy, and Alembic:** provide relational persistence, explicit transaction handling, and versioned schema changes.
- **Layered backend:** separates HTTP concerns, application rules, persistence, and data contracts.
- **React and TypeScript:** support component composition with compile-time checks.
- **TanStack Query:** manages server state, query keys, cache updates, invalidation, and optimistic mutations.
- **uv and lockfiles:** keep Python and frontend environments reproducible.
- **Docker Compose:** provides a repeatable local PostgreSQL and backend runtime while the frontend runs independently.
- **Separate hosting:** Vercel serves static frontend assets, Render runs the backend container, and Supabase provides managed PostgreSQL. This separation requires correct CORS and environment configuration.

## Repository structure

~~~text
.
├── client/                 # React, TypeScript, Vite, and frontend tooling
│   ├── public/             # Static frontend assets
│   ├── src/                # API, components, hooks, sections, and styles
│   ├── .env.example
│   ├── package.json
│   └── package-lock.json
├── server/                 # FastAPI application and Python tooling
│   ├── app/                # Core, routers, services, repositories, schemas, and models
│   ├── tests/              # Unit and PostgreSQL integration tests
│   ├── alembic.ini
│   ├── Dockerfile
│   ├── README.md
│   ├── pyproject.toml
│   └── uv.lock
├── .github/workflows/ci.yml
├── .husky/pre-commit
├── .env.example
├── compose.yaml
├── lint-staged.config.mjs
├── package.json
├── package-lock.json
└── README.md
~~~

## Getting started

### Prerequisites

#### Docker backend and database

Install Docker Desktop with Docker Compose. No local Python, uv, or PostgreSQL installation is required for the containerized backend workflow.

#### Manual backend development

Install Python 3.13, uv, and Docker Desktop with Docker Compose. Compose supplies the local PostgreSQL service.

#### Frontend development

Install Node.js 22.x and npm. The client uses React, Vite, and dependencies compatible with Node.js 22; Node.js 22 is also the CI runtime.

#### Optional root Git quality tooling

Install Node.js and npm if you want to run the root Husky and lint-staged tooling. From the repository root:

~~~powershell
npm ci
~~~

Use npm.cmd if PowerShell blocks npm.ps1.

### Option A: Docker backend and database

Compose starts PostgreSQL and the backend, not the frontend.

From the repository root:

~~~powershell
Copy-Item .env.example .env
docker compose up -d --build
docker compose ps
~~~

This builds the backend image, starts PostgreSQL, waits for its health check, starts the backend, applies pending Alembic migrations, starts Uvicorn, and enables health checks and persistent named-volume storage. No separate backend migration or startup command is required.

Start the frontend separately:

~~~powershell
Copy-Item client/.env.example client/.env
Set-Location client
npm ci
npm run dev
~~~

Open <http://127.0.0.1:5173>. The API is at <http://127.0.0.1:8000>, Swagger UI at <http://127.0.0.1:8000/docs>, and health at <http://127.0.0.1:8000/health>.

Stop containers while preserving data with docker compose down. Use docker compose down -v only when local database data can be removed.

### Option B: Local backend development

This option runs the API directly with uv and uses Compose only for PostgreSQL:

~~~powershell
Copy-Item .env.example .env
docker compose up -d --wait postgres
Set-Location server
uv sync --locked
uv run --locked alembic upgrade head
uv run --locked uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
~~~

In another terminal:

~~~powershell
Copy-Item client/.env.example client/.env
Set-Location client
npm ci
npm run dev
~~~

See [server/README.md](server/README.md) and [client/README.md](client/README.md) for detailed component setup.

## Configuration

Copy the root .env.example to .env. It contains safe local values for API metadata, APP_ENV, LOG_LEVEL, the JSON-array CORS_ALLOWED_ORIGINS value, DATABASE_URL, TEST_DATABASE_URL, and Compose PostgreSQL variables.

The backend reads the root .env; Compose overrides DATABASE_URL to use the postgres service hostname. Never commit real credentials.

Copy client/.env.example to client/.env:

~~~text
VITE_API_BASE_URL=http://127.0.0.1:8000/api
~~~

The hosted value is https://hiring-python-todo.onrender.com/api. Vite VITE_ variables are public build-time values and must not contain secrets. The backend CORS configuration must include the exact frontend origin, including scheme and port.

## API overview

FastAPI provides Swagger UI at /docs, ReDoc at /redoc, and OpenAPI JSON at /openapi.json.

| Method | Path | Description |
| --- | --- | --- |
| GET | /health | Application liveness |
| POST | /api/todos | Create a TODO |
| GET | /api/todos | List TODOs |
| GET | /api/todos/{todo_id} | Retrieve a TODO |
| PUT | /api/todos/{todo_id} | Update title and description |
| PATCH | /api/todos/{todo_id}/done | Toggle completion without a body |
| DELETE | /api/todos/{todo_id} | Delete a TODO; returns 204 No Content |

The list endpoint supports done=true|false, one-based page defaulting to 1, limit from 1 to 100 defaulting to 10, sort=newest|oldest|recentlyModified defaulting to newest, and case-insensitive literal search across title and description. Responses include data.items and data.pagination with page, limit, totalItems, and totalPages. Success responses use status, statusCode, and data; errors include message, errorCode, isCustomError, and optional validation details.

TODO titles must contain 1–200 characters after trimming. Descriptions are optional and support up to 1,000 characters. PUT updates are partial: omitted fields are preserved, description:null clears the description, and an empty description string is retained. At least one editable field is required; empty bodies, null or blank titles, and oversized values return 422 without changing the TODO. Invalid UUIDs and invalid list parameters also return 422, missing TODOs return 404, unsupported methods return 405, and unexpected failures return 500.

See [server/README.md](server/README.md) and the [Swagger UI](https://hiring-python-todo.onrender.com/docs) for complete request and response details.

## Testing and code quality

From server/:

~~~powershell
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy app
uv run --locked pytest
uv run --locked pytest --cov=app --cov-report=term-missing
~~~

The backend suite includes unit and PostgreSQL integration tests. Integration tests require TEST_DATABASE_URL to target the separate todo_test database, apply Alembic migrations, and use per-test transaction/savepoint isolation.

To prepare the local test database, start PostgreSQL and create todo_test once from the repository root:

~~~powershell
docker compose up -d --wait postgres
docker compose exec -T postgres psql -U todo -d postgres -c "CREATE DATABASE todo_test;"
Set-Location server
uv run --locked pytest
~~~

If todo_test already exists, continue without recreating it. This command targets only the local Compose PostgreSQL container; never use a hosted or shared database for the test URL. The fixture applies Alembic migrations to todo_test automatically.

From client/:

~~~powershell
npm run lint
npm run typecheck
npm run build
~~~

No frontend automated test framework is configured. The root pre-commit hook uses Husky and lint-staged for applicable staged-file checks. It does not run the full test suite or production build. Migrations remain in non-mutating Ruff checks while automatic migration fixes are excluded.

## Continuous integration

The single .github/workflows/ci.yml workflow has independent backend and frontend jobs:

~~~mermaid
flowchart TD
    Trigger[Push or pull request to develop or main]
    Trigger --> Backend[Backend job]
    Trigger --> Frontend[Frontend job]
    Backend --> Postgres[(Temporary PostgreSQL 17 service)]
    Backend --> BChecks[uv sync, Ruff, mypy, pytest]
    Frontend --> FChecks[npm ci, ESLint, TypeScript, Vite build]
~~~

The backend job uses Python 3.13 and uv 0.13.6, an isolated todo_test PostgreSQL service, and locked checks from server/. The frontend job uses Node.js 22, caches client/package-lock.json, installs with npm ci, and runs lint, typecheck, and build from client/. CI does not connect to the deployed database.

The workflow triggers on pushes and pull requests targeting develop or main, plus manual dispatch. The workflow does not prove that external branch protection rules are enabled.

## Cloud deployment

~~~mermaid
flowchart LR
    Browser[Browser]
    Vercel[Vercel-hosted React frontend]
    Render[Render-hosted Dockerized FastAPI backend]
    Supabase[(Supabase PostgreSQL)]
    Vercel -->|Static assets over HTTPS| Browser
    Browser -->|API requests over HTTPS| Render
    Render -->|PostgreSQL connection| Supabase
~~~

Vercel serves frontend assets. The browser sends API requests directly to Render; Vercel is not an API proxy. Only the backend connects to Supabase. Separate deployments require a matching frontend API URL and backend CORS origin.

The current hosting configuration uses develop as the deployment branch for both hosted services. main is intended for the final production branch configuration. Exact provider dashboard settings are not stored in this repository.

### Backend deployment

Render builds server/Dockerfile, installs locked production dependencies with uv, receives runtime environment variables, and runs:

~~~text
alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000
~~~

Already-applied migrations are not reapplied. Startup verifies database connectivity, exposes /health, and emits structured logs. The backend connects to the Supabase PostgreSQL URL supplied by the hosting environment.

### Frontend deployment

Vercel uses client as project root, installs with npm ci, runs npm run build, and publishes client/dist. The build receives VITE_API_BASE_URL; the current client configuration uses Node.js 22 and Vite.

### Database hosting

Supabase provides persistent managed PostgreSQL storage. Credentials remain backend-only. The backend requires the postgresql+psycopg:// URL scheme and manages schema changes through Alembic. Docker Compose is for local development, not hosted database deployment.

### Deployment workflow

~~~mermaid
flowchart TD
    GitHub[GitHub develop branch]
    GitHub --> CI[GitHub Actions CI]
    GitHub --> RenderDeploy[Render backend deployment]
    GitHub --> VercelDeploy[Vercel frontend deployment]
    CI --> Checks[Independent backend and frontend checks]
    RenderDeploy --> RenderRuntime[Build image, migrate, start Uvicorn]
    VercelDeploy --> VercelRuntime[Install, build, publish assets]
    RenderRuntime --> Supabase[(Supabase PostgreSQL)]
~~~

CI and hosting deployments are separate workflows. Any deployment gating is controlled by provider configuration outside this repository.

## Logging and operational visibility

The backend uses structured logs, with JSON rendering in production and human-readable rendering in development. Request middleware creates or preserves X-Request-ID, binds it to log context, records method, path, status, and duration, and returns the ID in response headers. Router, service, and repository operations emit flow logs; errors use appropriate severity.

The health endpoint provides application liveness. Render application logs and GitHub Actions results are available operational evidence sources. No external monitoring or alerting system is configured here, and request IDs are correlation identifiers rather than distributed tracing.

## Assumptions, limitations and trade-offs

- There is no authentication or authorization; all users share one TODO dataset.
- Backend and database availability are required for data operations.
- Free-tier hosting can introduce cold starts and slower first responses. Occasional slow responses were observed, but their exact cause was not established through timing analysis.
- Network latency depends on provider regions and service configuration.
- Completion is a non-idempotent toggle; repeated requests can reverse each other.
- Optimistic mutations can overlap. Failed completion and deletion mutations roll back the cached page, while settled mutations invalidate the TODO query family.
- Offset pagination can change under concurrent writes. Deleting the last item on a non-first page does not independently navigate to a previous page before query reconciliation.
- The detail modal displays the TODO already in list cache rather than issuing a separate detail request.
- The current deployment is a single-instance style arrangement without user or tenant partitioning.
- Migrations run during container startup; migration or database connectivity failure prevents normal startup.
- /health represents liveness and is not a full dependency-readiness contract.
- Production availability, hosting limits, and CI execution status depend on external provider configuration.

## Detailed documentation

- [server/README.md](server/README.md) covers backend setup, configuration, migrations, API contracts, architecture, testing, Docker, CI, deployment, and backend limitations.
- [client/README.md](client/README.md) covers frontend setup, API configuration, components, query/cache behavior, UX, scripts, CI, Vercel deployment, and frontend limitations.

The root README provides the system-level view while the component READMEs provide detailed instructions. No license has been specified for this repository.
