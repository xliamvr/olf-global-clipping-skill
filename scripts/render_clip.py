#!/usr/bin/env python3
"""Render one vertical 1080x1920 clip with ffmpeg. Stdlib only.

Modes:
  crop    centre-crop to 9:16 (single speaker, face near centre)
  blur    blurred-canvas layout keeping the full 16:9 frame (two speakers,
          screen content, text on screen that must not be cut off)
  stack   facecam panel on top, main frame below, over a blurred canvas.
          Needs --cam x,y,w,h as fractions of the source frame, e.g.
          --cam 0.72,0.0,0.28,0.32 for a top-right facecam. The main frame
          keeps its full width, so gameplay/HUD is never cropped away.
  follow  9:16 crop that follows the face. Needs OpenCV (cv2) with its
          Haar cascade; frames are sampled, the largest face centre is
          smoothed, and the crop x follows it. If cv2 is missing this
          errors out honestly instead of pretending to track.

Optional campaign overlays, both OFF by default and driven by the brief:
  --watermark "TEXT"          small text watermark, bottom-right safe zone
  --watermark-logo logo.png   image watermark, same corner
  --disclosure "TEXT"         line shown for the first --disclosure-secs
                              seconds (default 4), top safe zone

Re-encodes instead of stream-copying, so cuts land on the exact frame.
Audio is loudness-normalized for phone playback.
"""
import argparse
import glob
import json
import shutil
import subprocess
import sys
from pathlib import Path

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
]


def find_font() -> str | None:
    for cand in FONT_CANDIDATES:
        if Path(cand).exists():
            return cand
    hits = glob.glob("/usr/share/fonts/**/DejaVuSans-Bold.ttf", recursive=True)
    hits += glob.glob("/usr/share/fonts/**/*Sans*Bold*.ttf", recursive=True)
    return hits[0] if hits else None


def esc_drawtext(text: str) -> str:
    return (text.replace("\\", "\\\\").replace(":", "\\:")
            .replace("'", "\\'").replace("%", "\\%")
            .replace(",", "\\,").replace("[", "\\[").replace("]", "\\]"))


def probe(path: str) -> dict:
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_format", "-show_streams", path],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def even(n: float) -> int:
    v = int(round(n))
    return v - (v % 2)


def parse_cam(spec: str) -> tuple[float, float, float, float]:
    parts = [float(p) for p in spec.split(",")]
    if len(parts) != 4:
        raise ValueError("--cam needs x,y,w,h fractions, e.g. 0.72,0.0,0.28,0.32")
    x, y, w, h = parts
    if not (0 <= x < 1 and 0 <= y < 1 and 0 < w <= 1 and 0 < h <= 1
            and x + w <= 1.001 and y + h <= 1.001):
        raise ValueError("--cam fractions must fit inside the frame (x+w<=1, y+h<=1)")
    return x, y, w, h


def build_base(mode: str, src_w: int, src_h: int,
               cam: tuple | None, follow_expr: str | None) -> str:
    if mode == "crop":
        return "[0:v]crop=ih*9/16:ih,scale=1080:1920:flags=lanczos[base]"
    if mode == "follow":
        return (f"[0:v]crop=w=ih*9/16:h=ih:x='{follow_expr}':y=0,"
                "scale=1080:1920:flags=lanczos[base]")
    if mode == "blur":
        return (
            "[0:v]split=2[bg][fg];"
            "[bg]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,gblur=sigma=40,eq=brightness=-0.08[bgv];"
            "[fg]scale=1080:-2:flags=lanczos[fgv];"
            "[bgv][fgv]overlay=(W-w)/2:(H-h)/2[base]"
        )
    # stack: blurred canvas, facecam panel top, full-width main frame below
    cx, cy, cw, ch = cam
    cam_px_w, cam_px_h = cw * src_w, ch * src_h
    panel_h = even(min(760, max(420, 1080 * cam_px_h / cam_px_w)))
    main_h = even(1080 * src_h / src_w)
    cam_y = 150                      # below the top platform UI zone
    main_y = cam_y + panel_h + 28
    if main_y + main_h > 1920 - 320:  # keep clear of the bottom UI zone
        main_y = max(cam_y + panel_h + 12, 1920 - 320 - main_h)
    return (
        "[0:v]split=3[bg][camsrc][mainsrc];"
        "[bg]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,gblur=sigma=40,eq=brightness=-0.10[bgv];"
        f"[camsrc]crop=w=iw*{cw}:h=ih*{ch}:x=iw*{cx}:y=ih*{cy},"
        f"scale=1080:{panel_h}:force_original_aspect_ratio=increase,"
        f"crop=1080:{panel_h},setsar=1[camv];"
        "[mainsrc]scale=1080:-2:flags=lanczos,setsar=1[mainv];"
        f"[bgv][camv]overlay=0:{cam_y}[step1];"
        f"[step1][mainv]overlay=0:{main_y}[base]"
    )


