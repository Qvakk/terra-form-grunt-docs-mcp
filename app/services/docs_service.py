"""Documentation service for fetching and processing documentation."""
import httpx
import re
from typing import Dict, List, Optional, Any
from cachetools import TTLCache
from app.config import settings
from app.logging import logger
from app.services.vector_store import VectorStore


class DocsService:
    """Service for fetching and processing documentation."""

    def __init__(self):
        """Initialize the documentation service."""
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0),
            headers={"User-Agent": "terragrunt-docs-mcp/0.1.0"},
        )
        self.vector_store = VectorStore()
        self.docs_cache = TTLCache(maxsize=1000, ttl=settings.DOCS_CACHE_TTL)

    async def fetch_documentation(self, url: str) -> str:
        """
        Fetch documentation content from a URL.

        Args:
            url: URL to fetch documentation from

        Returns:
            Documentation content as string
        """
        if url in self.docs_cache:
            logger.debug(f"Cache hit for documentation URL: {url}")
            return self.docs_cache[url]

        try:
            # Validate URL
            if not self._is_valid_url(url):
                raise ValueError(f"Invalid or disallowed URL: {url}")

            response = await self.client.get(url)
            response.raise_for_status()

            # Extract readable content based on content type
            content_type = response.headers.get("content-type", "")
            if "html" in content_type:
                content = self._extract_html_content(response.text)
            else:
                # Raw markdown or plain text — use as-is
                content = response.text

            # Cache the result
            self.docs_cache[url] = content
            logger.info("fetched_documentation", url=url, content_length=len(content))

            return content
        except httpx.HTTPStatusError as e:
            logger.error("http_error_fetching_docs", url=url, status_code=e.response.status_code)
            raise
        except Exception as e:
            logger.error("error_fetching_docs", url=url, error=str(e))
            raise

    def _is_valid_url(self, url: str) -> bool:
        """Check if URL is valid and safe to fetch."""
        if not url.startswith(("http://", "https://")):
            return False

        # Allow only specific domains for security
        allowed_domains = [
            "github.com",
            "raw.githubusercontent.com",
            "terraform-docs.github.io",
        ]

        for domain in allowed_domains:
            if domain in url:
                return True

        return False

    def _extract_html_content(self, html: str) -> str:
        """
        Extract readable content from HTML using BeautifulSoup.

        Args:
            html: HTML content

        Returns:
            Extracted text content
        """
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html, "html.parser")

        # Remove script and style elements
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        # Get text content
        text = soup.get_text()

        # Clean up whitespace
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = " ".join(chunk for chunk in chunks if chunk)

        return text

    def split_document_by_headers(self, content: str) -> List[Dict[str, Any]]:
        """
        Split document content by ## headers.

        Args:
            content: Document content (markdown)

        Returns:
            List of document chunks with metadata
        """
        # Split by ## headers (as specified in instructions)
        sections = re.split(r"\n##\s+", content)

        chunks = []
        for i, section in enumerate(sections):
            if not section.strip():
                continue

            # Extract title (first line) and content (rest)
            lines = section.strip().split("\n")
            title = lines[0].strip() if lines else ""
            body = "\n".join(lines[1:]) if len(lines) > 1 else ""

            # Skip if content is too short
            if len(body.strip()) < 50:
                continue

            # Create chunk
            chunk: Dict[str, Any] = {
                "title": title,
                "content": body,
                "chunk_id": i,
                "language": "markdown",
            }

            # Include code blocks if they exist
            code_blocks = re.findall(r"```[\s\S]*?```", body)
            if code_blocks:
                chunk["code_blocks"] = code_blocks

            chunks.append(chunk)

        logger.info("split_document", chunk_count=len(chunks))
        return chunks

    async def ingest_documentation(self, url: str) -> None:
        """
        Ingest documentation from a URL into the vector store.

        Args:
            url: URL to fetch documentation from
        """
        try:
            # Fetch documentation
            content = await self.fetch_documentation(url)

            # Split into chunks
            chunks = self.split_document_by_headers(content)

            # Add to vector store
            self.vector_store.add_documents(chunks)

            logger.info("ingested_documentation", url=url, chunk_count=len(chunks))
        except Exception as e:
            logger.error("ingest_documentation_failed", url=url, error=str(e))
            raise

    def search_documentation(self, query: str, language: Optional[str] = None, k: int = 5) -> List[Dict[str, Any]]:
        """
        Search documentation using the vector store.

        Args:
            query: Search query
            language: Optional language filter
            k: Number of results to return

        Returns:
            List of search results
        """
        return self.vector_store.search(query, k, language)

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()