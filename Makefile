.PHONY: up down test lint format benchmark
up:
	docker compose up --build
down:
	docker compose down
test:
	cd backend && python -m pytest -m "not integration"
	cd frontend && npm test
lint:
	cd backend && ruff check . && black --check .
	cd frontend && npm run lint && npm run build
format:
	cd backend && black . && ruff check --fix .
	cd frontend && npm run format
benchmark:
	python benchmarks/benchmark.py
