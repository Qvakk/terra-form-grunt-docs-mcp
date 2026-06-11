"""GitHub service for fetching release information."""
import httpx
from typing import Dict, List, Optional
from cachetools import TTLCache
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from app.config import settings
from app.logging import logger


class GitHubService:
    """Service for interacting with GitHub API."""

    def __init__(self):
        """Initialize the GitHub service."""
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0),
            headers={"Accept": "application/vnd.github+json"},
        )
        self.version_cache = TTLCache(maxsize=100, ttl=settings.VERSION_CACHE_TTL)

        # Repository mappings
        self.repo_mapping = {
            "terragrunt": "gruntwork-io/terragrunt",
            "terraform-docs": "terraform-docs/terraform-docs",
        }

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.TimeoutException, httpx.ConnectError)),
        before_sleep=lambda retry_state: logger.warning(
            "github_retry",
            attempt=retry_state.attempt_number,
            exception=str(retry_state.outcome.exception()) if retry_state.outcome else "unknown",
        ),
    )
    async def _fetch_release(self, repo: str, headers: dict) -> dict:
        """Fetch latest release with retry logic."""
        url = f"https://api.github.com/repos/{repo}/releases/latest"
        response = await self.client.get(url, headers=headers)
        response.raise_for_status()
        return response.json()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.TimeoutException, httpx.ConnectError)),
        before_sleep=lambda retry_state: logger.warning(
            "github_retry",
            attempt=retry_state.attempt_number,
            exception=str(retry_state.outcome.exception()) if retry_state.outcome else "unknown",
        ),
    )
    async def _fetch_releases(self, repo: str, headers: dict, limit: int) -> list:
        """Fetch releases list with retry logic."""
        url = f"https://api.github.com/repos/{repo}/releases"
        response = await self.client.get(url, headers=headers, params={"per_page": limit})
        response.raise_for_status()
        return response.json()

    async def get_latest_version(self, product: str) -> Dict[str, str]:
        """
        Get the latest version of a product from GitHub releases.

        Args:
            product: The product name (terragrunt, terraform-docs)

        Returns:
            Dictionary containing version information
        """
        cache_key = f"latest_{product}"
        if cache_key in self.version_cache:
            logger.debug("cache_hit", key=cache_key)
            return self.version_cache[cache_key]

        repo = self.repo_mapping.get(product)
        if not repo:
            raise ValueError(f"Unknown product: {product}")

        headers = {}
        if settings.GITHUB_TOKEN:
            headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"

        try:
            data = await self._fetch_release(repo, headers)

            version_info = {
                "version": data["tag_name"],
                "published_at": data["published_at"],
                "url": data["html_url"],
            }

            # Cache the result
            self.version_cache[cache_key] = version_info
            logger.info("fetched_latest_version", product=product, version=version_info["version"])

            return version_info
        except Exception as e:
            logger.error("fetch_latest_version_failed", product=product, error=str(e))
            raise

    async def list_versions(self, product: str, limit: int = 10) -> List[Dict[str, str]]:
        """
        List the latest versions of a product from GitHub releases.

        Args:
            product: The product name (terragrunt, terraform-docs)
            limit: Maximum number of versions to return

        Returns:
            List of version information dictionaries
        """
        cache_key = f"list_{product}_{limit}"
        if cache_key in self.version_cache:
            logger.debug("cache_hit", key=cache_key)
            return self.version_cache[cache_key]

        repo = self.repo_mapping.get(product)
        if not repo:
            raise ValueError(f"Unknown product: {product}")

        headers = {}
        if settings.GITHUB_TOKEN:
            headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"

        try:
            data = await self._fetch_releases(repo, headers, limit)

            versions = []
            for release in data:
                versions.append({
                    "version": release["tag_name"],
                    "published_at": release["published_at"],
                    "url": release["html_url"],
                })

            # Cache the result
            self.version_cache[cache_key] = versions
            logger.info("fetched_versions", product=product, count=len(versions))

            return versions
        except Exception as e:
            logger.error("fetch_versions_failed", product=product, error=str(e))
            raise

    async def get_install_command(self, product: str, version: str, operating_system: str) -> str:
        """
        Generate install command for a product.

        Args:
            product: The product name (terragrunt, terraform-docs)
            version: The version to install
            operating_system: The operating system type (linux, darwin, windows)

        Returns:
            Install command as string
        """
        repo = self.repo_mapping.get(product)
        if not repo:
            raise ValueError(f"Unknown product: {product}")

        # Map OS types to binary suffixes
        os_suffix_mapping = {
            "linux": "linux_amd64",
            "darwin": "darwin_amd64",
            "windows": "windows_amd64",
        }

        binary_suffix = os_suffix_mapping.get(operating_system, "linux_amd64")
        binary_name = product

        # Build the correct download URL
        # Terragrunt format: terragrunt_linux_amd64
        # terraform-docs format: terraform-docs-v0.18.0-linux-amd64.tar.gz
        if product == "terragrunt":
            download_url = f"https://github.com/{repo}/releases/download/{version}/{binary_name}_{binary_suffix}"
        elif product == "terraform-docs":
            # terraform-docs uses a different naming convention
            clean_version = version.lstrip("v")
            download_url = (
                f"https://github.com/{repo}/releases/download/{version}/"
                f"terraform-docs-v{clean_version}-{binary_suffix.replace('_', '-')}.tar.gz"
            )
        else:
            download_url = f"https://github.com/{repo}/releases/download/{version}/{binary_name}_{binary_suffix}"

        # Generate appropriate command based on OS
        if operating_system == "windows":
            command = (
                f"# Windows PowerShell\n"
                f"Invoke-WebRequest -Uri '{download_url}' -OutFile '{binary_name}.exe'\n"
                f"# Add {binary_name}.exe to your PATH environment variable"
            )
        elif operating_system == "darwin":
            command = (
                f"# macOS\n"
                f"curl -L -o {binary_name} '{download_url}'\n"
                f"chmod +x {binary_name}\n"
                f"sudo mv {binary_name} /usr/local/bin/"
            )
        else:
            command = (
                f"# Linux\n"
                f"wget '{download_url}'\n"
                f"chmod +x {binary_name}\n"
                f"sudo mv {binary_name} /usr/local/bin/"
            )

        logger.info("generated_install_command", product=product, version=version, os=operating_system)
        return command

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()