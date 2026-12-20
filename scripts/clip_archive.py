#!/usr/bin/env python3
"""Anti-duplicate archive for clips already made/posted. Stdlib only.

One JSON object per line: source_id, start, end, title, campaign,
account, posted_at. Check before rendering so the same moment is never
clipped twice for the same account, even across campaign platforms.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path


def words(text: str) -> set:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return set(re.sub(r"[^a-z0-9 ]", " ", text.lower()).split())


def load(path: str) -> list:
    p = Path(path)
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def check(archive: list, source_id: str, start: float, end: float, title: str) -> list:
    hits = []
    title_words = words(title)
    for entry in archive:
        same_source = entry.get("source_id") == source_id
        overlap = 0.0
        if same_source:
            overlap = max(0.0, min(end, float(entry["end"])) - max(start, float(entry["start"])))
        entry_words = words(entry.get("title", ""))
        similar_title = bool(title_words and entry_words) and (
            title_words <= entry_words or entry_words <= title_words
            or len(title_words & entry_words) >= max(1, len(title_words) - 1))
        if overlap > 0 or (same_source and similar_title):
            hits.append({**entry, "overlap_seconds": round(overlap, 1)})
    return hits


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("archive"); c.add_argument("source_id")
    c.add_argument("start", type=float); c.add_argument("end", type=float)
    c.add_argument("title")
    a = sub.add_parser("add")
    a.add_argument("archive"); a.add_argument("source_id")
    a.add_argument("start", type=float); a.add_argument("end", type=float)
    a.add_argument("title")
    a.add_argument("--campaign", default=""); a.add_argument("--account", default="")
    a.add_argument("--posted-at", default="")
    args = parser.parse_args()

    if args.cmd == "check":
        hits = check(load(args.archive), args.source_id, args.start, args.end, args.title)
        if hits:
            print("PERNAH:")
            for hit in hits:
                print(f"- {hit.get('title')} [{hit.get('start')}-{hit.get('end')}s] "
                      f"campaign={hit.get('campaign','')} overlap={hit['overlap_seconds']}s")
            return 2
        print("NEW: not in the archive yet")
        return 0

    entry = {"source_id": args.source_id, "start": args.start, "end": args.end,
             "title": args.title, "campaign": args.campaign,
             "account": args.account, "posted_at": args.posted_at}
    with open(args.archive, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"archive entry added: {args.title}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
