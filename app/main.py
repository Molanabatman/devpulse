"""FastAPI app: serves the UI and /api/analyze endpoint."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .analytics import analyze_repo
from .config import settings
from .github_client import GitHubError

app = FastAPI(title="DevPulse", version="0.1.0")

_STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


class AnalyzeRequest(BaseModel):
    owner: str
    repo: str


@app.get("/api/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "authenticated": settings.has_token,
        "rate_limit": "5000/hr" if settings.has_token else "60/hr (unauthenticated)",
    }


@app.post("/api/analyze")
async def analyze_endpoint(req: AnalyzeRequest) -> JSONResponse:
    try:
        result = await analyze_repo(req.owner, req.repo)
        return JSONResponse(result)
    except GitHubError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    except Exception as exc:
        return JSONResponse({"error": f"Unexpected error: {exc}"}, status_code=500)


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(_STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=_STATIC_DIR), name="static")
