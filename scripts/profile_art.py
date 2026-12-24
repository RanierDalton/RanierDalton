"""Draws the profile README images.

    python scripts/profile_art.py static     link buttons and stack chips
    python scripts/profile_art.py activity   activity chart (needs GITHUB_TOKEN)

Text is converted to outlines, because a README image cannot load web fonts.
"""

import json
import math
import os
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ACCOUNTS = ["RanierDalton", "RanierDC"]

# Taken from the neon city in assets/header.gif. The images carry their own dark
# background, so they look the same on GitHub's light and dark themes.
COLORS = dict(
    bg="#06021a", border="#3d1a78", text="#f6eeff", muted="#b3a1d6", accent="#ff4fcb",
    button="#12062f",
    solid="#ff4fcb", on_solid="#1a0230", tile="#0f0730", tile_line="#2a1560",
    block_top="#ffb3ea", block_left=("#ff4fcb", "#a21caf"), block_right=("#7c2ae8", "#35106b"),
    block_line="#06021a",
)

LINKS = [("website", "Website", True), ("linkedin", "LinkedIn", False),
         ("email", "Email", False), ("resume", "Resume", False)]

# (file name, label, icon in scripts/icons or None)
CHIPS = [
    ("abap-cloud", "ABAP Cloud", None), ("rap", "RAP", None), ("cds", "CDS Views", None),
    ("cap", "SAP CAP", None), ("fiori", "Fiori / UI5", None), ("btp", "SAP BTP", "sap"),
    ("integration-suite", "Integration Suite", None), ("joule-studio", "Joule Studio", None),
    ("python", "Python", "python"), ("fastapi", "FastAPI", "fastapi"),
    ("langgraph", "LangGraph", "langgraph"), ("mcp", "MCP", "modelcontextprotocol"),
    ("java", "Java", "openjdk"), ("spring", "Spring Boot", "spring"), ("django", "Django", "django"),
    ("typescript", "TypeScript", "typescript"), ("javascript", "JavaScript", "javascript"),
    ("postgresql", "PostgreSQL", "postgresql"), ("mysql", "MySQL", "mysql"),
    ("docker", "Docker", "docker"), ("unity", "Unity", "unity"), ("fl-studio", "FL Studio", None),
]

# 24x24 stroke icons (Lucide, ISC licence).
LINE_ICONS = {
    "website": '<circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20M2 12h20"/>',
    "linkedin": '<path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-4 0v7h-4v-7a6 6 0 0 1 6-6z"/>'
                '<path d="M2 9h4v12H2z"/><circle cx="4" cy="4" r="2"/>',
    "email": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6.5L2 7"/>',
    "resume": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
}

# Markup and styling, not what a project is written in.
NOT_COUNTED = {"HTML", "CSS", "Jupyter Notebook", "ShaderLab", "HLSL"}


class Font:
    def __init__(self, name):
        self.font = TTFont(ROOT / "scripts" / "fonts" / f"{name}.woff")
        self.glyphs, self.cmap = self.font.getGlyphSet(), self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm

    def draw(self, text, x, y, size, fill, tracking=0.0, anchor="start"):
        """Return (svg path, x where the text ends)."""
        scale = size / self.upm
        names = [self.cmap[ord(c)] for c in text]
        width = sum(self.glyphs[n].width * scale + tracking * size for n in names)
        x -= width if anchor == "end" else 0
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        for name in names:
            self.glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, x, y)))
            x += self.glyphs[name].width * scale + tracking * size
        return f'<path fill="{fill}" d="{pen.getCommands()}"/>', x


def load_fonts():
    return dict(
        display=Font("fraunces-latin-400-normal"),
        medium=Font("plus-jakarta-sans-latin-500-normal"), bold=Font("plus-jakarta-sans-latin-600-normal"),
    )


def svg(width, height, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height:g}" '
            f'viewBox="0 0 {width:g} {height:g}" role="img"><title>{title}</title>{body}</svg>\n')


def save(name, content):
    path = ASSETS / f"{name}.svg"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


# ---------- Static images ----------

def button(name, label, filled, t, f):
    ink = t["on_solid"] if filled else t["text"]
    text, end = f["bold"].draw(label, 50, 28, 16, ink)
    width = math.ceil(end) + 24
    fill, stroke = (t["solid"], t["solid"]) if filled else (t["button"], t["accent"])
    body = (f'<rect x=".75" y=".75" width="{width - 1.5}" height="42.5" rx="21.25" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.5"/>'
            f'<g transform="translate(22 12.5) scale(.79)" fill="none" stroke="{ink}" stroke-width="2.2" '
            f'stroke-linecap="round" stroke-linejoin="round">{LINE_ICONS[name]}</g>{text}')
    return svg(width, 44, label, body)


def chip(label, icon, t, f):
    x, mark = 14, ""
    if icon:
        d = re.search(r' d="([^"]+)"', (ROOT / "scripts" / "icons" / f"{icon}.svg").read_text())[1]
        mark, x = f'<path transform="translate(13 9) scale(.6667)" fill="{t["accent"]}" d="{d}"/>', 38
    text, end = f["medium"].draw(label, x, 22.2, 14.5, t["text"])
    width = math.ceil(end) + 14
    body = (f'<rect x=".5" y=".5" width="{width - 1}" height="33" rx="8" fill="{t["bg"]}" '
            f'stroke="{t["border"]}"/>{mark}{text}')
    return svg(width, 34, label, body)


def build_static(f):
    for name, label, filled in LINKS:
        save(f"links/{name}", button(name, label, filled, COLORS, f))
    for name, label, icon in CHIPS:
        save(f"stack/{name}", chip(label, icon, COLORS, f))


