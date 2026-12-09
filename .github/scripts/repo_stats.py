"""Draw one small SVG per repository: stars, forks and the latest release tag.

Usage: repo_stats.py <output-dir>

Reads the owner from GITHUB_REPOSITORY_OWNER and an optional token from
GITHUB_TOKEN. An item is left out while its number is zero or while the
repository has no release. Any API failure exits non-zero, so the workflow
does not publish a half-empty set over the previous one.

The look follows the meta line of a GitHub repository card: a muted icon and
a number, no filled badges. Icons are Octicons (MIT).
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from xml.sax.saxutils import escape

REPOS = [
    "nyxdiffusion",
    "sd-webui-style-organizer",
    "sd-comfyui-style-organizer",
    "sd-comic-lettering",
    "sd-text-fix",
    "sd-anatomy-fix",
    "adetailer-hires-sync",
    "RuleDesk",
    "RuleDesk-Desktop",
]

HEIGHT = 16
TOP = 10  # empty space above the row, so it does not stick to the link over it
BOTTOM = 4  # and below it, for a cell that lists a second repository underneath
ICON = 13  # drawn size of a 16px Octicon
ICON_GAP = 4
ITEM_GAP = 12

STAR = (
    "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192"
    "a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374"
    "a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Zm0 2.445L6.615 5.5a.75.75 0 0 1-.564.41"
    "l-3.097.45 2.24 2.184a.75.75 0 0 1 .216.664l-.528 3.084 2.769-1.456a.75.75 0 0 1 .698 0l2.77 1.456"
    "-.53-3.084a.75.75 0 0 1 .216-.664l2.24-2.183-3.096-.45a.75.75 0 0 1-.564-.41L8 2.694Z"
)
FORK = (
    "M5 5.372v.878c0 .414.336.75.75.75h4.5a.75.75 0 0 0 .75-.75v-.878a2.25 2.25 0 1 1 1.5 0v.878"
    "a2.25 2.25 0 0 1-2.25 2.25h-1.5v2.128a2.251 2.251 0 1 1-1.5 0V8.5h-1.5A2.25 2.25 0 0 1 3.5 6.25v-.878"
    "a2.25 2.25 0 1 1 1.5 0ZM5 3.25a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Zm6.75.75a.75.75 0 1 0 0-1.5"
    " .75.75 0 0 0 0 1.5Zm-3 8.75a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Z"
)
TAG = (
    "M1 7.775V2.75C1 1.784 1.784 1 2.75 1h5.025c.464 0 .91.184 1.238.513l6.25 6.25a1.75 1.75 0 0 1 0 2.474"
    "l-5.026 5.026a1.75 1.75 0 0 1-2.474 0l-6.25-6.25A1.752 1.752 0 0 1 1 7.775Zm1.5 0c0 .066.026.13.073.177"
    "l6.25 6.25a.25.25 0 0 0 .354 0l5.025-5.025a.25.25 0 0 0 0-.354l-6.25-6.25a.25.25 0 0 0-.177-.073H2.75"
    "a.25.25 0 0 0-.25.25ZM6 5a1 1 0 1 1 0 2 1 1 0 0 1 0-2Z"
)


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
    """Rough width of 12px UI sans; textLength pins the real glyphs to it."""
    width = 0.0
    for ch in text:
        if ch == ".":
            width += 3
        elif ch.isdigit():
            width += 6.6
        else:
            width += 6
    return int(round(width))


def short_count(n):
    return str(n) if n < 1000 else "{:.1f}k".format(n / 1000.0)


def render(items):
    """items: list of (icon path, text). Returns the SVG source."""
    parts = []
    x = 0
    scale = ICON / 16.0
    for icon, text in items:
        tw = text_width(text)
        parts.append(
            '<path transform="translate({x} {y}) scale({s})" d="{d}"/>'
            '<text x="{tx}" y="{ty}" textLength="{tw}" lengthAdjust="spacingAndGlyphs">{t}</text>'.format(
                x=x, y=TOP + (HEIGHT - ICON) / 2.0, s=scale, d=icon, tx=x + ICON + ICON_GAP, ty=TOP + 12, tw=tw, t=escape(text)
            )
        )
        x += ICON + ICON_GAP + tw + ITEM_GAP
    total = max(x - ITEM_GAP, 1)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
        "<style>g{{fill:#59636e}}@media(prefers-color-scheme:dark){{g{{fill:#9198a1}}}}</style>"
        '<g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Noto Sans,Helvetica,Arial,sans-serif" '
        'font-size="12">{body}</g>'
        "</svg>\n"
    ).format(w=total, h=TOP + HEIGHT + BOTTOM, body="".join(parts))


def main():
    out_dir = sys.argv[1]
    owner = os.environ.get("GITHUB_REPOSITORY_OWNER", "KazeKaze93")
    os.makedirs(out_dir, exist_ok=True)
    for name in REPOS:
        repo = api("/repos/{}/{}".format(owner, name))
        if repo is None:
            raise SystemExit("Repository not found: {}/{}".format(owner, name))
        release = api("/repos/{}/{}/releases/latest".format(owner, name))
        items = []
        if repo["stargazers_count"] > 0:
            items.append((STAR, short_count(repo["stargazers_count"])))
        if repo["forks_count"] > 0:
            items.append((FORK, short_count(repo["forks_count"])))
        if release and release.get("tag_name"):
            tag = release["tag_name"].strip()[:16]
            if tag[:1].isdigit():
                tag = "v" + tag
            items.append((TAG, tag))
        with open(os.path.join(out_dir, name + ".svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(render(items))
        print("{}: {}".format(name, ", ".join(t for _, t in items) or "(nothing to show)"))


if __name__ == "__main__":
    main()
