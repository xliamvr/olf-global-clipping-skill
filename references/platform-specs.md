# Platform formats — TikTok, YouTube Shorts, Instagram Reels, X

One master render serves all four when the campaign allows multi-posting:
**1080x1920 (9:16), H.264 + AAC, about -14 LUFS, faststart**. Campaign
rules (duration band, exclusivity, one-submission limits) override these
defaults; check the brief before exporting variants.

## Safe zones (1080x1920 master)

- Keep hook banner, faces and key numbers clear of the top ~14% (platform
  header/search) and the bottom ~20-25% (caption, username, CTA) and the
  right rail (like/comment/share buttons).
- Burned captions sit above the bottom UI, at least ~56px, 3 words per
  group, uppercase, spoken word highlighted.
- First frame = cover frame: it must already look like the finished clip.
- Hold the last frame about 0.5s so the loop does not feel cut.

## Per platform

### TikTok
- 9:16 full screen; hook in the first 2 seconds; captions clear of the
  bottom caption block and right rail.
- Caption: hook line + exact campaign credit/mention/hashtags.
- Use the campaign's required sound/tag only when the brief says so.

### YouTube Shorts
- 9:16, title hook-first under 60 characters; description carries source
  credit and original link.
- Avoid burned text in the top area where Shorts overlays UI.

### Instagram Reels
- 9:16; cover frame matters for the profile grid — use the labelled
  cover so pillars stay navigable.
- Paid campaigns: use the paid-partnership label when required.

### X
- 9:16 master works; 16:9 variant only when the campaign allows it and
  the source is landscape-native. Short hook-first post text with the
  required mention/hashtag/link.

## Variants

```text
python3 scripts/export_variants.py clip.mp4 variants/
```

Produces 1:1 feed, 16:9 landscape and status shapes with blur canvas.
Export variants only when the brief allows multi-posting; exclusivity or
one-submission-ever rules mean one platform, one post, one submission.
