"""Tool for searching documentation."""
from typing import List, Dict, Optional
from app.services.docs_service import DocsService
from app.logging import logger


class SearchDocsTool:
    """Tool for searching documentation."""

    def __init__(self, docs_service: DocsService):
        self.docs_service = docs_service

    async def search_docs(self, query: str, language: Optional[str] = None) -> List[Dict]:
        """Search documentation using vector database."""
        logger.info("searching_docs", query=query)
        results = self.docs_service.search_documentation(query, language)
        logger.info("search_docs_complete", query=query, result_count=len(results))
        return results