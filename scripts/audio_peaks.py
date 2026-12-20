#!/usr/bin/env python3
"""Volume-spike and chat-density peaks for OLF Global Clipping. Stdlib only.

Two audience-energy signals for long streams/VODs, where a Most Replayed
heatmap often does not exist:

  volume  decode the audio with ffmpeg, measure RMS loudness per second,
          and report the seconds that jump above the median (shouting,
          laughter, a clutch moment, a drop). Score 0-10 per peak, ready
          to drop into rank_moments.py as the `volume` signal.
  chat    read a chat replay file and report 10-second windows where
          message density explodes. Score 0-10, ready as the `chat`
          signal. Accepts yt-dlp live-chat JSONL (replayChatItemAction /
          videoOffsetTimeMsec), a JSON list, or JSONL of simple objects
          with a t / time / timestamp / offset field in seconds
          (timestamp_ms / offset_ms in milliseconds also work).

Examples:
  python3 audio_peaks.py vod.mp4                 # volume peaks, text+JSON
  python3 audio_peaks.py vod.mp4 --json peaks.json --top 15
  python3 audio_peaks.py --chat chat.live_chat.json --json chat.json
"""
import argparse
import json
import math
import statistics
import subprocess
import sys

SAMPLE_RATE = 16000


def rms_per_second(path: str) -> list[float]:
    """Decode to mono s16le via ffmpeg, return RMS dBFS per second."""
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1",
           "-ar", str(SAMPLE_RATE), "-f", "s16le", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    per_second = []
    chunk_bytes = SAMPLE_RATE * 2  # 1s of s16
    while True:
        raw = proc.stdout.read(chunk_bytes)
        if not raw:
            break
        n = len(raw) // 2
        if n == 0:
            break
        total = 0.0
        for i in range(n):
            v = int.from_bytes(raw[2 * i:2 * i + 2], "little", signed=True)
            total += v * v
        rms = math.sqrt(total / n) / 32768.0
        per_second.append(20 * math.log10(rms) if rms > 0 else -90.0)
        if len(raw) < chunk_bytes:
            break
    proc.wait()
    if proc.returncode != 0:
        err = proc.stderr.read().decode("utf-8", "replace")[-1000:]
        raise RuntimeError(f"ffmpeg could not decode audio from {path}: {err}")
    if not per_second:
        raise RuntimeError(f"no audio decoded from {path} (file has no audio track?)")
    return per_second


def pick_peaks(values: list[float], top: int, min_gap: int,
               min_rel: float) -> list[dict]:
    """Local maxima above median+min_rel, strongest first, min_gap apart.
    Score maps relative jump to 0-10 (12 dB or 6x density = 10)."""
    median = statistics.median(values)
    order = sorted(range(len(values)), key=lambda i: values[i], reverse=True)
    chosen = []
    for i in order:
        rel = values[i] - median
        if rel < min_rel:
            break
        if any(abs(i - c["index"]) < min_gap for c in chosen):
            continue
        chosen.append({"index": i, "value": values[i], "rel": rel})
        if len(chosen) >= top:
            break
    return median, sorted(chosen, key=lambda c: c["index"])


def volume_peaks(path: str, top: int) -> dict:
    db = rms_per_second(path)
    median, peaks = pick_peaks(db, top=top, min_gap=5, min_rel=4.0)
    out = []
    for p in peaks:
        out.append({
            "t": p["index"],
            "dbfs": round(p["value"], 1),
            "db_above_median": round(p["rel"], 1),
            "score": round(min(10.0, p["rel"] / 12.0 * 10), 1),
        })
    return {"signal": "volume", "source": path, "seconds": len(db),
            "median_dbfs": round(median, 1), "peaks": out}


def chat_times(path: str) -> list[float]:
    """Extract message times (seconds) from common chat replay shapes."""
    times = []
    with open(path, encoding="utf-8") as fh:
        text = fh.read().strip()
    records = []
    try:
        parsed = json.loads(text)
        records = parsed if isinstance(parsed, list) else [parsed]
    except json.JSONDecodeError:
        for line in text.splitlines():
            line = line.strip()
            if line:
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    for rec in records:
        if not isinstance(rec, dict):
            continue
        action = rec.get("replayChatItemAction")
        if isinstance(action, dict) and "videoOffsetTimeMsec" in action:
            try:
                times.append(float(action["videoOffsetTimeMsec"]) / 1000.0)
                continue
            except (TypeError, ValueError):
                pass
        for key in ("t", "time", "timestamp", "offset", "video_offset"):
            if isinstance(rec.get(key), (int, float)):
                times.append(float(rec[key]))
                break
        else:
            for key in ("timestamp_ms", "offset_ms", "time_ms"):
                if isinstance(rec.get(key), (int, float)):
                    times.append(float(rec[key]) / 1000.0)
                    break
    if not times:
        raise RuntimeError(
            f"no message times found in {path}; expected yt-dlp live-chat "
            "JSONL or objects with t/time/timestamp/offset in seconds")
    return sorted(times)


def chat_peaks(path: str, top: int, window: int = 10) -> dict:
    times = chat_times(path)
    last = int(times[-1]) // window + 1
    counts = [0] * last
    for t in times:
        if t >= 0:
            counts[int(t) // window] += 1
    # Work in log2 density so pick_peaks' relative jump means doublings.
    logged = [math.log2(c + 1) for c in counts]
    median_log, peaks = pick_peaks(logged, top=top, min_gap=3, min_rel=1.0)
    out = []
    for p in peaks:
        out.append({
            "t": p["index"] * window,
            "window_seconds": window,
            "messages": counts[p["index"]],
            "doublings_above_median": round(p["rel"], 2),
            "score": round(min(10.0, p["rel"] / 2.6 * 10), 1),
        })
    return {"signal": "chat", "source": path, "messages": len(times),
            "median_messages_per_window": round(2 ** median_log - 1, 1),
            "peaks": out}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", help="audio/video file for volume peaks")
    parser.add_argument("--chat", help="chat replay file for chat-density peaks")
    parser.add_argument("--top", type=int, default=15)
    parser.add_argument("--json", help="also write the full result JSON here")
    args = parser.parse_args()
    if not args.input and not args.chat:
        parser.error("give an audio/video file and/or --chat FILE")

    results = []
    try:
        if args.input:
            results.append(volume_peaks(args.input, args.top))
        if args.chat:
            results.append(chat_peaks(args.chat, args.top))
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    for res in results:
        if res["signal"] == "volume":
            print(f"volume: {res['seconds']}s audio, median {res['median_dbfs']} dBFS, "
                  f"{len(res['peaks'])} peak(s)")
            for p in res["peaks"]:
                print(f"  t={p['t']:>6}s  {p['dbfs']:>6} dBFS  "
                      f"+{p['db_above_median']} dB  score {p['score']}")
        else:
            print(f"chat: {res['messages']} messages, median "
                  f"{res['median_messages_per_window']}/10s, {len(res['peaks'])} peak(s)")
            for p in res["peaks"]:
                print(f"  t={p['t']:>6}s  {p['messages']:>5} msgs/10s  "
                      f"+{p['doublings_above_median']} doublings  score {p['score']}")
    if args.json:
        payload = results[0] if len(results) == 1 else results
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
        print(f"wrote {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
