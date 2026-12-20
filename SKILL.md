# OLF Global Clipping (HERMES)

- Use this skill for international clipping work: turning long podcasts,
  streams, creator videos, game VODs, campaign film/series footage or
  fact content into vertical English clips for TikTok, YouTube Shorts,
  Instagram Reels and X, including paid campaigns on Whop / Content
  Rewards, Clipping.net and similar global platforms.
- This is Olympus Forge's global unit. It is separate from the Indonesian
  local clipping system: hooks, captions, titles and post packages are in
  English, and campaign rules come from the global brief only.
- Scripts live in `~/workspace/custom-skills/olf_global_clipping/scripts/`
  when installed (or `scripts/` inside this repo) and use only the Python
  standard library plus ffmpeg (with libass). No API keys anywhere.
- Read `references/global-campaigns.md` for platform notes,
  `references/campaign-platforms.md` for the per-campaign registry,
  `references/genre-playbooks.md` for per-genre rules,
  `references/hook-caption-templates.md` for English templates,
  `references/platform-specs.md` for formats/safe zones,
  `references/disclosure-ledger-proof.md` for paid disclosure, the
  submission ledger, proof and earnings, and
  `references/environment-check.md` before any research/upload session.
  Never invent a platform's rules; fill the registry from the actual brief.

## Rights and eligibility gate, before anything else

- Confirm the source is clip-able: an official campaign with approved
  footage, the operator's own video, or explicit creator permission.
- Confirm eligibility from the brief and platform terms: account
  requirements (followers, region, age), connected-account rules, payout
  method, identity/tax verification. Eligibility is about the operator's
  real details; region/timezone/locale settings do not create eligibility
  and must never be used to misrepresent residence or identity.
- Record the campaign rules: allowed platforms, required credit, hashtag,
  mention, link, watermark, disclosure, duration band, forbidden edits,
  exclusivity, payout rate/cap/counting window, submit deadline.
- Campaign rules override every default in this skill.
- Never present a clip as original work. Every deliverable carries source
  credit: creator/brand name, original title, original link.
- If rights or eligibility are unclear, stop and ask Liam. Do not download
  first and ask later.

## Campaign intake and anti-duplicate archive

- For every campaign, fill `templates/campaign-brief-intake.md`, then turn
  the brief into `campaign.json` (shape: `examples/campaign.example.json`)
  and validate it before rendering; fix every error, then work from the
  numbered checklist it writes. After writing the caption, verify it the
  same way, and compute the submit deadline from the actual post time:

```text
python3 scripts/campaign_check.py check campaign.json
python3 scripts/campaign_check.py caption campaign.json caption.txt
python3 scripts/campaign_check.py deadline campaign.json --posted "2026-12-20 19:05"
```

- Some global campaigns have short submit windows (for example, a link
  submitted within minutes of posting). If the brief has one, the post
  package and submission text are prepared BEFORE posting, never after.
- Before rendering, check the archive so the same moment is never clipped
  twice for the account, even across platforms; add every finished clip.
  After posting, record the post in the submission ledger (one ledger for
  every campaign) and update it through submitted/approved/paid; the
  ledger refuses duplicate submissions, re-posted moments and identical
  files. Keep dated proof snapshots per post. See
  `references/disclosure-ledger-proof.md`.

```text
python3 scripts/clip_archive.py check clips-archive.jsonl <source_id> START END "clip title"
python3 scripts/clip_archive.py add clips-archive.jsonl <source_id> START END "clip title" --campaign Whop --account <account>
python3 scripts/submission_ledger.py add --ledger ledger.json --url <post-url> --campaign Whop --account <account> --platform TikTok --source-id <source_id> --start START --end END --file clip.mp4
python3 scripts/submission_ledger.py proof --ledger ledger.json --url <post-url> --views N --collected-at "2026-12-22 19:05"
python3 scripts/earnings_estimate.py --views N --campaign-json campaign.json
```

## Intake

- Lock the brief: source link or file, target platform(s), number of
  clips, duration band (default 20-60 seconds), caption language
  (default English, en-US), credit line, deadline, submit window.
- Defaults when Liam does not specify: 5 candidate moments ranked, top 3
  rendered, 1080x1920, captions on, hook banner on.

## Acquire source and transcript

- Check tools first, before any download: run `python3 scripts/preflight.py`
  (python, ffmpeg/ffprobe, libass subtitles filter, yt-dlp, JS runtime).
  Fix every FAIL, then re-run until PASS. If `yt-dlp` is missing, install
  it into a workspace venv instead of touching the system Python. Current
  yt-dlp also needs a JavaScript runtime for YouTube: pass
  `--js-runtimes node` (or deno/bun, whichever preflight found).
