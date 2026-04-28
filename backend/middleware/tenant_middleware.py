from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware


class TenantMiddleware(BaseHTTPMiddleware):
    """Injects tenant context from JWT into request state."""

    async def dispatch(self, request: Request, call_next):
        # Tenant context is handled by dependency injection (get_current_tenant)
        # This middleware is a placeholder for any global tenant-level processing
        response = await call_next(request)
        return response
