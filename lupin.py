import requests
import concurrent.futures
import random
import time
import argparse
import urllib3
import re
import sys
import json
import csv
from urllib.parse import urlparse, quote

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:123.0) Gecko/20100101 Firefox/123.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.3 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.6261.119 Mobile Safari/537.36",
]

class C:
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    CYAN = "\033[96m"
    MAGENTA = "\033[95m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RESET = "\033[0m"

no_color = False

def c(code, text):
    if no_color:
        return text
    return f"{code}{text}{C.RESET}"

GLOBAL_FAIL_SIGNATURES = [
    "not found", "doesn't exist", "does not exist", "page not found",
    "account not found", "user not found", "unavailable", "suspended",
    "deactivated", "no such user", "this account doesn't exist",
    "couldn't find this account", "page isn't available", "page doesn't exist",
    "sorry, that page", "whoops", "we couldn't find that page",
    "content is unavailable", "no user", "profile not found",
    "this profile is not available", "page not avaliable",
    "was not found", "cannot be found", "could not be found",
    "profile does not exist", "account does not exist", "user does not exist",
    "this user was not found", "this profile was not found",
    "nobody on", "goes by that name", "name doesn't exist",
    "the specified profile could not be found",
    "this page is no longer available", "this page is unavailable",
    "the link you followed may be broken",
    "looks like this page is missing",
    "we can't find that", "we can't find the page",
    "we can't seem to find", "we cannot find",
    "sorry we couldn't find", "sorry we cannot find",
    "no account with that username", "no user with that name",
    "no user with that username", "this channel doesn't exist",
    "channel not found", "this user does not exist",
    "the page you are looking for doesn't exist",
    "this page doesn't seem to exist",
    "we're sorry", "we are sorry",
    "page not avaliable",
]

FAIL_PATH_PATTERNS = [
    "/404", "/notfound", "/not-found", "/not_found", "/error",
    "/missing", "/nouser", "/doesntexist", "/does-not-exist",
    "/does_not_exist", "/user-not-found", "/usernotfound",
    "/signup", "/sign-up", "/signup/", "/signin", "/sign-in", "/sign_in",
    "/login", "/log-in", "/login/", "/auth/login", "/accounts/login",
    "/register", "/join",
    "/users/sign_in", "/users/signin", "/users/login",
    "/search?q=", "/search/redirect", "/account-recovery",
    "/home", "/home/",
]

WAF_SIGNATURES = [
    "please wait", "please wait...",
    "please wait for verification", "js_challenge",
    "slardar", "wafchallenge", "_wafchallengeid",
    "cf-browser-verification", "cf-challenge",
    "g-recaptcha", "hcaptcha",
    "challenge-platform", "turnstile",
    "attention required", "checking your browser",
    "just a moment", "ddos protection",
    "you have been blocked", "access denied",
]

SITES = {
    "GitHub": {"url": "https://github.com/{}", "fail_strings": ["not found", "there isn't a github page"]},
    "Reddit": {"url": "https://old.reddit.com/user/{}", "fail_strings": ["sorry, nobody on reddit goes by that name", "page not found"]},
    "Twitter/X": {"url": "https://x.com/{}", "fail_strings": ["this account doesn't exist", "page doesn't exist"]},
    "Instagram": {"url": "https://www.instagram.com/{}", "fail_strings": ["sorry, this page isn't available", "page not found", "the link you followed may be broken"]},
    "TikTok": {"url": "https://www.tiktok.com/@{}", "fail_strings": [], "confirm": '"uniqueId":"{}"', "mobile": True},
    "Pinterest": {"url": "https://www.pinterest.com/{}/", "fail_strings": ["whoops! we couldn't find that page", "page not found"]},
    "Twitch": {"url": "https://www.twitch.tv/{}", "fail_strings": ["sorry, the channel", "content is unavailable", "page not found"]},
    "GitLab": {"url": "https://gitlab.com/{}", "fail_strings": ["404", "page not found"]},
    "HackerNews": {"url": "https://news.ycombinator.com/user?id={}", "fail_strings": ["no such user"]},
    "DevTo": {"url": "https://dev.to/{}", "fail_strings": ["404", "page not found"]},
    "Keybase": {"url": "https://keybase.io/{}", "fail_strings": ["sorry, that user doesn't exist"]},
    "Roblox": {"url": "https://www.roblox.com/users/profile?username={}", "fail_strings": ["404", "page not found"]},
    "Spotify": {"url": "https://open.spotify.com/user/{}", "fail_strings": ["oh snap, we couldn't find"]},
    "SoundCloud": {"url": "https://soundcloud.com/{}", "fail_strings": ["sounds page doesn't exist", "we can't find that user", "page not found"]},
    "Medium": {"url": "https://medium.com/@{}", "fail_strings": ["page not found", "404"]},
    "Blogger": {"url": "https://{}.blogspot.com", "fail_strings": ["404 not found", "page not found"]},
    "Bugcrowd": {"url": "https://bugcrowd.com/{}", "fail_strings": ["404 not found", "page not found"]},
    "BuyMeACoffee": {"url": "https://buymeacoffee.com/{}", "fail_strings": ["page not found", "looks like this page is missing"]},
    "Gravatar": {"url": "https://en.gravatar.com/{}", "fail_strings": ["user not found", "404"]},
    "Flickr": {"url": "https://www.flickr.com/people/{}", "fail_strings": ["page not found", "404", "no one found"]},
    "About.me": {"url": "https://about.me/{}", "fail_strings": ["page not found", "we couldn't find the page"]},
    "YouTube": {"url": "https://www.youtube.com/@{}", "fail_strings": ["not found", "page not found", "this channel doesn't exist"]},
    "Telegram": {"url": "https://t.me/{}", "fail_strings": ["sorry, this page doesn't seem to exist", "page not found"]},
    "Snapchat": {"url": "https://www.snapchat.com/add/{}", "fail_strings": ["page not found", "404", "couldn't find"]},
    "Patreon": {"url": "https://www.patreon.com/{}", "fail_strings": ["page not found", "we couldn't find the page"]},
    "Chess.com": {"url": "https://www.chess.com/member/{}", "fail_strings": ["page not found", "404", "whoops"]},
    "Mastodon.social": {"url": "https://mastodon.social/@{}", "fail_strings": ["page not found", "404", "no account with that username"]},
    "Dribbble": {"url": "https://dribbble.com/{}", "fail_strings": ["page not found", "404", "whoops"]},
    "Behance": {"url": "https://www.behance.net/{}", "fail_strings": ["page not found", "404"]},
    "Vimeo": {"url": "https://vimeo.com/{}", "fail_strings": ["page not found", "couldn't find that page"]},
    "Steam": {"url": "https://steamcommunity.com/id/{}", "fail_strings": ["the specified profile could not be found", "page not found"]},
    "WordPress": {"url": "https://{}.wordpress.com", "fail_strings": ["page not found", "404", "doesn't exist"]},
    "Trello": {"url": "https://trello.com/{}", "fail_strings": ["page not found", "404", "couldn't find that page"]},
    "Imgur": {"url": "https://imgur.com/user/{}", "fail_strings": ["page not found", "404", "this page is no longer available"]},
    "Disqus": {"url": "https://disqus.com/by/{}", "fail_strings": ["page not found", "404", "we couldn't find that page"]},
    "Wattpad": {"url": "https://www.wattpad.com/user/{}", "fail_strings": ["page not found", "404", "this user doesn't exist"]},
    "Giters": {"url": "https://giters.com/{}", "fail_strings": ["page not found", "404"]},
    "Giphy": {"url": "https://giphy.com/{}", "fail_strings": ["page not found", "404"]},
    "Replit": {"url": "https://replit.com/@{}", "fail_strings": ["page not found", "404", "we couldn't find that page"]},
    "CodePen": {"url": "https://codepen.io/{}", "fail_strings": ["page not found", "404"]},
    "Topcoder": {"url": "https://topcoder.com/members/{}", "fail_strings": ["page not found", "404", "no such profile"]},
    "TripAdvisor": {"url": "https://www.tripadvisor.com/members/{}", "fail_strings": ["page not found", "this page is unavailable"]},
    "Wikipedia": {"url": "https://en.wikipedia.org/wiki/User:{}", "fail_strings": ["page not found", "doesn't exist", "no page titled"]},
    "Etsy": {"url": "https://www.etsy.com/people/{}", "fail_strings": ["page not found", "404", "we're sorry"]},
    "VSCO": {"url": "https://vsco.co/{}/gallery", "fail_strings": ["page not found", "couldn't find that page"]},
    "Fiverr": {"url": "https://www.fiverr.com/{}", "fail_strings": ["page not found", "404", "not found"]},
    "CashApp": {"url": "https://cash.app/${}", "fail_strings": ["page not found", "404", "that page doesn't exist"]},
    "Venmo": {"url": "https://venmo.com/{}", "fail_strings": ["page not found", "404", "that profile doesn't exist"]},
    "TrainerRoad": {"url": "https://trainerroad.com/athlete/{}", "fail_strings": ["page not found", "404"]},
    "Mixcloud": {"url": "https://www.mixcloud.com/{}", "fail_strings": ["page not found", "404", "we couldn't find that page"]},
    "Trakt": {"url": "https://trakt.tv/users/{}", "fail_strings": ["page not found", "404"]},
    "Poshmark": {"url": "https://poshmark.com/closet/{}", "fail_strings": ["page not found", "the page you are looking for doesn't exist"]},
    "LeetCode": {"url": "https://leetcode.com/u/{}", "fail_strings": ["page not found", "404", "not found"]},
    "Scribd": {"url": "https://www.scribd.com/{}", "fail_strings": ["page not found", "404", "we can't find that page"]},
    "Rumble": {"url": "https://rumble.com/user/{}", "fail_strings": ["page not found", "this user does not exist"]},
    "Odysee": {"url": "https://odysee.com/@{}", "fail_strings": ["page not found", "404", "doesn't exist"]},
    "Bitchute": {"url": "https://www.bitchute.com/channel/{}", "fail_strings": ["page not found", "404", "channel not found"]},
    "DailyMotion": {"url": "https://www.dailymotion.com/{}", "fail_strings": ["page not found", "404", "this user doesn't exist"]},
    "VK": {"url": "https://vk.com/{}", "fail_strings": ["page not found", "no user", "this page doesn't exist"]},
    "SlideShare": {"url": "https://www.slideshare.net/{}", "fail_strings": ["page not found", "404"]},
    "Issuu": {"url": "https://issuu.com/{}", "fail_strings": ["page not found", "404"]},
    "Gumroad": {"url": "https://gumroad.com/{}", "fail_strings": ["page not found", "404", "doesn't exist"]},
    "Bilibili": {"url": "https://space.bilibili.com/{}", "fail_strings": ["page not found", "404", "doesn't exist"]},
    "Carrd": {"url": "https://{}.carrd.co", "fail_strings": ["page not found", "404", "doesn't exist"]},
    "HackerOne": {"url": "https://hackerone.com/{}", "fail_strings": ["page not found", "404", "not found"]},
    "OpenSea": {"url": "https://opensea.io/{}", "fail_strings": ["page not found", "404", "doesn't exist"]},
}

def compute_confidence(username, result_type, status, final_url, title_lower, content_lower, content_len, was_redirected):
    if result_type == "HIT":
        c = 30
        if username.lower() in title_lower:
            c += 25
        if username.lower() in content_lower:
            c += 20
        if username.lower() in final_url.lower():
            c += 15
        if content_len > 5000:
            c += 5
        if content_len > 20000:
            c += 5
        if not was_redirected:
            c += 5
        return min(c, 100)
    if result_type == "LOCKED":
        c = 20
        if username.lower() in final_url.lower():
            c += 15
        return min(c, 60)
    return 0

def is_waf_blocked(html):
    lower = html.lower()
    if len(html) < 150:
        return False
    if len(html) < 500:
        score = 0
        for sig in WAF_SIGNATURES:
            if sig in lower:
                score += 1
        return score >= 2
    score = 0
    for sig in WAF_SIGNATURES:
        if sig in lower:
            score += 1
    return score >= 2

def extract_title(html):
    match = re.search(r'<title>(.*?)</title>', html, re.IGNORECASE | re.DOTALL)
    return match.group(1).strip().lower() if match else ""

def url_has_fail_path(final_url):
    parsed = urlparse(final_url)
    path_lower = parsed.path.lower()
    for pattern in FAIL_PATH_PATTERNS:
        if pattern in path_lower:
            return True
    domain_lower = parsed.netloc.lower()
    if any(domain in domain_lower for domain in ["accounts.", "login.", "signup.", "signin.", "auth."]):
        return True
    return False

def vprint(*args, **kwargs):
    if kwargs.get("verbose"):
        del kwargs["verbose"]
        print(*args, **kwargs)

def probe(username, site_data, verbose=False, strict=False, timeout=10, proxies=None):
    name, data = site_data
    url = data["url"].format(quote(username))
    fail_strings = data.get("fail_strings", [])
    confirm = data.get("confirm")
    mobile = data.get("mobile", False)

    headers = {
        "User-Agent": USER_AGENTS[-1] if mobile else random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Connection": "keep-alive",
    }

    try:
        time.sleep(random.uniform(0.3, 1.0))
        response = requests.get(url, headers=headers, allow_redirects=True, timeout=timeout, verify=False, proxies=proxies)
        final_url = response.url
        status = response.status_code

        if response.status_code == 429:
            if verbose:
                print(f"  {c(C.YELLOW, 'RATE-LIMITED')} {name} (429)")
            time.sleep(3)
            return None

        if status == 404:
            if verbose:
                print(f"  {c(C.RED, 'MISS')}     {name} (404)")
            return None

        if status in (410, 451):
            if verbose:
                print(f"  {c(C.RED, 'MISS')}     {name} ({status})")
            return None

        if 500 <= status < 600:
            if verbose:
                print(f"  {c(C.RED, 'ERROR')}   {name} (Server Error {status})")
            return None

        if strict and urlparse(final_url).path != urlparse(url).path:
            if verbose:
                print(f"  {c(C.RED, 'MISS')}     {name} (Strict: redirect)")
            return None

        if is_waf_blocked(response.text):
            if verbose:
                print(f"  {c(C.MAGENTA, 'BLOCKED')}  {name} (WAF)")
            return f"[!] BLOCKED: {name} (WAF/blocked) -> {final_url} [0%]"

        content_lower = response.text.lower()
        title_lower = extract_title(response.text)
        content_len = len(response.text)

        if content_len < 150:
            if verbose:
                print(f"  {c(C.RED, 'MISS')}     {name} (content too small: {content_len}b)")
            return None

        if confirm:
            expected = confirm.format(username.lower()).lower()
            if expected in content_lower:
                if verbose:
                    print(f"  {c(C.GREEN, 'HIT')}      {name} (confirmed)")
                was_redirected = len(response.history) > 0
                conf = compute_confidence(username, "HIT", status, final_url,
                                          title_lower, content_lower, content_len, was_redirected)
                return f"[+] HIT: {name} -> {final_url} [{conf}%]"
            if verbose:
                print(f"  {c(C.RED, 'MISS')}     {name} (confirm string not found)")
            return None

        for fail in GLOBAL_FAIL_SIGNATURES:
            if fail in title_lower:
                if verbose:
                    print(f"  {c(C.RED, 'MISS')}     {name} (title: {title_lower[:50]})")
                return None
            if fail in content_lower:
                if verbose:
                    print(f"  {c(C.RED, 'MISS')}     {name} (global fail in body)")
                return None

        for fail in fail_strings:
            if fail.lower() in content_lower:
                if verbose:
                    print(f"  {c(C.RED, 'MISS')}     {name} (site-specific fail)")
                return None

        if len(response.history) > 0:
            orig_parsed = urlparse(url)
            final_parsed = urlparse(final_url)
            orig_path = orig_parsed.path.rstrip("/") or "/"
            final_path = final_parsed.path.rstrip("/") or "/"
            orig_domain = orig_parsed.netloc.lower()
            final_domain = final_parsed.netloc.lower()

            if orig_domain != final_domain and orig_domain not in final_domain:
                if verbose:
                    print(f"  {c(C.RED, 'MISS')}     {name} (domain redirect: {final_domain})")
                return None

            if orig_path != final_path:
                if url_has_fail_path(final_url) or final_path == "/":
                    if verbose:
                        print(f"  {c(C.RED, 'MISS')}     {name} (redirect to error/home path)")
                    return None
                if verbose:
                    print(f"  {c(C.YELLOW, 'REDIR')}   {name} -> {final_url}")

        if status == 200 or status == 403:
            was_redirected = len(response.history) > 0
            result_type = "HIT" if status == 200 else "LOCKED"
            conf = compute_confidence(username, result_type, status, final_url,
                                      title_lower, content_lower, content_len, was_redirected)
            if verbose:
                label = c(C.GREEN, 'HIT') if status == 200 else c(C.YELLOW, 'LOCKED')
                print(f"  {label}      {name} ({conf}%)")
            if status == 200:
                return f"[+] HIT: {name} -> {final_url} [{conf}%]"
            else:
                return f"[~] LOCKED: {name} (403 Forbidden) -> {final_url} [{conf}%]"

        if verbose:
            print(f"  {c(C.RED, 'MISS')}     {name} (unhandled status {status})")
        return None

    except requests.exceptions.Timeout:
        if verbose:
            print(f"  {c(C.DIM, 'TIMEOUT')}  {name}")
    except requests.exceptions.ConnectionError:
        if verbose:
            print(f"  {c(C.DIM, 'CONN ERR')} {name}")
    except requests.exceptions.RequestException as e:
        if verbose:
            print(f"  {c(C.DIM, 'ERROR')}   {name} ({type(e).__name__})")

    return None

def parse_result_line(s):
    conf = 0
    m = re.search(r'\[(\d+)%\]$', s)
    if m:
        conf = int(m.group(1))
        s = s[:m.start()].rstrip()
    if s.startswith("[+] HIT:"):
        site = s.split("->")[0].replace("[+] HIT:", "").strip()
        url = s.split("->")[1].strip() if "->" in s else ""
        return ("HIT", site, url, conf)
    if s.startswith("[~] LOCKED:"):
        rest = s.split("->")[0].replace("[~] LOCKED:", "").strip()
        site = rest.split("(")[0].strip()
        url = s.split("->")[1].strip() if "->" in s else ""
        return ("LOCKED", site, url, conf)
    if s.startswith("[!] BLOCKED:"):
        rest = s.split("->")[0].replace("[!] BLOCKED:", "").strip()
        site = rest.split("(")[0].strip()
        url = s.split("->")[1].strip() if "->" in s else ""
        return ("BLOCKED", site, url, conf)
    return ("UNKNOWN", "", "", 0)

def is_asset_url(url):
    path = urlparse(url).path.lower()
    return path.endswith(('.js', '.css', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.ico', '.webp',
                          '.woff', '.woff2', '.ttf', '.eot', '.mp4', '.webm', '.mp3', '.json'))

def scan_links(html, base_url=""):
    cleaned = re.sub(r'<(script|style|noscript|svg)[^>]*>.*?</\1>', '', html, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r'<[^>]+>', ' ', cleaned)
    cleaned = re.sub(r'\s+', ' ', cleaned)
    base_domain = urlparse(base_url).netloc.lower().lstrip('www.') if base_url else ""
    urls = re.findall(r'https?://(?:www\.)?[-a-zA-Z0-9@:%._+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}(?:[-a-zA-Z0-9()@:%_+.~#?&//=]*)', cleaned)
    seen = set()
    result = []
    for u in urls:
        u = u.rstrip('/.,;:!?)')
        if u in seen:
            continue
        seen.add(u)
        if is_asset_url(u):
            continue
        dom = urlparse(u).netloc.lower().lstrip('www.')
        if dom and dom != base_domain and not dom.endswith('.' + base_domain):
            result.append(u)
    return result[:20]

def check_wayback(url):
    try:
        api = f"https://archive.org/wayback/available?url={url}"
        r = requests.get(api, timeout=10, verify=False)
        data = r.json()
        snapshots = data.get("archived_snapshots", {})
        closest = snapshots.get("closest", {})
        if closest and closest.get("available", False):
            return {
                "available": True,
                "snapshot_url": closest.get("url", ""),
                "timestamp": closest.get("timestamp", ""),
                "status": closest.get("status", ""),
            }
    except Exception:
        pass
    return {"available": False, "snapshot_url": "", "timestamp": "", "status": ""}

def output_json(results, file=None):
    data = {
        "username": results["username"],
        "sites_checked": len(SITES),
        "summary": {
            "hits": len(results["hits"]),
            "locked": len(results["locked"]),
            "blocked": len(results["blocked"]),
        },
        "results": {
            "hits": [{"site": s, "url": u, "confidence": c} for _, s, u, c in results["hits"]],
            "locked": [{"site": s, "url": u, "confidence": c} for _, s, u, c in results["locked"]],
            "blocked": [{"site": s, "url": u, "confidence": c} for _, s, u, c in results["blocked"]],
        },
    }
    if "links" in results and any(v for v in results["links"].values()):
        data["links"] = {k: v for k, v in results["links"].items() if v}
    if "wayback" in results:
        data["wayback"] = {k: v for k, v in results["wayback"].items() if v.get("available")}
    out = json.dumps(data, indent=2)
    if file:
        file.write(out)
    else:
        print(out)

def output_csv(results, file=None):
    writer = csv.writer(file or sys.stdout)
    writer.writerow(["site", "result", "url", "confidence"])
    for kind, site, url, conf in sorted(results["hits"] + results["locked"] + results["blocked"]):
        writer.writerow([site, kind, url, conf])

def output_html(results, file=None):
    username = results["username"]
    hits, locked, blocked = results["hits"], results["locked"], results["blocked"]
    all_results = sorted(
        [("HIT", s, u, c) for _, s, u, c in hits]
        + [("LOCKED", s, u, c) for _, s, u, c in locked]
        + [("BLOCKED", s, u, c) for _, s, u, c in blocked],
        key=lambda x: x[1]
    )

    total = len(SITES)
    found = len(hits) + len(locked)

    rows = ""
    for kind, site, url, conf in all_results:
        if kind == "HIT":
            badge = f'<span class="badge hit">{conf}%</span>'
            row_class = "row-hit"
        elif kind == "LOCKED":
            badge = f'<span class="badge locked">{conf}%</span>'
            row_class = "row-locked"
        else:
            badge = '<span class="badge blocked">BLOCKED</span>'
            row_class = "row-blocked"

        rows += f"""\
        <tr class="{row_class}">
          <td class="site-cell"><a href="{url}" target="_blank">{site}</a></td>
          <td class="kind-cell">{kind}</td>
          <td class="conf-cell">{badge}</td>
          <td class="url-cell"><a href="{url}" target="_blank">{url}</a></td>
        </tr>
"""

    extra_sections = ""

    links = results.get("links")
    if links and any(v for v in links.values()):
        link_rows = ""
        for site_name, urls in sorted(links.items()):
            if not urls:
                continue
            for u in urls:
                link_rows += f'<tr><td class="site-cell">{site_name}</td><td class="url-cell"><a href="{u}" target="_blank">{u}</a></td></tr>\n'
        extra_sections += f"""
  <h2 style="margin-top:2rem;font-size:1.25rem">External Links</h2>
  <table>
    <thead><tr><th>Site</th><th>Link</th></tr></thead>
    <tbody>
{link_rows}    </tbody>
  </table>"""

    wayback = results.get("wayback")
    if wayback and any(v.get("available") for v in wayback.values()):
        wb_rows = ""
        for site_name, snap in sorted(wayback.items()):
            if not snap.get("available"):
                continue
            ts = snap.get("timestamp", "?")[:10]
            wb_rows += f'<tr><td class="site-cell">{site_name}</td><td class="url-cell"><a href="{snap["snapshot_url"]}" target="_blank">{ts}</a></td></tr>\n'
        extra_sections += f"""
  <h2 style="margin-top:2rem;font-size:1.25rem">Wayback Snapshots</h2>
  <table>
    <thead><tr><th>Site</th><th>Latest Snapshot</th></tr></thead>
    <tbody>
{wb_rows}    </tbody>
  </table>"""

    html = f"""\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Lupin — {username}</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0d1117; color: #c9d1d9; padding: 2rem; }}
  .container {{ max-width: 960px; margin: 0 auto; }}
  h1 {{ font-size: 1.5rem; margin-bottom: .25rem; }}
  h1 span {{ color: #58a6ff; }}
  .subtitle {{ color: #8b949e; font-size: .875rem; margin-bottom: 1.5rem; }}
  .summary {{ display: flex; gap: 1rem; margin-bottom: 2rem; }}
  .stat {{ background: #161b22; border: 1px solid #30363d; border-radius: 6px; padding: 1rem 1.5rem; text-align: center; flex: 1; }}
  .stat .num {{ font-size: 2rem; font-weight: 700; }}
  .stat .label {{ font-size: .75rem; text-transform: uppercase; letter-spacing: .05em; color: #8b949e; }}
  .num.hit {{ color: #3fb950; }} .num.locked {{ color: #d29922; }} .num.blocked {{ color: #f85149; }}
  table {{ width: 100%; border-collapse: collapse; margin-bottom: 1rem; }}
  th {{ text-align: left; padding: .5rem .75rem; border-bottom: 2px solid #30363d; font-size: .75rem; text-transform: uppercase; letter-spacing: .05em; color: #8b949e; }}
  td {{ padding: .5rem .75rem; border-bottom: 1px solid #21262d; font-size: .875rem; }}
  .row-hit td {{ border-left: 3px solid #3fb950; }}
  .row-locked td {{ border-left: 3px solid #d29922; }}
  .row-blocked td {{ border-left: 3px solid #f85149; }}
  .site-cell a {{ color: #c9d1d9; text-decoration: none; font-weight: 600; }}
  .site-cell a:hover {{ color: #58a6ff; }}
  .kind-cell {{ color: #8b949e; font-size: .75rem; }}
  .url-cell {{ max-width: 400px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
  .url-cell a {{ color: #58a6ff; text-decoration: none; }}
  .url-cell a:hover {{ text-decoration: underline; }}
  .badge {{ display: inline-block; padding: .125rem .5rem; border-radius: 9999px; font-size: .75rem; font-weight: 600; }}
  .badge.hit {{ background: rgba(63,185,80,.15); color: #3fb950; }}
  .badge.locked {{ background: rgba(210,153,34,.15); color: #d29922; }}
  .badge.blocked {{ background: rgba(248,81,73,.15); color: #f85149; }}
  .empty {{ text-align: center; padding: 3rem; color: #8b949e; }}
</style>
</head>
<body>
<div class="container">
  <h1>Lupin <span>{username}</span></h1>
  <p class="subtitle">{found} found / {total} sites &middot; {len(blocked)} blocked by WAF</p>
  <div class="summary">
    <div class="stat"><div class="num hit">{len(hits)}</div><div class="label">Hits</div></div>
    <div class="stat"><div class="num locked">{len(locked)}</div><div class="label">Locked</div></div>
    <div class="stat"><div class="num blocked">{len(blocked)}</div><div class="label">Blocked</div></div>
    <div class="stat"><div class="num" style="color:#8b949e">{total - found - len(blocked)}</div><div class="label">Not Found</div></div>
  </div>
  <table>
    <thead><tr><th>Site</th><th>Status</th><th>Confidence</th><th>URL</th></tr></thead>
    <tbody>
{rows}    </tbody>
  </table>
{extra_sections}
  <p class="subtitle" style="margin-top:1.5rem;text-align:center">Generated by Lupin</p>
</div>
</body>
</html>"""
    if file:
        file.write(html)
    else:
        print(html)

def write_stdout(results, username, output_file):
    hits, locked, blocked = results["hits"], results["locked"], results["blocked"]

    total_found = len(hits) + len(locked)
    summary = (
        f"  {c(C.GREEN + C.BOLD, str(len(hits)))} hits  "
        f"{c(C.YELLOW + C.BOLD, str(len(locked)))} locked  "
        f"{c(C.MAGENTA + C.BOLD, str(len(blocked)))} blocked  "
        f"{c(C.DIM, f'({total_found}/{len(SITES)} confirmed)')}"
    )

    print()
    print(f"  {'=' * 56}")
    print(f"  {c(C.BOLD, 'RESULTS')}")
    print(f"  {'=' * 56}")
    print(f"  {summary}")
    print(f"  {'=' * 56}")

    if hits:
        print(f"\n  {c(C.GREEN + C.BOLD, 'CONFIRMED HITS')}")
        for _, site, url, conf in sorted(hits):
            conf_color = C.GREEN if conf >= 70 else C.YELLOW if conf >= 40 else C.RED
            print(f"    {c(C.GREEN, '+')} {c(C.BOLD, site)} {c(conf_color, f'({conf}%)')}")
            print(f"      {c(C.DIM, url)}")

    if locked:
        print(f"\n  {c(C.YELLOW + C.BOLD, 'LOCKED (403)')}  {c(C.DIM, '— may exist, may be bot-blocked')}")
        for _, site, url, conf in sorted(locked):
            print(f"    {c(C.YELLOW, '~')} {c(C.BOLD, site)} {c(C.YELLOW, f'({conf}%)')}")
            print(f"      {c(C.DIM, url)}")

    if blocked:
        print(f"\n  {c(C.MAGENTA + C.BOLD, 'BLOCKED (WAF)')}  {c(C.DIM, '— could not determine')}")
        for _, site, url, conf in sorted(blocked):
            print(f"    {c(C.MAGENTA, '!')} {c(C.BOLD, site)}")
            print(f"      {c(C.DIM, url)}")

    links = results.get("links")
    if links:
        print(f"\n  {'=' * 56}")
        print(f"  {c(C.CYAN + C.BOLD, 'LINKS DISCOVERED')}")
        print(f"  {'=' * 56}")
        any_links = False
        for site_name, urls in sorted(links.items()):
            if urls:
                any_links = True
                print(f"\n    {c(C.BOLD, site_name)}")
                for u in urls:
                    print(f"      {c(C.CYAN, '→')} {u}")
        if not any_links:
            print(f"    {c(C.DIM, 'No external links found on HIT pages')}")

    if results.get("wayback"):
        print(f"\n  {'=' * 56}")
        print(f"  {c(C.CYAN + C.BOLD, 'WAYBACK SNAPSHOTS')}")
        print(f"  {'=' * 56}")
        any_wayback = False
        for site_name, snap in sorted(results["wayback"].items()):
            if snap.get("available"):
                any_wayback = True
                ts = snap.get("timestamp", "?")[:10]
                print(f"    {c(C.BOLD, site_name)}: {c(C.DIM, ts)} → {snap['snapshot_url']}")
        if not any_wayback:
            print(f"    {c(C.DIM, 'No Wayback snapshots available')}")

def execute_hunt(username, verbose, output_file, strict, threads, timeout=10, proxies=None, json_output=False, csv_output=False, html_output=False, discover=False, enrich=False):
    out = sys.stderr if json_output or csv_output or html_output else sys.stdout
    print(f"\n  {c(C.CYAN + C.BOLD, 'Lupin')} — OSINT Username Hunter", file=out)
    print(f"  {c(C.DIM, f'target: {username}  sites: {len(SITES)}')}", file=out)
    if strict:
        print(f"  {c(C.DIM, 'strict mode: ON')}", file=out)
    if proxies:
        proxy_str = proxies.get("http", "none")
        print(f"  {c(C.DIM, f'proxy: {proxy_str}')}", file=out)
    print(file=out)

    hits = []
    locked = []
    blocked = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=threads) as executor:
        future_to_site = {
            executor.submit(probe, username, item, verbose, strict, timeout, proxies): item
            for item in SITES.items()
        }
        for future in concurrent.futures.as_completed(future_to_site):
            result = future.result()
            if result:
                if result.startswith("[+]"):
                    hits.append(parse_result_line(result))
                elif result.startswith("[~]"):
                    locked.append(parse_result_line(result))
                elif result.startswith("[!]"):
                    blocked.append(parse_result_line(result))

    results = {
        "username": username,
        "hits": hits,
        "locked": locked,
        "blocked": blocked,
    }

    if discover or enrich:
        all_urls = [(s, u) for _, s, u, _ in hits + locked if u]
        headers = {"User-Agent": random.choice(USER_AGENTS), "Accept-Language": "en-US,en;q=0.5"}

        if discover:
            links_data = {}
            for site_name, url in all_urls:
                try:
                    r = requests.get(url, headers=headers, timeout=timeout, verify=False, proxies=proxies)
                    links_data[site_name] = scan_links(r.text, base_url=url)
                except Exception:
                    links_data[site_name] = []
            results["links"] = links_data

        if enrich:
            wayback_data = {}
            for site_name, url in all_urls:
                wayback_data[site_name] = check_wayback(url)
            results["wayback"] = wayback_data

    if not json_output and not csv_output and not html_output:
        write_stdout(results, username, output_file)

    if html_output:
        if output_file:
            with open(output_file, "w", encoding="utf-8") as f:
                output_html(results, f)
            print(file=sys.stderr)
            print(f"  {c(C.DIM, f'HTML → {output_file}')}", file=sys.stderr)
        else:
            output_html(results)
    elif json_output:
        if output_file:
            with open(output_file, "w", encoding="utf-8") as f:
                output_json(results, f)
            print(file=sys.stderr)
            print(f"  {c(C.DIM, f'JSON → {output_file}')}", file=sys.stderr)
        else:
            output_json(results)
    elif csv_output:
        if output_file:
            with open(output_file, "w", encoding="utf-8", newline="") as f:
                output_csv(results, f)
            print(file=sys.stderr)
            print(f"  {c(C.DIM, f'CSV → {output_file}')}", file=sys.stderr)
        else:
            output_csv(results)
    elif output_file:
        ext = output_file.rsplit(".", 1)[-1].lower() if "." in output_file else ""
        if ext == "html":
            with open(output_file, "w", encoding="utf-8") as f:
                output_html(results, f)
            print(f"  {c(C.DIM, f'HTML → {output_file}')}")
        elif ext == "json":
            with open(output_file, "w", encoding="utf-8") as f:
                output_json(results, f)
            print(f"  {c(C.DIM, f'JSON → {output_file}')}")
        elif ext == "csv":
            with open(output_file, "w", encoding="utf-8", newline="") as f:
                output_csv(results, f)
            print(f"  {c(C.DIM, f'CSV → {output_file}')}")
        else:
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(f"Lupin results for: {username}\n")
                f.write(f"Hits: {len(hits)}, Locked: {len(locked)}, Blocked: {len(blocked)}\n\n")
                for _, site, url, conf in sorted(hits):
                    f.write(f"[+] HIT: {site} ({conf}%) -> {url}\n")
                for _, site, url, conf in sorted(locked):
                    f.write(f"[~] LOCKED: {site} ({conf}%) -> {url}\n")
                for _, site, url, conf in sorted(blocked):
                    f.write(f"[!] BLOCKED: {site} -> {url}\n")
                if results.get("links"):
                    f.write("\n=== EXTERNAL LINKS ===\n")
                    for sname, urls in sorted(results["links"].items()):
                        if urls:
                            f.write(f"\n{sname}:\n")
                            for u in urls:
                                f.write(f"  → {u}\n")
                if results.get("wayback"):
                    f.write("\n=== WAYBACK SNAPSHOTS ===\n")
                    for sname, snap in sorted(results["wayback"].items()):
                        if snap.get("available"):
                            ts = snap["timestamp"][:10]
                            f.write(f"  {sname}: {ts} -> {snap['snapshot_url']}\n")
            print(f"  {c(C.DIM, f'results saved → {output_file}')}")

    print()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Lupin - OSINT Username Hunter",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("-u", "--username", required=True, help="Target username")
    parser.add_argument("-o", "--output", help="Save results to file (auto-detects JSON/CSV from extension)")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show individual probe results")
    parser.add_argument("--strict", action="store_true", help="Reject any response that went through a redirect")
    parser.add_argument("--no-color", action="store_true", help="Disable colored output")
    parser.add_argument("-t", "--threads", type=int, default=10, help="Thread count (default: 10)")
    parser.add_argument("--timeout", type=int, default=10, help="Request timeout in seconds (default: 10)")
    parser.add_argument("--proxy", help="Proxy URL (e.g. http://127.0.0.1:8080 or socks5h://127.0.0.1:9050)")
    parser.add_argument("--tor", action="store_true", help="Shortcut for --proxy socks5h://127.0.0.1:9050")
    parser.add_argument("--json", action="store_true", help="JSON output")
    parser.add_argument("--csv", action="store_true", help="CSV output")
    parser.add_argument("--html", action="store_true", help="HTML report output")
    parser.add_argument("--discover", action="store_true", help="Scan HIT pages for emails, phones, social links, crypto addresses")
    parser.add_argument("--enrich", action="store_true", help="Fetch Wayback Machine snapshots for HIT URLs")

    args = parser.parse_args()
    no_color = args.no_color

    proxies = None
    if args.tor:
        proxies = {"http": "socks5h://127.0.0.1:9050", "https": "socks5h://127.0.0.1:9050"}
    elif args.proxy:
        proxies = {"http": args.proxy, "https": args.proxy}

    execute_hunt(args.username, args.verbose, args.output, args.strict, args.threads,
                 timeout=args.timeout, proxies=proxies,
                 json_output=args.json, csv_output=args.csv, html_output=args.html,
                 discover=args.discover, enrich=args.enrich)
