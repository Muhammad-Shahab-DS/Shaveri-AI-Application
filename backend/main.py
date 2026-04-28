from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from backend.config import settings
from backend.database import connect_to_mongo, close_mongo_connection
from backend.middleware.rate_limit_middleware import limiter

from backend.routers import (
    auth, agents, knowledge, integrations,
    webhooks, chat, billing, analytics, admin, uploads,
)
from backend.routers import settings as settings_router

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

# Rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://shaveri.ai",
        "https://www.shaveri.ai",
        "http://localhost:3000",
        "http://localhost:8080",
        "http://127.0.0.1:5500",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


# Startup / Shutdown
@app.on_event("startup")
async def startup():
    await connect_to_mongo()


@app.on_event("shutdown")
async def shutdown():
    await close_mongo_connection()


# Health check
@app.get("/health")
async def health():
    return {"status": "ok", "service": "shaveri-backend"}


# Global error handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    import traceback
    traceback.print_exc()
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": "INTERNAL_ERROR",
                "message": str(exc) if settings.DEBUG else "An unexpected error occurred",
                "message_ur": "ایک غیر متوقع خرابی ہوئی",
            },
        },
    )


# Register routers
app.include_router(auth.router)
app.include_router(agents.router)
app.include_router(knowledge.router)
app.include_router(integrations.router)
app.include_router(webhooks.router)
app.include_router(chat.router)
app.include_router(billing.router)
app.include_router(analytics.router)
app.include_router(admin.router)
app.include_router(uploads.router)
app.include_router(settings_router.router)
