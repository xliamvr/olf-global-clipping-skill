#!/usr/bin/env python3
"""Submission ledger and proof snapshots for global clipping campaigns.

Stdlib only, original Olympus Forge implementation. One JSON ledger for
every campaign: which post went to which campaign, when it was posted and
submitted, and dated analytics snapshots (views/likes/comments/shares)
kept as proof for review or payout disputes.

It refuses the mistakes that cannot be undone on global platforms:
- the same post URL submitted twice (tracking parameters are stripped
  before comparing, so ?igsh= / ?si= / utm_* do not create a "new" post)
- short share links (open them and record the full post URL instead)
- the same source moment posted again on the same account

Usage:
  submission_ledger.py add --ledger ledger.json --url URL --campaign NAME
      --account @handle --platform TikTok --source-id ID --start S --end E
      [--posted-at "2026-12-20 19:05"] [--submitted-at "..."]
      [--submission-id ID] [--file clip.mp4] [--status posted|submitted]
  submission_ledger.py update --ledger ledger.json --url URL
      [--status submitted|approved|rejected|paid] [--submission-id ID]
      [--submitted-at "..."]
  submission_ledger.py proof --ledger ledger.json --url URL --views N
      [--likes N] [--comments N] [--shares N] [--collected-at "..."]
  submission_ledger.py list --ledger ledger.json [--campaign NAME]
Exit code 0 = ok, 1 = refused/error.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

TRACKING_PARAMS = {"igsh", "si", "is_from_webapp", "feature", "ref", "s"}
SHORT_HOSTS = {"vm.tiktok.com", "vt.tiktok.com", "youtu.be"}


def normalize_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"not a valid post URL: {url!r}")
    host = parsed.netloc.lower()
    if host in SHORT_HOSTS:
        raise ValueError(
            f"short share link refused ({host}): open it and record the "
            "full post URL so duplicates can be detected")
    query = [(k, v) for k, v in parse_qsl(parsed.query)
             if k not in TRACKING_PARAMS and not k.startswith("utm_")]
    path = parsed.path.rstrip("/") or "/"
    return urlunparse((parsed.scheme, host, path, "", urlencode(query), ""))


def load_ledger(path: Path) -> dict:
    if not path.exists():
        return {"posts": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("posts"), list):
        raise ValueError("ledger must be a JSON object with a posts list")
    return data


def save_ledger(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def find_post(data: dict, url: str) -> dict | None:
    for post in data["posts"]:
        if post.get("url") == url:
            return post
    return None


def cmd_add(args) -> int:
    path = Path(args.ledger)
    data = load_ledger(path)
    url = normalize_url(args.url)
    existing = find_post(data, url)
    if existing:
        print(f"error: post already in ledger for campaign "
              f"{existing.get('campaign')!r} (status "
              f"{existing.get('status')!r}); a post is submitted once, ever",
              file=sys.stderr)
        return 1
    if args.source_id and args.start is not None and args.end is not None:
        for post in data["posts"]:
            if (post.get("account") == args.account
                    and post.get("source_id") == args.source_id
                    and post.get("start") is not None
                    and post.get("end") is not None
                    and args.start < post["end"] and post["start"] < args.end):
                print(f"error: moment {args.start}-{args.end}s of "
                      f"{args.source_id} overlaps a post already on "
                      f"{args.account} ({post.get('url')})", file=sys.stderr)
                return 1
    entry = {
        "url": url,
        "campaign": args.campaign,
        "account": args.account,
        "platform": args.platform,
        "source_id": args.source_id,
        "start": args.start,
        "end": args.end,
        "posted_at": args.posted_at,
        "submitted_at": args.submitted_at,
        "submission_id": args.submission_id,
        "status": args.status,
        "proof": [],
    }
    if args.file:
        digest = hashlib.sha256()
        with open(args.file, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                digest.update(chunk)
        entry["file"] = args.file
        entry["sha256"] = digest.hexdigest()
        for post in data["posts"]:
            if post.get("sha256") == entry["sha256"]:
                print(f"error: identical clip file already posted "
                      f"({post.get('url')}, campaign "
                      f"{post.get('campaign')!r})", file=sys.stderr)
                return 1
    data["posts"].append(entry)
    save_ledger(path, data)
    print(f"recorded: {url} -> {args.campaign} ({args.status})")
    return 0


def cmd_update(args) -> int:
    path = Path(args.ledger)
    data = load_ledger(path)
    url = normalize_url(args.url)
    post = find_post(data, url)
    if not post:
        print(f"error: post not in ledger: {url}", file=sys.stderr)
        return 1
    if args.status:
        post["status"] = args.status
    if args.submission_id:
        post["submission_id"] = args.submission_id
    if args.submitted_at:
        post["submitted_at"] = args.submitted_at
    save_ledger(path, data)
    print(f"updated: {url} status={post.get('status')}")
    return 0


def cmd_proof(args) -> int:
    path = Path(args.ledger)
    data = load_ledger(path)
    url = normalize_url(args.url)
    post = find_post(data, url)
    if not post:
        print(f"error: post not in ledger: {url}", file=sys.stderr)
        return 1
    snapshot = {
        "collected_at": args.collected_at,
        "views": args.views,
        "likes": args.likes,
        "comments": args.comments,
        "shares": args.shares,
    }
    if snapshot in post.setdefault("proof", []):
        print("proof snapshot already recorded, nothing added")
        return 0
    post["proof"].append(snapshot)
    save_ledger(path, data)
    print(f"proof recorded: {url} views={args.views} "
          f"at {args.collected_at}")
    return 0


def cmd_list(args) -> int:
    data = load_ledger(Path(args.ledger))
    posts = [p for p in data["posts"]
             if not args.campaign or p.get("campaign") == args.campaign]
    if not posts:
        print("ledger is empty" if not args.campaign
              else f"no posts for campaign {args.campaign!r}")
        return 0
    for post in posts:
        proof = post.get("proof") or []
        latest = proof[-1]["views"] if proof else "-"
        print(f"{post.get('status', '?'):>10}  {post.get('campaign')}  "
              f"{post.get('account')}  views={latest}  {post.get('url')}")
    print(f"total: {len(posts)} post(s)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add", help="record a post/submission")
    p.add_argument("--ledger", required=True)
    p.add_argument("--url", required=True)
    p.add_argument("--campaign", required=True)
    p.add_argument("--account", required=True)
    p.add_argument("--platform", required=True)
    p.add_argument("--source-id")
    p.add_argument("--start", type=float)
    p.add_argument("--end", type=float)
    p.add_argument("--posted-at")
    p.add_argument("--submitted-at")
    p.add_argument("--submission-id")
    p.add_argument("--file", help="clip file; its sha256 blocks re-posts")
    p.add_argument("--status", default="posted",
                   choices=["posted", "submitted", "approved",
                            "rejected", "paid"])
    p.set_defaults(fn=cmd_add)

    p = sub.add_parser("update", help="update status/submission fields")
    p.add_argument("--ledger", required=True)
    p.add_argument("--url", required=True)
    p.add_argument("--status",
                   choices=["posted", "submitted", "approved",
                            "rejected", "paid"])
    p.add_argument("--submission-id")
    p.add_argument("--submitted-at")
    p.set_defaults(fn=cmd_update)

    p = sub.add_parser("proof", help="append an analytics snapshot")
    p.add_argument("--ledger", required=True)
    p.add_argument("--url", required=True)
    p.add_argument("--views", type=int, required=True)
    p.add_argument("--likes", type=int)
    p.add_argument("--comments", type=int)
    p.add_argument("--shares", type=int)
    p.add_argument("--collected-at", required=True,
                   help='"YYYY-MM-DD HH:MM" in the campaign timezone')
    p.set_defaults(fn=cmd_proof)

    p = sub.add_parser("list", help="list ledger posts")
    p.add_argument("--ledger", required=True)
    p.add_argument("--campaign")
    p.set_defaults(fn=cmd_list)

    args = parser.parse_args()
    try:
        return args.fn(args)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
