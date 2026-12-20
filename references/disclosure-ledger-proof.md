# Disclosure, submission ledger, proof and earnings (global)

Paid global campaigns are advertising, even when pay is per view and the
clipper gives no opinion. This is the part of the foreign workflow that
differs most from local campaigns, so it is a default here, not an option.

## Disclosure in three places

For every paid campaign clip (not the operator's own unpaid content):

1. **On screen at the start** — render with
   `--disclosure "Paid partnership with <brand>"` (or the brief's exact
   wording) for the opening seconds.
2. **First in the caption** — the caption starts with `#ad` (or the
   brief's stronger wording), before the hook line and hashtags. A brand
   tag alone, or a disclosure buried among hashtags or only in a comment,
   does not count.
3. **The platform's own label** — TikTok branded-content / paid
   partnership toggle, Instagram paid-partnership label, YouTube paid
   promotion checkbox, as applicable. If a label can only be set in the
   app, it is a step inside the submit window, prepared before posting.

If the operator appears on camera or adds a voiceover, say it in the
opening seconds too.

### When a brief asks to hide it

Brief lines like "don't make it feel like an ad", "no #ad", "act natural"
or "posts with #ad will not be approved" conflict with marketplace terms
and advertising rules in the US/UK/EU. Flag the conflict to Liam in plain
words, keep the disclosure in place, and let Liam decide whether to ask
the campaign team in writing or skip the campaign. Never quietly remove
the disclosure to win approval. A brief asking for different disclosure
wording is fine; hiding it is not.

This file is operational guidance, not legal advice; the live brief,
marketplace terms and platform rules are the authority.

## Submission ledger

One ledger for every global campaign (`scripts/submission_ledger.py`),
because the expensive mistakes are irreversible: a post submitted twice,
a post sent to the wrong campaign, the same moment re-posted on the same
account, or an identical file re-uploaded. The ledger refuses all four;
tracking parameters in URLs do not disguise a duplicate, and short share
links are refused until the full post URL is recorded.

Record each post when it goes live (URL, campaign, account, platform,
source moment, posted/submitted times, submission id, clip sha256), then
update its status: posted -> submitted -> approved/rejected -> paid.
Never edit the ledger by hand to get past a refusal; if a record is
genuinely wrong, fix that one entry with Liam.

## Proof snapshots

Campaigns review and dispute late, so keep dated evidence per post:

- Screenshot of the submission confirmation, with the time.
- Analytics screenshots at the times the brief names (commonly 48h, 72h
  and 7d), including audience countries when the campaign cares about
  viewer region.
- Numeric snapshots in the ledger:
  `submission_ledger.py proof --url ... --views N --collected-at "..."`.

The campaign's own tracker decides what is paid; snapshots are evidence,
not the payout source.

## Earnings estimates

Use `scripts/earnings_estimate.py` with the brief's own rate (per 1,000
or per 100,000 views), cap, minimum views/payout, platform fee and any
flat fee. Report the estimate with its notes (below minimum, capped, fee
applied) and say plainly that it is an estimate: most clips get few
views, budgets run out, counting windows close, and fake views or
engagement schemes risk a permanent ban. Never promise income.
