from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from ai_service.config import settings
from ai_service.routers import chat, embed, scrape

app = FastAPI(title="Shaveri AI Service", version="1.0.0", docs_url="/docs")


# Service secret validation
@app.middleware("http")
async def validate_service_secret(request: Request, call_next):
    # Allow health check and docs
    if request.url.path in ("/health", "/docs", "/openapi.json"):
        return await call_next(request)

    secret = request.headers.get("X-Service-Secret", "")
    if settings.AI_SERVICE_SECRET and secret != settings.AI_SERVICE_SECRET:
        return JSONResponse(status_code=403, content={"detail": "Invalid service secret"})

    return await call_next(request)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "shaveri-ai-service"}


app.include_router(chat.router)
app.include_router(embed.router)
app.include_router(scrape.router)