def follow_crop_expr(input_path: str, start: float, end: float,
                     src_w: int, src_h: int) -> str:
    """Sample frames, detect the largest face, smooth its centre, and
    return an ffmpeg crop-x expression over t (seconds into the clip).
    Raises RuntimeError with an honest message when tracking is impossible."""
    try:
        import cv2
    except ImportError:
        raise RuntimeError(
            "mode follow needs OpenCV (cv2), which is not installed here. "
            "Install it in the clipper venv (pip install opencv-python-headless) "
            "or use --mode stack (facecam) / --mode crop / --mode blur instead. "
            "Not rendering a fake 'follow' clip.")
    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    cascade = cv2.CascadeClassifier(cascade_path)
    if cascade.empty():
        raise RuntimeError(f"Haar cascade not found at {cascade_path}; "
                           "use --mode stack/crop/blur instead.")
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        raise RuntimeError(f"OpenCV cannot open {input_path}")
    crop_w = src_h * 9 / 16
    max_x = max(0.0, src_w - crop_w)
    samples = []  # (t_in_clip, crop_x_px)
    t = start
    last_x = max_x / 2
    while t < end:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, frame = cap.read()
        if ok:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = cascade.detectMultiScale(gray, 1.15, 5,
                                             minSize=(src_h // 12, src_h // 12))
            if len(faces):
                fx, fy, fw, fh = max(faces, key=lambda f: f[2] * f[3])
                centre = fx + fw / 2
                last_x = min(max_x, max(0.0, centre - crop_w / 2))
            samples.append((t - start, last_x))
        t += 0.5
    cap.release()
    if not samples:
        raise RuntimeError("no frames could be sampled for face tracking; "
                           "use --mode stack/crop/blur instead.")
    # Smooth: moving average over neighbours, then clamp step size so the
    # crop glides instead of jumping between detections.
    xs = [x for _, x in samples]
    smoothed = []
    for i in range(len(xs)):
        lo, hi = max(0, i - 2), min(len(xs), i + 3)
        smoothed.append(sum(xs[lo:hi]) / (hi - lo))
    max_step = src_w * 0.06  # per 0.5s sample
    for i in range(1, len(smoothed)):
        delta = smoothed[i] - smoothed[i - 1]
        if abs(delta) > max_step:
            smoothed[i] = smoothed[i - 1] + (max_step if delta > 0 else -max_step)
    # Piecewise-linear expression over t, commas escaped for filtergraph.
    points = [(samples[i][0], smoothed[i]) for i in range(len(samples))]
    expr = f"{points[-1][1]:.1f}"
    for i in range(len(points) - 2, -1, -1):
        t0, x0 = points[i]
        t1, x1 = points[i + 1]
        seg = f"{x0:.1f}+({x1 - x0:.1f})*(t-{t0:.2f})/{max(t1 - t0, 0.01):.2f}"
        expr = f"if(lt(t\\,{t1:.2f})\\,{seg}\\,{expr})"
    return expr


def overlay_filters(args, font: str | None) -> tuple[list[str], bool]:
    """Return (filter steps applied after [base], logo_input_used)."""
    steps = []
    cur = "base"
    if args.captions:
        steps.append(f"[{cur}]subtitles={args.captions}[cap]")
        cur = "cap"
    if args.disclosure:
        if not font:
            raise RuntimeError("no bold font found for --disclosure text")
        steps.append(
            f"[{cur}]drawtext=fontfile={font}:text='{esc_drawtext(args.disclosure)}'"
            f":fontsize=44:fontcolor=white:borderw=2:bordercolor=black"
            f":box=1:boxcolor=black@0.55:boxborderw=14"
            f":x=(w-text_w)/2:y=170:enable='lt(t,{args.disclosure_secs})'[disc]")
        cur = "disc"
    if args.watermark:
        if not font:
            raise RuntimeError("no bold font found for --watermark text")
        steps.append(
            f"[{cur}]drawtext=fontfile={font}:text='{esc_drawtext(args.watermark)}'"
            f":fontsize=40:fontcolor=white@0.92:borderw=2:bordercolor=black"
            f":box=1:boxcolor=black@0.45:boxborderw=10"
            f":x=w-text_w-36:y=h-text_h-270[wm]")
        cur = "wm"
    logo_used = bool(args.watermark_logo)
    if logo_used:
        steps.append("[1:v]scale=200:-2,format=rgba,colorchannelmixer=aa=0.92[logo]")
        steps.append(f"[{cur}][logo]overlay=W-w-36:H-h-250[wmimg]")
        cur = "wmimg"
    steps.append(f"[{cur}]null[vout]")
    return steps, logo_used


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("start", type=float, help="start second")
    parser.add_argument("end", type=float, help="end second")
    parser.add_argument("output")
    parser.add_argument("--mode", choices=["crop", "blur", "stack", "follow"],
                        default="crop")
    parser.add_argument("--cam", help="facecam box x,y,w,h as frame fractions "
                                      "(required for --mode stack)")
    parser.add_argument("--captions", help=".ass file from make_captions.py")
    parser.add_argument("--watermark", help="watermark text (brief-driven, off by default)")
    parser.add_argument("--watermark-logo", help="watermark image PNG (brief-driven)")
    parser.add_argument("--disclosure", help="disclosure line for the opening seconds "
                                             "(only when the brief asks for it)")
    parser.add_argument("--disclosure-secs", type=float, default=4.0)
    parser.add_argument("--crf", type=int, default=18)
    args = parser.parse_args()

    if not shutil.which("ffmpeg"):
        print("error: ffmpeg not found", file=sys.stderr)
        return 1
    if args.end <= args.start:
        print("error: end must be after start", file=sys.stderr)
        return 1
    cam = None
    if args.mode == "stack":
        if not args.cam:
            print("error: --mode stack needs --cam x,y,w,h (frame fractions), "
                  "e.g. --cam 0.72,0.0,0.28,0.32", file=sys.stderr)
            return 1
        try:
            cam = parse_cam(args.cam)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
    if args.watermark_logo and not Path(args.watermark_logo).exists():
        print(f"error: watermark logo not found: {args.watermark_logo}", file=sys.stderr)
        return 1
    captions = None
    if args.captions:
        captions = str(Path(args.captions).resolve())
        if any(ch in captions for ch in " ':\\"):
            print("error: captions path must not contain spaces, quotes, colons or backslashes; "
                  "copy it to a simple path first", file=sys.stderr)
            return 1
        args.captions = captions

    info = probe(args.input)
    video_in = next(s for s in info["streams"] if s["codec_type"] == "video")
    src_w, src_h = int(video_in["width"]), int(video_in["height"])

    follow_expr = None
    if args.mode == "follow":
        try:
            follow_expr = follow_crop_expr(args.input, args.start, args.end,
                                           src_w, src_h)
        except RuntimeError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    try:
        steps, logo_used = overlay_filters(args, find_font())
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    graph = build_base(args.mode, src_w, src_h, cam, follow_expr)
    graph += ";" + ";".join(steps)

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y",
           "-ss", str(args.start), "-to", str(args.end), "-i", args.input]
    if logo_used:
        cmd += ["-i", args.watermark_logo]
    cmd += [
        "-filter_complex", graph,
        "-map", "[vout]", "-map", "0:a?",
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-c:v", "libx264", "-preset", "medium", "-crf", str(args.crf),
        "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
        "-movflags", "+faststart",
        args.output,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr[-3000:], file=sys.stderr)
        return result.returncode

    info = probe(args.output)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    duration = float(info["format"]["duration"])
    print(f"wrote {args.output}: {video['width']}x{video['height']}, {duration:.1f}s, mode={args.mode}")
    if (video["width"], video["height"]) != (1080, 1920):
        print("error: output is not 1080x1920", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
