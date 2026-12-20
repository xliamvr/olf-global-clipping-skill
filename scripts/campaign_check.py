#!/usr/bin/env python3
"""Validate a clip-campaign brief and check deliverables against it.

Stdlib only. The campaign.json is filled from the ACTUAL brief the operator
received (never invented); this script turns it into a numbered
checklist and refuses to pass a brief or caption that would get a clip
rejected: missing required hashtag/mention/link/credit, impossible
duration band, missing watermark/disclosure the brief demands, an
account that is not named, or a submit deadline nobody computed.

campaign.json shape (see examples/campaign.example.json):
  {
    "platform": "Whop / Content Rewards",
    "brand": "Example Brand",
    "accounts": ["@example.clips"],
    "duration_min": 20, "duration_max": 60,
    "required_hashtags": ["#brand", "#campaign"],
    "required_mentions": ["@brand"],
    "required_links": ["https://..."],
    "credit_line": "Source: Example Brand",
    "watermark": "BRAND",              // or null
    "disclosure": "Paid partnership",   // or null; only if brief asks
    "exclusive": true,
    "submit_deadline_minutes": 30,     // after posting; or null
    "timezone": "America/Los_Angeles"
  }

Usage:
  campaign_check.py check campaign.json [--checklist checklist.md]
  campaign_check.py caption campaign.json caption.txt
  campaign_check.py deadline campaign.json --posted "2026-12-20 19:05"
Exit code 0 = pass, 1 = errors found (warnings do not fail).
"""
import argparse
import json
import re
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def load_campaign(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError("campaign.json must be a JSON object")
    return data


def validate(c: dict) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    if not str(c.get("platform", "")).strip():
        errors.append("platform is empty: enter the campaign platform from the brief")
    accounts = c.get("accounts")
    if not isinstance(accounts, list) or not [a for a in accounts if str(a).strip()]:
        errors.append("accounts is empty: name the posting account (clips from "
                      "unregistered accounts are usually rejected)")
    dmin, dmax = c.get("duration_min"), c.get("duration_max")
    if not isinstance(dmin, (int, float)) or not isinstance(dmax, (int, float)):
        errors.append("duration_min/duration_max must be numbers of seconds from the brief")
    elif dmin <= 0 or dmax <= dmin:
        errors.append(f"duration range makes no sense: {dmin}-{dmax} seconds")
    elif dmax > 180:
        warnings.append(f"duration_max {dmax}s is long for a vertical clip; re-check the brief")
    for field, prefix in (("required_hashtags", "#"), ("required_mentions", "@")):
        items = c.get(field, [])
        if items is None:
            items = []
        if not isinstance(items, list):
            errors.append(f"{field} must be a list")
            continue
        for item in items:
            if not str(item).startswith(prefix) or " " in str(item):
                errors.append(f"{field} item is invalid: {item!r} (must start with {prefix}, no spaces)")
    links = c.get("required_links") or []
    if not isinstance(links, list):
        errors.append("required_links must be a list")
    else:
        for link in links:
            if not re.match(r"https?://\S+$", str(link)):
                errors.append(f"required_links is not a valid URL: {link!r}")
    if not str(c.get("credit_line", "")).strip():
        errors.append("credit_line is empty: every clip needs the exact source/brand "
                      "credit from the brief")
    if c.get("watermark") is not None and not str(c["watermark"]).strip():
        errors.append("watermark is set but empty: enter its text or null")
    if c.get("disclosure") is not None and not str(c["disclosure"]).strip():
        errors.append("disclosure is set but empty: enter its text or null")
    if not isinstance(c.get("exclusive"), bool):
        warnings.append("exclusive is not set (true/false): check the brief, "
                        "it decides whether multi-posting is allowed")
    deadline = c.get("submit_deadline_minutes")
    if deadline is not None and (not isinstance(deadline, (int, float)) or deadline <= 0):
        errors.append("submit_deadline_minutes must be a positive number of minutes or null")
    tz = c.get("timezone", "America/Los_Angeles")
    try:
        ZoneInfo(str(tz))
    except (ZoneInfoNotFoundError, ValueError):
        errors.append(f"unknown timezone: {tz!r}")
    if not (c.get("required_hashtags") or c.get("required_mentions")
            or c.get("required_links")):
        warnings.append("no required hashtag/mention/link: confirm the brief "
                        "really does not require any")
    return errors, warnings


def checklist_lines(c: dict) -> list[str]:
    lines = [f"# Campaign checklist: {c.get('platform', '?')}"
             + (f" — {c['brand']}" if c.get("brand") else ""), ""]
    n = 0

    def add(text):
        nonlocal n
        n += 1
        lines.append(f"{n}. [ ] {text}")

    add(f"Post only from these accounts: {', '.join(c.get('accounts') or ['?'])}")
    add(f"Clip duration {c.get('duration_min')}-{c.get('duration_max')} seconds, 1080x1920")
    if c.get("watermark"):
        add(f"Watermark \"{c['watermark']}\" is visible in the clip (render --watermark)")
    if c.get("disclosure"):
        add(f"Disclosure \"{c['disclosure']}\" appears in the opening seconds (render --disclosure)")
    add(f"Exact credit line: {c.get('credit_line', '?')}")
    for tag in c.get("required_hashtags") or []:
        add(f"Caption contains {tag}")
    for mention in c.get("required_mentions") or []:
        add(f"Caption contains mention {mention}")
    for link in c.get("required_links") or []:
        add(f"Caption contains link {link}")
    if c.get("exclusive") is True:
        add("Exclusive: this clip is NOT posted to other platforms/accounts")
    elif c.get("exclusive") is False:
        add("Multi-posting is allowed by the brief (platform variants are OK)")
    if c.get("submit_deadline_minutes"):
        add(f"Submit the link within {c['submit_deadline_minutes']} minutes of "
            f"posting (compute it: campaign_check.py deadline)")
    add("Check the anti-duplicate archive before rendering, add to it afterwards")
    add("QA gate passes and start/middle/end frames were inspected")
    return lines


def check_caption(c: dict, caption: str) -> list[str]:
    errors = []
    low = caption.lower()
    for tag in c.get("required_hashtags") or []:
        if tag.lower() not in low:
            errors.append(f"caption is missing required hashtag {tag}")
    for mention in c.get("required_mentions") or []:
        if mention.lower() not in low:
            errors.append(f"caption is missing required mention {mention}")
    for link in c.get("required_links") or []:
        if link not in caption:
            errors.append(f"caption is missing required link {link}")
    credit = str(c.get("credit_line", "")).strip()
    if credit and credit.lower() not in low:
        errors.append(f"caption is missing required credit: {credit!r}")
    return errors


def cmd_check(args) -> int:
    c = load_campaign(args.campaign)
    errors, warnings = validate(c)
    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}")
    if errors:
        print(f"FAIL: {len(errors)} errors, {len(warnings)} warnings - brief is not ready to render")
        return 1
    lines = checklist_lines(c)
    out = args.checklist or "checklist.md"
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"PASS: campaign is valid ({len(warnings)} warnings), checklist -> {out}")
    print("\n".join(lines))
    return 0


