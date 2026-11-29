"""Draw one small SVG per repository: stars, forks and the latest release tag.

Usage: repo_stats.py <output-dir>

Reads the owner from GITHUB_REPOSITORY_OWNER and an optional token from
GITHUB_TOKEN. A badge is left out while its number is zero or while the
repository has no release. Any API failure exits non-zero, so the workflow
does not publish a half-empty set over the previous one.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from xml.sax.saxutils import escape

REPOS = [
    "sd-webui-style-organizer",
    "sd-comfyui-style-organizer",
    "sd-comic-lettering",
    "sd-text-fix",
    "sd-anatomy-fix",
    "adetailer-hires-sync",
    "RuleDesk",
    "RuleDesk-Desktop",
]

HEIGHT = 20
PAD = 7
GAP = 4
STAR, FORK, RELEASE = "#7c3aed", "#6b7280", "#2563eb"


def api(path):
    """GET a GitHub API path. Returns parsed JSON, or None on 404."""
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "profile-repo-stats")
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    last = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as err:
            if err.code == 404:
                return None
            last = err
        except (urllib.error.URLError, TimeoutError) as err:
            last = err
        time.sleep(2 * (attempt + 1))
    raise SystemExit("GitHub API failed for {}: {}".format(path, last))


def text_width(text):
    """Rough width of 11px Verdana; textLength pins the real glyphs to it."""
    width = 0.0
    for ch in text:
        if ch == "★":
            width += 9
        elif ch in " .":
            width += 4
        elif ch.isdigit():
            width += 7
        else:
            width += 6.5
    return int(round(width))


def short_count(n):
    return str(n) if n < 1000 else "{:.1f}k".format(n / 1000.0)


def render(badges):
    """badges: list of (text, colour). Returns the SVG source."""
    parts = []
    x = 0
    for text, colour in badges:
        tw = text_width(text)
        w = tw + PAD * 2
        parts.append(
            '<rect x="{x}" width="{w}" height="{h}" rx="4" fill="{c}"/>'
            '<text x="{tx}" y="14" textLength="{tw}" lengthAdjust="spacingAndGlyphs">{t}</text>'.format(
                x=x, w=w, h=HEIGHT, c=colour, tx=x + PAD, tw=tw, t=escape(text)
            )
        )
        x += w + GAP
    total = max(x - GAP, 1)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
        '<g font-family="Verdana,DejaVu Sans,Geneva,sans-serif" font-size="11" fill="#fff">{body}</g>'
        "</svg>\n"
    ).format(w=total, h=HEIGHT, body="".join(parts))


def main():
    out_dir = sys.argv[1]
    owner = os.environ.get("GITHUB_REPOSITORY_OWNER", "KazeKaze93")
    os.makedirs(out_dir, exist_ok=True)
    for name in REPOS:
        repo = api("/repos/{}/{}".format(owner, name))
        if repo is None:
            raise SystemExit("Repository not found: {}/{}".format(owner, name))
        release = api("/repos/{}/{}/releases/latest".format(owner, name))
        badges = []
        if repo["stargazers_count"] > 0:
            badges.append(("★ " + short_count(repo["stargazers_count"]), STAR))
        if repo["forks_count"] > 0:
            badges.append(("forks " + short_count(repo["forks_count"]), FORK))
        if release and release.get("tag_name"):
            tag = release["tag_name"].strip()[:16]
            if tag[:1].isdigit():
                tag = "v" + tag
            badges.append((tag, RELEASE))
        with open(os.path.join(out_dir, name + ".svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(render(badges))
        print("{}: {}".format(name, ", ".join(t for t, _ in badges) or "(nothing to show)"))


if __name__ == "__main__":
    main()
