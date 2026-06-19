# Lupin.py — Project Status

## Goal
Transform Lupin.py into a robust OSINT username hunter tool (Sherlock-like) with accurate detection, WAF bypass, structured output (JSON/CSV/HTML), and OSINT enrichment features (`--discover`, `--enrich`).

## Infrastructure
- **Language**: Python 3, `requests` library only — no headless browser
- **File**: `/home/duck/CTF/tools/Lupin.py` (now 813 lines)
- **Status**: `/home/duck/CTF/tools/status.md`

## Done
### Core Detection
- **Redirect-to-root bug** (lines 247–269): `final_parsed.path.rstrip("/")` returned `""` for root `/`, skipping the path comparison check entirely. Fixed with `or "/"` fallback so redirects to home are detected as MISS
- **Expanded `GLOBAL_FAIL_SIGNATURES`** from 22 to 47 patterns
- **Fixed `is_waf_blocked` 2000-byte cap**: now runs at any size ≥150 bytes
- **Added specific WAF signatures**: `"please wait for verification"` and `"js_challenge"` match Reddit's challenge page without false positives

### WAF & Proxy
- **`--proxy` / `--tor`**: routes all requests through a proxy. `--tor` is shortcut for `socks5h://127.0.0.1:9050`
- **`--timeout N`**: configurable request timeout (default 10s)
- **WAF → BLOCKED, 403 → LOCKED**: clear distinction between bot-blocking and inconclusive

### Confidence Scoring
- **Confidence scoring**: signals weighted (username in title +25, body +20, URL +15, content size +10, no redirect +5). HIT base 30%, capped at 100%. LOCKED capped at 60%

### Output Formats
- **`--json` / `--csv` / `--html`**: machine-readable output. Auto-detects from `-o` file extension
- **HTML report**: dark-mode theme, summary stats bar, color-coded rows, confidence badges, clickable links
- **`--discover`**: scans HIT pages for emails, phones, Discord invites, Telegram handles, crypto addresses, URLs. Displayed in terminal output, JSON, HTML
- **`--enrich`**: checks Wayback Machine CDX API for historical snapshots of HIT URLs. Displayed in terminal output, JSON, HTML

### Site-Specific Fixes
- **Reddit**: `www.reddit.com` → JS challenge (BLOCKED). `old.reddit.com` → 403 (LOCKED). Both inconclusive — use `--tor` or visit manually
- **TikTok**: `confirm` pattern (`"uniqueId":"username"`) runs BEFORE fail strings to avoid i18n-key false positives. Mobile UA required
- **`confirm` field in SITES**: runs username check BEFORE fail strings for sites with embedded JSON data

## In Progress
- **(none)**

## Next Steps
- **`--list` (batch matrix mode)**: scan multiple usernames from a file, output matrix with users as rows, sites as columns
- **`--category` filter**: tag sites as `social`, `dev`, `gaming`, `forum`, `blog`, `video` and scan only specific categories
- **Profile scraping**: scrape display name, bio, avatar URL, follower count from HIT pages and store alongside the result
- **Google Cache / Pastebin enrichment**: additional sources for `--enrich`

## Key Decisions
- **Trust confirm over fail strings**: for TikTok, the `confirm` pattern runs BEFORE global/site fail strings because page i18n bundles contain generic "unavailable" strings for ALL users
- **Mobile UA for WAF-heavy sites**: TikTok requires Android mobile User-Agent to avoid slardar WAF. Added `"mobile": True` flag
- **WAF signature additions must be specific**: single-word signatures like "verification" or "blocked" cause false positives. Use multi-word phrases or unique tokens
- **`is_waf_blocked` scoring**: requires ≥2 WAF signature matches across the full content
- **Enrichment runs after probes finish**: contacts and wayback data collected in a second pass over HIT/LOCKED URLs so probe speed is unaffected

## Critical Context
- **Reddit is unfixable via requests**: both domains block automated requests. Tool correctly marks them inconclusive
- **TikTok SPA reliance**: detection relies on finding `"uniqueId":"username"` in embedded JSON bundle. Works with mobile UA but may break if TikTok changes their app shell
- **Contact regex patterns are basic**: phone, bitcoin, and URL patterns may produce false positives. The tool surfaces data for analyst verification
- **Wayback API rate limits**: the `available` endpoint is fast but may be slow for many URLs. Consider parallelizing in future
