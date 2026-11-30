# TODO App Frontend

The frontend is a React and TypeScript application for creating, organizing, and managing TODO items through the FastAPI backend.

## Live demo

The configured hosted services are:

- Frontend: <https://hiring-python-todo.vercel.app>
- Backend API: <https://hiring-python-todo.onrender.com/api>
- API documentation: <https://hiring-python-todo.onrender.com/docs>

Hosted availability depends on the deployed services and their runtime state.

## Features

- Create TODOs with client-side Yup validation.
- View TODO details in a modal.
- Edit title and description values.
- Delete TODOs with confirmation.
- Toggle completion status with a visual distinction between pending and completed items.
- Search title and description with a 300 ms debounce.
- Filter by all, pending, or completed status.
- Sort by newly created, older created, or recently modified.
- Paginate results and display matching totals.
- Optimistically update completion and deletion actions.
- Roll back optimistic cache changes when a mutation fails.
- Display loading, background-refresh, empty, and error states.
- Show success and error feedback through React Toastify.
- Use modal interactions for viewing, editing, and delete confirmation.
- Provide responsive layouts, transitions, hover states, and loading indicators.

## Technology stack

| Technology | Responsibility | Version |
| --- | --- | --- |
| React | Component-based user interface | `^19.3.1` |
| TypeScript | Strict static typing | `~6.0.3` |
| Vite | Development server and production bundling | `^8.4.0` |
| Tailwind CSS | Utility-first styling | `4.3.5` |
| TanStack Query | Server-state fetching, caching, invalidation, and mutations | `5.108.4` |
| Axios | HTTP client and request timeout handling | `1.21.1` |
| Yup | Form validation | `1.7.1` |
| React Toastify | User-facing success and error notifications | `11.2.0` |
| ESLint | Static JavaScript and TypeScript analysis | `^10.15.0` |

The client is an independent npm project under `client/`. It does not use npm workspaces or a frontend dependency installed at the repository root.

## Prerequisites

- Node.js 22.x. Node.js 22 is used by the CI workflow.
- npm compatible with the installed Node.js version.
- The backend API available at the configured `VITE_API_BASE_URL` for list and mutation functionality.
- A running backend environment configured to allow the frontend origin through CORS.

