"""FastAPI application entrypoint."""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import account, auth, garmin, recommendations, runs
from app.config import get_settings

settings = get_settings()

MAX_BODY_BYTES = 20 * 1024 * 1024

app = FastAPI(
    title=settings.app_name,
    description="Backend for running analytics: GPS processing, pace/splits, training recommendations.",
    version="1.0.0",
)


@app.middleware("http")
async def limit_body_size(request: Request, call_next):
    """Refuse big uploads before reading them. Browsers always send the length."""
    length = request.headers.get("content-length", "")
    if "transfer-encoding" in request.headers or (length.isdecimal() and int(length) > MAX_BODY_BYTES):
        return JSONResponse({"detail": "That file is too big. The limit is 20 MB."}, status_code=413)
    return await call_next(request)


# Added last, so it also covers the answer above.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(account.router, prefix="/api")
app.include_router(runs.router, prefix="/api")
app.include_router(recommendations.router, prefix="/api")
app.include_router(garmin.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok"}
