from __future__ import annotations

from typing import Any, Dict, List

from google_ads_common import (
    DEFAULT_CAMPAIGNS,
    DEFAULT_CUSTOMER_ID,
    campaign_filter,
    date_ranges,
    load_client,
    run_search_stream,
)


def test_connection(customer_id: str = DEFAULT_CUSTOMER_ID) -> Dict[str, Any]:
    client = load_client()
    query = """
    SELECT
      campaign.id,
      campaign.name,
      campaign.status,
      campaign.advertising_channel_type,
      metrics.impressions,
      metrics.clicks,
      metrics.cost_micros,
      metrics.conversions,
      metrics.cost_per_conversion
    FROM campaign
    WHERE segments.date DURING LAST_30_DAYS
      AND campaign.status != 'REMOVED'
    ORDER BY metrics.cost_micros DESC
    """
    rows = run_search_stream(client, customer_id, query)
    campaigns = []
    for row in rows:
        campaigns.append({
            "id": row.campaign.id,
            "name": row.campaign.name,
            "status": row.campaign.status.name,
            "channel_type": row.campaign.advertising_channel_type.name,
            "impressions": row.metrics.impressions,
            "clicks": row.metrics.clicks,
            "cost": row.metrics.cost_micros / 1_000_000,
            "conversions": row.metrics.conversions,
            "cost_per_conversion": (row.metrics.cost_per_conversion / 1_000_000) if row.metrics.conversions > 0 else 0,
        })
    return {"customer_id": customer_id, "campaigns": campaigns}


def weekly_campaign_report(customer_id: str = DEFAULT_CUSTOMER_ID, campaigns: List[str] | None = None) -> Dict[str, Any]:
    client = load_client()
    dr = date_ranges()
    filter_sql = campaign_filter(campaigns)

    def fetch(start: str, end: str) -> Dict[str, Dict[str, Any]]:
        query = f"""
        SELECT
          campaign.id,
          campaign.name,
          metrics.impressions,
          metrics.clicks,
          metrics.ctr,
          metrics.average_cpc,
          metrics.cost_micros,
          metrics.conversions
        FROM campaign
        WHERE segments.date BETWEEN '{start}' AND '{end}'
          AND {filter_sql}
        ORDER BY campaign.name
        """
        rows = run_search_stream(client, customer_id, query)
        grouped: Dict[str, Dict[str, Any]] = {}
        for row in rows:
            name = row.campaign.name
            current = grouped.setdefault(name, {
                "campaign_id": row.campaign.id,
                "campaign_name": name,
                "impressions": 0,
                "clicks": 0,
                "cost": 0.0,
                "conversions": 0.0,
            })
            current["impressions"] += row.metrics.impressions
            current["clicks"] += row.metrics.clicks
            current["cost"] += row.metrics.cost_micros / 1_000_000
            current["conversions"] += row.metrics.conversions
        for record in grouped.values():
            record["ctr"] = (record["clicks"] / record["impressions"]) if record["impressions"] else 0
            record["avg_cpc"] = (record["cost"] / record["clicks"]) if record["clicks"] else 0
        return grouped

    current = fetch(dr["last_7_start"], dr["last_7_end"])
    prior = fetch(dr["prior_7_start"], dr["prior_7_end"])
    names = sorted(set(current) | set(prior) | set(campaigns or DEFAULT_CAMPAIGNS))

    def pct_change(now: float, before: float) -> float | None:
        if before == 0:
            return None if now == 0 else 999.0
        return ((now - before) / before) * 100

    results = []
    for name in names:
        now = current.get(name, {"campaign_name": name, "impressions": 0, "clicks": 0, "cost": 0.0, "conversions": 0.0, "ctr": 0.0, "avg_cpc": 0.0})
        before = prior.get(name, {"campaign_name": name, "impressions": 0, "clicks": 0, "cost": 0.0, "conversions": 0.0, "ctr": 0.0, "avg_cpc": 0.0})
        results.append({
            "campaign": name,
            "current": now,
            "prior": before,
            "changes": {
                "impressions_pct": pct_change(now["impressions"], before["impressions"]),
                "clicks_pct": pct_change(now["clicks"], before["clicks"]),
                "cost_pct": pct_change(now["cost"], before["cost"]),
                "conversions_pct": pct_change(now["conversions"], before["conversions"]),
                "ctr_delta": now["ctr"] - before["ctr"],
                "avg_cpc_pct": pct_change(now["avg_cpc"], before["avg_cpc"]),
            },
        })

    return {
        "customer_id": customer_id,
        "date_ranges": dr,
        "campaigns": results,
    }


def keyword_quality_report(customer_id: str = DEFAULT_CUSTOMER_ID, campaign_name: str = "Neurofeedback Search", limit: int = 20) -> Dict[str, Any]:
    client = load_client()
    dr = date_ranges()
    query = f"""
    SELECT
      ad_group_criterion.keyword.text,
      ad_group_criterion.keyword.match_type,
      ad_group_criterion.quality_info.quality_score,
      metrics.impressions,
      metrics.clicks,
      metrics.cost_micros,
      metrics.ctr
    FROM keyword_view
    WHERE segments.date BETWEEN '{dr['last_7_start']}' AND '{dr['last_7_end']}'
      AND campaign.name = '{campaign_name}'
    ORDER BY metrics.impressions DESC
    LIMIT {int(limit)}
    """
    rows = run_search_stream(client, customer_id, query)
    data = []
    for row in rows:
        data.append({
            "keyword": row.ad_group_criterion.keyword.text,
            "match_type": row.ad_group_criterion.keyword.match_type.name,
            "quality_score": row.ad_group_criterion.quality_info.quality_score,
            "impressions": row.metrics.impressions,
            "clicks": row.metrics.clicks,
            "cost": row.metrics.cost_micros / 1_000_000,
            "ctr": row.metrics.ctr,
        })
    return {"customer_id": customer_id, "campaign_name": campaign_name, "keywords": data}


def search_terms_report(customer_id: str = DEFAULT_CUSTOMER_ID, campaigns: List[str] | None = None, limit: int = 15) -> Dict[str, Any]:
    client = load_client()
    dr = date_ranges()
    filter_sql = campaign_filter(campaigns)
    query = f"""
    SELECT
      campaign.name,
      search_term_view.search_term,
      metrics.impressions,
      metrics.clicks,
      metrics.cost_micros,
      metrics.ctr,
      metrics.conversions
    FROM search_term_view
    WHERE segments.date BETWEEN '{dr['last_7_start']}' AND '{dr['last_7_end']}'
      AND {filter_sql}
    ORDER BY metrics.impressions DESC
    LIMIT {int(limit)}
    """
    rows = run_search_stream(client, customer_id, query)
    data = []
    for row in rows:
        data.append({
            "campaign": row.campaign.name,
            "search_term": row.search_term_view.search_term,
            "impressions": row.metrics.impressions,
            "clicks": row.metrics.clicks,
            "ctr": row.metrics.ctr,
            "cost": row.metrics.cost_micros / 1_000_000,
            "conversions": row.metrics.conversions,
        })
    return {"customer_id": customer_id, "search_terms": data}
