#!/usr/bin/env python3
"""Split a long video into a labelled PART 1/2/3 vertical series.

Boundaries snap to the nearest detected silence around each target
length, so parts end between sentences instead of mid-word. Mechanical
equal cuts are the fallback only when no silence is near. A final part
under 3 seconds merges into the previous one. Stdlib + ffmpeg only.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


def run(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr[-2000:], file=sys.stderr)
        raise SystemExit(result.returncode)
    return result


def duration(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
         "-of", "csv=p=0", path], text=True)
    return float(out.strip())


def silences(path: str) -> list:
    err = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", path, "-af",
         "silencedetect=noise=-35dB:d=0.35", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    return [(s + e) / 2 for s, e in zip(starts, ends)]


def plan(total: float, per: float, mids: list) -> list:
    bounds, start = [], 0.0
    while total - start > per * 1.15:
        target = start + per
        near = [m for m in mids if abs(m - target) <= per * 0.25 and m > start + 5]
        cut = min(near, key=lambda m: abs(m - target)) if near else target
        bounds.append((start, cut))
        start = cut
    if bounds and total - start < 3:
        bounds[-1] = (bounds[-1][0], total)
    else:
        bounds.append((start, total))
    return bounds


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("outdir")
    parser.add_argument("--per", type=float, default=45, help="target seconds per part")
    parser.add_argument("--mode", choices=["crop", "blur"], default="blur")
    parser.add_argument("--no-label", action="store_true")
    args = parser.parse_args()
    if not 10 <= args.per <= 300:
        print("error: --per must be 10-300 seconds", file=sys.stderr)
        return 1

    total = duration(args.input)
    parts = plan(total, args.per, silences(args.input))
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    font = next((f for f in FONTS if Path(f).exists()), None)
    summary = []
    for i, (start, end) in enumerate(parts, 1):
        if args.mode == "crop":
            graph = "[0:v]crop=ih*9/16:ih,scale=1080:1920[base]"
        else:
            graph = ("[0:v]split=2[bg][fg];"
                     "[bg]scale=1080:1920:force_original_aspect_ratio=increase,"
                     "crop=1080:1920,gblur=sigma=40,eq=brightness=-0.08[bgv];"
                     "[fg]scale=1080:-2[fgv];[bgv][fgv]overlay=(W-w)/2:(H-h)/2[base]")
        if not args.no_label and font:
            graph += (f";[base]drawtext=fontfile={font}:text='PART {i}':fontsize=72:"
                      "fontcolor=white:borderw=6:bordercolor=black:"
                      "x=(w-text_w)/2:y=90[vout]")
        else:
            graph += ";[base]null[vout]"
        dst = outdir / f"part-{i:02d}.mp4"
        run(["ffmpeg", "-y", "-v", "error", "-ss", str(start), "-to", str(end),
             "-i", args.input, "-filter_complex", graph, "-map", "[vout]",
             "-map", "0:a?", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
             "-c:v", "libx264", "-preset", "medium", "-crf", "18",
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
             "-movflags", "+faststart", str(dst)])
        summary.append({"part": i, "file": dst.name,
                        "start": round(start, 2), "end": round(end, 2),
                        "duration": round(end - start, 2)})
        print(f"wrote {dst} ({end - start:.1f}s)")
    (outdir / "ringkasan.json").write_text(
        json.dumps({"source_duration": round(total, 2), "parts": summary},
                   indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{len(parts)} part(s), summary in {outdir}/ringkasan.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
