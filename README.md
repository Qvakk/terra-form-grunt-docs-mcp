# Terragrunt/Terraform Docs MCP Server

A secure MCP server for Terragrunt and Terraform documentation. Built with Python 3.14 and FastAPI.

Provides AI agents and developers with Infrastructure as Code tools:
- Terraform provider discovery and documentation
- Version management for IAC tools
- Cross-platform installation commands
- Best practices and how-to guides

## Key Features

- Terraform Registry integration
- Version discovery via GitHub Releases
- Platform-specific install commands
- Vector search through documentation
- Docker containerized deployment
- Prometheus metrics and health checks

## MCP Tools

| Tool | Description |
|------|-------------|
| `search_docs` | Semantic vector search across documentation |
| `fetch_docs` | Fetch documentation from URLs |
| `get_latest_version` | Get latest Terragrunt/terraform-docs version |
| `list_versions` | List recent versions |
| `get_install_command` | Generate OS-specific install command |
| `search_terraform_providers` | Search Terraform Registry for providers |
| `get_provider_versions` | Get provider versions |
| `get_provider_docs` | Get provider documentation |
| `list_terragrunt_guides` | List Terragrunt/Terraform guides |
| `get_terragrunt_guide` | Fetch a specific guide |

## Quick Start

### Docker (Recommended)

```bash
docker build -t terragrunt-docs-mcp .
docker run -d --name terragrunt-docs-mcp -p 8012:8000 terragrunt-docs-mcp
```

Then ingest documentation into the vector store:

```bash
docker exec terragrunt-docs-mcp python scripts/ingest_docs.py
docker restart terragrunt-docs-mcp
```

### Docker Compose

```bash
docker-compose up --build
```

### Python

```bash
pip install -r requirements.txt
python scripts/ingest_docs.py
python -m app.main
```

## API Endpoints

### Core

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Server info |
| `GET` | `/health` | Liveness check |
| `GET` | `/health/deep` | Deep health (GitHub API + vector store) |
| `GET` | `/metrics` | Prometheus metrics |
| `GET` | `/docs` | Swagger UI |

### MCP Protocol

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/mcp` | JSON-RPC 2.0 over SSE (MCP streamable HTTP) |
| `POST` | `/mcp-tool` | Legacy custom JSON tool router |

### Legacy REST Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/search-docs` | Search documentation |
| `POST` | `/fetch-docs` | Fetch documentation from URL |
| `POST` | `/get-latest-version` | Get latest version |
| `POST` | `/list-versions` | List versions |
| `POST` | `/get-install-command` | Generate install command |
| `POST` | `/terraform-providers/search` | Search providers |
| `POST` | `/terraform-providers/{name}/versions` | Get provider versions |
| `POST` | `/terraform-providers/{name}/docs` | Get provider docs |

## Environment Variables

Copy `.env.example` to `.env` and configure:

```bash
# GitHub token for API access (optional, increases rate limits)
GITHUB_TOKEN=

# API settings
API_HOST=0.0.0.0
API_PORT=8000
API_DEBUG=False

# Auth settings (disabled by default for local dev)
AUTH_ENABLED=False
API_KEY=your-secret-api-key-here
API_KEY_HEADER=Authorization
API_KEY_SCHEME=Bearer

# Metrics
METRICS_ENABLED=True

# Vector store
VECTOR_DIMENSION=768
VECTOR_STORE_PATH=data/embeddings

# Cache TTLs (seconds)
VERSION_CACHE_TTL=3600
DOCS_CACHE_TTL=86400
```

## VS Code Integration

Add to `mcp.json`:

```json
"terragrunt-docs-mcp": {
  "type": "http",
  "url": "http://localhost:8012/mcp",
  "description": "Terragrunt/Terraform Docs MCP - search docs, versions, install commands, providers, guides"
}
```

## Security

- Bearer token or API key authentication (configurable, off by default)
- URL allowlist for documentation fetching (GitHub and Terraform Registry only)
- Non-root user in Docker container
- Hardened base image with security patches applied at build time
- Input validation via Pydantic models