- Download at most 1080p, prefer mp4/m4a, and fetch subtitles in English
  first, including auto-captions as fallback.
- If no subtitles exist, transcribe the audio with word timestamps
  (faster-whisper `small` int8 with VAD in a workspace venv, or the
  transcribe skill of the host Muse). Word-level timing is required for
  captions; sentence-level SRT alone is not enough for the karaoke
  highlight — when only SRT exists, distribute each line's words evenly
  across its timestamps and say so in the report. Automatic transcription
  mishears slang and names: offer word fixes, never silently ship a wrong
  name.
- Keep the original file untouched; all cuts are new files under
  `~/workspace/clips/<source-slug>/`.

## Mine and rank moments

Collect candidates from every available signal, then score them; never
pick by gut alone.

1. **Most Replayed heatmap** (when YouTube exposes it): real audience
   behaviour, weight it highest. Absent on new/small videos — normal.
2. **Timestamped comments**: clusters of timestamps, repeated quotes and
   strong reactions mark moments viewers already clip mentally.
3. **Volume + chat spikes** (long streams/VODs): loudness jumps and
   chat-replay density, via the helper:

```text
python3 scripts/audio_peaks.py vod.mp4 --json peaks.json
python3 scripts/audio_peaks.py --chat chat.live_chat.json --json chat.json
```

4. **Transcript scoring**: hook strength of the opening line, payoff
   completeness, emotion/surprise, standalone clarity, one clear topic.
5. Penalize mid-thought starts, endings before the payoff, moments that
   need five minutes of context, overlapping speakers, noisy audio.

Write candidates to JSON and rank them; weights renormalize when a signal
is missing and near-duplicate overlaps are suppressed:

```text
python3 scripts/rank_moments.py candidates.json --top 10
```

Each candidate: `id`, `start`, `end`, `title`, `signals` (heatmap,
comments, volume, chat, hook, payoff, emotion, standalone, clarity; each
0-10 or omitted), `penalties` (mid_thought_start, weak_ending,
needs_context).

Show Liam the ranked list with one-line reasons before rendering when the
brief is exploratory; render straight away when he already said to
produce the clips.

## Hook rules (English)

- Draft **3 hook variants** and recommend one: shocking (the strangest
  true fact, stated plainly), question (one the viewer must answer), big
  number (the most extreme true figure). Each variant names the visual
  for second 0-1. Facts must be verifiable; qualify uncertain numbers.
  Templates: `references/hook-caption-templates.md`.
- The first 3 seconds decide the clip. Start on the strongest complete
  line, never on greetings or context-setting. If the payoff line is
  stronger, consider a cold open: payoff line first with the hook banner,
  then the natural start — only when it does not distort meaning.
- Hook banner: maximum 7 words, curiosity or stakes, no clickbait the
  clip does not pay off.
- End on the payoff or a loopable line. Cut trailing filler and dead air;
  tighten internal silences longer than about 0.4 seconds when speech
  rhythm allows.
- Snap every cut to word boundaries: never start or end mid-word.

## Captions (English)

- Word-by-word highlight, 3 words per group, uppercase, spoken word in
  gold, parked above the bottom UI safe zone (the helper sets margins
  for 1080x1920).
- Captions in natural spoken English. Keep names/terms accurate; shorten
  rather than literal-translate when reading speed demands it. Bilingual
  captions only when Liam asks.
- Build the ASS file from word timestamps relative to the clip start:

```text
python3 scripts/make_captions.py words.json clip.ass --hook "HOOK TEXT HERE"
```

- Two styles: `highlight` (spoken word gold, default) and
  `--style karaoke` (colour sweep). Chunking is phrase-aware: breaks at
  sentence ends, speech gaps over 0.6s, or the word/char limit.
- Caption file paths handed to ffmpeg must contain no spaces or colons;
  keep clip folders space-free.

## Render

```text
python3 scripts/render_clip.py source.mp4 START END out.mp4 --mode crop --captions clip.ass
```

- `--mode crop`: centre-crop 9:16, single speaker near frame centre.
  Check sampled frames first; if the face sits off-centre, pre-crop with
  an explicit x offset or switch mode.
- `--mode blur`: blurred canvas keeping the full 16:9 frame. Two
  speakers, screen recordings, charts, on-screen text.
