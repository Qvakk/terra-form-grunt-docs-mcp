"""MCP Protocol handler — JSON-RPC 2.0 over SSE streaming."""
import json
import asyncio
from typing import AsyncGenerator, Dict, Any, Callable, Awaitable
from app.logging import logger


# ── JSON-RPC 2.0 helpers ──────────────────────────────────────────────

def jsonrpc_response(id: Any, result: Any) -> dict:
    return {"jsonrpc": "2.0", "id": id, "result": result}


def jsonrpc_error(id: Any, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": id, "error": {"code": code, "message": message}}


# ── Tool definitions (MCP tools/list) ──────────────────────────────────

TOOL_DEFINITIONS = [
    {
        "name": "search_docs",
        "description": "Search Terragrunt/Terraform documentation using vector search",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "language": {"type": "string", "description": "Optional language filter"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "fetch_docs",
        "description": "Fetch raw documentation content from a URL",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL to fetch documentation from"},
            },
            "required": ["url"],
        },
    },
    {
        "name": "get_latest_version",
        "description": "Get the latest version of Terragrunt or terraform-docs",
        "inputSchema": {
            "type": "object",
            "properties": {
                "product": {
                    "type": "string",
                    "description": "Product name: terragrunt or terraform-docs",
                },
            },
            "required": ["product"],
        },
    },
    {
        "name": "list_versions",
        "description": "List recent versions of Terragrunt or terraform-docs",
        "inputSchema": {
            "type": "object",
            "properties": {
                "product": {
                    "type": "string",
                    "description": "Product name: terragrunt or terraform-docs",
                },
            },
            "required": ["product"],
        },
    },
    {
        "name": "get_install_command",
        "description": "Generate OS-specific install command for Terragrunt or terraform-docs",
        "inputSchema": {
            "type": "object",
            "properties": {
                "product": {"type": "string", "description": "Product name"},
                "version": {"type": "string", "description": "Version to install"},
                "os": {
                    "type": "string",
                    "description": "Operating system: linux, darwin, or windows",
                },
            },
            "required": ["product", "version", "os"],
        },
    },
    {
        "name": "search_terraform_providers",
        "description": "Search Terraform Registry for providers by name",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Provider name to search for"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_provider_versions",
        "description": "Get available versions for a Terraform provider",
        "inputSchema": {
            "type": "object",
            "properties": {
                "provider_name": {
                    "type": "string",
                    "description": "Full provider name, e.g. hashicorp/aws",
                },
            },
            "required": ["provider_name"],
        },
    },
    {
        "name": "get_provider_docs",
        "description": "Get documentation (resources, data sources, guides) for a Terraform provider version",
        "inputSchema": {
            "type": "object",
            "properties": {
                "provider_name": {
                    "type": "string",
                    "description": "Full provider name, e.g. hashicorp/aws",
                },
                "version": {
                    "type": "string",
                    "description": "Provider version (defaults to latest)",
                },
            },
            "required": ["provider_name"],
        },
    },
    {
        "name": "list_terragrunt_guides",
        "description": "List all available Terragrunt/Terraform how-to guide topics (quick-start, units, stacks, CLI, HCL, caching, etc.)",
        "inputSchema": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "get_terragrunt_guide",
        "description": "Fetch a specific Terragrunt/Terraform how-to guide by topic (e.g., 'units', 'stacks', 'cli', 'install', 'hcl', 'caching', 'filter', 'catalog', 'migrate', 'terraform-docs-intro')",
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "Guide topic key. Use list_terragrunt_guides to see all available topics.",
                },
            },
            "required": ["topic"],
        },
    },
]


# ── SSE stream helpers ─────────────────────────────────────────────────

async def sse_event(event: str, data: dict) -> str:
    """Format a single SSE event."""
    payload = json.dumps(data, default=str)
    return f"event: {event}\ndata: {payload}\n\n"


async def sse_stream(events: AsyncGenerator[tuple[str, dict], None]) -> AsyncGenerator[str, None]:
    """Yield SSE-formatted events from a generator of (event_type, data) tuples."""
    async for event_type, data in events:
        yield await sse_event(event_type, data)


# ── MCP request handler ────────────────────────────────────────────────

class MCPProtocolHandler:
    """Handles JSON-RPC 2.0 MCP requests and produces SSE stream responses."""

    def __init__(self, tool_handlers: Dict[str, Callable[..., Awaitable[Any]]]):
        self.tool_handlers = tool_handlers

    async def handle_request(self, body: dict) -> AsyncGenerator[str, None]:
        """Process a JSON-RPC 2.0 request and yield SSE events."""
        method = body.get("method", "")
        request_id = body.get("id")
        params = body.get("params", {})

        logger.info("mcp_request", method=method, id=request_id)

        try:
            if method == "initialize":
                result = await self._handle_initialize(params)
                yield await sse_event("message", jsonrpc_response(request_id, result))

            elif method == "notifications/initialized":
                # No response needed for notifications
                pass

            elif method == "tools/list":
                result = {"tools": TOOL_DEFINITIONS}
                yield await sse_event("message", jsonrpc_response(request_id, result))

            elif method == "tools/call":
                tool_name = params.get("name", "")
                arguments = params.get("arguments", {})
                result = await self._call_tool(tool_name, arguments)
                yield await sse_event("message", jsonrpc_response(request_id, result))

            elif method == "ping":
                yield await sse_event("message", jsonrpc_response(request_id, {}))

            else:
                yield await sse_event(
                    "message",
                    jsonrpc_error(request_id, -32601, f"Method not found: {method}"),
                )

        except Exception as e:
            logger.error("mcp_handler_error", method=method, error=str(e))
            yield await sse_event(
                "message",
                jsonrpc_error(request_id, -32603, str(e)),
            )

    async def _handle_initialize(self, params: dict) -> dict:
        """Handle the initialize request — return server capabilities."""
        requested = params.get("protocolVersion", "2024-11-05")
        protocol_version = requested if requested in ("2024-11-05", "2025-03-26") else "2024-11-05"
        return {
            "protocolVersion": protocol_version,
            "capabilities": {
                "tools": {},
            },
            "serverInfo": {
                "name": "terragrunt-docs-mcp",
                "version": "0.1.0",
            },
        }

    async def _call_tool(self, tool_name: str, arguments: dict) -> dict:
        """Call a tool by name with the given arguments."""
        handler = self.tool_handlers.get(tool_name)
        if handler is None:
            raise ValueError(f"Unknown tool: {tool_name}")

        # Map argument names to handler parameter names
        result = await handler(**arguments)

        # Wrap result for MCP content format
        content_text = json.dumps(result, default=str, indent=2)
        return {
            "content": [{"type": "text", "text": content_text}],
        }
