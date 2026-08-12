.PHONY: install lint test migrate web bot up down

install:
	pip install -e ".[dev]"
lint:
	ruff check .
test:
	pytest
migrate:
	alembic upgrade head
web:
	uvicorn app.web.main:app --reload
bot:
	python -m app.bot.main
up:
	docker compose up --build
down:
	docker compose down

