"""Authentication middleware for Bearer token / API key validation."""
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from app.config import settings
from app.logging import logger


PUBLIC_PATHS = {"/", "/health", "/docs", "/redoc", "/openapi.json", "/metrics"}


class AuthMiddleware(BaseHTTPMiddleware):
    """Middleware that validates Bearer tokens or API keys on protected routes."""

    async def dispatch(self, request: Request, call_next):
        # Skip auth for public paths
        if request.url.path in PUBLIC_PATHS:
            return await call_next(request)

        # Skip auth if disabled
        if not settings.AUTH_ENABLED:
            return await call_next(request)

        # Extract token/key from header
        auth_header = request.headers.get(settings.API_KEY_HEADER, "")

        if not auth_header:
            logger.warning("auth_missing_header", path=request.url.path)
            return JSONResponse(
                status_code=401,
                content={"detail": "Missing authentication header"},
            )

        if settings.API_KEY_SCHEME == "Bearer":
            # Expect "Bearer <token>"
            parts = auth_header.split(" ", 1)
            if len(parts) != 2 or parts[0].lower() != "bearer":
                logger.warning("auth_invalid_bearer_format", path=request.url.path)
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Invalid Authorization header format. Expected: Bearer <token>"},
                )
            token = parts[1]
        else:
            # Raw API key
            token = auth_header

        # Validate against configured key
        if not settings.API_KEY or token != settings.API_KEY:
            logger.warning("auth_invalid_token", path=request.url.path)
            return JSONResponse(
                status_code=403,
                content={"detail": "Invalid API key or token"},
            )

        return await call_next(request)
