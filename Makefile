.PHONY: up down reset test e2e simulate dashboard

up:
	docker compose up -d --build
	./scripts/setup_n8n.sh

down:
	docker compose down

reset:
	docker compose down -v

test:
	python -m pytest -q

e2e:
	python3 scripts/e2e_test.py

simulate:
	python3 scripts/simulate_leads.py --count 300

dashboard:
	python3 scripts/dashboard_preview.py
