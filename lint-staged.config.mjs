export default {
  "server/**/*.py": [
    'uv run --directory server --locked ruff check --select I --fix --force-exclude --extend-exclude "app/db/migrations/versions/**"',
    'uv run --directory server --locked ruff format --force-exclude --extend-exclude "app/db/migrations/versions/**"',
    "uv run --directory server --locked ruff check",
  ],
};
