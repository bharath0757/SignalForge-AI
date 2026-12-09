.PHONY: test check evaluate api
test:
	uv run pytest --cov --cov-fail-under=95
check:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy backend/app
	uv run bandit -r backend/app -q
evaluate:
	uv run python scripts/manage.py evaluate
api:
	uv run uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
