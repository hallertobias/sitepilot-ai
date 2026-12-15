# SitePilot AI

SitePilot AI helps digital agencies turn a public web page into a prioritized list of fixes. A Vue dashboard shows the technical evidence. An optional Gemini report explains the impact of each issue and suggests what to change.

**Local prototype** · German interface and reports · [Sample PDF](docs/example/sitepilot-audit.pdf) · [Architecture](docs/architecture.md) · [Roadmap](#roadmap) · [Run locally](#run-locally)

## Example audit

The mobile audit of `immersio-360.at` scored 86 for performance. The largest visible content element took 4.1 seconds to render, and the HTML check found no H1 heading.

![SitePilot dashboard showing mobile Lighthouse scores of 86 for performance, 96 for accessibility, 100 for best practices and 92 for SEO](docs/example/dashboard.png)

### From findings to recommendations

Gemini ranked loading time as the highest priority and suggested adding a descriptive H1. The report uses a second Lighthouse run, which scored 84 for performance and measured a 4.2-second Largest Contentful Paint.

![German Gemini report with prioritized recommendations for loading speed and the missing H1 heading](docs/example/recommendations.png)

[View the complete two-page audit (PDF, German)](docs/example/sitepilot-audit.pdf)

## What an audit covers

| Check | Evidence in the dashboard |
| --- | --- |
| Performance | Mobile Lighthouse scores and lab metrics for first paint (FCP), largest paint (LCP), blocking time (TBT) and layout shifts (CLS) |
| SEO | Page title, meta description, H1 count and Lighthouse SEO score |
| Accessibility | Images missing an `alt` attribute and the Lighthouse accessibility score |
| Link health | HTTP 404 and 410 responses from a sample of up to ten same-host HTTPS links |
| Recommendations | Optional German report with strengths, priorities, impact and suggested fixes, printable as PDF |

For example, an image with no `alt` attribute triggers a finding. An image with `alt=""` does not, because the author may have marked it as decorative. A reviewer still needs to decide whether that choice is appropriate. The audit covers one page and cannot establish WCAG compliance.

## Architecture

```mermaid
flowchart TD
    UI["Vue 3 · TypeScript"] -->|POST /analyze| Audit["FastAPI · run_audit"]
    UI -->|POST /report| Agent["Python report agent"]
    Agent <-->|Function call and structured output| Gemini["Gemini API"]
    Agent -->|MCP over stdio| Tool["audit_website"]
    Tool --> Audit
    Audit --> HTML["HTTPX + Beautiful Soup"]
    HTML --> Rules["SEO and accessibility rules"]
    HTML --> Links["Async link checks"]
    HTML --> PSI["PageSpeed Insights"]
```

**Python owns the measurements.** It runs the HTML checks, then checks links and requests PageSpeed data concurrently. If PageSpeed is unavailable, the dashboard can still show the local findings. Technical audits work without a Gemini key.

**The model explains the findings.** The [agent](backend/agent.py) verifies the requested tool and URL before calling the [MCP server](backend/mcp_server.py). A second Gemini request uses a JSON schema generated from Pydantic. The backend validates the result before Vue renders it.

**Current trade-off:** requesting a report runs a second audit. Scores can differ between runs. The [planned architecture](docs/architecture.md#planned-report-flow) reuses the original measurements through an audit ID.

## Run locally

Use Python 3.12 and Node.js 22.12+ with npm. From the repository root, start the API in one terminal:

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp -n .env.example .env
uvicorn main:app --reload
```

Start the dashboard in another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open [the dashboard](http://127.0.0.1:5173), choose an example or enter a public URL, then select **Analyse starten**. Use **Drucken / PDF** to save the results. Vite forwards local `/api` requests to FastAPI on port 8000.

### Configuration

Keep credentials in `backend/.env`. Restart FastAPI after changing them.

| Variable | Purpose |
| --- | --- |
| `GOOGLE_PAGESPEED_API_KEY` | Optional Google API key. Without it, the backend attempts an unauthenticated PageSpeed request. |
| `GEMINI_API_KEY` | Enables **Bericht erstellen**. Leave empty for technical audits only. |
| `GEMINI_MODEL` | Model used for function calling and structured reports. See [the example configuration](backend/.env.example). |
| `FRONTEND_ORIGIN` | Exact browser origin for a separately hosted dashboard. Leave empty for local development. |

The [Cloudflare configuration](frontend/wrangler.jsonc) serves static assets. For separate hosting, set `VITE_API_URL` to the backend origin at build time, without `/api`. All Vite variables exposed to the client are public. The [Render blueprint](render.yaml) is optional. Review [deployment boundaries](docs/architecture.md#deployment-boundaries) before exposing the API.

### Verify the setup

[Interactive API docs](http://127.0.0.1:8000/docs) are available while FastAPI is running.

```bash
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/analyze \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://example.org/"}'
```

Run the offline tests from `backend/` with the virtual environment active:

```bash
python -m unittest discover -s tests -v
```

## Roadmap

| Stage | Goal | Completion criterion |
| --- | --- | --- |
| 1 · Reuse audits | Add a short-lived audit store | Generating a report makes no additional requests to the audited website. |
| 2 · Automate reports | Connect n8n to read-only MCP tools | A workflow returns a validated report for an existing audit ID. |
| 3 · Publish a demo | Offer precomputed examples and a walkthrough | Visitors can inspect results and save a PDF without triggering paid API calls. |
| 4 · Evaluate recommendations | Retrieve guidance from WCAG, SEO and Web Vitals references | Each recommendation links to supporting evidence and passes evaluation on a fixed set of audits. |

Longer term, scheduled comparisons could create reviewable issue drafts when a site regresses. The [design notes](docs/architecture.md) describe the proposed interfaces and migration path.
