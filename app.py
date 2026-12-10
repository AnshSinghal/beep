"""FastAPI service exposing the cleaned job feed."""
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Query, Response
from fastapi.middleware.cors import CORSMiddleware

from jobfeed.feed import fresher_feed, load, search

def _jobs_file():
    candidates = [
        Path(__file__).resolve().parent / "data" / "jobs.json",
        Path.cwd() / "data" / "jobs.json",
    ]
    for path in candidates:
        if path.is_file():
            return path
    return candidates[0]


JOBS = load(_jobs_file())

app = FastAPI(
    title="Job Feed API",
    description="Cleaned fresher-friendly job feed API with city and role search.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count"],
)


@app.get("/")
def root():
    return {
        "service": "Job Feed API",
        "endpoints": {
            "jobs": "/jobs",
            "example": "/jobs?city=Pune&q=analyst",
            "health": "/health",
            "docs": "/docs",
        },
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "total_loaded": len(JOBS),
        "fresher_count": len(fresher_feed(JOBS)),
    }


@app.get("/jobs")
def get_jobs(
    response: Response,
    city: Optional[str] = Query(
        default=None,
        description="Filter by city name (case-insensitive; aliases like Bangalore/Delhi supported).",
    ),
    q: Optional[str] = Query(
        default=None,
        description="Case-insensitive substring match against job title or company.",
    ),
    fresher_only: bool = Query(
        default=True,
        description="Return only fresher-eligible roles (min experience <= 1 year).",
    ),
):
    results = search(JOBS, city=city, role_contains=q, fresher_only=fresher_only)
    response.headers["X-Total-Count"] = str(len(results))
    return results
