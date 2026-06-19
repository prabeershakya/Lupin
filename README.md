# Lupin

OSINT username hunter — check username availability across 66+ social networks and platforms.

## Features

- **66 sites** — GitHub, Twitter/X, Instagram, TikTok, Reddit, YouTube, and more
- **Confidence scoring** — each result gets a 0–100% confidence rating based on signals (username in title/body/URL, content size, redirects)
- **WAF detection** — identifies Cloudflare/recaptcha/challenge pages, marks as BLOCKED
- **Locked detection** — 403 responses flagged as LOCKED (may exist, may be bot-blocked)
- **Structured output** — JSON, CSV, HTML (dark-mode report with summary stats)
- **Proxy/Tor support** — route all requests through a proxy or Tor SOCKS5
- **`--discover`** — scan HIT pages for external links, social profiles, personal websites (extracted from visible text only)
- **`--enrich`** — check Wayback Machine for historical snapshots of HIT URLs

## Install

```bash
git clone https://github.com/YOUR_USER/lupin
cd lupin
pip install requests
```

## Usage

```bash
python3 lupin.py -u username
python3 lupin.py -u username --verbose
python3 lupin.py -u username --json -o results.json
python3 lupin.py -u username --csv -o results.csv
python3 lupin.py -u username --html -o report.html
python3 lupin.py -u username --discover --enrich
python3 lupin.py -u username --tor -t 20
python3 lupin.py -u username --proxy http://127.0.0.1:8080
```

## Options

| Flag | Description |
|------|-------------|
| `-u, --username` | Target username (required) |
| `-o, --output` | Save to file (auto-detects JSON/CSV/HTML from extension) |
| `-v, --verbose` | Show live probe results |
| `--strict` | Reject any response that redirects |
| `--no-color` | Disable ANSI colors |
| `-t, --threads` | Thread count (default: 10) |
| `--timeout` | Request timeout in seconds (default: 10) |
| `--proxy` | Proxy URL (http/socks5) |
| `--tor` | Shortcut for `--proxy socks5h://127.0.0.1:9050` |
| `--json` | JSON output |
| `--csv` | CSV output |
| `--html` | HTML report |
| `--discover` | Extract external links from HIT pages |
| `--enrich` | Fetch Wayback Machine snapshots for HIT URLs |

## How `--discover` works

1. Strips `<script>`, `<style>`, `<svg>`, `<noscript>` blocks and HTML tags
2. Finds all `https://` URLs in the remaining visible text
3. Filters out asset files (`.js`, `.css`, `.png`, etc.) and same-domain links
4. Returns up to 20 external links per page

## How `--enrich` works

For each HIT/LOCKED URL, queries the Wayback Machine `available` API for the closest snapshot. Returns the snapshot URL, timestamp, and HTTP status.

## Supported Sites

66 sites including GitHub, Reddit, Twitter/X, Instagram, TikTok, YouTube, Twitch, Steam, Spotify, Telegram, Discord (via Chess.com), Pinterest, GitLab, HackerNews, Keybase, Medium, Flickr, Snapchat, Patreon, and more.

## Notes

- **Reddit**: blocked by both `www` (JS challenge) and `old` (403). Use `--tor` or visit manually
- **TikTok**: detected via `"uniqueId"` in embedded page JSON. Mobile User-Agent required
