import asyncio
import os
from collections import deque
from time import monotonic
import logging
import httpx

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from google.genai import errors
from pydantic import BaseModel, field_validator

from analyzer import normalize_url
from audit import run_audit
from agent import generate_report, WebsiteReport

app = FastAPI(
    title="SitePilot AI",
    version="1.0.0"
)


origin = os.getenv("FRONTEND_ORIGIN", "").strip().rstrip("/")
if origin:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin],
        allow_methods=["POST"],
        allow_headers=["Content-Type"],
    )

audit_slots = asyncio.Semaphore(2)
recent_audits = deque()


class AuditRequest(BaseModel):
    url: str

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        return normalize_url(value)


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/analyze")
async def analyze(request: AuditRequest):
    now = monotonic()
    while recent_audits and recent_audits[0] <= now - 60:
        recent_audits.popleft()
    if audit_slots.locked() or len(recent_audits) >= 6:
        raise HTTPException(status_code=429, detail="Audit limit reached")
    recent_audits.append(now)
    try:
        async with audit_slots, asyncio.timeout(135):
            audit = await run_audit(request.url)
        return {**audit, "report_available": bool(os.getenv("GEMINI_API_KEY"))}

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except (OSError, TimeoutError):
        raise HTTPException(
            status_code=502,
            detail="Website konnte nicht erreicht werden"
        )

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
