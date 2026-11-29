.PHONY: train test lint up down smoke
train:
	python -m modelwatch.model
test:
	python -m pytest --cov=modelwatch
lint:
	ruff check modelwatch tests scripts/smoke.py scripts/browser_demo.py
	node --check modelwatch/static/app.js
up:
	docker compose up --build --wait api
down:
	docker compose down
smoke:
	python scripts/smoke.py
