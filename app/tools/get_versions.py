"""Tool for getting version information."""
from typing import List, Dict
from app.services.github_service import GitHubService
from app.logging import logger


class GetVersionsTool:
    """Tool for getting version information."""

    def __init__(self, github_service: GitHubService):
        self.github_service = github_service

    async def get_latest_version(self, product: str) -> Dict:
        """Get the latest version of a product."""
        logger.info("getting_latest_version", product=product)
        version_info = await self.github_service.get_latest_version(product)
        logger.info("latest_version_retrieved", product=product, version=version_info["version"])
        return version_info

    async def list_versions(self, product: str) -> List[Dict]:
        """List versions of a product."""
        logger.info("listing_versions", product=product)
        versions = await self.github_service.list_versions(product)
        logger.info("versions_listed", product=product, count=len(versions))
        return versions