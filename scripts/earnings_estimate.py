#!/usr/bin/env python3
"""Estimate campaign earnings from the brief's own payout numbers.

Stdlib only, original Olympus Forge implementation. This is arithmetic,
not a promise: the campaign's tracker decides which views count, budgets
run out, and a non-compliant clip earns zero. Every number here must come
from the actual brief (rate, cap, minimums, fee) — never from memory.

Usage:
  earnings_estimate.py --views 250000 --rate 1 --per 1000
      [--cap 250] [--minimum-payout 10] [--minimum-views 2000]
      [--fee-percent 10] [--flat-fee 0]
  earnings_estimate.py --views 250000 --campaign-json campaign.json
      (reads payout_rate, payout_per_views, payout_cap, minimum_payout,
       minimum_views, platform_fee_percent, flat_fee when present;
       explicit flags override the file)
"""
import argparse
import json
import sys


def estimate(views, rate, per, cap, minimum_payout, minimum_views,
             fee_percent, flat_fee):
    notes = []
    if minimum_views and views < minimum_views:
        notes.append(f"below the {minimum_views:,}-view minimum: "
                     "views do not count yet")
        return 0.0, 0.0, notes
    gross = views / per * rate + flat_fee
    if cap and gross > cap:
        notes.append(f"capped at {cap:.2f} (uncapped would be {gross:.2f})")
        gross = cap
    if minimum_payout and gross < minimum_payout:
        notes.append(f"below the {minimum_payout:.2f} minimum payout: "
                     "not payable yet")
        return gross, 0.0, notes
    net = gross * (1 - fee_percent / 100)
    if fee_percent:
        notes.append(f"platform fee {fee_percent:g}% applied")
    return gross, net, notes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--views", type=int, required=True)
    parser.add_argument("--rate", type=float,
                        help="pay per --per views, from the brief")
    parser.add_argument("--per", type=int, default=1000,
                        help="views per rate unit (1000 or 100000)")
    parser.add_argument("--cap", type=float, help="max payout per clip")
    parser.add_argument("--minimum-payout", type=float)
    parser.add_argument("--minimum-views", type=int)
    parser.add_argument("--fee-percent", type=float, default=0.0)
    parser.add_argument("--flat-fee", type=float, default=0.0,
                        help="flat fee per approved post, if the brief has one")
    parser.add_argument("--campaign-json",
                        help="read payout fields from campaign.json")
    args = parser.parse_args()

    values = {
        "rate": args.rate, "per": args.per, "cap": args.cap,
        "minimum_payout": args.minimum_payout,
        "minimum_views": args.minimum_views,
        "fee_percent": args.fee_percent, "flat_fee": args.flat_fee,
    }
    if args.campaign_json:
        with open(args.campaign_json, encoding="utf-8") as fh:
            campaign = json.load(fh)
        file_values = {
            "rate": campaign.get("payout_rate"),
            "per": campaign.get("payout_per_views"),
            "cap": campaign.get("payout_cap"),
            "minimum_payout": campaign.get("minimum_payout"),
            "minimum_views": campaign.get("minimum_views"),
            "fee_percent": campaign.get("platform_fee_percent"),
            "flat_fee": campaign.get("flat_fee"),
        }
        for key, value in file_values.items():
            if value is not None and (values[key] is None
                                      or (key in ("per", "fee_percent",
                                                  "flat_fee")
                                          and values[key] in (1000, 0.0))):
                values[key] = value
    if values["rate"] is None:
        print("error: no rate given; pass --rate from the brief or set "
              "payout_rate in campaign.json", file=sys.stderr)
        return 1
    if args.views < 0 or values["rate"] < 0 or values["per"] <= 0:
        print("error: views/rate must be >= 0 and --per must be > 0",
              file=sys.stderr)
        return 1

    gross, net, notes = estimate(
        args.views, values["rate"], values["per"], values["cap"],
        values["minimum_payout"], values["minimum_views"],
        values["fee_percent"] or 0.0, values["flat_fee"] or 0.0)
    print(f"views          : {args.views:,}")
    print(f"rate           : {values['rate']:g} per {values['per']:,} views")
    print(f"gross estimate : {gross:.2f}")
    print(f"net estimate   : {net:.2f}")
    for note in notes:
        print(f"note: {note}")
    print("Estimate only: the campaign tracker decides counted views, "
          "budgets can run out, and non-compliant clips earn zero.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
