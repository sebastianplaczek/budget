# Makefile for Budget Tracker

# Variables
PYTHON := python3
PIP := pip
APP := src/main.py

# Install dependencies
install:
	$(PIP) install -r requirements.txt

# Run the application
run:
	$(PYTHON) $(APP)

# Run in development mode
dev:
	uvicorn src.main:app --reload

# Run tests
test:
	pytest tests/

# Create database migrations
migrate:
	alembic revision --autogenerate -m "Auto migration"

# Apply migrations
upgrade:
	alembic upgrade head

# Install development dependencies
install-dev:
	$(PIP) install -r requirements.txt
	$(PIP) install pytest httpx

# Clean build artifacts
clean:
	rm -rf *.egg-info
	find . -type f -name '*.pyc' -delete
	find . -type d -name '__pycache__' -delete

# Help
help:
	@echo "Available commands:"
	@echo "  install     - Install dependencies"
	@echo "  run         - Run the application"
	@echo "  dev         - Run in development mode with auto-reload"
	@echo "  test        - Run tests"
	@echo "  migrate     - Create database migrations"
	@echo "  upgrade     - Apply database migrations"
	@echo "  install-dev - Install development dependencies"
	@echo "  clean       - Clean build artifacts"
	@echo "  help        - Show this help message"

.PHONY: install run dev test migrate upgrade install-dev clean help