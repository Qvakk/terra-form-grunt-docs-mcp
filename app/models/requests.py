"""Request models for the MCP server."""
from typing import Optional
from pydantic import BaseModel


class SearchDocsRequest(BaseModel):
    """Request model for searching documentation."""
    query: str
    language: Optional[str] = None


class FetchDocsRequest(BaseModel):
    """Request model for fetching documentation."""
    url: str


class GetVersionRequest(BaseModel):
    """Request model for getting version information."""
    product: str
    version: Optional[str] = None


class GetInstallCommandRequest(BaseModel):
    """Request model for getting install commands."""
    product: str
    version: str
    os: str


class ProviderSearchRequest(BaseModel):
    """Request model for searching Terraform providers."""
    query: str


class MCPRequest(BaseModel):
    """Base request model for MCP tools."""
    tool: str
    input_data: dict