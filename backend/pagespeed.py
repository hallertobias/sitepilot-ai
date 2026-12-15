import os
import httpx
from dotenv import load_dotenv

load_dotenv()

API_URL = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"


async def get_pagespeed(url: str) -> dict:
    params = {
        "url": url,
        "strategy": "mobile",
        "category": [
            "performance",
            "accessibility",
            "seo",
            "best-practices"
        ]
    }

    api_key = os.getenv("GOOGLE_PAGESPEED_API_KEY")

    if api_key:
        params["key"] = api_key

    try:
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.get(API_URL, params=params)
            response.raise_for_status()

        lighthouse = response.json()["lighthouseResult"]

        if lighthouse.get("runtimeError"):
            return {"error": "Lighthouse analysis failed"}

        categories = lighthouse["categories"]
        audits = lighthouse["audits"]

        scores = {
            name: round(category["score"] * 100)
            for name, category in categories.items()
            if category.get("score") is not None
        }

        metrics = {
            "first_contentful_paint": audits.get(
                "first-contentful-paint", {}
            ).get("displayValue"),
            "largest_contentful_paint": audits.get(
                "largest-contentful-paint", {}
            ).get("displayValue"),
            "total_blocking_time": audits.get(
                "total-blocking-time", {}
            ).get("displayValue"),
            "cumulative_layout_shift": audits.get(
                "cumulative-layout-shift", {}
            ).get("displayValue")
        }

        return {
            "scores": scores,
            "metrics": metrics
        }

    except httpx.HTTPStatusError as exc:
        return {
            "error": f"PageSpeed returned HTTP {exc.response.status_code}"
        }
    except (httpx.RequestError, KeyError, ValueError):
        return {"error": "PageSpeed analysis unavailable"}