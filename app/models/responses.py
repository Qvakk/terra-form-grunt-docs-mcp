"""Response models for the MCP server."""
from typing import List, Optional, Any, Dict
from pydantic import BaseModel


class SearchDocsResponse(BaseModel):
    """Response model for documentation search."""
    results: List[Dict[str, Any]]
    query: str


class FetchDocsResponse(BaseModel):
    """Response model for documentation fetch."""
    content: str
    url: str


class VersionInfo(BaseModel):
    """Version information model."""
    version: str
    published_at: str
    url: str


class GetVersionResponse(BaseModel):
    """Response model for version information."""
    version_info: VersionInfo


class ListVersionsResponse(BaseModel):
    """Response model for listing versions."""
    versions: List[VersionInfo]


class GetInstallCommandResponse(BaseModel):
    """Response model for install commands."""
    command: str
    product: str
    version: str
    os: str


class MCPResponse(BaseModel):
    """Base response model for MCP tools."""
    tool: str
    result: Any
    success: bool
    error: Optional[str] = None