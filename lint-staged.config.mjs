export default {
  "server/**/*.py": [
    "uv run --directory server --locked ruff check --select I --fix",
    "uv run --directory server --locked ruff format",
    "uv run --directory server --locked ruff check",
  ],
};
