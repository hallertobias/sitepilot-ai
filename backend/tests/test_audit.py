import unittest
from unittest.mock import AsyncMock, patch

from pydantic import ValidationError

from agent import WebsiteReport
from analyzer import analyze_html, normalize_url, public_request
from audit import run_audit
from evaluator import evaluate_website
from link_checker import check_links, extract_links

URL = "https://example.org/"


class AuditTests(unittest.IsolatedAsyncioTestCase):
    def test_normalization(self):
        self.assertEqual(normalize_url(" example.org/#intro "), URL)
        for url in ("file:///tmp/index.html", "https://user@example.org", "https://example.org:8080"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                normalize_url(url)

    async def test_loopback_rejected_before_fetch(self):
        with patch("analyzer.httpx.AsyncClient") as client:
            with self.assertRaisesRegex(ValueError, "Only public websites"):
                await public_request("http://127.0.0.1/")
            client.assert_not_called()

    def test_missing_and_empty_alt_are_distinct(self):
        data = analyze_html('<h1>Home</h1><img alt=""><img><img alt="Logo">')
        self.assertEqual(data["images_without_alt"], 1)
        issues = evaluate_website(data)
        self.assertEqual([i["category"] for i in issues].count("Accessibility"), 1)
        self.assertIn("Missing page title", [i["message"] for i in issues])

    def test_link_sample_is_bounded(self):
        html = ''.join(f'<a href="/page/{i}">Page</a>' for i in range(15))
        html += '<a href="https://another.example/">External</a>'
        links = extract_links(html, URL)
        self.assertEqual(len(links), 10)
        self.assertTrue(all(link.startswith(URL) for link in links))

    async def test_only_confirmed_missing_links_are_reported(self):
        statuses = [200, 404, 410, 503, None]
        html = ''.join(f'<a href="/{i}">Link</a>' for i in range(len(statuses)))
        results = [{"url": URL + str(i), "status": s} for i, s in enumerate(statuses)]
        with patch("link_checker.check_link", AsyncMock(side_effect=results)):
            self.assertEqual(await check_links(html, URL), results[1:3])

    async def test_pagespeed_failure_preserves_findings(self):
        with (
            patch("audit.fetch_website", AsyncMock(return_value=("<h1>Home</h1>", URL))),
            patch("audit.get_pagespeed", AsyncMock(return_value={"error": "Unavailable"})),
        ):
            audit = await run_audit(URL)
        self.assertEqual(audit["pagespeed"]["error"], "Unavailable")
        self.assertEqual(audit["data"]["h1_count"], 1)
        self.assertTrue(audit["issues"])

    def test_invalid_report_priority_is_rejected(self):
        recommendation = dict(priority="urgent", category="SEO", problem="No title",
                              impact="Unclear topic", solution="Add a title")
        with self.assertRaises(ValidationError) as error:
            WebsiteReport(summary="Audit", strengths=[], recommendations=[recommendation])
        self.assertEqual(error.exception.errors()[0]["loc"], ("recommendations", 0, "priority"))
