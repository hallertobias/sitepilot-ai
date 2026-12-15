import os
import logging
import httpx

from typing import Literal
from fastapi import FastAPI, HTTPException
from google.genai import errors
from pydantic import BaseModel

from audit import run_audit
from agent import generate_report, WebsiteReport

app = FastAPI(
    title="SitePilot AI",
    version="1.0.0"
)


class AuditRequest(BaseModel):
    url: Literal[
        "https://example.com",
        "https://www.python.org/",
        "https://www.wikipedia.org/"
    ]


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/analyze")
async def analyze(request: AuditRequest):
    try:
        return await run_audit(request.url)

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Website timeout"
        )

    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="Website could not be fetched"
        )


@app.post("/report", response_model=WebsiteReport)
async def report(request: AuditRequest):
    if not os.getenv("GEMINI_API_KEY"):
        raise HTTPException(
            status_code=503,
            detail="Gemini API key not configured"
        )

    try:
        return await generate_report(request.url)

    except errors.APIError as exc:
        if exc.code == 429:
            raise HTTPException(
                status_code=429,
                detail="Gemini quota exceeded"
            )

        raise HTTPException(
            status_code=502,
            detail=f"Gemini API error: {exc.code}"
        )

    except Exception:
        logging.exception("Report generation failed")
        raise HTTPException(
            status_code=502,
            detail="Report generation failed"
        )