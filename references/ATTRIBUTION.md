# Attribution

`olf_global_clipping` is the global-market edition of Olympus Forge's
original `olf_viral_clipper` skill (repo: xliamvr/olf-clipper), adapted
2026-12-20 for English/international campaigns. The underlying skill is
an original Olympus Forge skill written for Muse,
created 2026-12-19 after Liam asked which of two public skills to apply.
No code was copied from either repository; the scripts here are new,
standard-library-only implementations.

Concepts it builds on, with thanks:

- op7418/Youtube-clipper-skill (MIT) — semantic analysis of subtitles to
  find meaningful segments, yt-dlp download plus subtitle extraction,
  FFmpeg clipping and burned-in subtitles, per-clip summary output.
- retpara645/muse-paradox (MIT), specifically the described
  `paradox_yt_viral_clipper` concept — ranking viral moments from the
  YouTube Most Replayed heatmap and timestamped comments, cutting 9:16
  clips with ffmpeg, packaged as a Muse custom skill. That repository's
  contents were not downloaded or installed; only its public description
  informed the concept, and the ranking/rendering code here is original.

Both projects are MIT licensed. If code from either is ever incorporated
directly in the future, keep their copyright and permission notices with it.

## Second wave (2026-12-19, reviewed at Liam's request)

Concepts adapted, code rewritten, from these MIT projects:

- tutorialunfaed3/Riset-Topik-Viral-skill — anti-duplicate archive idea
  (adapted from topic archive to clip archive with timestamp overlap),
  topic-research mode for original fact content.
- tutorialunfaed3/Hook-Caption-Generator-skill — three hook variants
  (shocking / question / big number), second 0-1 visual, curiosity gap,
  pinned-comment question.
- tutorialunfaed3/Auto-Subtitle-Indonesia-skill (name as published) — faster-whisper word
  timestamps as the no-subtitle fallback, karaoke sweep caption style.
- tutorialunfaed3/Cover-Reel-Otomatis-skill — most-detailed-frame cover
  heuristic (largest candidate JPEG) plus big title.
- tutorialunfaed3/Auto-Cut-Video-skill — labelled PART 1/2/3 series;
  boundaries here snap to silences instead of mechanical equal cuts.
- tutorialunfaed3/Satu-Video-Semua-Platform-skill — multi-shape exports
  (9:16, WhatsApp Status, 1:1, 16:9) with blur canvas.
- satyaxbt/reel-skills — house rules, QA gate and failure-log concepts,
  phrase-aware caption chunking. Its 66 animated story styles were NOT
  imported: they serve original animated explainers, not campaign
  clipping, and one account needs packaging consistency over style volume.

## Third wave (2026-12-20, reviewed at Liam's request)

Concepts adapted, code rewritten from scratch:

- social-media-skills/ai-clipping-skill (MIT, Frank Heijdenrijk) —
  brief-to-checklist validation, required hashtag/mention/link/credit
  caption checks, watermark/disclosure overlays, submit-deadline
  arithmetic. Its WoopSocial posting and mandatory FTC-style disclosure
  were NOT imported into the local edition: posting stays manual. In this
global edition, its paid-campaign disclosure discipline (on screen,
caption-first `#ad`, platform label), submission ledger/proof and
earnings-estimate concepts were adapted for international campaigns and
re-implemented originally in `scripts/submission_ledger.py` and
`scripts/earnings_estimate.py`; no code was copied. Its WoopSocial
posting automation was NOT imported: posting and submission stay manual
and inside the operator's own accounts.
- stream-clips (zip shared via Google Drive, NO license file inside) —
  concept only: facecam-over-gameplay stack layout, face-following crop,
  loudness-spike and chat-replay-density moment signals. No code or text
  was copied; the implementations here are original. Its browser-cookie
  suggestion was NOT imported.
