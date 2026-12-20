# OLF Global Clipping Skill

Olympus Forge's global-market clipping skill for ORPHEUS: turn long-form
podcasts, streams, creator videos, game VODs, film/series campaign footage
and fact content into vertical 9:16 clips for **TikTok, YouTube Shorts,
Instagram Reels and X**, packaged for international clipping campaigns
such as **Whop / Content Rewards** and **Clipping.net**.

This repository is the global unit only. It is deliberately separate from
Olympus Forge's Indonesian local system: English hooks, English captions,
English post packages, and campaign rules taken from the actual global
brief — never from local-platform habits.

## What it does

- **Moment ranking from real audience signals**: YouTube Most Replayed
  heatmap, timestamped comments, volume/chat spikes on long VODs, and
  transcript hook/payoff scoring. Works when the heatmap is absent.
- **Hook system**: 3 variants per clip (shocking fact, open question,
  big number), hook banner in the first 3 seconds, optional cold open.
- **English word-by-word captions**, spoken word highlighted in gold,
  parked above the platform UI safe zone.
- **1080x1920 rendering** in four layouts: centre crop, blur canvas,
  facecam-stack (facecam on top, gameplay below) and face-following crop.
- **Campaign compliance gate**: the brief becomes `campaign.json`,
  validated by code (`campaign_check.py`) — duration band, required
  hashtag/mention/link/credit, watermark, disclosure, exclusivity and
  the submit deadline are checked before and after posting.
- **Disclosure by default**: paid campaign clips disclose on screen, at
  the start of the caption (`#ad`), and via the platform label.
- **Anti-duplicate archive + submission ledger**: the same moment is
  never clipped twice for the same account, a post is never submitted
  twice across campaigns, and dated proof snapshots are kept per post.
- **Earnings estimates** from the brief's own rate/cap/minimum/fee,
  labelled as estimates, never promised income.
- **Cover, PART series, platform variants, QA gate** (resolution,
  loudness, black/frozen frames, contact sheet).
- **Post-ready package**: title, English caption with exact campaign
  credit, hashtags, pinned-comment question, submission text.

Scripts use only the Python standard library plus ffmpeg (with libass).
No API keys anywhere.

## Install in Muse

This repo is the skill package itself. Clone it into the target Muse's
custom-skills folder:

```bash
git clone https://github.com/xliamvr/olf-global-clipping-skill.git
mkdir -p ~/workspace/custom-skills
cp -r olf-global-clipping-skill ~/workspace/custom-skills/olf_global_clipping
rm -rf ~/workspace/custom-skills/olf_global_clipping/.git
```

Then ask that Muse to verify the `olf_global_clipping` skill and run one
test render. Full agent instructions live in `SKILL.md`.

## Repository layout

```text
SKILL.md                          agent SOP (read this first)
skill.yaml                        Muse skill metadata
scripts/preflight.py              tool check before any download
scripts/rank_moments.py           rank candidate moments (JSON in, scores out)
scripts/audio_peaks.py            volume-spike + chat-density signals
scripts/make_captions.py          word timestamps -> ASS captions + hook banner
scripts/render_clip.py            1080x1920 render: crop/blur/stack/follow
scripts/campaign_check.py         brief checklist, caption check, submit deadline
scripts/clip_archive.py           anti-duplicate archive
scripts/submission_ledger.py      submission ledger + proof snapshots
scripts/earnings_estimate.py      payout estimate from brief numbers
scripts/make_cover.py             cover frame + title + series label
scripts/split_series.py           PART 1/2/3 split at sentence gaps
scripts/export_variants.py        1:1 / 16:9 / status variants
scripts/qa_clip.py                QA gate + contact sheet
references/global-campaigns.md    Whop / Content Rewards + Clipping.net notes
references/campaign-platforms.md  per-campaign registry template
references/genre-playbooks.md     per-genre moment/layout/hook rules
references/hook-caption-templates.md  English hook, caption, subtitle templates
references/platform-specs.md      TikTok / Shorts / Reels / X formats + safe zones
references/environment-check.md   region, timezone, locale and IP-leak checks
references/disclosure-ledger-proof.md  paid disclosure, ledger, proof, earnings
references/ATTRIBUTION.md         concept credits
templates/campaign-brief-intake.md    fill-in brief intake
templates/post-package.md             ready-to-post package template
examples/                         example campaign/candidates/words/caption
```

## Quick start

```bash
python3 scripts/preflight.py
python3 scripts/campaign_check.py check examples/campaign.example.json
python3 scripts/rank_moments.py examples/candidates.example.json
python3 scripts/make_captions.py examples/words.example.json clip.ass --hook "The most expensive beginner mistake"
python3 scripts/render_clip.py source.mp4 120 158 clip.mp4 --mode crop --captions clip.ass
python3 scripts/qa_clip.py clip.mp4 --sheet sheet.jpg
```

## Ground rules

- Clip only official campaign footage, your own video, or footage with
  explicit creator permission. The campaign brief overrides every
  default in this skill.
- Every clip carries the exact credit, hashtag, mention and link the
  brief requires. A non-compliant clip earns zero however viral it goes.
- Check eligibility before posting: account region/age requirements,
  payout method and identity verification are the operator's real
  details — a proxy or timezone setting does not change eligibility.
- One consistent environment profile per account (region, timezone,
  locale). See `references/environment-check.md` and verify the exit IP
  and leak checks before research or upload sessions.

## License

MIT. Original Olympus Forge code; concepts it builds on are credited in
`references/ATTRIBUTION.md`.

xliamvr · Olympus Forge
