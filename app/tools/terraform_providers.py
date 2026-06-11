"""Tool for searching Terraform providers and fetching their documentation."""
from typing import List, Dict, Any, Optional
import httpx
from cachetools import TTLCache
from app.config import settings
from app.logging import logger


class TerraformProvidersTool:
    """Tool for discovering Terraform providers, versions, and documentation."""

    REGISTRY_BASE = "https://registry.terraform.io/v1"

    def __init__(self, github_service=None):
        """Initialize the Terraform providers tool."""
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0),
            headers={"User-Agent": "terragrunt-docs-mcp/0.1.0"},
        )
        self.github_service = github_service
        self.provider_cache = TTLCache(maxsize=500, ttl=settings.VERSION_CACHE_TTL)
        self.docs_cache = TTLCache(maxsize=500, ttl=settings.DOCS_CACHE_TTL)

    async def search_providers(self, query: str) -> List[Dict[str, Any]]:
        """
        Search for Terraform providers by name.

        Uses the Terraform Registry API to find providers matching the query.

        Args:
            query: Search query (e.g., "aws", "azure", "kubernetes")

        Returns:
            List of matching providers with metadata
        """
        cache_key = f"provider_search_{query}"
        if cache_key in self.provider_cache:
            logger.debug("cache_hit", key=cache_key)
            return self.provider_cache[cache_key]

        url = f"{self.REGISTRY_BASE}/providers"
        params = {
            "q": query,
            "limit": 20,
        }

        try:
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            providers = []
            for item in data.get("providers", []):
                providers.append({
                    "id": item.get("id"),
                    "namespace": item.get("namespace"),
                    "name": item.get("name"),
                    "full_name": f"{item.get('namespace')}/{item.get('name')}",
                    "source": item.get("source"),
                    "description": item.get("description", ""),
                    "verified": item.get("verified", False),
                    "tier": item.get("tier", "community"),
                    "downloads": item.get("downloads", 0),
                    "published_at": item.get("published_at", ""),
                    "updated_at": item.get("updated_at", ""),
                })

            self.provider_cache[cache_key] = providers
            logger.info("searched_providers", query=query, count=len(providers))
            return providers

        except Exception as e:
            logger.error("search_providers_failed", query=query, error=str(e))
            raise

    async def get_provider_versions(self, provider_name: str) -> List[Dict[str, Any]]:
        """
        Get available versions for a Terraform provider.

        Args:
            provider_name: Full provider name (e.g., "hashicorp/aws")

        Returns:
            List of versions with metadata
        """
        cache_key = f"provider_versions_{provider_name}"
        if cache_key in self.provider_cache:
            logger.debug("cache_hit", key=cache_key)
            return self.provider_cache[cache_key]

        # Normalize provider name
        if "/" not in provider_name:
            provider_name = f"hashicorp/{provider_name}"

        url = f"{self.REGISTRY_BASE}/providers/{provider_name}/versions"

        try:
            response = await self.client.get(url)
            response.raise_for_status()
            data = response.json()

            versions = []
            for item in data.get("versions", []):
                versions.append({
                    "version": item.get("version"),
                    "protocols": item.get("protocols", []),
                    "platforms": [p.get("os") + "/" + p.get("arch") for p in item.get("platforms", [])],
                    "published_at": item.get("published_at", ""),
                })

            self.provider_cache[cache_key] = versions
            logger.info("fetched_provider_versions", provider=provider_name, count=len(versions))
            return versions

        except Exception as e:
            logger.error("get_provider_versions_failed", provider=provider_name, error=str(e))
            raise

    async def get_provider_docs(
        self, provider_name: str, version: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get documentation for a specific Terraform provider version.

        Fetches the provider's documentation including resources, data sources,
        and guides from the Terraform Registry.

        Args:
            provider_name: Full provider name (e.g., "hashicorp/aws")
            version: Specific version (defaults to latest)

        Returns:
            Documentation data including resources and data sources
        """
        # Normalize provider name
        if "/" not in provider_name:
            provider_name = f"hashicorp/{provider_name}"

        # If no version specified, get latest
        if not version:
            versions = await self.get_provider_versions(provider_name)
            if versions:
                version = versions[0]["version"]
            else:
                version = "latest"

        cache_key = f"provider_docs_{provider_name}_{version}"
        if cache_key in self.docs_cache:
            logger.debug("cache_hit", key=cache_key)
            return self.docs_cache[cache_key]

        # Fetch provider documentation from the Registry
        url = f"{self.REGISTRY_BASE}/providers/{provider_name}/{version}"

        try:
            response = await self.client.get(url)
            response.raise_for_status()
            data = response.json()

            # Extract documentation sections
            docs = {
                "provider": provider_name,
                "version": version,
                "description": data.get("description", ""),
                "source_url": data.get("source", ""),
                "resources": [],
                "data_sources": [],
                "guides": [],
            }

            # Fetch detailed docs for resources and data sources
            docs_url = f"{self.REGISTRY_BASE}/providers/{provider_name}/{version}/docs"
            try:
                docs_response = await self.client.get(docs_url)
                docs_response.raise_for_status()
                docs_data = docs_response.json()

                for resource in docs_data.get("resources", []):
                    docs["resources"].append({
                        "name": resource.get("name"),
                        "description": resource.get("description", ""),
                        "category": resource.get("category", ""),
                    })

                for ds in docs_data.get("data_sources", []):
                    docs["data_sources"].append({
                        "name": ds.get("name"),
                        "description": ds.get("description", ""),
                        "category": ds.get("category", ""),
                    })

                for guide in docs_data.get("guides", []):
                    docs["guides"].append({
                        "title": guide.get("title"),
                        "description": guide.get("description", ""),
                        "slug": guide.get("slug"),
                    })

            except Exception as e:
                logger.warning("provider_docs_detail_failed", provider=provider_name, error=str(e))

            # Also try to get changelog from GitHub if available
            if data.get("source") and "github.com" in data.get("source", ""):
                docs["changelog_url"] = data["source"].rstrip("/") + "/releases"

            self.docs_cache[cache_key] = docs
            logger.info(
                "fetched_provider_docs",
                provider=provider_name,
                version=version,
                resources=len(docs["resources"]),
                data_sources=len(docs["data_sources"]),
            )
            return docs

        except Exception as e:
            logger.error("get_provider_docs_failed", provider=provider_name, version=version, error=str(e))
            raise

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
