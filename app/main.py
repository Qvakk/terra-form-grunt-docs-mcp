"""Main application file for the MCP server."""
from contextlib import asynccontextmanager
from typing import Dict, Any
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, StreamingResponse

from app.config import settings
from app.logging import logger
from app.middleware.auth import AuthMiddleware
from app.middleware.metrics import MetricsMiddleware, metrics
from app.middleware.rate_limit import RateLimitMiddleware
from app.models.requests import (
    SearchDocsRequest,
    FetchDocsRequest,
    GetVersionRequest,
    GetInstallCommandRequest,
    ProviderSearchRequest,
    MCPRequest,
)
from app.models.responses import (
    SearchDocsResponse,
    FetchDocsResponse,
    GetVersionResponse,
    ListVersionsResponse,
    GetInstallCommandResponse,
    MCPResponse,
)
from app.services.github_service import GitHubService
from app.services.docs_service import DocsService
from app.tools.search_docs import SearchDocsTool
from app.tools.fetch_docs import FetchDocsTool
from app.tools.get_versions import GetVersionsTool
from app.tools.install_commands import InstallCommandsTool
from app.tools.terraform_providers import TerraformProvidersTool
from app.tools.terragrunt_guide import TerragruntGuideTool
from app.transport.mcp_protocol import MCPProtocolHandler


# Global service instances
github_service: GitHubService | None = None
docs_service: DocsService | None = None

# Global tool instances
search_docs_tool: SearchDocsTool | None = None
fetch_docs_tool: FetchDocsTool | None = None
get_versions_tool: GetVersionsTool | None = None
install_commands_tool: InstallCommandsTool | None = None
terraform_providers_tool: TerraformProvidersTool | None = None
terragrunt_guide_tool: TerragruntGuideTool | None = None
mcp_protocol_handler: MCPProtocolHandler | None = None


