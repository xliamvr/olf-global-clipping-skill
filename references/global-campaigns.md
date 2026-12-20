# Global clipping campaigns — platform notes

Checked 2026-12-20 from public pages. Platform terms, rates and campaign
rules change often: these notes are orientation only. The live campaign
brief and the platform's current terms always override this file. Never
quote a rate, minimum or deadline from memory — read it off the campaign
page and record it in the registry (`campaign-platforms.md`).

## Whop / Content Rewards

- Brands/creators fund campaigns; clippers cut approved long-form footage
  (podcasts, streams, webinars) into shorts for TikTok, YouTube Shorts,
  Instagram Reels and X, post from their own connected accounts, submit
  the post link, and earn per verified view (or per post / retainer /
  pool, depending on the campaign) once the brand approves the clip.
- Content Rewards started inside Whop and also runs at
  contentrewards.com; withdrawals are handled through Whop.
- Operational details that bite (verify in the live brief): connected
  account must be the posting account; a post can typically be submitted
  only once; submit windows can be short (reported as within 30 minutes
  of posting); minimum payout thresholds gate review; per-clip caps stop
  earnings; a platform fee applies; fake/botted views risk permanent ban
  and withheld payout; minimum age 18.
- Workflow consequence: prepare the full post package and submission text
  before posting, post, then submit immediately and compute the deadline
  with `campaign_check.py deadline`. Disclose the paid partnership on
  screen, caption-first (`#ad`) and via the platform label, and record
  the post in the submission ledger (see `disclosure-ledger-proof.md`).

## Clipping.net (CLIPPING)

- Brands, streamers, labels and apps fund campaigns/bounties; clippers
  sign in with Discord, link and verify their TikTok / Shorts / Reels / X
  accounts (bio code), pick a bounty, post clips, paste the post link,
  and are paid per verified view when a payout cycle closes and passes
  review.
- Payout methods reported on its public pages: PayPal, USDC or USDT on
  Ethereum, fixed per campaign. Bounties show rate per 100K views (or a
  pool), minimum counted views, accepted platforms and requirements such
  as a sound, caption tag or brand mention.
- Operational details that bite (verify in the live bounty): a clip needs
  a minimum view count before its views count at all; the campaign total
  must pass its minimum before payout; rates can differ by platform;
  no botting or duplicate submissions.

## Eligibility and payout honesty

- Before joining any campaign, confirm from the terms/brief: who may
  participate (age, region, account standing), which accounts must be
  connected/verified, payout method and whether the operator can actually
  receive it, identity/tax verification, and counting/review windows.
- Region, timezone and locale settings (see `environment-check.md`) keep
  a browser profile consistent; they do not change eligibility and must
  never be used to misrepresent residence, identity or account ownership.
- Report payout math from the brief's own rate, cap, minimum and fee.
  Views are not guaranteed; a non-compliant clip earns zero.

## Sources (public, checked 2026-12-20)

- https://clipping.net/
- https://clipping.net/blog/how-to-become-a-clipper
- https://clipping.net/docs/getting-started/how-it-works
- https://clipping.net/creators
- https://pacinghouse.com/guides/whop-clipping/
- https://burncaps.app/how-to-start-clipping
- https://remuxe.com/articles/clipping-campaigns
