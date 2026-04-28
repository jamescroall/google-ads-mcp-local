#!/usr/bin/env python3
"""Full diagnostic pull: search terms, keyword quality scores, ad status, campaign settings."""
import os
from google.ads.googleads.client import GoogleAdsClient
from datetime import datetime, timedelta

config_file = os.getenv("GOOGLE_ADS_YAML_PATH", "./google-ads.yaml")
client = GoogleAdsClient.load_from_storage(config_file)
customer_id = "7690046078"
ga_service = client.get_service("GoogleAdsService")

today = datetime.now().date()
week_ago = (today - timedelta(days=7)).strftime("%Y-%m-%d")
today_str = today.strftime("%Y-%m-%d")
two_weeks_ago = (today - timedelta(days=14)).strftime("%Y-%m-%d")

# ── 1. AD STATUS ──────────────────────────────────────────────────────────────
print("=" * 60)
print("AD STATUS")
print("=" * 60)

ad_query = """
SELECT
  campaign.name,
  ad_group.name,
  ad_group_ad.status,
  ad_group_ad.policy_summary.approval_status,
  ad_group_ad.policy_summary.review_status,
  ad_group_ad.ad.id,
  ad_group_ad.ad.type,
  ad_group_ad.ad.final_urls
FROM ad_group_ad
WHERE campaign.name IN ('ADHD Search', 'Neurofeedback Search')
ORDER BY campaign.name, ad_group_ad.status
"""

for batch in ga_service.search_stream(customer_id=customer_id, query=ad_query):
    for row in batch.results:
        print(f"Campaign: {row.campaign.name}")
        print(f"  Ad Group: {row.ad_group.name}")
        print(f"  Ad ID: {row.ad_group_ad.ad.id}")
        print(f"  Status: {row.ad_group_ad.status.name}")
        print(f"  Approval: {row.ad_group_ad.policy_summary.approval_status.name}")
        print(f"  Review: {row.ad_group_ad.policy_summary.review_status.name}")
        print()

# ── 2. KEYWORD QUALITY SCORES ─────────────────────────────────────────────────
print("=" * 60)
print("KEYWORD QUALITY SCORES")
print("=" * 60)

kw_query = f"""
SELECT
  campaign.name,
  ad_group.name,
  ad_group_criterion.keyword.text,
  ad_group_criterion.keyword.match_type,
  ad_group_criterion.status,
  ad_group_criterion.quality_info.quality_score,
  ad_group_criterion.cpc_bid_micros,
  metrics.impressions,
  metrics.clicks
FROM keyword_view
WHERE campaign.name IN ('ADHD Search', 'Neurofeedback Search')
  AND segments.date BETWEEN '{week_ago}' AND '{today_str}'
ORDER BY campaign.name, metrics.impressions DESC
"""

for batch in ga_service.search_stream(customer_id=customer_id, query=kw_query):
    for row in batch.results:
        crit = row.ad_group_criterion
        qi = crit.quality_info
        print(f"Campaign: {row.campaign.name}")
        print(f"  Keyword: [{crit.keyword.match_type.name}] {crit.keyword.text}")
        print(f"  Status: {crit.status.name}")
        print(f"  Quality Score: {qi.quality_score if qi.quality_score else 'N/A'}")
        print(f"  CPC Bid: ${crit.cpc_bid_micros / 1_000_000:.2f}")
        print(f"  Impressions (7d): {row.metrics.impressions:,} | Clicks: {row.metrics.clicks:,}")
        print()

# ── 3. SEARCH TERMS (current vs prior week) ───────────────────────────────────
print("=" * 60)
print("TOP SEARCH TERMS — CURRENT WEEK")
print("=" * 60)

st_query = f"""
SELECT
  campaign.name,
  search_term_view.search_term,
  search_term_view.status,
  metrics.impressions,
  metrics.clicks,
  metrics.ctr,
  metrics.cost_micros,
  metrics.conversions
FROM search_term_view
WHERE campaign.name IN ('ADHD Search', 'Neurofeedback Search')
  AND segments.date BETWEEN '{week_ago}' AND '{today_str}'
  AND metrics.impressions > 0
ORDER BY campaign.name, metrics.impressions DESC
LIMIT 30
"""

