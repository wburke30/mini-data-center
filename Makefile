.PHONY: dev-up dev-down migrate-supervisor test-supervisor test-node-agent test-all

dev-up:
	docker compose -f docker-compose.dev.yml up --build

dev-down:
	docker compose -f docker-compose.dev.yml down -v

migrate-supervisor:
	cd supervisor && alembic upgrade head

test-supervisor:
	cd supervisor && pytest -q

test-node-agent:
	cd node-agent && pytest -q

test-all: test-supervisor test-node-agent
