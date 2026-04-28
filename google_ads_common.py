from __future__ import annotations

import json
import os
from datetime import date, timedelta
from typing import Any, Dict, List

from google.ads.googleads.client import GoogleAdsClient

DEFAULT_CUSTOMER_ID = os.getenv("GOOGLE_ADS_CUSTOMER_ID", "7690046078")
DEFAULT_CONFIG_PATH = os.getenv(
    "GOOGLE_ADS_YAML_PATH",
    os.path.join(os.path.dirname(__file__), "google-ads.yaml"),
)
DEFAULT_CAMPAIGNS = ["ADHD Search", "Neurofeedback Search"]


def load_client(config_path: str = DEFAULT_CONFIG_PATH) -> GoogleAdsClient:
    return GoogleAdsClient.load_from_storage(path=config_path, version="v23")


def get_service(client: GoogleAdsClient):
    return client.get_service("GoogleAdsService")


def iso(d: date) -> str:
    return d.strftime("%Y-%m-%d")


def date_ranges() -> Dict[str, str]:
    today = date.today()
    return {
        "today": iso(today),
        "last_7_start": iso(today - timedelta(days=7)),
        "last_7_end": iso(today),
        "prior_7_start": iso(today - timedelta(days=14)),
        "prior_7_end": iso(today - timedelta(days=8)),
    }


def campaign_filter(campaigns: List[str] | None = None) -> str:
    names = campaigns or DEFAULT_CAMPAIGNS
    quoted = ", ".join(repr(name) for name in names)
    return f"campaign.name IN ({quoted})"


def run_search_stream(client: GoogleAdsClient, customer_id: str, query: str) -> List[Any]:
    rows: List[Any] = []
    service = get_service(client)
    for batch in service.search_stream(customer_id=customer_id, query=query):
        rows.extend(batch.results)
    return rows


def to_json(data: Any) -> str:
    return json.dumps(data, indent=2, default=str)