def build_tool_handlers() -> Dict[str, Any]:
    """Map tool names to async handlers (shared by MCP protocol and legacy router)."""

    async def install_command_handler(product: str, version: str, os: str = "linux") -> str:
        return await install_commands_tool.get_install_command(
            product=product, version=version, operating_system=os
        )

    return {
        "search_docs": search_docs_tool.search_docs,
        "fetch_docs": fetch_docs_tool.fetch_docs,
        "get_latest_version": get_versions_tool.get_latest_version,
        "list_versions": get_versions_tool.list_versions,
        "get_install_command": install_command_handler,
        "search_terraform_providers": terraform_providers_tool.search_providers,
        "get_provider_versions": terraform_providers_tool.get_provider_versions,
        "get_provider_docs": terraform_providers_tool.get_provider_docs,
        "list_terragrunt_guides": terragrunt_guide_tool.list_guides,
        "get_terragrunt_guide": terragrunt_guide_tool.get_guide,
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown events."""
    global github_service, docs_service
    global search_docs_tool, fetch_docs_tool, get_versions_tool, install_commands_tool
    global terraform_providers_tool, mcp_protocol_handler, terragrunt_guide_tool

    logger.info("mcp_server_starting")

    # Initialize services
    github_service = GitHubService()
    docs_service = DocsService()

    # Initialize tools
    search_docs_tool = SearchDocsTool(docs_service)
    fetch_docs_tool = FetchDocsTool(docs_service)
    get_versions_tool = GetVersionsTool(github_service)
    install_commands_tool = InstallCommandsTool(github_service)
    terraform_providers_tool = TerraformProvidersTool(github_service)
    terragrunt_guide_tool = TerragruntGuideTool()

    # Initialize MCP protocol handler (JSON-RPC 2.0 over SSE)
    mcp_protocol_handler = MCPProtocolHandler(build_tool_handlers())

    logger.info("mcp_server_started")

    yield

    logger.info("mcp_server_shutting_down")

    # Clean up services
    if github_service:
        await github_service.close()

    if docs_service:
        await docs_service.close()

    logger.info("mcp_server_shut_down")


# Create FastAPI app
app = FastAPI(
    title="Terragrunt/Terraform Docs MCP Server",
    description="MCP server for Terragrunt and Terraform documentation",
    version="0.1.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_CREDENTIALS,
    allow_methods=settings.CORS_METHODS,
    allow_headers=settings.CORS_HEADERS,
)

# Add metrics middleware (before auth so metrics are always collected)
if settings.METRICS_ENABLED:
    app.add_middleware(MetricsMiddleware)

# Add rate limiting middleware
app.add_middleware(RateLimitMiddleware)

# Add auth middleware (after metrics, before routes)
app.add_middleware(AuthMiddleware)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Terragrunt/Terraform Docs MCP Server",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/health/deep")
async def deep_health_check():
    """Deep health check — verifies GitHub API connectivity and vector store."""
    status: dict = {"status": "healthy", "checks": {}}

    # Check GitHub API connectivity
    if github_service is not None:
        try:
            version = await github_service.get_latest_version("terragrunt")
            status["checks"]["github_api"] = {
                "status": "ok",
                "latest_terragrunt": version["version"],
            }
        except Exception as e:
            status["checks"]["github_api"] = {"status": "error", "error": str(e)}
            status["status"] = "degraded"
    else:
        status["checks"]["github_api"] = {"status": "unavailable"}

    # Check vector store
    if docs_service is not None:
        doc_count = docs_service.vector_store.get_document_count()
        status["checks"]["vector_store"] = {
            "status": "ok" if doc_count > 0 else "empty",
            "document_count": doc_count,
        }
    else:
        status["checks"]["vector_store"] = {"status": "unavailable"}

    return status


@app.get("/metrics")
async def get_metrics():
    """Prometheus metrics endpoint."""
    if not settings.METRICS_ENABLED:
        raise HTTPException(status_code=404, detail="Metrics are disabled")
    return PlainTextResponse(content=metrics.generate_prometheus_text())


@app.post("/search-docs", response_model=SearchDocsResponse)
async def search_docs(request: SearchDocsRequest):
    """Search documentation endpoint."""
    try:
        results = await search_docs_tool.search_docs(
            query=request.query,
            language=request.language,
        )

        return SearchDocsResponse(results=results, query=request.query)
    except Exception as e:
        logger.error("search_docs_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/fetch-docs", response_model=FetchDocsResponse)
async def fetch_docs(request: FetchDocsRequest):
    """Fetch documentation endpoint."""
    try:
        content = await fetch_docs_tool.fetch_docs(url=request.url)

        return FetchDocsResponse(content=content, url=request.url)
    except Exception as e:
        logger.error("fetch_docs_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/get-latest-version", response_model=GetVersionResponse)
async def get_latest_version(request: GetVersionRequest):
    """Get latest version endpoint."""
    try:
        # If version is specified, use it directly
        if request.version:
            version_info = {
                "version": request.version,
                "published_at": "N/A",
                "url": "N/A",
            }
        else:
            # Otherwise fetch latest version
            version_info = await get_versions_tool.get_latest_version(product=request.product)

        return GetVersionResponse(version_info=version_info)
    except Exception as e:
        logger.error("get_latest_version_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/list-versions", response_model=ListVersionsResponse)
async def list_versions(request: GetVersionRequest):
    """List versions endpoint."""
    try:
        versions = await get_versions_tool.list_versions(product=request.product)

        return ListVersionsResponse(versions=versions)
    except Exception as e:
        logger.error("list_versions_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/get-install-command", response_model=GetInstallCommandResponse)
async def get_install_command(request: GetInstallCommandRequest):
    """Get install command endpoint."""
    try:
        command = await install_commands_tool.get_install_command(
            product=request.product,
            version=request.version,
            operating_system=request.os,
        )

        return GetInstallCommandResponse(
            command=command,
            product=request.product,
            version=request.version,
            os=request.os,
        )
    except Exception as e:
        logger.error("get_install_command_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/terraform-providers/search")
async def search_terraform_providers(request: ProviderSearchRequest):
    """Search Terraform providers."""
    try:
        results = await terraform_providers_tool.search_providers(query=request.query)
        return {"providers": results, "query": request.query}
    except Exception as e:
        logger.error("search_providers_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/terraform-providers/{provider_name}/versions")
async def get_provider_versions(provider_name: str):
    """Get versions for a specific Terraform provider."""
    try:
        versions = await terraform_providers_tool.get_provider_versions(
            provider_name=provider_name,
        )
        return {"provider": provider_name, "versions": versions}
    except Exception as e:
        logger.error("get_provider_versions_failed", provider=provider_name, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/terraform-providers/{provider_name}/docs")
async def get_provider_docs(provider_name: str, request: GetVersionRequest):
    """Get documentation for a specific Terraform provider version."""
    try:
        docs = await terraform_providers_tool.get_provider_docs(
            provider_name=provider_name,
            version=request.version,
        )
        return {"provider": provider_name, "version": request.version, "docs": docs}
    except Exception as e:
        logger.error("get_provider_docs_failed", provider=provider_name, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/mcp")
async def mcp_endpoint(request: Request):
    """MCP streamable HTTP endpoint — JSON-RPC 2.0, responses streamed as SSE."""
    try:
        body = await request.json()
    except Exception:
        return Response(
            content='{"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"Parse error"}}',
            media_type="application/json",
            status_code=400,
        )

    # JSON-RPC notifications (no id) are acknowledged with 202 and no body
    if body.get("id") is None:
        logger.debug("mcp_notification", method=body.get("method", ""))
        return Response(status_code=202)

    return StreamingResponse(
        mcp_protocol_handler.handle_request(body),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/mcp-tool")
async def mcp_tool(request: MCPRequest):
    """Legacy simple tool router endpoint (custom JSON format)."""
    try:
        result = await route_tool(request.tool, request.input_data)
        return MCPResponse(tool=request.tool, result=result, success=True)
    except ValueError as e:
        logger.warning("mcp_unknown_tool", tool=request.tool, error=str(e))
        return MCPResponse(tool=request.tool, result=None, success=False, error=str(e))
    except Exception as e:
        logger.error("mcp_tool_failed", tool=request.tool, error=str(e))
        return MCPResponse(tool=request.tool, result=None, success=False, error=str(e))


async def route_tool(tool: str, input_data: Dict[str, Any]):
    """
    Route tool requests to appropriate handlers.

    Args:
        tool: Tool name
        input_data: Input data for the tool

    Returns:
        Tool result
    """
    handler = build_tool_handlers().get(tool)
    if handler is None:
        raise ValueError(f"Unknown tool: {tool}")

    return await handler(**input_data)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.API_DEBUG,
        log_level="info",
    )