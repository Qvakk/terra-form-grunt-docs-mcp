"""Tool for fetching Terragrunt how-to guides and learning docs."""
import httpx
from typing import Dict, Any, Optional
from cachetools import TTLCache
from app.config import settings
from app.logging import logger


# Map of guide topics to their raw GitHub URLs
TERRAGRUNT_GUIDES: Dict[str, Dict[str, str]] = {
    "quick-start": {
        "title": "Quick Start",
        "url": "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/01-getting-started/01-quick-start.mdx",
    },
    "overview": {
        "title": "Overview",
        "url": "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/01-getting-started/02-overview.mdx",
    },
    "install": {
        "title": "Install Terragrunt",
        "url": "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/01-getting-started/03-install.mdx",
    },
    "terminology": {
        "title": "Terminology",
        "url": "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/01-getting-started/04-terminology.md",
    },
    "units": {
        "title": "Units",
        "url": "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/03-features/01-units/index.mdx",
    },
    "stacks": {
        "title": "Stacks",
        "url": "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/03-features/02-stacks/index.mdx",
    },
    "catalog": {
        "title": "Catalog (SCIA)",
        "url": "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/03-features/06-catalog/index.mdx",
    },
    "caching": {
        "title": "Caching",
        "url": "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/03-features/07-caching/index.mdx",
    },
    "filter": {
        "title": "Filter",
        "url": "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/03-features/08-filter/index.mdx",
    },
    "hcl": {
        "title": "HCL Reference",
        "url": "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/04-reference/01-hcl/01-overview.mdx",
    },
    "cli": {
        "title": "CLI Reference",
        "url": "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/04-reference/02-cli/01-overview.mdx",
    },
    "strict-controls": {
        "title": "Strict Controls",
        "url": "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/04-reference/03-strict-controls.md",
    },
    "experiments": {
        "title": "Experiments",
        "url": "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/04-reference/04-experiments.md",
    },
    "logging": {
        "title": "Logging",
        "url": "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/04-reference/07-logging.mdx",
    },
    "cache": {
        "title": "Terragrunt Cache",
        "url": "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/04-reference/08-terragrunt-cache.md",
    },
    "migrate": {
        "title": "Migration Guide",
        "url": "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/08-migrate.mdx",
    },
    "terraform-docs-intro": {
        "title": "terraform-docs Introduction",
        "url": "https://raw.githubusercontent.com/terraform-docs/terraform-docs/master/docs/user-guide/introduction.md",
    },
    "terraform-docs-install": {
        "title": "terraform-docs Installation",
        "url": "https://raw.githubusercontent.com/terraform-docs/terraform-docs/master/docs/user-guide/installation.md",
    },
    "terraform-docs-config": {
        "title": "terraform-docs Configuration",
        "url": "https://raw.githubusercontent.com/terraform-docs/terraform-docs/master/docs/user-guide/configuration.md",
    },
}


class TerragruntGuideTool:
    """Tool for fetching Terragrunt/Terraform how-to guides and learning docs."""

    def __init__(self):
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0),
            headers={"User-Agent": "terragrunt-docs-mcp/0.1.0"},
        )
        self.guide_cache = TTLCache(maxsize=200, ttl=settings.DOCS_CACHE_TTL)

    async def list_guides(self) -> list[Dict[str, str]]:
        """List all available Terragrunt/Terraform guide topics."""
        return [
            {"topic": key, "title": val["title"]}
            for key, val in TERRAGRUNT_GUIDES.items()
        ]

    async def get_guide(self, topic: str) -> Dict[str, Any]:
        """
        Fetch a specific Terragrunt/Terraform how-to guide by topic.

        Args:
            topic: Guide topic key (e.g., 'units', 'stacks', 'cli', 'install')

        Returns:
            Guide content with metadata
        """
        cache_key = f"guide_{topic}"
        if cache_key in self.guide_cache:
            logger.debug("cache_hit", key=cache_key)
            return self.guide_cache[cache_key]

        guide = TERRAGRUNT_GUIDES.get(topic)
        if not guide:
            # Try fuzzy match
            matches = [
                k for k in TERRAGRUNT_GUIDES if topic.lower() in k.lower()
            ]
            if matches:
                guide = TERRAGRUNT_GUIDES[matches[0]]
                topic = matches[0]
            else:
                available = ", ".join(TERRAGRUNT_GUIDES.keys())
                raise ValueError(
                    f"Unknown guide topic: '{topic}'. Available topics: {available}"
                )

        try:
            response = await self.client.get(guide["url"])
            response.raise_for_status()

            result = {
                "topic": topic,
                "title": guide["title"],
                "url": guide["url"],
                "content": response.text,
            }

            self.guide_cache[cache_key] = result
            logger.info("fetched_guide", topic=topic, title=guide["title"])
            return result

        except Exception as e:
            logger.error("fetch_guide_failed", topic=topic, error=str(e))
            raise

    async def close(self):
        await self.client.aclose()
