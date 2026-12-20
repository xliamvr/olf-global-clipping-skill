#!/usr/bin/env python3
"""Preflight for OLF Global Clipping: check every external tool the pipeline
needs BEFORE downloading or rendering, so a missing piece fails in seconds
with a fix, not halfway through a job. Stdlib only.

Checks: python >= 3.9, ffmpeg, ffprobe, ffmpeg subtitles filter (libass),
yt-dlp (PATH or ~/workspace/.venv-clipper), and a JavaScript runtime
(node/deno/bun) that current yt-dlp needs for YouTube extraction.
Exit 1 if anything required is missing.
"""
import shutil
import subprocess
import sys
from pathlib import Path


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    except Exception as exc:  # noqa: BLE001 - report, never crash preflight
        return exc


def main():
    fails = []

    ok = sys.version_info >= (3, 9)
    print(f"{'PASS' if ok else 'FAIL'} python {sys.version.split()[0]} (need >= 3.9)")
    if not ok:
        fails.append("python")

    for tool in ("ffmpeg", "ffprobe"):
        path = shutil.which(tool)
        print(f"{'PASS' if path else 'FAIL'} {tool}" + (f" ({path})" if path else " — install ffmpeg"))
        if not path:
            fails.append(tool)

    if shutil.which("ffmpeg"):
        out = run(["ffmpeg", "-hide_banner", "-filters"])
        has_subs = not isinstance(out, Exception) and " subtitles " in (out.stdout + out.stderr)
        print(f"{'PASS' if has_subs else 'FAIL'} ffmpeg subtitles filter (libass)"
              + ("" if has_subs else " — captions cannot burn in; use an ffmpeg build with libass"))
        if not has_subs:
            fails.append("libass")

    ytdlp = shutil.which("yt-dlp")
    venv_ytdlp = Path.home() / "workspace" / ".venv-clipper" / "bin" / "yt-dlp"
    if not ytdlp and venv_ytdlp.exists():
        ytdlp = str(venv_ytdlp)
    if ytdlp:
        out = run([ytdlp, "--version"])
        ver = out.stdout.strip() if not isinstance(out, Exception) else "?"
        print(f"PASS yt-dlp {ver} ({ytdlp})")
    else:
        print("FAIL yt-dlp — install: python3 -m venv ~/workspace/.venv-clipper && "
              "~/workspace/.venv-clipper/bin/pip install yt-dlp")
        fails.append("yt-dlp")

    js = next((r for r in ("node", "deno", "bun") if shutil.which(r)), None)
    if js:
        print(f"PASS JavaScript runtime: {js} (pass --js-runtimes {js} to yt-dlp for YouTube)")
    else:
        print("WARN no JavaScript runtime (node/deno/bun) — current yt-dlp needs one "
              "for full YouTube extraction; local-file clipping still works")

    if fails:
        print(f"\nPREFLIGHT FAIL: missing {', '.join(fails)}. Fix the above, then re-run.")
        return 1
    print("\nPREFLIGHT PASS: pipeline tools ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
