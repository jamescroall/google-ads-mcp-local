#!/usr/bin/env python3
import os
"""
Google Ads performance report for ADHD Search and Neurofeedback Search campaigns.
Uses local config at os.getenv("GOOGLE_ADS_YAML_PATH", "./google-ads.yaml")
"""

import sys
from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException
from datetime import datetime, timedelta

# Initialize client
client = GoogleAdsClient.load_from_storage(
    version="v23",
    path=os.getenv("GOOGLE_ADS_YAML_PATH", "./google-ads.yaml")
)

customer_id = "7690046078"  # Bay Area Peak Performance
ga_service = client.get_service("GoogleAdsService")

# Date ranges
today = datetime.now().date()
last_7_days_start = (today - timedelta(days=7)).strftime("%Y-%m-%d")
last_7_days_end = today.strftime("%Y-%m-%d")
prior_week_start = (today - timedelta(days=14)).strftime("%Y-%m-%d")
prior_week_end = (today - timedelta(days=8)).strftime("%Y-%m-%d")

print("=" * 80)
print(f"GOOGLE ADS PERFORMANCE REPORT")
print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S PT')}")
print(f"Customer ID: {customer_id}")
print("=" * 80)
print()

# ============================================================================
# 1. CAMPAIGN-LEVEL PERFORMANCE (Last 7 Days vs Prior Week)
# ============================================================================
print("1. CAMPAIGN PERFORMANCE METRICS")
print("-" * 80)

query = f"""
SELECT
  campaign.id,
  campaign.name,
  metrics.impressions,
  metrics.clicks,
  metrics.cost_micros,
  metrics.ctr,
  metrics.average_cpc,
  metrics.conversions,
  segments.date
FROM campaign
WHERE segments.date BETWEEN '{last_7_days_start}' AND '{last_7_days_end}'
  AND campaign.name IN ('ADHD Search', 'Neurofeedback Search')
ORDER BY campaign.name, segments.date
"""

try:
    response = ga_service.search_stream(customer_id=customer_id, query=query)
    
    campaign_data = {}
    for batch in response:
        for row in batch.results:
            campaign_name = row.campaign.name
            date = row.segments.date
            metrics_key = f"{campaign_name}_{date}"
            
            if campaign_name not in campaign_data:
                campaign_data[campaign_name] = {}
            
            campaign_data[campaign_name][date] = {
                'impressions': row.metrics.impressions,
                'clicks': row.metrics.clicks,
                'cost_micros': row.metrics.cost_micros,
                'ctr': row.metrics.ctr,
                'avg_cpc': row.metrics.average_cpc,
                'conversions': row.metrics.conversions
            }
    
    # Print aggregated metrics by campaign for last 7 days
    for campaign_name in sorted(campaign_data.keys()):
        dates_data = campaign_data[campaign_name]
        
        total_impressions = sum(d['impressions'] for d in dates_data.values())
        total_clicks = sum(d['clicks'] for d in dates_data.values())
        total_cost = sum(d['cost_micros'] for d in dates_data.values()) / 1_000_000
        total_conversions = sum(d['conversions'] for d in dates_data.values())
        
        avg_ctr = (total_clicks / total_impressions * 100) if total_impressions > 0 else 0
        avg_cpc = (total_cost / total_clicks) if total_clicks > 0 else 0
        
        print(f"\n{campaign_name} (Last 7 Days: {last_7_days_start} to {last_7_days_end})")
        print(f"  Impressions:    {total_impressions:,}")
        print(f"  Clicks:         {total_clicks:,}")
        print(f"  Cost:           ${total_cost:,.2f}")
        print(f"  CTR:            {avg_ctr:.2f}%")
        print(f"  Avg CPC:        ${avg_cpc:.2f}")
        print(f"  Conversions:    {total_conversions}")
        
except GoogleAdsException as ex:
    print(f"Request failed with status code {ex.error.code().name}")
    print(f"Failure details: {ex.failure.errors}")
    sys.exit(1)

# Query prior week for comparison
print("\n\nPRIOR WEEK COMPARISON")
print("-" * 80)

query_prior = f"""
SELECT
  campaign.id,
  campaign.name,
  metrics.impressions,
  metrics.clicks,
  metrics.cost_micros,
  metrics.ctr,
  metrics.average_cpc,
  metrics.conversions
FROM campaign
WHERE segments.date BETWEEN '{prior_week_start}' AND '{prior_week_end}'
  AND campaign.name IN ('ADHD Search', 'Neurofeedback Search')
ORDER BY campaign.name
"""

