"""
GEX Indicator — FastAPI backend
Run: uvicorn web.api:app --host 0.0.0.0 --port 8001 --reload
"""

import asyncio
import json
import os
import subprocess
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor

_executor = ThreadPoolExecutor(max_workers=2)

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

# Allow imports from project root
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
_WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "worker.py")
# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(title="GEX Indicator API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve the React build at / (added after the build exists)
_FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "frontend", "build")
_ASSETS_DIR = os.path.join(_FRONTEND_DIR, "assets")
if os.path.isdir(_ASSETS_DIR):
    app.mount("/assets", StaticFiles(directory=_ASSETS_DIR), name="assets")

# ---------------------------------------------------------------------------
# In-memory job store
# ---------------------------------------------------------------------------

_jobs: dict[str, dict] = {}

# ---------------------------------------------------------------------------
# Presets
# ---------------------------------------------------------------------------

_PRESETS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    ".gex_presets.json",
)
_DEFAULT_PRESETS = [
    "AAPL", "MSFT", "TSLA", "NVDA", "SPX",
    "META", "GOOG", "AMZN", "NFLX", "DIS",
    "JPM", "INTC", "AMD", "CRM", "ARM",
]


def _load_presets() -> list[str]:
    try:
        with open(_PRESETS_PATH) as f:
            data = json.load(f)
        return data if isinstance(data, list) else list(_DEFAULT_PRESETS)
    except Exception:
        return list(_DEFAULT_PRESETS)


def _save_presets(presets: list[str]) -> None:
    with open(_PRESETS_PATH, "w") as f:
        json.dump(presets, f, indent=2)


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------

class AnalyzeRequest(BaseModel):
    ticker: str
    expiration_type: str = "all"
    expiration_month: str = "all"
    split_visualization: bool = False
    parse_only_zero_dte: bool = False
    calc_flip_point: bool = True


class SavePresetsRequest(BaseModel):
    presets: list[str]


# ---------------------------------------------------------------------------
# Subprocess worker — avoids asyncio/Playwright conflicts on Windows
# ---------------------------------------------------------------------------

def _blocking_worker(job_id: str, req_json: str) -> None:
    """Run web/worker.py as a subprocess. Runs in a thread — no asyncio involved."""
    _jobs[job_id]["status"] = "running"
    try:
        proc = subprocess.run(
            [sys.executable, _WORKER, req_json],
            capture_output=True,          # bytes mode — avoid Windows GBK decoding
            timeout=300,
            cwd=_ROOT,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},  # force UTF-8 in worker
        )
        # Decode as UTF-8 (worker may log emoji; GBK would crash here)
        stderr = proc.stderr.decode("utf-8", errors="replace")
        stdout = proc.stdout.decode("utf-8", errors="replace")

        for line in stderr.splitlines():
            print(line, flush=True)

        if proc.returncode != 0:
            last_line = stderr.strip().splitlines()
            raise RuntimeError(last_line[-1] if last_line else f"Worker exited with code {proc.returncode}")

        # Take only the last non-empty line — guard against stray stdout from imports
        lines = [l for l in stdout.splitlines() if l.strip()]
        if not lines:
            raise RuntimeError("Worker produced no JSON output")
        _jobs[job_id] = {"status": "done", "result": json.loads(lines[-1])}

    except subprocess.TimeoutExpired:
        _jobs[job_id] = {"status": "error", "error": "Analysis timed out after 5 minutes"}
    except Exception as exc:
        _jobs[job_id] = {"status": "error", "error": repr(exc)}


async def _run_worker(job_id: str, req: AnalyzeRequest) -> None:
    req_json = json.dumps({
        "ticker": req.ticker,
        "expiration_type": req.expiration_type,
        "expiration_month": req.expiration_month,
        "split_visualization": req.split_visualization,
        "parse_only_zero_dte": req.parse_only_zero_dte,
        "calc_flip_point": req.calc_flip_point,
    })
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(_executor, _blocking_worker, job_id, req_json)


# ---------------------------------------------------------------------------
# API routes
# ---------------------------------------------------------------------------

@app.post("/api/analyze")
async def analyze(req: AnalyzeRequest):
    """Start a GEX analysis job. Returns a job_id to poll with GET /api/job/{job_id}."""
    job_id = str(uuid.uuid4())
    _jobs[job_id] = {"status": "pending"}
    asyncio.create_task(_run_worker(job_id, req))
    return {"job_id": job_id}


@app.get("/api/job/{job_id}")
async def get_job(job_id: str):
    """Poll job status. Returns {status: pending|running|done|error, result?, error?}."""
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.get("/api/presets")
async def get_presets():
    """Return the saved ticker presets list."""
    return {"presets": _load_presets()}


@app.post("/api/presets")
async def save_presets(req: SavePresetsRequest):
    """Persist an updated ticker presets list."""
    _save_presets(req.presets)
    return {"ok": True}


# ---------------------------------------------------------------------------
# Catch-all: serve React index.html for any non-API route
# ---------------------------------------------------------------------------

@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):
    index = os.path.join(_FRONTEND_DIR, "index.html")
    if os.path.isfile(index):
        return FileResponse(index)
    return {"detail": "Frontend not built yet. Run: cd web/frontend && npm run build"}
