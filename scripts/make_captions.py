#!/usr/bin/env python3
"""Build burned-in ASS captions for a 1080x1920 vertical clip. Stdlib only.

Input JSON: word timestamps relative to the clip start:
  [{"word": "this", "start": 0.10, "end": 0.42}, ...]
Output: ASS with 3-word groups, the spoken word highlighted gold, captions
parked above the platform UI safe zone, plus an optional hook banner for
the first seconds.
"""
import argparse
import json
import sys

HEADER = """[Script Info]
Title: OLF Global Clipping captions
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,DejaVu Sans,72,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,6,2,2,60,60,360,1
Style: Karaoke,DejaVu Sans,72,&H0000D7FF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,6,2,2,60,60,360,1
Style: Hook,DejaVu Sans,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&HC8000000,-1,0,0,0,100,100,0,0,3,4,0,8,60,60,180,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

GOLD = r"{\c&H0000D7FF&}"   # ASS colours are &HAABBGGRR
WHITE = r"{\c&H00FFFFFF&}"


def ts(seconds: float) -> str:
    seconds = max(0.0, seconds)
    h = int(seconds // 3600)
    m = int(seconds % 3600 // 60)
    s = seconds % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def escape(text: str) -> str:
    return text.replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ")


def group_words(words: list, group_size: int = 3, max_chars: int = 28, max_gap: float = 0.6) -> list:
    """Chunk by phrase: size/char limit, sentence end, or a speech gap."""
    groups, current = [], []
    for word in words:
        if current:
            gap = float(word["start"]) - float(current[-1]["end"])
            chars = sum(len(str(w["word"])) + 1 for w in current)
            sentence_end = str(current[-1]["word"]).rstrip().endswith((".", "!", "?", "…"))
            if len(current) >= group_size or chars > max_chars or gap > max_gap or sentence_end:
                groups.append(current)
                current = []
        current.append(word)
    if current:
        groups.append(current)
    return groups


def build(words: list, hook: str = "", hook_seconds: float = 3.0, group_size: int = 3,
          style: str = "highlight") -> str:
    lines = [HEADER]
    if hook:
        # Wrap the banner so it never overflows the 1080px frame width.
        wrapped, current = [], ""
        for word in escape(hook.upper()).split():
            if current and len(current) + 1 + len(word) > 18:
                wrapped.append(current)
                current = word
            else:
                current = f"{current} {word}".strip()
        if current:
            wrapped.append(current)
        hook_text = r"\N".join(wrapped[:3])
        lines.append(
            f"Dialogue: 1,{ts(0)},{ts(hook_seconds)},Hook,,0,0,0,,{hook_text}"
        )
    for group in group_words(words, group_size):
        if style == "karaoke":
            text = ""
            for j, word in enumerate(group):
                dur_cs = max(1, int(round((float(word["end"]) - float(word["start"])) * 100)))
                gap = ""
                if j + 1 < len(group):
                    gap_cs = int(round((float(group[j + 1]["start"]) - float(word["end"])) * 100))
                    if gap_cs > 0:
                        gap = "{\\k" + str(gap_cs) + "}"
                text += "{\\kf" + str(dur_cs) + "}" + escape(str(word["word"]).upper()) + " " + gap
            lines.append(
                f"Dialogue: 0,{ts(float(group[0]['start']))},{ts(float(group[-1]['end']))},"
                f"Karaoke,,0,0,0,,{text.strip()}")
            continue
        for active in group:
            parts = []
            for word in group:
                text = escape(str(word["word"]).upper())
                parts.append(f"{GOLD}{text}{WHITE}" if word is active else text)
            lines.append(
                f"Dialogue: 0,{ts(float(active['start']))},{ts(float(active['end']))},"
                f"Caption,,0,0,0,,{' '.join(parts)}"
            )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("words", help="word-timestamp JSON file")
    parser.add_argument("output", help="output .ass file")
    parser.add_argument("--hook", default="", help="hook banner text, first seconds")
    parser.add_argument("--hook-seconds", type=float, default=3.0)
    parser.add_argument("--group-size", type=int, default=3)
    parser.add_argument("--style", choices=["highlight", "karaoke"], default="highlight")
    args = parser.parse_args()

    with open(args.words, encoding="utf-8") as fh:
        words = json.load(fh)
    if not words:
        print("error: no words in input", file=sys.stderr)
        return 1
    ass = build(words, args.hook, args.hook_seconds, args.group_size, args.style)
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(ass)
    print(f"wrote {args.output} ({len(words)} words)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
