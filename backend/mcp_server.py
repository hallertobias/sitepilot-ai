from mcp.server.fastmcp import FastMCP
from audit import run_audit

mcp = FastMCP("SitePilot AI")


@mcp.tool()
async def audit_website(url: str) -> dict:
    """Analyze a public website for performance, SEO, accessibility and broken links."""
    return await run_audit(url)


if __name__ == "__main__":
    mcp.run(transport="stdio")