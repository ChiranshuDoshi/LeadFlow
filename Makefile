.PHONY: up down reset test

up:
	docker compose up -d --build
	./scripts/setup_n8n.sh

down:
	docker compose down

reset:
	docker compose down -v

test:
	python -m pytest -q
