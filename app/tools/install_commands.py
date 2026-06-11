"""Tool for generating install commands."""
from app.services.github_service import GitHubService
from app.logging import logger


class InstallCommandsTool:
    """Tool for generating install commands."""

    def __init__(self, github_service: GitHubService):
        self.github_service = github_service

    async def get_install_command(self, product: str, version: str, operating_system: str) -> str:
        """Generate install command for a product."""
        logger.info("generating_install_command", product=product, version=version, os=operating_system)
        command = await self.github_service.get_install_command(product, version, operating_system)
        logger.info("install_command_generated", product=product, version=version, os=operating_system)
        return command