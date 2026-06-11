"""Security utilities for Terragrunt/Terraform Docs MCP server."""
from urllib.parse import urlparse
from app.logging import logger


# Whitelist of allowed domains for documentation fetching
ALLOWED_DOMAINS = [
    "github.com",
    "www.terraform.io",
    "terraform.io",
    "registry.terraform.io",
    "gruntwork.io",
    "terragrunt.gruntwork.io",
    "docs.github.com",
]


def validate_doc_url(url: str) -> bool:
    """Validate that a URL is from an allowed domain (SSRF prevention)."""
    try:
        parsed = urlparse(url)
        
        # Require https or http
        if parsed.scheme not in ["https", "http"]:
            logger.warning("invalid_url_scheme", url=url, scheme=parsed.scheme)
            return False
        
        # Check domain whitelist
        netloc = parsed.netloc.lower()
        for domain in ALLOWED_DOMAINS:
            if netloc == domain or netloc.endswith(f".{domain}"):
                return True
        
        logger.warning("url_not_whitelisted", url=url, netloc=netloc)
        return False
    except Exception as e:
        logger.error("url_validation_error", url=url, error=str(e))
        return False


class URLValidationError(Exception):
    """Raised when URL validation fails."""
    pass


def validate_url_or_raise(url: str) -> None:
    """Validate URL and raise exception if invalid."""
    if not url:
        raise URLValidationError("URL cannot be empty")
    
    if not validate_doc_url(url):
        raise URLValidationError(f"URL not whitelisted: {url}")