# ---------- Activity chart ----------

QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection { contributionCalendar {
    totalContributions weeks { contributionDays { date weekday contributionCount } } } }
  pullRequests { totalCount }
  repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
    nodes { primaryLanguage { name } } }
} }"""


def fetch(login, token):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        {"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("errors"):
        raise SystemExit(f"GitHub refused the query for {login}: {answer['errors']}")
    return answer["data"]["user"]


def combine(users):
    """Add up the accounts. `days` maps an ISO date to its contributions."""
    days, languages = {}, {}
    for user in users:
        for week in user["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for day in week["contributionDays"]:
                days[day["date"]] = days.get(day["date"], 0) + day["contributionCount"]
        for repo in user["repositories"]["nodes"]:
            name = (repo["primaryLanguage"] or {}).get("name")
            if name and name not in NOT_COUNTED:
                languages[name] = languages.get(name, 0) + 1
    return dict(days=days, languages=sorted(languages.items(), key=lambda item: (-item[1], item[0]))[:4],
                contributions=sum(days.values()), pull_requests=sum(u["pullRequests"]["totalCount"] for u in users))


def activity(data, t, f):
    # One block per day. Weeks run right and slightly down, days run left and down.
    week, day, origin = (13.2, 3.1), (-8.4, 5.4), (92, 72)
    gap, tallest = 0.86, 104
    days = sorted(data["days"].items())
    peak = max(1, max(count for _, count in days))
    first = date.fromisoformat(days[0][0])
    offset = (first.weekday() + 1) % 7  # the calendar's weeks start on Sunday

    out, months = [], []
    for iso, count in days:
        when = date.fromisoformat(iso)
        w, d = divmod((when - first).days + offset, 7)
        x, y = origin[0] + w * week[0] + d * day[0], origin[1] + w * week[1] + d * day[1]
        a, b = (week[0] * gap, week[1] * gap), (day[0] * gap, day[1] * gap)
        # Square root, so that a single huge day does not flatten the rest of the year.
        h = 5 + (tallest - 5) * math.sqrt(count / peak) if count else 0
        top = f"M{x:.1f} {y - h:.1f}l{a[0]:.1f} {a[1]:.1f} {b[0]:.1f} {b[1]:.1f} {-a[0]:.1f} {-a[1]:.1f}z"
        if not count:
            out.append((w + d, f'<path d="{top}" fill="{t["tile"]}" stroke="{t["tile_line"]}"/>'))
        else:
            left = f"M{x + b[0]:.1f} {y + b[1] - h:.1f}l{a[0]:.1f} {a[1]:.1f}v{h:.1f}l{-a[0]:.1f} {-a[1]:.1f}z"
            right = (f"M{x + a[0]:.1f} {y + a[1] - h:.1f}l{b[0]:.1f} {b[1]:.1f}v{h:.1f}"
                     f"l{-b[0]:.1f} {-b[1]:.1f}z")
            out.append((w + d, f'<g stroke="{t["block_line"]}"><path d="{top}" fill="{t["block_top"]}"/>'
                               f'<path d="{left}" fill="url(#left)"/>'
                               f'<path d="{right}" fill="url(#right)"/></g>'))
        if when.day == 1 and w < 52:
            mx, my = origin[0] + w * week[0] + 7 * day[0], origin[1] + w * week[1] + 7 * day[1]
            months.append(f["medium"].draw(when.strftime("%b"), mx - 6, my + 18, 13, t["muted"])[0])
    blocks = "".join(shape for _, shape in sorted(out, key=lambda item: item[0]))

    defs = "".join(f'<linearGradient id="{side}" x2="0" y2="1"><stop stop-color="{top}"/>'
                   f'<stop offset="1" stop-color="{bottom}"/></linearGradient>'
                   for side, (top, bottom) in (("left", t["block_left"]), ("right", t["block_right"])))
    panel = f'<defs>{defs}</defs><rect x=".5" y=".5" width="839" height="387" rx="14" fill="{t["bg"]}" stroke="{t["border"]}"/>'
    text = [f["display"].draw(f'{data["contributions"]:,}', 36, 304, 60, t["text"], -0.02)[0],
            f["medium"].draw("contributions in the last year", 38, 334, 17, t["muted"])[0],
            f["medium"].draw(f'and {data["pull_requests"]:,} pull requests so far', 38, 357, 17, t["muted"])[0]]
    summary = ", ".join(f"{name} in {count}" for name, count in data["languages"])
    x = 372
    text.append(f["medium"].draw("Public repositories by main language", x, 300, 15, t["muted"])[0])
    for name, count in data["languages"]:
        number, _ = f["display"].draw(str(count), x, 335, 30, t["text"])
        label, end = f["medium"].draw(name, x, 358, 17, t["muted"])
        text += [number, label]
        x = end + 30
    title = (f'{data["contributions"]:,} contributions in the last year and {data["pull_requests"]:,} pull requests '
             f"across two accounts. Main language of public repositories: {summary}.")
    return svg(840, 388, title, panel + f'<g stroke-width=".8" stroke-linejoin="round">{blocks}</g>'
               + "".join(months) + "".join(text))


def build_activity(f):
    fixture = os.environ.get("ACTIVITY_FIXTURE")
    if fixture:
        users = json.loads(Path(fixture).read_text())
    else:
        token = os.environ.get("GITHUB_TOKEN") or sys.exit("Set GITHUB_TOKEN to read the activity.")
        users = [fetch(login, token) for login in ACCOUNTS]
    data = combine(users)
    save("activity", activity(data, COLORS, f))


if __name__ == "__main__":
    commands = {"static": build_static, "activity": build_activity}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]](load_fonts())
