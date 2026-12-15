from typing import Literal
from mcp.server.fastmcp import FastMCP
from audit import run_audit

mcp = FastMCP("SitePilot AI")


@mcp.tool()
async def audit_website(
    url: Literal[
        "https://example.com",
        "https://www.python.org/",
        "https://www.wikipedia.org/"
    ]
) -> dict:
    """Analyze website performance, SEO, accessibility and broken links."""
    return await run_audit(url)


if __name__ == "__main__":
    mcp.run(transport="stdio")