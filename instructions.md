
#  MCP Server Build Instructions (Python 3.14)

##  Goal

Build a **secure, modern MCP (Model Context Protocol) server** using:

- ✅ Python 3.14
- ✅ FastAPI with HTTP streaming
- ✅ Clean, human-readable naming
- ✅ Async-first architecture
- ✅ Secure execution model

This MCP server must support:

1. Documentation retrieval (Terragrunt / Terraform )
https://github.com/terraform-docs/terraform-docs and https://github.com/gruntwork-io/terragrunt/tree/main/docs
2. Version discovery (latest + specific versions)
3. Install command generation
4. GitHub release integration
5. Vector search for docs
6. Safe, structured responses

---
mcp_server/
│
├── app/
│   ├── main.py
│   ├── config.py
│   ├── logging.py
│   │
│   ├── tools/
│   │   ├── search_docs.py
│   │   ├── fetch_docs.py
│   │   ├── get_versions.py
│   │   ├── install_commands.py
│   │
│   ├── services/
│   │   ├── github_service.py
│   │   ├── docs_service.py
│   │   ├── vector_store.py
│   │
│   ├── transport/
│   │   ├── http_streaming.py
│   │
│   └── models/
│       ├── requests.py
│       ├── responses.py
│
├── data/
│   ├── docs/
│   ├── embeddings/
│
├── scripts/
│   ├── ingest_docs.py
│
├── pyproject.toml
└── README.md

---

# ⚙️ Requirements

## Python
- Python **3.14**
- Fully async (`async/await`)
- Strict typing

- use latest versions of packages.
- use good naming so developer understand



 MCP Tools
1. search_docs
Pythonasync def search_docs(query: str, language: str | None = None) -> list:Show more lines

Query vector database
Return top relevant chunks


2. fetch_docs
Pythonasync def fetch_docs(url: str) -> str:Show more lines

Validate URL
Fetch content using httpx
Extract readable content


3. get_latest_version
Pythonasync def get_latest_version(product: str) -> dict:Show more lines
Implementation
Pythonurl = f"https://api.github.com/repos/{repo}/releases/latest"Show more lines
Output
JSON{  "version": "v1.0.0",  "published_at": "...",  "url": "..."}Show more lines

4. list_versions
Pythonasync def list_versions(product: str) -> list:Show more lines

Return latest versions (top 10)


5. get_install_command
Pythonasync def get_install_command(product: str, version: str, os: str) -> str:Show more lines
Example output
Shellwget https://github.com/gruntwork-io/terragrunt/releases/download/v1.0.0/terragrunt_linux_amd64chmod +x terragruntsudo mv terragrunt /usr/local/bin/Show more lines

 Documentation Ingestion
Source
Use GitHub docs repo:

Terragrunt docs repo ✅


Ingestion Script
Pythondef ingest_markdown_files(path: str):    for file in markdown_files:        content = extract_sections(file)        chunks = split_by_headers(content)        store_in_vector_db(chunks)Show more lines

Chunking Rules

Split by ## headers
Include code blocks
Max ~800 tokens

 Version Handling




InputActionlatestfetch from GitHub APIv1.0.0use directlyemptydefault to latest

🔄 Caching
Pythoncache = {    "key": {        "value": ...,        "expires": datetime    }}Show more lines
TTL

Versions: 1 hour
Docs: 24 hours


🔧 MCP Router
Pythonasync def route_tool(tool: str, input_data: dict):    if tool == "search_docs":        return await search_docs(**input_data)    if tool == "get_latest_version":        return await get_latest_version(**input_data)    if tool == "get_install_command":        return await get_install_command(**input_data)    raise ValueError("Unknown tool")Show more lines

🧠 Code Quality Rules
✅ Use clear names:

get_latest_version
fetch_terragrunt_docs

✅ Avoid:

abbreviations
overly complex functions

✅ Always:

split logic into small functions
use clear responsibilities


🚀 Optional Enhancements

Hybrid search (vector + keyword)
Semantic reranking
Package-specific fetch tools
Project context ingestion


Server must:
Shelluvicorn app.main:app --reloadShow more lines

async execution
HTTP streaming
structured JSON responses



secure
readable
maintainable


🧠 Final Summary
Build an MCP server that:

Uses docs from GitHub (structured)
Fetches versions from GitHub API
Generates install commands safely
Streams results over HTTP
Uses modern Python 3.14 patterns


containerized for docker and ready for apim and appgw with auth web-token with rbac control

Add a short readme to get people going