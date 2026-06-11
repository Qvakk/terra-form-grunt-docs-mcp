"""Script for ingesting documentation into the vector store."""
import asyncio
import os
import sys
from typing import List

# Add parent directory to path to import app modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.docs_service import DocsService
from app.logging import logger


# Documentation sources to ingest
DOCS_SOURCES = [
    # Terragrunt documentation (Astro site under docs/src/content/docs/)
    "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/01-getting-started/01-quick-start.mdx",
    "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/01-getting-started/02-overview.mdx",
    "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/01-getting-started/03-install.mdx",
    "https://raw.githubusercontent.com/gruntwork-io/terragrunt/master/docs/src/content/docs/01-getting-started/04-terminology.md",

    # Terraform-docs documentation
    "https://raw.githubusercontent.com/terraform-docs/terraform-docs/master/docs/user-guide/introduction.md",
    "https://raw.githubusercontent.com/terraform-docs/terraform-docs/master/docs/user-guide/installation.md",
    "https://raw.githubusercontent.com/terraform-docs/terraform-docs/master/docs/user-guide/configuration.md",
]


async def ingest_documentation_sources(sources: List[str]) -> None:
    """Ingest documentation from multiple sources."""
    logger.info("ingestion_starting", source_count=len(sources))

    docs_service = DocsService()

    try:
        for i, url in enumerate(sources, 1):
            logger.info("ingesting_source", index=i, total=len(sources), url=url)

            try:
                await docs_service.ingest_documentation(url)
                logger.info("source_ingested", url=url)
            except Exception as e:
                logger.error("source_ingest_failed", url=url, error=str(e))

        logger.info("ingestion_completed")
    finally:
        await docs_service.close()


def main():
    """Main entry point for the ingestion script."""
    logger.info("documentation_ingestion_script_starting")
    asyncio.run(ingest_documentation_sources(DOCS_SOURCES))


if __name__ == "__main__":
    main()