for batch in ga_service.search_stream(customer_id=customer_id, query=st_query):
    for row in batch.results:
        print(f"[{row.campaign.name}] \"{row.search_term_view.search_term}\"")
        print(f"  Status: {row.search_term_view.status.name} | Impr: {row.metrics.impressions} | Clicks: {row.metrics.clicks} | Cost: ${row.metrics.cost_micros/1_000_000:.2f} | Conv: {row.metrics.conversions:.0f}")

print()
print("=" * 60)
print("TOP SEARCH TERMS — PRIOR WEEK (for comparison)")
print("=" * 60)

st_prior_query = f"""
SELECT
  campaign.name,
  search_term_view.search_term,
  metrics.impressions,
  metrics.clicks,
  metrics.conversions
FROM search_term_view
WHERE campaign.name IN ('ADHD Search', 'Neurofeedback Search')
  AND segments.date BETWEEN '{two_weeks_ago}' AND '{week_ago}'
  AND metrics.impressions > 0
ORDER BY campaign.name, metrics.impressions DESC
LIMIT 30
"""

for batch in ga_service.search_stream(customer_id=customer_id, query=st_prior_query):
    for row in batch.results:
        print(f"[{row.campaign.name}] \"{row.search_term_view.search_term}\"")
        print(f"  Impr: {row.metrics.impressions} | Clicks: {row.metrics.clicks} | Conv: {row.metrics.conversions:.0f}")

# ── 4. CAMPAIGN SETTINGS ──────────────────────────────────────────────────────
print()
print("=" * 60)
print("CAMPAIGN SETTINGS & BUDGET")
print("=" * 60)

camp_query = """
SELECT
  campaign.name,
  campaign.status,
  campaign.bidding_strategy_type,
  campaign.target_cpa.target_cpa_micros,
  campaign.maximize_conversions.target_cpa_micros,
  campaign_budget.amount_micros,
  campaign_budget.total_amount_micros,
  campaign.start_date,
  campaign.end_date
FROM campaign
WHERE campaign.name IN ('ADHD Search', 'Neurofeedback Search')
"""

for batch in ga_service.search_stream(customer_id=customer_id, query=camp_query):
    for row in batch.results:
        budget = row.campaign_budget.amount_micros / 1_000_000 if row.campaign_budget.amount_micros else 0
        print(f"Campaign: {row.campaign.name}")
        print(f"  Status: {row.campaign.status.name}")
        print(f"  Bidding Strategy: {row.campaign.bidding_strategy_type.name}")
        print(f"  Daily Budget: ${budget:.2f}")
        print(f"  Start: {row.campaign.start_date} | End: {row.campaign.end_date or 'None'}")
        print()

# ── 5. NEGATIVE KEYWORDS ──────────────────────────────────────────────────────
print("=" * 60)
print("NEGATIVE KEYWORDS")
print("=" * 60)

neg_query = """
SELECT
  campaign.name,
  campaign_criterion.keyword.text,
  campaign_criterion.keyword.match_type,
  campaign_criterion.negative,
  campaign_criterion.type
FROM campaign_criterion
WHERE campaign.name IN ('ADHD Search', 'Neurofeedback Search')
  AND campaign_criterion.negative = TRUE
  AND campaign_criterion.type = 'KEYWORD'
ORDER BY campaign.name
"""

neg_count = 0
for batch in ga_service.search_stream(customer_id=customer_id, query=neg_query):
    for row in batch.results:
        neg_count += 1
        print(f"[{row.campaign.name}] [{row.campaign_criterion.keyword.match_type.name}] -{row.campaign_criterion.keyword.text}")

if neg_count == 0:
    print("No campaign-level negative keywords found.")

# Also check shared negative keyword sets
print()
print("=" * 60)
print("SHARED NEGATIVE KEYWORD SETS")
print("=" * 60)

shared_query = """
SELECT
  shared_set.name,
  shared_set.type,
  shared_set.member_count,
  shared_set.status
FROM shared_set
WHERE shared_set.type = 'NEGATIVE_KEYWORDS'
"""

for batch in ga_service.search_stream(customer_id=customer_id, query=shared_query):
    for row in batch.results:
        print(f"Set: {row.shared_set.name} | Members: {row.shared_set.member_count} | Status: {row.shared_set.status.name}")
