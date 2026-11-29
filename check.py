"""Checks every post must pass before it is merged (and so published).

    python check.py            # all posts
    python check.py --offline  # skip the link checks

- a hero: exists, PNG/JPEG/WebP, at least 1200 wide, with hero_alt
- alt text on every image in the body
- 600-1200 words, at least one code block
- every github.com/<o>/<r>/blob link is pinned to a commit sha, never a branch
- every link resolves, and every linked or `repos:` repo is public (reads the
  API's `private` field; set GITHUB_TOKEN to avoid the 60/hour limit)
- elsewhere/*.md (articles published on other sites, listed in the index):
  title, an ISO date, an https url, venue, project, summary and a hero that
  exists
- `medium` in channels: social/<post>/medium.md exists with a subtitle, one
  to five tags (Medium's limit), the post's canonical and a hero
- `substack` in channels: if social/<post>/substack.md exists, its subtitle
  is at most 256 characters

What this cannot check is what must not be said: private repo names and each
project's `avoid` list live in the dashboard, and listing them here would
publish them. The dashboard checks those before a draft can be approved.
"""
from __future__ import annotations

import json
import os
import re
import struct
import sys
import urllib.error
import urllib.request
from pathlib import Path

from build import frontmatter

ROOT = Path(__file__).parent
UA = {"User-Agent": "devlog-check"}


def image_size(data: bytes) -> tuple[int, int] | None:
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:3] == b"\xff\xd8\xff":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            if data[i + 1] in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP" and data[12:16] == b"VP8X":
        return int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1
    return None


def resolves(url: str) -> bool:
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url.split("#")[0], method=method, headers=UA)
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status < 400
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 405) and method == "HEAD":
                continue
            return False
        except Exception:  # noqa: BLE001
            return False
    return False


_visibility: dict[str, str] = {}


def repo_visibility(slug: str) -> str:
    """'public', 'private' or 'unknown: <why>' for owner/repo.

    Reads the API's `private` field, never just the status: with GITHUB_TOKEN
    set, the API also answers 200 for private repos the token can see. The
    token is there for the rate limit (60 requests an hour without it, which
    parallel runs used up and reported as "not public"). A 404 means private
    or missing, which is a failure either way. A rate limit or network error is
    'unknown', and reported as that rather than as private.
    """
    if slug in _visibility:
        return _visibility[slug]
    headers = {**UA, "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{slug}", headers=headers)
        with urllib.request.urlopen(req, timeout=20) as r:
            result = "private" if json.load(r).get("private", True) else "public"
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            result = "private"
        elif exc.code in (403, 429):
            result = "unknown: GitHub rate limit; set GITHUB_TOKEN"
        else:
            result = f"unknown: HTTP {exc.code}"
    except Exception as exc:  # noqa: BLE001
        result = f"unknown: {exc}"
    _visibility[slug] = result
    return result


def check(post: Path, online: bool) -> list[str]:
    fm, body = frontmatter(post.read_text(encoding="utf-8"))
    errs = []
    hero = fm.get("hero", "")
    if not hero:
        errs.append("no hero: in frontmatter")
    else:
        f = (post.parent / hero).resolve()
        if not f.exists():
            errs.append(f"hero {hero} does not exist")
        else:
            size = image_size(f.read_bytes())
            if not size:
                errs.append("hero is not PNG, JPEG or WebP")
            elif size[0] < 1200:
                errs.append(f"hero is {size[0]}x{size[1]}, needs 1200 wide")
    if not fm.get("hero_alt"):
        errs.append("no hero_alt")
    for alt, src in re.findall(r"!\[([^\]]*)\]\(([^)\s]+)\)", body):
        if not alt.strip():
            errs.append(f"image {src} has no alt text")
        if not src.startswith("http") and not (post.parent / src).resolve().exists():
            errs.append(f"image {src} does not exist")
    prose = re.sub(r"```.*?```", "", body, flags=re.S)
    words = len(prose.split())
    if not 600 <= words <= 1200:
        errs.append(f"{words} words; 600-1200")
    if "```" not in body:
        errs.append("no code excerpt")
    links = set(re.findall(r"\]\((https?://[^)\s]+)\)", body))
    for url in links:
        if re.match(r"https://github\.com/[^/]+/[^/]+/(blob|tree)/", url) and \
                not re.match(r"https://github\.com/[^/]+/[^/]+/(blob|tree)/[0-9a-f]{40}/", url):
            errs.append(f"not pinned to a commit: {url}")
    if "medium" in (fm.get("channels") or []):
        mf = ROOT / "social" / post.stem / "medium.md"
        if not mf.exists():
            errs.append("channels has medium but there is no medium.md")
        else:
            mfm, _ = frontmatter(mf.read_text(encoding="utf-8"))
            if not mfm.get("subtitle"):
                errs.append("medium.md has no subtitle")
            if not 1 <= len(mfm.get("tags") or []) <= 5:
                errs.append("medium.md needs 1-5 tags")
            if mfm.get("canonical") != fm.get("canonical"):
                errs.append("medium.md canonical differs from the post's")
            if not mfm.get("hero"):
                errs.append("medium.md has no hero")
    sf = ROOT / "social" / post.stem / "substack.md"
    if "substack" in (fm.get("channels") or []) and sf.exists():
        sfm, _ = frontmatter(sf.read_text(encoding="utf-8"))
        if len(sfm.get("subtitle", "")) > 256:
            errs.append("substack.md subtitle is over 256 characters")
    if online:
        for url in sorted(links):
            if not resolves(url):
                errs.append(f"does not resolve: {url}")
        linked = {f"{o}/{r}" for u in links for o, r in re.findall(r"https://github\.com/([^/]+)/([^/#)?]+)", u)}
        for slug in sorted(linked | set(fm.get("repos") or [])):
            vis = repo_visibility(slug)
            if vis == "private":
                errs.append(f"repo is not public: {slug}")
            elif vis != "public":
                errs.append(f"could not check {slug} is public ({vis[9:]})")
    return errs


def check_elsewhere(f: Path, online: bool) -> list[str]:
    fm, _ = frontmatter(f.read_text(encoding="utf-8"))
    errs = [f"no {k}" for k in ("title", "date", "url", "venue", "project", "summary") if not fm.get(k)]
    if fm.get("date") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fm["date"]):
        errs.append("date must be YYYY-MM-DD")
    if fm.get("url") and not fm["url"].startswith("https://"):
        errs.append("url must be https")
    hero = fm.get("hero", "")
    if not hero:
        errs.append("no hero: every entry in the index has one")
    elif not (f.parent / hero).resolve().exists():
        errs.append(f"hero {hero} does not exist")
    if online and fm.get("url", "").startswith("https://") and not resolves(fm["url"]):
        errs.append(f"does not resolve: {fm['url']}")
    return errs


def main() -> int:
    online = "--offline" not in sys.argv
    bad = 0
    for f in sorted((ROOT / "elsewhere").glob("*.md")) if (ROOT / "elsewhere").exists() else []:
        errs = check_elsewhere(f, online)
        print(f"{'FAIL' if errs else 'ok  '} elsewhere/{f.name}")
        for x in errs:
            print(f"     - {x}")
        bad += bool(errs)
    for post in sorted((ROOT / "posts").glob("*.md")):
        errs = check(post, online)
        print(f"{'FAIL' if errs else 'ok  '} {post.name}")
        for x in errs:
            print(f"     - {x}")
        bad += bool(errs)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
