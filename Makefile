# Makefile for Terragrunt/Terraform Docs MCP Server

.PHONY: install run test docker-build docker-run docker-compose-up docker-compose-down clean

# Install dependencies
install:
	pip install -r requirements.txt

# Run the server
run:
	python -m app.main

# Run with uvicorn for development
dev:
	uvicorn app.main:app --reload

# Run tests
test:
	python test_server.py

# Build Docker image
docker-build:
	docker build -t terragrunt-docs-mcp .

# Run Docker container
docker-run:
	docker run -p 8000:8000 terragrunt-docs-mcp

# Start with Docker Compose
docker-compose-up:
	docker-compose up --build

# Stop Docker Compose
docker-compose-down:
	docker-compose down

# Clean up
clean:
	rm -rf data/embeddings/*
	rm -rf data/docs/*
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete

# Ingest documentation
ingest:
	python scripts/ingest_docs.py

# Show help
help:
	@echo "Available targets:"
	@echo "  install             Install dependencies"
	@echo "  run                 Run the server"
	@echo "  dev                 Run with uvicorn for development"
	@echo "  test                Run tests"
	@echo "  docker-build        Build Docker image"
	@echo "  docker-run          Run Docker container"
	@echo "  docker-compose-up   Start with Docker Compose"
	@echo "  docker-compose-down Stop Docker Compose"
	@echo "  clean               Clean up"
	@echo "  ingest              Ingest documentation"
	@echo "  help                Show this help"