try:
    response = ga_service.search_stream(customer_id=customer_id, query=query_prior)
    
    prior_data = {}
    for batch in response:
        for row in batch.results:
            campaign_name = row.campaign.name
            if campaign_name not in prior_data:
                prior_data[campaign_name] = {
                    'impressions': 0, 'clicks': 0, 'cost_micros': 0,
                    'conversions': 0
                }
            
            prior_data[campaign_name]['impressions'] += row.metrics.impressions
            prior_data[campaign_name]['clicks'] += row.metrics.clicks
            prior_data[campaign_name]['cost_micros'] += row.metrics.cost_micros
            prior_data[campaign_name]['conversions'] += row.metrics.conversions
    
    for campaign_name in sorted(campaign_data.keys()):
        this_week_impressions = sum(d['impressions'] for d in campaign_data[campaign_name].values())
        this_week_cost = sum(d['cost_micros'] for d in campaign_data[campaign_name].values()) / 1_000_000
        this_week_clicks = sum(d['clicks'] for d in campaign_data[campaign_name].values())
        this_week_conversions = sum(d['conversions'] for d in campaign_data[campaign_name].values())
        
        if campaign_name in prior_data:
            prior_impressions = prior_data[campaign_name]['impressions']
            prior_cost = prior_data[campaign_name]['cost_micros'] / 1_000_000
            prior_clicks = prior_data[campaign_name]['clicks']
            prior_conversions = prior_data[campaign_name]['conversions']
        else:
            prior_impressions = prior_cost = prior_clicks = prior_conversions = 0
        
        print(f"\n{campaign_name}")
        print(f"  Impressions:    {this_week_impressions:,} (prior: {prior_impressions:,}, {((this_week_impressions/prior_impressions - 1) * 100) if prior_impressions > 0 else 0:+.1f}%)")
        print(f"  Clicks:         {this_week_clicks:,} (prior: {prior_clicks:,}, {((this_week_clicks/prior_clicks - 1) * 100) if prior_clicks > 0 else 0:+.1f}%)")
        print(f"  Cost:           ${this_week_cost:,.2f} (prior: ${prior_cost:,.2f}, {((this_week_cost/prior_cost - 1) * 100) if prior_cost > 0 else 0:+.1f}%)")
        print(f"  Conversions:    {this_week_conversions} (prior: {prior_conversions})")

except GoogleAdsException as ex:
    print(f"Request failed with status code {ex.error.code().name}")
    print(f"Failure details: {ex.failure.errors}")

# ============================================================================
# 2. KEYWORD QUALITY SCORES FOR NEW NEUROFEEDBACK AD
# ============================================================================
print("\n\n2. KEYWORD QUALITY SCORES (Neurofeedback Ad 798125733333)")
print("-" * 80)

query_quality = f"""
SELECT
  ad_group_criterion.keyword.text,
  ad_group_criterion.keyword.match_type,
  ad_group_criterion.quality_info.quality_score,
  metrics.impressions,
  metrics.clicks,
  metrics.cost_micros,
  metrics.ctr
FROM keyword_view
WHERE segments.date BETWEEN '{last_7_days_start}' AND '{last_7_days_end}'
  AND campaign.name = 'Neurofeedback Search'
ORDER BY metrics.impressions DESC
LIMIT 20
"""

try:
    response = ga_service.search_stream(customer_id=customer_id, query=query_quality)
    
    print(f"\nTop Keywords by Impressions (Last 7 Days):\n")
    print(f"{'Keyword':<45} {'Match':<12} {'QS':<4} {'Impressions':<12} {'Clicks':<8} {'Cost':<10}")
    print("-" * 100)
    
    for batch in response:
        for row in batch.results:
            keyword = row.ad_group_criterion.keyword.text[:44]
            match_type = row.ad_group_criterion.keyword.match_type.name if row.ad_group_criterion.keyword.match_type else "N/A"
            qs = row.ad_group_criterion.quality_info.quality_score if row.ad_group_criterion.quality_info.quality_score else "N/A"
            impressions = row.metrics.impressions
            clicks = row.metrics.clicks
            cost = row.metrics.cost_micros / 1_000_000
            
            print(f"{keyword:<45} {match_type:<12} {qs:<4} {impressions:<12,} {clicks:<8} ${cost:<9.2f}")
    
except GoogleAdsException as ex:
    print(f"Request failed with status code {ex.error.code().name}")
    print(f"Failure details: {ex.failure.errors}")

# ============================================================================
# 3. TOP 15 SEARCH TERMS BY IMPRESSIONS
# ============================================================================
print("\n\n3. TOP 15 SEARCH TERMS BY IMPRESSIONS")
print("-" * 80)

query_terms = f"""
SELECT
  search_term_view.search_term,
  metrics.impressions,
  metrics.clicks,
  metrics.cost_micros,
  metrics.ctr,
  metrics.conversions
FROM search_term_view
WHERE segments.date BETWEEN '{last_7_days_start}' AND '{last_7_days_end}'
  AND campaign.name IN ('ADHD Search', 'Neurofeedback Search')
ORDER BY metrics.impressions DESC
LIMIT 15
"""

try:
    response = ga_service.search_stream(customer_id=customer_id, query=query_terms)
    
    print(f"\n{'Search Term':<50} {'Impressions':<12} {'Clicks':<8} {'CTR':<8} {'Cost':<10} {'Conv':<6}")
    print("-" * 100)
    
    for batch in response:
        for row in batch.results:
            search_term = row.search_term_view.search_term[:49]
            impressions = row.metrics.impressions
            clicks = row.metrics.clicks
            ctr = row.metrics.ctr * 100
            cost = row.metrics.cost_micros / 1_000_000
            conversions = row.metrics.conversions
            
            print(f"{search_term:<50} {impressions:<12,} {clicks:<8} {ctr:<7.2f}% ${cost:<9.2f} {int(conversions):<6}")
    
except GoogleAdsException as ex:
    print(f"Request failed with status code {ex.error.code().name}")
    print(f"Failure details: {ex.failure.errors}")

print("\n" + "=" * 80)
print("END OF REPORT")
print("=" * 80)
