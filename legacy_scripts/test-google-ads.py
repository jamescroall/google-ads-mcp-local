#!/usr/bin/env python3
import os
"""Test Google Ads API connection and pull campaign data"""

from google.ads.googleads.client import GoogleAdsClient
import sys

CUSTOMER_ID = "7690046078"

try:
    # Load credentials from yaml
    client = GoogleAdsClient.load_from_storage(os.getenv("GOOGLE_ADS_YAML_PATH", "./google-ads.yaml"))
    ga_service = client.get_service("GoogleAdsService")
    
    print("✅ Connected to Google Ads API")
    print(f"📊 Querying campaigns for account {CUSTOMER_ID}...")
    print()
    
    # Query campaigns with last 30 days performance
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
    
    response = ga_service.search(customer_id=CUSTOMER_ID, query=query)
    
    print("Campaign Performance (Last 30 Days)")
    print("=" * 80)
    
    for row in response:
        campaign = row.campaign
        metrics = row.metrics
        
        cost = metrics.cost_micros / 1_000_000
        conversions = metrics.conversions
        cpa = (metrics.cost_per_conversion / 1_000_000) if conversions > 0 else 0
        
        status_icon = "✅" if campaign.status.name == "ENABLED" else "⏸️"
        
        print(f"{status_icon} {campaign.name}")
        print(f"   Cost: ${cost:,.2f} | Clicks: {metrics.clicks:,} | Impressions: {metrics.impressions:,}")
        print(f"   Conversions: {conversions:.1f} | CPA: ${cpa:,.2f}")
        print()
    
    print("=" * 80)
    print("✅ SUCCESS! Google Ads API is working.")
    
except Exception as e:
    print(f"❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
