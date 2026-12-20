#!/usr/bin/env python3
"""Rank clip candidates for OLF Global Clipping. Stdlib only.

Input JSON: list of candidates, each:
  {"id": "c1", "start": 123.0, "end": 165.0, "title": "...",
   "signals": {"heatmap": 0-10, "comments": 0-10, "volume": 0-10,
               "chat": 0-10, "hook": 0-10, "payoff": 0-10,
               "emotion": 0-10, "standalone": 0-10, "clarity": 0-10},
Volume/chat scores come from audio_peaks.py (loudness spikes and
chat-replay density on long streams where no heatmap exists).
   "penalties": {"mid_thought_start": 0-10, "weak_ending": 0-10,
                 "needs_context": 0-10}}
Missing signals are treated as unknown and the remaining weights are
renormalized, so a video without a Most Replayed heatmap still ranks
fairly on transcript signals alone.
"""
import argparse
import json
import sys

WEIGHTS = {
    "heatmap": 0.20,     # real audience replay behaviour
    "comments": 0.11,    # timestamped comment density/sentiment
    "volume": 0.10,      # loudness spike (audio_peaks.py): shout/laugh/clutch
    "chat": 0.08,        # chat-replay density spike (audio_peaks.py --chat)
    "hook": 0.18,        # first-3-seconds stopping power
    "payoff": 0.13,      # the moment delivers a complete point
    "emotion": 0.08,     # surprise, humour, tension, awe
    "standalone": 0.08,  # makes sense with zero prior context
    "clarity": 0.04,     # clean audio, one speaker, readable topic
}
PENALTY_WEIGHT = 0.06  # per penalty point, subtracted from 0-10 score


def duration_factor(seconds: float) -> float:
    """Sweet spot 20-60s. Gentle falloff outside it, never zero."""
    if 20 <= seconds <= 60:
        return 1.0
    if seconds < 20:
        return max(0.55, 0.55 + 0.45 * (seconds / 20))
    return max(0.5, 1.0 - (seconds - 60) / 240)


def score(candidate: dict) -> dict:
    signals = candidate.get("signals", {})
    known = {k: float(v) for k, v in signals.items() if k in WEIGHTS and v is not None}
    if not known:
        raise ValueError(f"candidate {candidate.get('id')}: no known signals")
    total_weight = sum(WEIGHTS[k] for k in known)
    base = sum(WEIGHTS[k] * v for k, v in known.items()) / total_weight
    penalties = candidate.get("penalties", {})
    penalty = PENALTY_WEIGHT * sum(float(v) for v in penalties.values())
    duration = float(candidate["end"]) - float(candidate["start"])
    if duration <= 0:
        raise ValueError(f"candidate {candidate.get('id')}: end must be after start")
    final = max(0.0, (base - penalty) * duration_factor(duration))
    return {
        **candidate,
        "duration": round(duration, 2),
        "base_score": round(base, 2),
        "penalty": round(penalty, 2),
        "score": round(final, 2),
        "signals_used": sorted(known),
    }


def suppress_overlaps(ranked: list, max_overlap_ratio: float = 0.5) -> list:
    kept = []
    for cand in ranked:
        clash = False
        for other in kept:
            overlap = max(0.0, min(cand["end"], other["end"]) - max(cand["start"], other["start"]))
            shorter = min(cand["duration"], other["duration"])
            if shorter and overlap / shorter > max_overlap_ratio:
                clash = True
                break
        cand["overlap_suppressed"] = clash
        if not clash:
            kept.append(cand)
    return ranked


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="candidates JSON file")
    parser.add_argument("--top", type=int, default=10, help="how many to print")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args()

    with open(args.input, encoding="utf-8") as fh:
        candidates = json.load(fh)
    ranked = sorted((score(c) for c in candidates), key=lambda c: c["score"], reverse=True)
    ranked = suppress_overlaps(ranked)

    if args.json:
        print(json.dumps(ranked[: args.top], indent=2, ensure_ascii=False))
        return 0
    for i, cand in enumerate(ranked[: args.top], 1):
        flag = " [overlap, skip]" if cand["overlap_suppressed"] else ""
        print(
            f"{i}. score {cand['score']:.2f}  {cand['start']:.1f}-{cand['end']:.1f}s "
            f"({cand['duration']:.0f}s)  {cand.get('title', cand.get('id', ''))}{flag}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
