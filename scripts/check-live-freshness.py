#!/usr/bin/env python3
"""Fail loudly when the deployed site has gone stale.

From 2026-10-27 to 2026-11-12 every build failed (posix-spawn, fixed in #103),
so nothing reached gh-pages for 17 days and /downloads/ kept offering v0.14.1
for two days after v0.14.2 shipped. Each failed run sent an email; nobody
noticed. This check reads what is actually deployed and fails when:

1. the gh-pages branch has had no deploy for more than MAX_DEPLOY_AGE (the
   daily build normally deploys every day; the largest gap outside the
   outage, Oct-Dec 2026, was 31.6 h), or
2. gh-pages /downloads/ still shows an older stable than the latest standard
   stable release, more than RELEASE_GRACE after that release was published.

It reads gh-pages through the GitHub API, not activitywatch.net, so it doesn't
depend on Cloudflare letting a CI runner through.

    GITHUB_TOKEN=... python3 scripts/check-live-freshness.py
"""

import base64
import importlib.util
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

SITE_REPO = "ActivityWatch/activitywatch.github.io"
MAX_DEPLOY_AGE = timedelta(hours=72)
RELEASE_GRACE = timedelta(hours=48)
SERVED_VERSION = re.compile(r"<h3[^>]*>\s*ActivityWatch\s+(v[^<\s]+)\s*</h3>")

# Reuse update-downloads.py's API URL and standard-tag filter, so this check and
# the page agree on which releases count.
_spec = importlib.util.spec_from_file_location(
    "update_downloads", Path(__file__).resolve().parent / "update-downloads.py")
ud = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(ud)


NO_RELEASE = "no stable release found in the GitHub API response"
NO_HEADING = "could not find the stable version heading on gh-pages /downloads/"


def parse_time(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def served_version(html: str) -> str | None:
    m = SERVED_VERSION.search(html)
    return m.group(1) if m else None


def latest_stable(releases: list[dict]) -> dict | None:
    stable = [r for r in releases
              if not r["draft"] and not r["prerelease"] and ud.STANDARD_TAG.match(r["tag_name"])]
    return max(stable, key=lambda r: r["created_at"], default=None)


def problems(now: datetime, last_deploy: datetime, served: str | None,
             releases: list[dict]) -> list[str]:
    """Return human-readable problems; empty means the site is fresh."""
    out = []
    age = now - last_deploy
    if age > MAX_DEPLOY_AGE:
        out.append(f"gh-pages last deployed {age.total_seconds() / 3600:.0f} h ago "
                   f"({last_deploy:%Y-%m-%d %H:%M} UTC); the daily build is not deploying")
    latest = latest_stable(releases)
    if latest is None:
        out.append(NO_RELEASE)
    elif served is None:
        out.append(NO_HEADING)
    elif served != latest["tag_name"]:
        published = parse_time(latest["published_at"] or latest["created_at"])
        if now - published > RELEASE_GRACE:
            out.append(f"/downloads/ shows {served}, but {latest['tag_name']} was published "
                       f"{(now - published).total_seconds() / 3600:.0f} h ago")
    return out


EXIT_STALE = 1
EXIT_UNCHECKABLE = 2


def check() -> int:
    import requests

    headers = {"Accept": "application/vnd.github+json"}
    if token := os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    api = "https://api.github.com/repos/" + SITE_REPO

    def get(url: str):
        r = requests.get(url, headers=headers, timeout=30)
        r.raise_for_status()
        return r.json()

    branch = get(api + "/branches/gh-pages")
    last_deploy = parse_time(branch["commit"]["commit"]["committer"]["date"])
    page = get(api + "/contents/downloads/index.html?ref=gh-pages")
    html = base64.b64decode(page["content"]).decode("utf-8")
    releases = get(ud.API)

    served = served_version(html)
    latest = latest_stable(releases)
    print(f"gh-pages: {last_deploy:%Y-%m-%d %H:%M} UTC, /downloads/ shows {served}, "
          f"latest stable {latest['tag_name'] if latest else None}")
    found = problems(datetime.now(tz=timezone.utc), last_deploy, served, releases)
    for p in found:
        print(f"STALE: {p}")
    stale = [p for p in found if p not in (NO_HEADING, NO_RELEASE)]
    if stale:
        return EXIT_STALE
    # A missing heading or release list says nothing about whether the site is stale.
    return EXIT_UNCHECKABLE if found else 0


def main() -> int:
    """0 fresh, 1 stale, 2 could not check (API error, timeout, changed shape).

    Kept apart so a GitHub API hiccup never files a "site is stale" alarm.
    """
    try:
        return check()
    except Exception as e:  # noqa: BLE001 - any failure to read state is "could not check"
        print(f"ERROR: could not check freshness: {e!r}")
        return EXIT_UNCHECKABLE


if __name__ == "__main__":
    sys.exit(main())
