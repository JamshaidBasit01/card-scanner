import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .api.routes import router
from .config import get_settings
from .database import init_db
from .extraction import ExtractionError, ExtractorNotConfigured

logging.basicConfig(level=logging.INFO)
settings = get_settings()
ROOT = Path(__file__).resolve().parents[2]


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(title="Card Scanner API", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins.split(","), allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(ExtractionError)
async def extraction_error(_: Request, exc: ExtractionError):
    if isinstance(exc, ExtractorNotConfigured):
        return JSONResponse(status_code=503, content={"detail": str(exc)})
    return JSONResponse(status_code=502, content={"detail": f"Could not read this card. {exc}"})


app.include_router(router)
Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")
# Next.js static export (cd frontend && npm run build  ->  frontend/out)
WEB_DIR = ROOT / "frontend" / "out"
if WEB_DIR.is_dir():
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="frontend")
else:
    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def frontend_missing():
        return (
            "<h2>Frontend is not built yet</h2>"
            "<p>Run <code>cd frontend && npm install && npm run build</code>, then reload. "
            "For development run <code>npm run dev</code> and open http://localhost:3000.</p>"
        )
