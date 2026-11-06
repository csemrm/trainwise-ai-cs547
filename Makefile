PY := .venv/bin/python
.DEFAULT_GOAL := help

help: ## list targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "} {printf "  %-12s %s\n", $$1, $$2}'

venv: ## create the virtualenv and install dependencies
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.txt -r requirements-dev.txt

lint: ## ruff checks
	.venv/bin/ruff check .

test: ## run the test suite (needs PostgreSQL: make up)
	$(PY) -m pytest -q

up: ## start PostgreSQL and the UI (Docker)
	docker compose up -d postgres app

down: ## stop the stack (keeps data)
	docker compose down

ingest: ## load documents into PostgreSQL and embed them into ChromaDB
	$(PY) -m ingestion.load
	$(PY) -m ingestion.index

eval: ## run the 15-question development evaluation (a few cents)
	$(PY) -m evaluation.run

heldout: ## run the 10-question held-out evaluation
	$(PY) -m evaluation.run --questions evaluation/heldout_questions.json --out evaluation/results/heldout-$(shell date +%Y%m%d-%H%M%S)

app: ## run the Streamlit UI locally
	$(PY) -m streamlit run app/streamlit_app.py

.PHONY: help venv lint test up down ingest eval heldout app