For backend and PostgreSQL setup, see the [backend Docker Compose quick start](../server/README.md#quick-start-with-docker-compose).

## Local development setup

Run the following commands from the repository root unless a different directory is shown.

### 1. Enter the client directory

```powershell
Set-Location client
```

### 2. Install locked dependencies

```powershell
npm ci
```

If PowerShell blocks `npm.ps1`, use `npm.cmd` instead:

```powershell
npm.cmd ci
```

### 3. Configure the API URL

Create the client environment file from the provided example:

```powershell
Copy-Item .env.example .env
```

The local default is:

```text
VITE_API_BASE_URL=http://127.0.0.1:8000/api
```

### 4. Start the backend

Start PostgreSQL and the backend using either the [Docker Compose quick start](../server/README.md#quick-start-with-docker-compose) or the [manual backend setup](../server/README.md#manual-backend-setup). The frontend expects the API to be available before making TODO requests.

### 5. Start the frontend

From `client/`:

```powershell
npm run dev
```

The Vite server listens on `http://127.0.0.1:5173` and uses strict port binding.

### 6. Open the application

Visit <http://127.0.0.1:5173> in a browser. The client communicates with the backend through the configured API base URL.

## Environment variables

| Variable | Purpose | Required | Example |
| --- | --- | --- | --- |
| `VITE_API_BASE_URL` | Base URL for the FastAPI `/api` routes | Yes | `http://127.0.0.1:8000/api` |

Local backend value:

```text
VITE_API_BASE_URL=http://127.0.0.1:8000/api
```

Deployed backend value:

```text
VITE_API_BASE_URL=https://hiring-python-todo.onrender.com/api
```

Vite exposes variables prefixed with `VITE_` to browser code. Never place passwords, tokens, database URLs, or other secrets in frontend environment variables.

The backend must allow the exact frontend origin through its `CORS_ALLOWED_ORIGINS` configuration. A changed local or hosted frontend domain requires a corresponding backend CORS update.

## Available scripts

Run these commands from `client/`:

| Command | Purpose |
| --- | --- |
| `npm run dev` | Start the Vite development server on port 5173. |
| `npm run lint` | Run ESLint without modifying source files. |
| `npm run typecheck` | Run the strict TypeScript project build. |
| `npm run build` | Type-check and create the production bundle in `dist/`. |
| `npm run preview` | Serve the generated `dist/` directory locally. |

## Project structure

```text
client/
├── public/                 # Static favicon, illustration, and icon assets
├── src/
│   ├── api/                # Axios client and typed TODO API functions
│   ├── components/         # Shared Button, Dropdown, and Modal components
│   ├── hooks/              # TanStack Query state and mutation orchestration
│   ├── sections/
│   │   ├── dashboard/      # Dashboard hero content
│   │   └── todos/          # Form, toolbar, tabs, list, item, and edit modal
│   ├── types/              # API and query TypeScript contracts
│   ├── utils/              # Date formatting and user-facing error messages
│   ├── App.tsx             # Application composition
│   ├── main.tsx            # React entry point and providers
│   └── styles.css          # Tailwind entry point and global styles
├── .env.example
├── eslint.config.mjs
├── package.json
├── package-lock.json
├── tsconfig*.json
└── vite.config.ts
```

## Architecture and data flow

The UI is component-based. Presentational components own rendering and user interaction, while `useTodos` owns server-state access, query state, mutation state, cache updates, invalidation, and toast feedback.

```mermaid
flowchart LR
    UI[React components] --> Hook[useTodos]
    Hook --> Query[TanStack Query cache]
    Hook --> API[Typed TODO API functions]
    API --> Client[Axios client]
    Client --> Backend[FastAPI backend]
    Backend --> Query
    Query --> UI
```

### State management

- Query keys include `['todos', todoQuery]`, so search, status, sorting, and pagination state identify separate cached result pages.
- `TodoToolbar` debounces search input and resets pagination to page 1 when the search changes.
- `TodoStatusTabs` manages all/pending/completed filtering and sorting selection, resetting pagination when either changes.
- `TodoListSection` renders totals and previous/next pagination controls.
- `useTodos` preserves previous data during background refetches with TanStack Query placeholder data.
- Successful create, update, completion, and delete mutations invalidate the TODO query family.
- Completion and deletion use optimistic cache updates, restore the previous page on failure, and display toast feedback.

### API and validation layers

- `src/api/client.ts` validates the configured HTTP(S) base URL and creates one Axios client with a 10-second timeout.
- `src/api/todoApi.ts` contains reusable typed functions for all TODO operations and unwraps successful API envelopes.
- `src/types/api.ts` defines the frontend representation of TODOs, pagination metadata, query state, and error envelopes.
- `TodoForm` and `EditTodoModal` validate user input with Yup before submitting it.
- `src/utils/errorMessage.ts` provides consistent user-facing messages for API and unexpected failures.

## API integration

The client sends requests to `VITE_API_BASE_URL`, which should end with `/api`. The API adapter appends resource paths such as `/todos` and `/todos/{id}/done`.

Successful resource requests use the backend's `data` response envelope. The adapter returns the typed `data` value to hooks and components. DELETE requests handle the bodyless HTTP `204 No Content` response without attempting JSON parsing.

Backend error envelopes are normalized into `ApiError` instances containing the status code, error code, custom-error flag, and optional validation fields. Network failures and malformed responses receive stable user-facing fallback messages. The Axios request timeout is 10 seconds.

Queries use TanStack Query's default query behavior. The create mutation explicitly disables retry; other mutations do not define a custom retry policy. Mutations invalidate the TODO query family after successful or settled operations where required by the current flow.

The frontend does not connect directly to PostgreSQL. All data access goes through the FastAPI API, and browser requests require the backend CORS configuration to include the exact frontend origin.

## User experience

- New completion states appear immediately through optimistic cache updates.
- Failed completion and deletion mutations restore the previous cached page.
- Search input waits 300 ms before changing the query.
- Initial loading and background refresh states are visually distinct.
- Empty states adapt to the current search and completion filter.
- Form validation reports invalid title and description values before requests are sent.
- Toasts communicate successful and failed operations.
- View, edit, and delete actions use modal interactions.
- Responsive layouts, hover treatments, transitions, and loading indicators are included where implemented.

The frontend does not provide formal accessibility compliance. Keyboard and screen-reader behavior should be reviewed when making UI changes.

## Code quality and continuous integration

TypeScript uses strict compiler settings, including unused-code checks and exact optional property handling. ESLint uses a standalone flat configuration with TypeScript and explicit React Hooks rules.

The root pre-commit hook runs frontend ESLint and TypeScript checks when staged `client/` files are present. The frontend GitHub Actions job runs independently with:

1. Node.js 22 setup.
2. npm cache keyed by `client/package-lock.json`.
3. `npm ci`.
4. `npm run lint`.
5. `npm run typecheck`.
6. `npm run build`.

The frontend has no automated test framework configured. GitHub Actions provides the authoritative status for remote CI runs.

## Production build

Build from `client/`:

```powershell
npm ci
npm run build
```

Vite writes the static production output to `client/dist/`. `VITE_API_BASE_URL` is read during the build and embedded into the browser bundle. Configure the correct backend URL before building a deployment artifact.

Preview the generated output locally:

```powershell
npm run preview
```

## Cloud deployment

The frontend deployment uses Vercel with this configuration:

- Framework preset: Vite
- Root directory: `client`
- Node.js: 22.x
- Install command: `npm ci`
- Build command: `npm run build`
- Output directory: `dist`
- Environment variable: `VITE_API_BASE_URL`

The deployment flow is:

1. Vercel retrieves the configured Git branch.
2. Vercel installs the locked client dependencies.
3. Vite builds the frontend with the configured API URL.
4. Vercel deploys the generated static assets.
5. The browser communicates over HTTPS with the Render-hosted FastAPI backend.

The backend uses Render and connects to PostgreSQL hosted by Supabase. The frontend never connects directly to Supabase or PostgreSQL.

The current hosting configuration uses the `develop` branch. Treat that as an environment setting rather than a permanent deployment requirement. Deployment gating, if enabled, is controlled by provider configuration outside this repository.

When the frontend domain changes, update the backend CORS origins before testing browser requests.

## Troubleshooting

### The application reports that `VITE_API_BASE_URL` is missing or invalid

Confirm that `client/.env` exists, contains a valid absolute HTTP or HTTPS URL, and includes the `/api` path:

```text
VITE_API_BASE_URL=http://127.0.0.1:8000/api
```

Restart Vite after changing environment variables.

### Requests cannot reach the backend

Confirm that the backend is running, the configured URL includes `/api`, and port 8000 is available. Check the backend's `/health` endpoint and browser network errors.

### The browser reports a CORS error

Confirm that the exact frontend origin, including scheme and port, is present in the backend `CORS_ALLOWED_ORIGINS` value. `localhost` and `127.0.0.1` are different origins.

### Requests use the wrong API path

The environment variable must contain the backend API prefix:

```text
http://127.0.0.1:8000/api
```

The API functions append `/todos` and related resource paths themselves. Do not add `/todos` to `VITE_API_BASE_URL`.

### The hosted backend responds slowly

A free-tier backend may be suspended between requests and require a cold start. Failed read requests can be retried after the backend becomes available. Do not blindly retry a timed-out create or completion-toggle request because the original operation may have reached the backend and succeeded. The client timeout is 10 seconds; check the deployed backend logs if the problem persists.

## Assumptions and limitations

- The frontend requires a reachable FastAPI backend for TODO data and mutations.
- Network connectivity, backend availability, CORS configuration, and the configured API URL are runtime dependencies.
- The application has no authentication or user-specific data isolation. Visitors share the same TODO dataset exposed by the backend.
- Client-side Yup validation improves feedback but does not replace backend validation.
- Optimistic mutations can overlap if users trigger repeated actions quickly; the current flow does not add a separate concurrency lock.
- Failed optimistic mutations roll back the cached page and settled mutations invalidate the TODO query family, but ambiguous network outcomes depend on the subsequent refetch.
- Deleting the last item on a non-first page does not independently navigate to a previous page or fetch a replacement item before query reconciliation.
- The detail modal displays the TODO object already present in the list cache; it does not make a separate detail request.
- Free-tier hosting can introduce cold-start delays, and the client uses a 10-second request timeout.
- Browser visual behavior and hosted-service availability depend on the current browser, network, provider configuration, and runtime data.