def cmd_caption(args) -> int:
    c = load_campaign(args.campaign)
    errors, _ = validate(c)
    if errors:
        for e in errors:
            print(f"error: {e}")
        print("FAIL: campaign.json itself is not valid yet, fix it first")
        return 1
    with open(args.caption_file, encoding="utf-8") as fh:
        caption = fh.read()
    errors = check_caption(c, caption)
    for e in errors:
        print(f"error: {e}")
    if errors:
        print(f"FAIL: caption does not meet the brief ({len(errors)} missing items)")
        return 1
    print("PASS: caption contains every required hashtag/mention/link/credit")
    return 0


def cmd_deadline(args) -> int:
    c = load_campaign(args.campaign)
    minutes = c.get("submit_deadline_minutes")
    if not minutes:
        print("error: this campaign has no submit_deadline_minutes in the brief",
              file=sys.stderr)
        return 1
    tz = ZoneInfo(str(c.get("timezone", "America/Los_Angeles")))
    posted = None
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M"):
        try:
            posted = datetime.strptime(args.posted, fmt).replace(tzinfo=tz)
            break
        except ValueError:
            continue
    if posted is None:
        print("error: --posted format is \"YYYY-MM-DD HH:MM\"", file=sys.stderr)
        return 1
    limit = posted + timedelta(minutes=float(minutes))
    print(f"posted  : {posted.strftime('%Y-%m-%d %H:%M %Z')}")
    print(f"deadline: {limit.strftime('%Y-%m-%d %H:%M %Z')} "
          f"({minutes} minutes after posting) - submit before this time")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("check", help="validate campaign.json, write checklist.md")
    p.add_argument("campaign")
    p.add_argument("--checklist", help="checklist output path (default checklist.md)")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("caption", help="verify a caption file against the brief")
    p.add_argument("campaign")
    p.add_argument("caption_file")
    p.set_defaults(fn=cmd_caption)
    p = sub.add_parser("deadline", help="compute the submit deadline from post time")
    p.add_argument("campaign")
    p.add_argument("--posted", required=True, help='"YYYY-MM-DD HH:MM" local time')
    p.set_defaults(fn=cmd_deadline)
    args = parser.parse_args()
    try:
        return args.fn(args)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
