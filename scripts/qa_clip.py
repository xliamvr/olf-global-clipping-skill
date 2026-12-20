#!/usr/bin/env python3
"""QA gate for a finished clip: probe, loudness, black/frozen frames.

Prints PASS/WARN/FAIL lines and writes a 3-frame contact sheet to look
at. Exit 1 on any FAIL. Stdlib + ffmpeg/ffprobe only.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def probe(path: str) -> dict:
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_format", "-show_streams", path], text=True)
    return json.loads(out)


def ffmpeg_stderr(args: list) -> str:
    return subprocess.run(["ffmpeg", "-hide_banner", *args],
                          capture_output=True, text=True).stderr


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("--sheet", help="contact sheet jpg path")
    parser.add_argument("--expect", default="1080x1920")
    args = parser.parse_args()

    info = probe(args.input)
    video = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    audio = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    duration = float(info["format"]["duration"])
    results = []

    def report(level, label, detail=""):
        results.append(level)
        print(f"{level}: {label} {detail}".rstrip())

    if not video:
        report("FAIL", "no video stream")
        return 1
    size = f"{video['width']}x{video['height']}"
    report("PASS" if size == args.expect else "FAIL", "resolution", size)
    report("PASS" if video["codec_name"] == "h264" else "WARN", "codec", video["codec_name"])
    report("PASS" if 5 <= duration <= 180 else "WARN", "duration", f"{duration:.1f}s")
    report("PASS" if audio else "WARN", "audio", "present" if audio else "missing")

    if audio:
        err = ffmpeg_stderr(["-i", args.input, "-af", "loudnorm=print_format=json",
                             "-f", "null", "-"])
        match = re.search(r'"input_i"\s*:\s*"(-?[\d.]+)"', err)
        if match:
            lufs = float(match.group(1))
            report("PASS" if -17 <= lufs <= -11 else "WARN", "loudness", f"{lufs:.1f} LUFS")

    err = ffmpeg_stderr(["-i", args.input, "-vf", "blackdetect=d=0.5:pix_th=0.10",
                         "-an", "-f", "null", "-"])
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", err)
    report("WARN" if blacks else "PASS", "black frames",
           f"{len(blacks)} segment(s)" if blacks else "none")

    err = ffmpeg_stderr(["-i", args.input, "-vf", "freezedetect=n=-60dB:d=2",
                         "-an", "-f", "null", "-"])
    freezes = re.findall(r"freeze_start: ([\d.]+)", err)
    report("WARN" if freezes else "PASS", "frozen picture",
           f"{len(freezes)} freeze(s) over 2s" if freezes else "none")

    if args.sheet:
        Path(args.sheet).parent.mkdir(parents=True, exist_ok=True)
        times = [duration * f for f in (0.05, 0.5, 0.95)]
        inputs, labels = [], []
        for i, t in enumerate(times):
            inputs += ["-ss", f"{t:.2f}", "-i", args.input]
            labels.append(f"[{i}:v]scale=360:640[v{i}]")
        graph = ";".join(labels) + ";[v0][v1][v2]hstack=inputs=3[out]"
        subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs,
                        "-filter_complex", graph, "-map", "[out]",
                        "-frames:v", "1", args.sheet], check=True)
        print(f"contact sheet: {args.sheet} (look at it before shipping)")

    verdict = "FAIL" if "FAIL" in results else ("WARN" if "WARN" in results else "PASS")
    print(f"verdict: {verdict}")
    return 1 if verdict == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
