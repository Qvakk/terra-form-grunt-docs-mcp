"""Tool for fetching documentation."""
from app.services.docs_service import DocsService
from app.logging import logger


class FetchDocsTool:
    """Tool for fetching documentation."""

    def __init__(self, docs_service: DocsService):
        self.docs_service = docs_service

    async def fetch_docs(self, url: str) -> str:
        """Fetch documentation content from URL."""
        logger.info("fetching_docs", url=url)
        content = await self.docs_service.fetch_documentation(url)
        logger.info("fetch_docs_complete", url=url, content_length=len(content))
        return content