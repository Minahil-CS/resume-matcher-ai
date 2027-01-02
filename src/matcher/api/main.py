"""FastAPI service. Run: uvicorn matcher.api.main:app --reload"""
import json
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from matcher.ranking.hybrid_matcher import build_vectorizer, load_config, score_match
from matcher.taxonomy.normalizer import extract_skills

MODEL_VERSION = "hybrid-v1.0"
CORPUS = Path(__file__).resolve().parents[3] / "data" / "synthetic" / "candidates.jsonl"

Skill = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


class MatchRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"example": {
            "candidate_resume": "BSCS grad skilled in Python, SQL, FastAPI and Git",
            "candidate_years_exp": 1.5,
            "job_title": "Junior AI Engineer",
            "required_skills": ["python", "fastapi", "sql", "docker"],
            "preferred_skills": ["pytest", "redis"],
        }},
    )

    candidate_resume: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50_000)]
    candidate_years_exp: float = Field(ge=0, le=60)
    job_title: str = Field(min_length=1, max_length=200)
    required_skills: list[Skill] = Field(min_length=1, max_length=100)
    preferred_skills: list[Skill] = Field(default_factory=list, max_length=100)


class MatchResponse(BaseModel):
    score: float = Field(ge=0, le=100)
    matched_required: list[str]
    missing_required: list[str]
    model_version: str
    latency_ms: float
    request_id: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load config, taxonomy and vectorizer once at startup."""
    lines = CORPUS.read_text(encoding="utf-8").splitlines()
    app.state.vectorizer = build_vectorizer().fit(json.loads(x)["resume_text"] for x in lines)
    app.state.config = load_config()
    extract_skills("")  # warm the taxonomy cache
    yield


app = FastAPI(title="Resume Matcher API", version=MODEL_VERSION, lifespan=lifespan)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "model_version": MODEL_VERSION}


@app.post("/api/v1/match", response_model=MatchResponse)
def match(payload: MatchRequest, request: Request) -> dict:
    start = time.perf_counter()
    job = {
        "required_skills": payload.required_skills,
        "preferred_skills": payload.preferred_skills,
        "min_years": 1,
        "description": " ".join(
            [payload.job_title, *payload.required_skills, *payload.preferred_skills]
        ),
    }
    result = score_match(payload.candidate_resume, payload.candidate_years_exp, job,
                         request.app.state.config, request.app.state.vectorizer)
    return {
        **result,
        "model_version": MODEL_VERSION,
        "latency_ms": round((time.perf_counter() - start) * 1000, 2),
        "request_id": f"req_{uuid.uuid4().hex[:8]}",
    }
