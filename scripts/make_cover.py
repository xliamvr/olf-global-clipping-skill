#!/usr/bin/env python3
"""Make a 1080x1920 cover from the most detailed candidate frame.

Heuristic: among evenly spread frames (skipping the first/last 5%),
the largest JPEG is usually the sharpest/most detailed. A series label
band keeps one account's pillars recognisable in the profile grid.
Stdlib + ffmpeg only.
"""
import argparse
import os
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

FONTS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
]


def run(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr[-2000:], file=sys.stderr)
        raise SystemExit(result.returncode)


def duration(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
         "-of", "csv=p=0", path], text=True)
    return float(out.strip())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("title")
    parser.add_argument("output")
    parser.add_argument("--series", default="", help="pillar/series label, e.g. PODCAST")
    parser.add_argument("--candidates", type=int, default=8)
    parser.add_argument("--at", type=float, help="prefer frames near this second (hook/payoff)")
    parser.add_argument("--after", type=float, default=0,
                        help="skip frames before this second (use 3.5 on a finished clip so the hook banner is not in the cover)")
    args = parser.parse_args()

    font = next((f for f in FONTS if os.path.exists(f)), None)
    if not font:
        print("error: DejaVuSans-Bold.ttf not found", file=sys.stderr)
        return 1
    total = duration(args.input)
    with tempfile.TemporaryDirectory() as tmp:
        best, best_size = None, -1
        for i in range(args.candidates):
            if args.at is not None:
                t = min(max(args.at + (i - args.candidates / 2) * 0.7, 0.1), total - 0.1)
            else:
                t = args.after + (total - args.after) * (0.05 + 0.9 * (i + 0.5) / args.candidates)
            frame = os.path.join(tmp, f"cand-{i}.jpg")
            run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", args.input,
                 "-frames:v", "1", "-q:v", "2", frame])
            size = os.path.getsize(frame)
            if size > best_size:
                best, best_size = frame, size
        title_file = os.path.join(tmp, "title.txt")
        Path(title_file).write_text(
            "\n".join(textwrap.wrap(args.title.upper(), width=16)), encoding="utf-8")
        filters = (
            "split[a][b];"
            "[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            "gblur=sigma=40,eq=brightness=-0.08[bg];"
            "[b]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,"
            f"drawtext=fontfile={font}:textfile={title_file}:fontsize=88:"
            "fontcolor=white:borderw=6:bordercolor=black:line_spacing=12:"
            "x=(w-text_w)/2:y=200"
        )
        if args.series:
            series_file = os.path.join(tmp, "series.txt")
            Path(series_file).write_text(args.series.upper(), encoding="utf-8")
            filters += (
                f",drawtext=fontfile={font}:textfile={series_file}:fontsize=54:"
                "fontcolor=black:box=1:boxcolor=0xFFD700@1:boxborderw=18:"
                "x=(w-text_w)/2:y=80")
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        run(["ffmpeg", "-y", "-v", "error", "-i", best, "-vf", filters,
             "-frames:v", "1", "-q:v", "2", args.output])
    print(f"wrote {args.output} (1080x1920 cover)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