- `--mode stack --cam x,y,w,h`: facecam panel on top, full-width main
  frame below (gameplay/HUD never cropped). The stream/game default.
  `--cam` is the facecam box as frame fractions; measure it from a
  sampled frame, never guess blindly.
- `--mode follow`: 9:16 crop that follows the face. Needs OpenCV in the
  clipper venv; without it the script errors honestly — fall back to
  stack/crop, never claim tracking that did not happen.
- Watermark only when the brief asks: `--watermark "TEXT"` or
  `--watermark-logo logo.png`.
- Disclosure is a default for paid global campaigns, in three places:
  on screen at the start (`--disclosure "Paid partnership with <brand>"
  --disclosure-secs 4` or the brief's exact wording), `#ad` first in the
  caption, and the platform's paid-partnership/branded-content label.
  Only the operator's own unpaid content skips it. If a brief asks to
  hide the disclosure, flag the conflict to Liam and keep it in place;
  never quietly remove it. Full rules:
  `references/disclosure-ledger-proof.md`.
- The renderer re-encodes (frame-accurate cuts), outputs 1080x1920
  H.264 + AAC, loudness-normalized to about -14 LUFS, faststart enabled.

## Cover, series parts, platform variants

```text
python3 scripts/make_cover.py clip.mp4 "COVER TITLE" cover.jpg --series PODCAST --after 3.5
python3 scripts/split_series.py source.mp4 parts/ --per 45
python3 scripts/export_variants.py clip.mp4 variants/
```

- Cover: most detailed candidate frame plus big title and pillar label.
- Long source as a series: labelled PART 1/2/3, boundaries snapped to
  silences between sentences.
- Other shapes (1:1 feed, 16:9, X) only when the campaign allows
  multi-posting; some campaigns require exclusivity or one submission
  per post ever. Format details: `references/platform-specs.md`.

## QC before delivery

```text
python3 scripts/qa_clip.py clip.mp4 --sheet sheet.jpg
```

- Report PASS/WARN/FAIL honestly, fix FAILs and re-run.
- House rules: first frame already looks like the finished clip, hook
  readable inside the first 2 seconds, text/face/key numbers clear of the
  top ~14% and bottom ~20% platform UI, captions at least ~56px, last
  frame held about 0.5s, no flashing faster than 3x/second.
- Probe every output: 1080x1920, duration inside the band, audio present.
- Extract frames at start, middle and end and actually look at them.
- Verify credit, title, caption and hashtags against the brief with
  `campaign_check.py caption`, not by eyeballing.

## Deliverable package

Per clip, hand Liam (template: `templates/post-package.md`): the MP4 and
cover, plus a ready-to-post block — title (hook-first, under 60
characters), English caption with exact campaign credit/hashtag/mention/
link, 3-5 hashtags (niche first, no #fyp spam), one pinned-comment
question, the submission text/link field ready to paste inside the submit
window, suggested posting time only when asked, and the moment's score
with its one-line reason. Report honestly which signals were available
and any approximation made.

## Environment discipline

Before a research or upload session on a global platform, run the checks
in `references/environment-check.md` in the SAME browser profile that will
be used: exit IP country/city, timezone, locale/language, WebRTC/DNS/IPv6
leak checks, geolocation permission off. One consistent profile per
account (US West: America/Los_Angeles + en-US, US East:
America/New_York + en-US, or UK: Europe/London + en-GB — never mix,
and the timezone follows the observed proxy city). Report the observed values; never claim a check that was not
run in that account's own browser. Controlling the account from a phone
chat does not route the platform through the phone, but opening the
platform app/browser on the phone itself does use the phone's local
connection — keep platform sessions inside the designated browser.

## Failure log

- YouTube download died with HTTP 403 on every player API (seen
  2026-12-19, yt-dlp 2026.12.12): first retry with `--js-runtimes node`;
  if 403 persists it is usually the network/IP being refused, not the
  clip scripts. Do not loop retries. Fall back in order: (1) the
  campaign's own download link or the creator's file, (2) a local file
  Liam uploads, (3) report the block honestly with the exact error.
- Hook banner overflowed the frame width when long. Fix: wrap to at most
  18 characters per line, max 3 lines (already in make_captions.py).
- Stream-copy cuts land on keyframes, not the chosen frame. Fix: always
  re-encode.
- Caption file paths with spaces/colons break the ffmpeg subtitles
  filter. Fix: space-free clip folders.
- Add new entries here as symptom -> cause -> fix whenever a render bites.
