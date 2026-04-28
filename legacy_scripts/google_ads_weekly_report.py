#!/usr/bin/env python3
import os
import sys
from google.ads.googleads.client import GoogleAdsClient
from datetime import datetime, timedelta

# Load config
config_file = os.getenv("GOOGLE_ADS_YAML_PATH", "./google-ads.yaml")
client = GoogleAdsClient.load_from_storage(config_file)

customer_id = "7690046078"
ga_service = client.get_service("GoogleAdsService")

# Date ranges
today = datetime.now().date()
week_ago = today - timedelta(days=7)
two_weeks_ago = today - timedelta(days=14)

# Format dates for GAQL
current_week_start = (today - timedelta(days=6)).strftime("%Y-%m-%d")
current_week_end = today.strftime("%Y-%m-%d")
prior_week_start = (two_weeks_ago).strftime("%Y-%m-%d")
prior_week_end = (week_ago).strftime("%Y-%m-%d")

def run_campaign_query(customer_id, date_start, date_end, campaign_name):
    query = f"""
    SELECT
      campaign.name,
      metrics.impressions,
      metrics.clicks,
      metrics.ctr,
      metrics.average_cpc,
      metrics.cost_micros,
      metrics.conversions
    FROM campaign
    WHERE campaign.name = '{campaign_name}'
      AND segments.date BETWEEN '{date_start}' AND '{date_end}'
    """
    
    results = ga_service.search_stream(customer_id=customer_id, query=query)
    
    data = {
        "impressions": 0,
        "clicks": 0,
        "ctr": 0,
        "avg_cpc": 0,
        "cost_micros": 0,
        "conversions": 0
    }
    
    for batch in results:
        for row in batch.results:
            metrics = row.metrics
            data["impressions"] += metrics.impressions
            data["clicks"] += metrics.clicks
            data["ctr"] += metrics.ctr
            data["avg_cpc"] += metrics.average_cpc
            data["cost_micros"] += metrics.cost_micros
            data["conversions"] += metrics.conversions
    
    # Average CTR and CPC across days
    day_count = max((datetime.strptime(date_end, "%Y-%m-%d") - datetime.strptime(date_start, "%Y-%m-%d")).days + 1, 1)
    data["ctr"] = data["ctr"] / day_count if day_count > 0 else 0
    data["avg_cpc"] = data["avg_cpc"] / day_count if day_count > 0 else 0
    
    # Convert cost from micros to dollars
    data["cost"] = data["cost_micros"] / 1_000_000
    del data["cost_micros"]
    
    return data

campaigns = ["ADHD Search", "Neurofeedback Search"]
results = {}

print(f"Querying campaigns for current week: {current_week_start} to {current_week_end}")
print(f"Querying campaigns for prior week: {prior_week_start} to {prior_week_end}\n")

for campaign in campaigns:
    current = run_campaign_query(customer_id, current_week_start, current_week_end, campaign)
    prior = run_campaign_query(customer_id, prior_week_start, prior_week_end, campaign)
    
    results[campaign] = {
        "current_week": current,
        "prior_week": prior
    }

# Output results
for campaign, data in results.items():
    curr = data["current_week"]
    prior = data["prior_week"]
    
    print(f"\n{'='*60}")
    print(f"Campaign: {campaign}")
    print(f"{'='*60}")
    print(f"\nCurrent Week ({current_week_start} to {current_week_end}):")
    print(f"  Impressions: {curr['impressions']:,}")
    print(f"  Clicks: {curr['clicks']:,}")
    print(f"  CTR: {curr['ctr']:.2%}")
    print(f"  Avg CPC: ${curr['avg_cpc']/1_000_000:.2f}")
    print(f"  Cost: ${curr['cost']:.2f}")
    print(f"  Conversions: {curr['conversions']:.0f}")
    
    print(f"\nPrior Week ({prior_week_start} to {prior_week_end}):")
    print(f"  Impressions: {prior['impressions']:,}")
    print(f"  Clicks: {prior['clicks']:,}")
    print(f"  CTR: {prior['ctr']:.2%}")
    print(f"  Avg CPC: ${prior['avg_cpc']/1_000_000:.2f}")
    print(f"  Cost: ${prior['cost']:.2f}")
    print(f"  Conversions: {prior['conversions']:.0f}")
    
    # Calculate WoW changes
    print(f"\nWeek-over-Week Change:")
    if prior['impressions'] > 0:
        impr_change = ((curr['impressions'] - prior['impressions']) / prior['impressions']) * 100
        print(f"  Impressions: {impr_change:+.1f}%")
    if prior['clicks'] > 0:
        click_change = ((curr['clicks'] - prior['clicks']) / prior['clicks']) * 100
        print(f"  Clicks: {click_change:+.1f}%")
    if prior['cost'] > 0:
        cost_change = ((curr['cost'] - prior['cost']) / prior['cost']) * 100
        print(f"  Cost: {cost_change:+.1f}%")
    if prior['conversions'] > 0:
        conv_change = ((curr['conversions'] - prior['conversions']) / prior['conversions']) * 100
        print(f"  Conversions: {conv_change:+.1f}%")
