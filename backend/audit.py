import asyncio
from analyzer import analyze_html, fetch_website
from evaluator import evaluate_website
from link_checker import check_links
from pagespeed import get_pagespeed


async def run_audit(url: str) -> dict:
    html, url = await fetch_website(url)

    data = analyze_html(html)
    issues = evaluate_website(data)

    broken_links, pagespeed = await asyncio.gather(
        check_links(html, url),
        get_pagespeed(url)
    )

    if broken_links:
        issues.append({
            "category": "Broken Links",
            "severity": "high",
            "message": f"{len(broken_links)} broken links detected"
        })

    return {
        "url": url,
        "data": data,
        "issues": issues,
        "broken_links": broken_links,
        "pagespeed": pagespeed
    }