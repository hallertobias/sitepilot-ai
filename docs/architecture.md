# SitePilot AI architecture

[Back to the project](../README.md)

## Current request flow

The dashboard uses two independent FastAPI routes. Both accept a JSON object with a `url` field. Only the report route uses a language model.

```mermaid
sequenceDiagram
    actor User
    participant UI as Vue
    participant API as FastAPI
    participant Audit as Python audit
    participant AI as Gemini
    participant MCP as MCP subprocess
    User->>UI: Start analysis
    UI->>API: POST /analyze
    API->>Audit: run_audit(url)
    Audit-->>API: HTML data, issues, links, Lighthouse
    API-->>UI: Results and report availability
    opt User requests a report with Gemini enabled
        UI->>API: POST /report
        API->>AI: Require an audit_website function call
        AI-->>API: Tool name and arguments
        API->>API: Validate call count, name and URL
        API->>MCP: Call audit_website via stdio
        MCP->>Audit: Run a fresh audit
        Audit-->>MCP: Measurements
        MCP-->>API: Tool result
        API->>AI: Audit JSON and report schema
        AI-->>API: Structured report
        API->>API: Validate with Pydantic
        API-->>UI: Summary, strengths and recommendations
    end
```

### Responsibility boundaries

| Component | Responsibility |
| --- | --- |
| [Vue dashboard](../frontend/src/App.vue) | Collect input, show measurements, render the optional report and print the page. |
| [FastAPI](../backend/main.py) | Validate requests, handle errors, expose health and coordinate the two routes. |
| [Audit pipeline](../backend/audit.py) | Combine [HTML extraction](../backend/analyzer.py), [rules](../backend/evaluator.py), [link sampling](../backend/link_checker.py) and [PageSpeed](../backend/pagespeed.py). |
| [Report agent](../backend/agent.py) | Declare the tool, check the proposed call, invoke MCP and validate structured output. |
| [MCP server](../backend/mcp_server.py) | Expose the same audit implementation to an MCP client over local process streams. |

Function calling and MCP serve different roles here. Gemini proposes a call to a single required function. Python controls execution and uses MCP to invoke it. Gemini receives the URL and the resulting audit data, including extracted page text and links. PageSpeed receives the target URL. Only use public pages suitable for sharing with those providers.

Schema validation checks required fields, types and priority values. It cannot verify that a recommendation follows from the evidence. The five-recommendation limit is currently a prompt instruction.

## Planned report flow

The first migration step is to separate the lifetime of a measurement from the lifetime of a report. A report should describe exactly what the user saw in the dashboard.

```mermaid
flowchart TD
    UI["Vue dashboard"] -->|Analyze URL| API["FastAPI"]
    API -->|Run once| Audit["Technical audit"]
    Audit -->|Save snapshot| Store[("In-memory audit store")]
    API -->|Results and audit ID| UI
    UI -->|Request report by ID| API
    API -->|ID and summary| Flow["Private n8n webhook"]
    Flow --> Agent["n8n AI Agent"]
    Agent <--> Model["Gemini"]
    Agent -->|Streamable HTTP| MCP["Read-only MCP tools in FastAPI"]
    MCP -->|Lookup by ID| Store
    Agent --> Parser["Structured Output Parser"]
    Parser -->|Webhook response| API
```

1. **Store a snapshot.** Generate a UUID for each successful audit. Keep at most 50 snapshots for 30 minutes and evict the oldest when full. Run one FastAPI process while the store is in memory. A restart clears the snapshots.
2. **Change the report contract.** Accept an `audit_id` instead of a URL. For an unknown or expired ID, prompt the user to start a new audit. Never silently rerun it.
3. **Expose narrow tools.** Mount MCP in the FastAPI process so it can read the same store. Each tool accepts only an audit ID and returns a subset of the existing snapshot.
4. **Introduce n8n.** Send a summary and ID to a private webhook. Let the agent request details, parse its output, and validate the response again in FastAPI. Keep the current Python agent until the new path passes end-to-end tests. Export the workflow without credentials.

| Proposed MCP tool | Evidence returned |
| --- | --- |
| `get_seo_details` | Title, description, H1 count and SEO issues |
| `get_performance_details` | Mobile lab metrics, scores and unavailable measurements |
| `get_accessibility_issues` | Accessibility findings and missing alt attributes |
| `get_broken_links` | Sampled links confirmed as HTTP 404 or 410 |

## Deployment boundaries

- **Current safeguards.** The fetcher checks resolved addresses on each redirect, connects to a validated IP and limits HTML downloads to 2 MiB. The analysis route allows two concurrent audits and six starts per minute per process. These limits are shared across users.
- **Before public access.** The report route currently has no equivalent quota. Add authentication or abuse controls, request size limits and provider spending limits. CORS controls browser access only. Review provider terms for the intended audience before enabling live AI reports.
- **Public demo.** A static set of reviewed examples can demonstrate the UI without exposing an audit service or sending visitor input to external providers.
- **Future hosting.** A Linux VM with Docker Compose could run FastAPI and n8n behind HTTPS. Keep n8n administration, webhook credentials and MCP access private. Persist n8n data separately from the temporary audit store.
