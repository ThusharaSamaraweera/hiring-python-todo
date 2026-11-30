# TODO API Backend

The backend is a FastAPI service for managing TODO items. It provides a REST API, PostgreSQL persistence, OpenAPI documentation, structured request logging, validation, and database migrations.

## Live service

- API: https://hiring-python-todo.onrender.com
- Swagger UI: https://hiring-python-todo.onrender.com/docs
- Health check: https://hiring-python-todo.onrender.com/health

These URLs identify the hosted services. Availability depends on the current hosting environment.

## Technology

- Python 3.13
- FastAPI 0.165.0
- Uvicorn 0.55.0
- SQLAlchemy 2.1.9
- Psycopg 3.3.9
- Alembic 1.20.1
- Pydantic Settings 2.16.3
- PostgreSQL 17
- uv for dependency and environment management

Development tooling includes Ruff 0.17.6, mypy 2.4.1, pytest 9.2.0, pytest-cov 7.1.0, and HTTPX 0.29.0.

## Quick Start with Docker Compose

### Prerequisites

Install Docker Desktop and ensure Docker Compose is available. No local Python, uv, or PostgreSQL installation is required for this setup.

### Environment configuration

From the repository root, create the local environment file from the safe example:

```powershell
Copy-Item .env.example .env
```

Review the generated `.env` if you need to change the local PostgreSQL credentials or allowed frontend origins. The Compose configuration supplies the backend container with the database connection using the Compose service name and uses the configured `CORS_ALLOWED_ORIGINS` value.

### Start the stack

Run this single command from the repository root:

```powershell
docker compose up -d --build
```

This command builds the backend image, starts PostgreSQL, waits for the PostgreSQL health check, starts the backend container, applies pending Alembic migrations, and starts the FastAPI server. The configured container health checks are enabled, and the named `todo_postgres_data` volume provides persistent PostgreSQL storage.

No separate migration command or backend startup command is required when using this Docker Compose approach.

Local endpoints:

- API: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

Useful operational commands:

```powershell
docker compose ps
docker compose logs -f backend
docker compose down
```

## Manual backend setup

Install Python 3.13, uv, and Docker Desktop. PostgreSQL is normally provided by Docker Compose. Node.js is required only when using the frontend or root tooling.

Run these commands from the repository root:

```powershell
Copy-Item .env.example .env
docker compose up -d postgres
Set-Location server
uv sync --locked
uv run --locked alembic upgrade head
uv run --locked uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API is then available at `http://127.0.0.1:8000`. OpenAPI is available at `/docs`, `/redoc`, and `/openapi.json`.

## Configuration

The application reads the root `.env` file and supports environment-variable overrides.

| Variable | Purpose | Local example |
| --- | --- | --- |
| `APP_NAME` | Application title | `TODO API` |
| `APP_DESCRIPTION` | OpenAPI description | `REST API for TODO management` |
| `APP_VERSION` | API version | `0.1.0` |
| `APP_ENV` | Runtime environment | `development`, `testing`, or `production` |
| `LOG_LEVEL` | Logging threshold | `INFO` |
| `CORS_ALLOWED_ORIGINS` | JSON array of allowed browser origins | `["http://localhost:5173","http://127.0.0.1:5173"]` |
| `DATABASE_URL` | SQLAlchemy PostgreSQL URL | `postgresql+psycopg://todo:todo_local@localhost:5432/todo` |
| `TEST_DATABASE_URL` | Isolated test database URL | `postgresql+psycopg://todo:todo_local@localhost:5432/todo_test` |
| `POSTGRES_DB` | Compose database name | `todo` |
| `POSTGRES_USER` | Compose database user | `todo` |
| `POSTGRES_PASSWORD` | Compose database password | `todo_local` |

Do not commit real environment files or credentials. `.env.example` contains safe local defaults.

## Database and migrations

The service uses SQLAlchemy with Psycopg and PostgreSQL. The engine enables connection pre-ping, a five-second connection timeout, and UTC session timezone configuration. Each request receives a scoped database session; failed transactions are rolled back and sessions are closed during cleanup.

Alembic owns schema changes. The current migration head creates the `todos` table and revision `a6e834a6bedf` is the current head.

```powershell
uv run --locked alembic current
uv run --locked alembic check
uv run --locked alembic upgrade head
uv run --locked alembic revision --autogenerate -m "describe change"
```

Review generated revisions before applying them. Migration revisions remain included in non-mutating quality checks while automatic Ruff import and formatting fixes exclude the migration versions directory.

## API

All TODO routes use the `/api/todos` prefix.

| Method | Path | Purpose | Success |
| --- | --- | --- | --- |
| `GET` | `/health` | Application liveness | `200` |
| `POST` | `/api/todos` | Create a TODO | `201` |
| `GET` | `/api/todos` | List TODOs | `200` |
| `GET` | `/api/todos/{todo_id}` | Retrieve one TODO | `200` |
| `PUT` | `/api/todos/{todo_id}` | Update title and description | `200` |
| `PATCH` | `/api/todos/{todo_id}/done` | Toggle completion atomically | `200` |
| `DELETE` | `/api/todos/{todo_id}` | Delete a TODO | `204` |

