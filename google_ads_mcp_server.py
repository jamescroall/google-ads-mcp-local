from __future__ import annotations

from typing import Optional

from mcp.server.fastmcp import FastMCP

from reports import (
    keyword_quality_report,
    search_terms_report,
    test_connection,
    weekly_campaign_report,
)

mcp = FastMCP("google-ads-local")


@mcp.tool()
def ping() -> str:
    return "google-ads-local MCP server is running"


@mcp.tool()
def google_ads_test_connection(customer_id: str = "7690046078") -> dict:
    """Test Google Ads connectivity and list campaign performance for the last 30 days."""
    return test_connection(customer_id=customer_id)


@mcp.tool()
def google_ads_weekly_campaign_report(customer_id: str = "7690046078") -> dict:
    """Return 7-day vs prior-7-day metrics for the core campaigns."""
    return weekly_campaign_report(customer_id=customer_id)


@mcp.tool()
def google_ads_keyword_quality_report(
    customer_id: str = "7690046078",
    campaign_name: str = "Neurofeedback Search",
    limit: int = 20,
) -> dict:
    """Return keyword quality scores and performance for one campaign."""
    return keyword_quality_report(
        customer_id=customer_id,
        campaign_name=campaign_name,
        limit=limit,
    )


@mcp.tool()
def google_ads_search_terms_report(
    customer_id: str = "7690046078",
    limit: int = 15,
) -> dict:
    """Return top recent search terms for the core campaigns."""
    return search_terms_report(customer_id=customer_id, limit=limit)


if __name__ == "__main__":
    mcp.run()
