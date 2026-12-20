#!/usr/bin/env python3
"""Export one finished clip to other platform shapes, blur-canvas style.

Only use when the campaign allows posting the same clip in several
places; some campaigns require exclusivity on one platform/account.
"""
import argparse
import subprocess
import sys
from pathlib import Path

VARIANTS = {
    "reels-tiktok-shorts-9x16": (1080, 1920, None),
    "status-whatsapp-9x16": (1080, 1920, "wa"),
    "feed-1x1": (1080, 1080, None),
    "landscape-16x9": (1920, 1080, None),
}


def render(src: str, dst: Path, width: int, height: int, max_seconds):
    graph = (
        f"[0:v]split=2[bg][fg];"
        f"[bg]scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},gblur=sigma=40,eq=brightness=-0.08[bgv];"
        f"[fg]scale={width}:{height}:force_original_aspect_ratio=decrease[fgv];"
        f"[bgv][fgv]overlay=(W-w)/2:(H-h)/2[vout]"
    )
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", src]
    if max_seconds:
        cmd += ["-t", str(max_seconds)]
    cmd += ["-filter_complex", graph, "-map", "[vout]", "-map", "0:a?",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart", str(dst)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr[-2000:], file=sys.stderr)
        raise SystemExit(result.returncode)
    print(f"wrote {dst} ({width}x{height})")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("outdir")
    parser.add_argument("--wa-seconds", type=float, default=30,
                        help="WhatsApp Status cut length (default 30)")
    parser.add_argument("--only", help="comma list of variant names")
    args = parser.parse_args()
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    wanted = args.only.split(",") if args.only else list(VARIANTS)
    for name in wanted:
        width, height, limit = VARIANTS[name]
        render(args.input, outdir / f"{name}.mp4", width, height,
               args.wa_seconds if limit == "wa" else None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