Create and update requests accept a title and optional description. Titles are trimmed and must be non-blank. TODO identifiers are UUIDs. Missing records produce the documented not-found error response.

`PUT /api/todos/{todo_id}` supports partial updates. Send at least one of `title` or `description`; omitted fields retain their existing values. Titles must contain 1–200 characters after trimming and cannot be null or blank. Descriptions may be omitted, may contain up to 1,000 characters, and may explicitly be `null` to clear the stored value; an empty string is preserved as an empty description. An empty object, `title: null`, blank or oversized title, and oversized description return `422` without changing the TODO.

The list endpoint supports:

- `done=true|false` for completion filtering;
- `page` starting at `1`, defaulting to `1`;
- `limit` from `1` through `100`, defaulting to `10`;
- `sort=newest|oldest|recentlyModified`, defaulting to `newest`;
- `search` for case-insensitive substring matching in title and description.

List responses include `data.items` and `data.pagination` with `page`, `limit`, `totalItems`, and `totalPages`. Invalid UUIDs, query values, request bodies, and unsupported methods return `422` or `405` respectively. Missing TODOs return `404`; unexpected server failures return `500`.

Successful responses use an envelope containing `status`, `statusCode`, and `data`, with an optional `message`. Errors use `status`, `statusCode`, `message`, `errorCode`, and `isCustomError`, with field details when applicable.

Example:

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/todos `
  -H "Content-Type: application/json" `
  -d '{"title":"Review API documentation","description":"Check examples"}'
```

## Architecture

The backend is organized into focused layers:

```text
app/
├── core/          settings, exceptions, logging, security
├── db/            engine, sessions, models, and Alembic migrations
├── repositories/  database access
├── services/      application rules and transaction boundaries
├── routers/       HTTP routing and request/response translation
└── schemas/       Pydantic API contracts
```

Routers remain thin. Services coordinate business operations and transaction ownership. Repositories handle persistence. ORM models and API schemas are kept separate. The application lifespan checks database connectivity during startup and disposes the engine during shutdown.

Request middleware adds correlation IDs, structured request logs, CORS handling, and security headers. Authentication is not currently implemented; the service is intended for trusted or appropriately protected environments.

## Testing and quality

Integration tests use the separate `TEST_DATABASE_URL` database and apply migrations before testing. Tests use transaction isolation and savepoints so test data does not persist between cases.

### Prepare the local test database

The Compose PostgreSQL service creates the development database from `POSTGRES_DB`; it does not create `todo_test`. Create the isolated test database once, using the local Compose container only:

```powershell
docker compose up -d --wait postgres
docker compose exec -T postgres psql -U todo -d postgres -c "CREATE DATABASE todo_test;"
```

If `todo_test` already exists, leave it in place and continue. The integration fixture validates that `TEST_DATABASE_URL` targets `todo_test`, applies the current Alembic head automatically, and rolls back each test transaction. Run the suite from `server/`:

```powershell
uv run --locked pytest
```

This workflow uses only the local PostgreSQL container and must not be pointed at a hosted or shared database.

From `server/`, run tests and quality checks:

```powershell
uv run --locked pytest
uv run --locked pytest --cov=app --cov-report=term-missing
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy app
```

The root pre-commit workflow runs staged backend and frontend checks appropriate to the changed files. It does not run the full test suite or production build.

## Docker

The Compose configuration provides PostgreSQL and the backend service:

```powershell
docker compose up -d postgres
docker compose up --build backend
docker compose ps
docker compose logs -f backend
docker compose restart backend
docker compose down
```

The backend image uses Python 3.13, uv, a locked production dependency install, a non-root runtime user, and starts by applying migrations before launching Uvicorn. PostgreSQL is exposed on localhost only by the local Compose configuration.

## Continuous integration

GitHub Actions contains independent backend and frontend jobs. The backend job installs Python 3.13 dependencies with uv, starts an isolated PostgreSQL test service, and runs Ruff, mypy, and the test suite. The frontend job uses Node.js and npm to run lint, typecheck, and production build checks. The workflow runs for pushes and pull requests targeting `develop` and `main`, with manual dispatch available.

## Deployment

The documented deployment arrangement uses:

- Supabase PostgreSQL for hosted database infrastructure;
- Render for the backend container;
- Vercel for the frontend.

Configure production environment variables in the hosting platforms rather than committing them. The backend must receive a PostgreSQL URL using the `postgresql+psycopg` driver and a CORS origin for the deployed frontend. The backend container applies migrations during startup.

## Operational limitations

- Authentication and authorization are not implemented.
- The completion endpoint is a toggle and is not idempotent when repeated.
- Pagination is offset-based and does not provide cursor consistency under concurrent writes.
- Search is substring matching over the title and description fields.
- Startup performs a database connectivity check and migration execution; unavailable database or migration failures prevent normal startup.
- Health reports application liveness and does not perform dependency readiness checks.
- Production availability, TLS, hosting limits, and deployment-specific observability depend on the selected hosting providers and are not guaranteed by the local configuration.
