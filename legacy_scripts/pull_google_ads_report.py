#!/usr/bin/env python3
"""
Pull Google Ads performance report for past 7 days vs prior 7 days.
Query campaigns: ADHD Search, Neurofeedback Search
Metrics: impressions, clicks, CTR, avg CPC, cost, conversions
Show week-over-week change.
"""

import os
import sys
from datetime import datetime, timedelta
from google.ads.googleads.client import GoogleAdsClient

# Initialize Google Ads client
def init_client():
    """Initialize Google Ads API client."""
    config_path = os.getenv("GOOGLE_ADS_YAML_PATH", "./google-ads.yaml")
    client = GoogleAdsClient.load_from_storage(config_path)
    return client

def fetch_campaign_data(client, customer_id, date_start, date_end):
    """Fetch campaign performance data for a date range."""
    ga_service = client.get_service("GoogleAdsService")
    
    # GAQL query for campaign metrics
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
    WHERE segments.date BETWEEN '{date_start}' AND '{date_end}'
        AND campaign.name IN ('ADHD Search', 'Neurofeedback Search')
    ORDER BY campaign.name
    """
    
    results = []
    request = client.get_type("SearchGoogleAdsRequest")
    request.customer_id = customer_id
    request.query = query
    
    response = ga_service.search(request=request)
    
    for row in response:
        campaign = row.campaign
        metrics = row.metrics
        results.append({
            'campaign_id': campaign.id,
            'campaign_name': campaign.name,
            'impressions': metrics.impressions,
            'clicks': metrics.clicks,
            'ctr': metrics.ctr,
            'avg_cpc': metrics.average_cpc / 1_000_000,  # Convert from micros
            'cost': metrics.cost_micros / 1_000_000,  # Convert from micros
            'conversions': metrics.conversions,
        })
    
    return results

def main():
    """Main function."""
    # Setup dates
    today = datetime(2026, 3, 30)  # Monday, March 30, 2026
    
    # Past 7 days: March 23-29, 2026
    past_end = today - timedelta(days=1)  # March 29
    past_start = past_end - timedelta(days=6)  # March 23
    
    # Prior 7 days: March 16-22, 2026
    prior_end = past_start - timedelta(days=1)  # March 22
    prior_start = prior_end - timedelta(days=6)  # March 16
    
    date_past_start = past_start.strftime("%Y-%m-%d")
    date_past_end = past_end.strftime("%Y-%m-%d")
    date_prior_start = prior_start.strftime("%Y-%m-%d")
    date_prior_end = prior_end.strftime("%Y-%m-%d")
    
    print(f"[DEBUG] Past 7 days: {date_past_start} to {date_past_end}")
    print(f"[DEBUG] Prior 7 days: {date_prior_start} to {date_prior_end}")
    
    # Initialize client
    try:
        client = init_client()
    except Exception as e:
        print(f"ERROR: Failed to initialize Google Ads client: {e}", file=sys.stderr)
        sys.exit(1)
    
    customer_id = "7690046078"  # Remove dashes if any
    
    # Fetch data
    try:
        past_data = fetch_campaign_data(client, customer_id, date_past_start, date_past_end)
        prior_data = fetch_campaign_data(client, customer_id, date_prior_start, date_prior_end)
    except Exception as e:
        print(f"ERROR: Failed to fetch campaign data: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Aggregate by campaign
    campaigns = {}
    
    for row in past_data:
        name = row['campaign_name']
        if name not in campaigns:
            campaigns[name] = {}
        campaigns[name]['past'] = row
    
    for row in prior_data:
        name = row['campaign_name']
        if name not in campaigns:
            campaigns[name] = {}
        campaigns[name]['prior'] = row
    
    # Generate report
    print("\n" + "="*70)
    print("GOOGLE ADS PERFORMANCE REPORT")
    print(f"Past 7 days: {date_past_start} to {date_past_end}")
    print(f"Prior 7 days: {date_prior_start} to {date_prior_end}")
    print("="*70 + "\n")
    
    anomalies = []
    
    for campaign_name in sorted(campaigns.keys()):
        data = campaigns[campaign_name]
        past = data.get('past', {})
        prior = data.get('prior', {})
        
        print(f"📊 {campaign_name}")
        print("-" * 70)
        
        if not past:
            print("  [NO DATA FOR PAST PERIOD]")
            print()
            continue
        
        # Calculate metrics
        metrics_past = {
            'impressions': past.get('impressions', 0),
            'clicks': past.get('clicks', 0),
            'ctr': past.get('ctr', 0),
            'avg_cpc': past.get('avg_cpc', 0),
            'cost': past.get('cost', 0),
            'conversions': past.get('conversions', 0),
        }
        
        metrics_prior = {
            'impressions': prior.get('impressions', 0) if prior else 0,
            'clicks': prior.get('clicks', 0) if prior else 0,
            'ctr': prior.get('ctr', 0) if prior else 0,
            'avg_cpc': prior.get('avg_cpc', 0) if prior else 0,
            'cost': prior.get('cost', 0) if prior else 0,
            'conversions': prior.get('conversions', 0) if prior else 0,
        }
        
        # Calculate week-over-week changes
        def pct_change(current, prior_val):
            if prior_val == 0:
                return 0 if current == 0 else 999
            return ((current - prior_val) / prior_val) * 100
        
        changes = {
            'impressions': pct_change(metrics_past['impressions'], metrics_prior['impressions']),
            'clicks': pct_change(metrics_past['clicks'], metrics_prior['clicks']),
            'ctr': metrics_past['ctr'] - metrics_prior['ctr'],
            'avg_cpc': pct_change(metrics_past['avg_cpc'], metrics_prior['avg_cpc']),
            'cost': pct_change(metrics_past['cost'], metrics_prior['cost']),
            'conversions': pct_change(metrics_past['conversions'], metrics_prior['conversions']),
        }
        
        # Print metrics
        print(f"  Impressions:  {metrics_past['impressions']:>8}  (prev: {metrics_prior['impressions']:>8})  {changes['impressions']:+.1f}%")
        print(f"  Clicks:       {metrics_past['clicks']:>8}  (prev: {metrics_prior['clicks']:>8})  {changes['clicks']:+.1f}%")
        print(f"  CTR:          {metrics_past['ctr']:>7.2%}  (prev: {metrics_prior['ctr']:>7.2%})  {changes['ctr']:+.2%}")
        print(f"  Avg CPC:      ${metrics_past['avg_cpc']:>7.2f}  (prev: ${metrics_prior['avg_cpc']:>7.2f})  {changes['avg_cpc']:+.1f}%")
        print(f"  Cost:         ${metrics_past['cost']:>7.2f}  (prev: ${metrics_prior['cost']:>7.2f})  {changes['cost']:+.1f}%")
        print(f"  Conversions:  {metrics_past['conversions']:>7.1f}  (prev: {metrics_prior['conversions']:>7.1f})  {changes['conversions']:+.1f}%")
        
        # Flag anomalies
        if abs(changes['ctr']) > 0.5:
            anomalies.append(f"{campaign_name}: CTR changed {changes['ctr']:+.2%}")
        if abs(changes['avg_cpc']) > 20:
            anomalies.append(f"{campaign_name}: Avg CPC changed {changes['avg_cpc']:+.1f}%")
        if changes['cost'] < -30:
            anomalies.append(f"{campaign_name}: Cost dropped {changes['cost']:.1f}% (possible pause/issue)")
        if metrics_past['clicks'] > 0 and metrics_past['conversions'] == 0:
            anomalies.append(f"{campaign_name}: No conversions despite {metrics_past['clicks']} clicks")
        
        print()
    
    # Summary and anomalies
    print("=" * 70)
    if anomalies:
        print("⚠️  ANOMALIES WORTH FLAGGING:")
        for anomaly in anomalies:
            print(f"  • {anomaly}")
    else:
        print("✓ No major anomalies detected.")
    
    print("\n" + "="*70)
    print("RECOMMENDATION FOR JAMES:")
    print("-" * 70)
    print("Review the week-over-week trends above. Focus on:")
    print("  1. Any CTR drops > 0.5% (quality score or auction change?)")
    print("  2. Cost per conversion (conversions ÷ cost)")
    print("  3. Whether ad spend adjustments align with budget goals")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
