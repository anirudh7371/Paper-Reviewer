# Makefile for Research Paper Reviewer

.PHONY: help install run ui-run ui-open test lint format docker-build docker-run clean

help: ## Show this help message
	@echo "Usage: make [target]"
	@echo ""
	@echo "Available targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-20s %s\n", $$1, $$2}'

install: ## Install dependencies using Poetry
	poetry install

install-dev: ## Install with development dependencies
	poetry install --with dev

run: ## Run the application locally
	poetry run uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

ui-run: ## Serve the simple web UI on port 5500
	python3 -m http.server 5500 --directory ui

ui-open: ## Open the UI in your default browser
	open http://localhost:5500

test: ## Run tests
	poetry run pytest -v

test-cov: ## Run tests with coverage
	poetry run pytest --cov=src --cov-report=html --cov-report=term

lint: ## Run linters
	poetry run flake8 src/ tests/
	poetry run mypy src/

format: ## Format code with black
	poetry run black src/ tests/

format-check: ## Check code formatting
	poetry run black --check src/ tests/

docker-build: ## Build Docker image
	docker build -t paper-reviewer:latest .

docker-run: ## Run Docker container
	docker-compose up

docker-stop: ## Stop Docker container
	docker-compose down

docker-clean: ## Remove Docker containers and images
	docker-compose down -v
	docker rmi paper-reviewer:latest

clean: ## Clean temporary files
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	rm -rf htmlcov/
	rm -rf .coverage
	rm -rf dist/
	rm -rf build/

setup: ## Initial setup (copy env file)
	cp .env.example .env
	@echo "Please edit .env and add your GOOGLE_API_KEY"

deps-export: ## Export requirements.txt from Poetry
	poetry export -f requirements.txt --output requirements.txt --without-hashes
