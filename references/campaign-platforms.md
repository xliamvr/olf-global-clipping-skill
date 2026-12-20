# Campaign platforms — registry template (global)

ORPHEUS's global unit clips on international campaign platforms such as
Whop / Content Rewards and Clipping.net. Rules differ per campaign and
change; never invent them from memory. For every campaign, fill this
registry from the actual brief (campaign page, screenshot or text Liam
provides) before rendering. Campaign rules override every default.

## Per-campaign fields

- Platform + campaign/bounty name, brand/creator being clipped
- Eligibility: age, region, account followers/standing, connected or
  verified account requirements, payout method, identity/tax checks
- Source allowed: approved footage list, or any video of the creator
- Posting platform(s): TikTok / YouTube Shorts / Instagram Reels / X
- Duration: minimum / maximum seconds; aspect ratio
- Required: credit line, hashtag, tag/mention, link, watermark/logo,
  disclosure text or paid-partnership label, sound, caption tag
- Forbidden: edits, caption style, other brands, reposting elsewhere,
  duplicate submissions
- Exclusivity: one platform/submission only, or multi-post allowed
- Payout: per 1,000 / per 100,000 views, per post, retainer or pool;
  rate, cap, minimum views/payout, counting window, platform fee
- Deadline and submission method: link form/dashboard, submit window
  after posting, review window, payout cycle
- Transform requirement: commentary/narration/reaction needed, or raw
  clip OK

## Intake checklist per brief

1. Read the brief completely; list every requirement above.
2. Anything missing that changes the edit or eligibility — ask Liam
   once, together, before rendering.
3. Turn the brief into `campaign.json`, validate with
   `campaign_check.py check`, render to the checklist.
4. QC against the brief line by line, then `campaign_check.py caption`.
5. Archive the clip (source, timestamps, campaign, account) and record
   the post in the submission ledger, so the same moment/post is never
   submitted twice, on any platform. Keep proof snapshots per post.
6. Deliver the post package with submission text ready; if there is a
   submit window, compute the deadline the moment the clip is posted.

## Money honesty

- Report payout math from the brief's own rate, cap, minimum and fee;
  never promise earnings. Views are not guaranteed and counting windows
  matter.
- Brief compliance is checked before hook quality: a clip that violates
  the brief earns zero no matter how viral it goes.
