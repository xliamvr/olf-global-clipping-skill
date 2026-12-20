# Environment check — region, timezone, locale, IP leaks

Purpose: one consistent browser profile per global account, verified
before research or upload sessions. This keeps the profile coherent
(region, clock and language telling one story) and prevents accidental
local-IP exposure through the wrong browser. It does not change campaign
eligibility and must never be used to misrepresent residence or identity;
eligibility, payout and identity checks use the operator's real details.

## Pick ONE profile (never mix)

| Profile | Dedicated proxy region | Custom timezone | Locale |
| --- | --- | --- | --- |
| US West (HERMES current) | United States (West) | America/Los_Angeles | English (US), en-US |
| US East | United States (East) | America/New_York | English (US), en-US |
| UK | United Kingdom | Europe/London | English (UK), en-GB |

- US proxy + London timezone, or UK proxy + en-US + New York clock, are
  mismatches. Choose the profile that matches the account's campaign
  market and keep it stable; do not hop regions between sessions.
- The timezone follows the observed proxy city, not the other way
  round: a California exit means America/Los_Angeles, an East Coast
  exit means America/New_York. Do not force New York onto a West Coast
  exit, and do not change the profile between sessions without
  re-verifying the whole checklist.

## Verify in the SAME browser that will be used

Run these checks inside the designated account browser/profile (for
example the Muse virtual browser configured for that account), not in a
different browser, and record the observed values:

1. **Exit IP**: open an IP-check page (for example browserleaks.com/ip).
   Record IP, country, region/state, city, ISP/ASN and usage type.
   Pass = country matches the chosen profile.
2. **Timezone**: the IP page and browserleaks.com/javascript show the
   browser timezone. Pass = the timezone of the exit IP's city (for example
   America/Los_Angeles for a California exit, America/New_York for an
   East Coast exit, Europe/London for a UK exit).
3. **Language/locale**: Accept-Language / navigator.languages.
   Pass = en-US first (US profile) or en-GB first (UK profile).
4. **WebRTC leak**: browserleaks.com/webrtc. Pass = public IP is empty
   or equals the exit IP; any other public IP is a fail — stop and fix
   before opening a campaign platform.
5. **DNS / IPv6 leak**: DNS resolver location and any IPv6 address shown
   on the IP page. Pass = no resolver or IPv6 address from the operator's
   local network/country.
6. **Geolocation**: permission denied/off for campaign and social sites;
   never grant precise location from a phone or local browser.

## Phone-control rule

- Giving instructions to the account from a phone chat does not route the
  platform session through the phone; the platform sees the designated
  browser's exit IP.
- Opening the platform app or website directly on the phone DOES use the
  phone's local connection. Keep logins, research and uploads inside the
  designated browser; do not "just check quickly" from the phone.
- The same applies to any other local browser: one account, one profile,
  one exit region.

## Report format (to Liam, before first upload session)

```text
Profile: US / UK
Proxy region setting: <value shown in settings>
Custom timezone setting: <value>
Locale setting: <value>
Observed exit IP: <ip> (<city, region, country>, <ISP/ASN>)
Observed browser timezone: <value>
Observed language: <value>
WebRTC: pass/fail (<what was shown>)
DNS/IPv6: pass/fail (<what was shown>)
Geolocation permission: off/denied
Checked in: <which browser/profile>, <date/time with timezone>
```

Report only values actually observed in that account's browser. If a
setting cannot be found or a check fails, say so plainly and stop before
uploading; do not substitute values from another account or browser.
