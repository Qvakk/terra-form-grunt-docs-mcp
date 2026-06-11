"""Rate limiting middleware for the Terragrunt/Terraform Docs MCP server."""
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from collections import defaultdict
from time import time
from app.logging import logger


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple rate limiter: 100 requests per minute per IP."""
    
    def __init__(self, app, requests_per_minute: int = 100):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.requests = defaultdict(list)  # IP -> list of timestamps
    
    async def dispatch(self, request: Request, call_next):
        # Get client IP
        client_ip = request.client.host if request.client else "unknown"
        
        # Skip rate limiting for health checks
        if request.url.path in ["/health", "/health/deep", "/metrics"]:
            return await call_next(request)
        
        # Get current timestamp
        now = time()
        
        # Clean old requests (older than 1 minute)
        self.requests[client_ip] = [
            ts for ts in self.requests[client_ip]
            if now - ts < 60
        ]
        
        # Check rate limit
        if len(self.requests[client_ip]) >= self.requests_per_minute:
            logger.warning("rate_limit_exceeded", client_ip=client_ip, path=request.url.path)
            raise HTTPException(
                status_code=429,
                detail="Too many requests. Rate limit: 100 requests per minute."
            )
        
        # Add current request
        self.requests[client_ip].append(now)
        
        # Process request
        response = await call_next(request)
        return response
