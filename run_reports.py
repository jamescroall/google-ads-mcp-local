#!/usr/bin/env python3
from __future__ import annotations

import argparse

from google_ads_common import to_json
from reports import (
    keyword_quality_report,
    search_terms_report,
    test_connection,
    weekly_campaign_report,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run local Google Ads reports")
    parser.add_argument(
        "report",
        choices=["test", "weekly", "quality", "terms"],
        help="Which report to run",
    )
    parser.add_argument("--customer-id", default="7690046078")
    parser.add_argument("--campaign-name", default="Neurofeedback Search")
    parser.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()

    if args.report == "test":
        result = test_connection(customer_id=args.customer_id)
    elif args.report == "weekly":
        result = weekly_campaign_report(customer_id=args.customer_id)
    elif args.report == "quality":
        result = keyword_quality_report(
            customer_id=args.customer_id,
            campaign_name=args.campaign_name,
            limit=args.limit,
        )
    else:
        result = search_terms_report(customer_id=args.customer_id, limit=args.limit)

    print(to_json(result))


if __name__ == "__main__":
    main()
