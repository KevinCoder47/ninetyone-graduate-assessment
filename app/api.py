"""
RESTful API built with FastAPI.

Endpoints:
  POST /scores          – Add a new score record
  GET  /scores/{first}/{second} – Retrieve a specific person's score
  GET  /scores/top      – Retrieve the top scorer(s)

Security:
  All endpoints are protected by API-key authentication via the
  'X-API-Key' request header. See the README for details on how
  to rotate or extend this to OAuth2 / JWT for production.
"""

from fastapi import FastAPI, HTTPException, Security, Depends
from fastapi.security.api_key import APIKeyHeader
from pydantic import BaseModel, Field
from typing import List

from app.database import init_db, insert_score, get_top_scorers, get_score_for_person

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Top Scorers API",
    description="Store and query test scores.",
    version="1.0.0",
)

# Initialise the database table on startup
@app.on_event("startup")
def on_startup():
    init_db()


# ---------------------------------------------------------------------------
# API-key security
# ---------------------------------------------------------------------------

API_KEY = "changeme-supersecret-key"   # In production: load from env / secrets manager
API_KEY_NAME = "X-API-Key"

api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)


def require_api_key(key: str = Security(api_key_header)):
    if key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid or missing API key.")
    return key


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class ScoreIn(BaseModel):
    first_name: str = Field(..., example="Sipho")
    second_name: str = Field(..., example="Lolo")
    score: int = Field(..., ge=0, le=100, example=78)


class ScoreOut(BaseModel):
    first_name: str
    second_name: str
    score: int


class TopScorersOut(BaseModel):
    score: int
    scorers: List[ScoreOut]


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.post(
    "/scores",
    response_model=ScoreOut,
    status_code=201,
    summary="Add a new score",
    dependencies=[Depends(require_api_key)],
)
def add_score(payload: ScoreIn):
    """Receive a new score and persist it to the database."""
    insert_score(payload.first_name, payload.second_name, payload.score)
    return ScoreOut(
        first_name=payload.first_name,
        second_name=payload.second_name,
        score=payload.score,
    )


@app.get(
    "/scores/top",
    response_model=TopScorersOut,
    summary="Get the top scorer(s)",
    dependencies=[Depends(require_api_key)],
)
def top_scores():
    """
    Return the highest score and all people who achieved it,
    sorted alphabetically. If multiple people share the top score
    all are returned.
    """
    result = get_top_scorers()
    if result["score"] is None:
        raise HTTPException(status_code=404, detail="No scores found in the database.")
    return TopScorersOut(
        score=result["score"],
        scorers=[ScoreOut(**s, score=result["score"]) for s in result["scorers"]],
    )


@app.get(
    "/scores/{first_name}/{second_name}",
    response_model=ScoreOut,
    summary="Get a specific person's score",
    dependencies=[Depends(require_api_key)],
)
def get_score(first_name: str, second_name: str):
    """Retrieve the most recent score for the given person."""
    record = get_score_for_person(first_name, second_name)
    if record is None:
        raise HTTPException(
            status_code=404,
            detail=f"No score found for '{first_name} {second_name}'.",
        )
    return ScoreOut(**record)
