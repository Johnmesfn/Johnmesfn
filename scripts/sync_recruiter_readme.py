#!/usr/bin/env python3
# Engineering Portfolio Dashboard - dual-theme SVG cards + self-healing README sections, stdlib only.

import hashlib
import html
import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

USERNAME = "Johnmesfn"
API = "https://api.github.com"
PROFILE_REPO = f"{USERNAME}/{USERNAME}"

HEADERS = {
    "User-Agent": f"{USERNAME}-profile-dashboard",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}
TOKEN = os.environ.get("GITHUB_TOKEN")
if TOKEN:
    HEADERS["Authorization"] = f"Bearer {TOKEN}"

STAMP = "@@SYNCED@@"

MONO = "ui-monospace, SFMono-Regular, Menlo, monospace"
SANS = "system-ui, -apple-system, Segoe UI, sans-serif"
STAR_POINTS = "0.00,-7.00 1.76,-2.43 6.66,-2.16 2.85,0.93 4.11,5.66 0.00,3.00 -4.11,5.66 -2.85,0.93 -6.66,-2.16 -1.76,-2.43"

THEMES = {
    "dark": {
        "bg": "#0D1117", "tile": "#161B22", "border": "#30363D", "track": "#21262D",
        "text": "#F0F6FC", "muted": "#8B949E", "faint": "#484F58",
        "blue": "#58A6FF", "green": "#3FB950", "yellow": "#D29922",
        "purple": "#BC8CFF", "orange": "#FFA657", "red": "#FF7B72",
        "g1": "#0D1117", "g2": "#161B22", "glow_op": "0.16",
    },
    "light": {
        "bg": "#FFFFFF", "tile": "#F6F8FA", "border": "#D0D7DE", "track": "#EAEEF2",
        "text": "#1F2328", "muted": "#59636E", "faint": "#818B98",
        "blue": "#0969DA", "green": "#1A7F37", "yellow": "#9A6700",
        "purple": "#8250DF", "orange": "#BC4C00", "red": "#CF222E",
        "g1": "#FFFFFF", "g2": "#F6F8FA", "glow_op": "0.08",
    },
}

LANG_COLORS = {
    "Python": "#3572A5", "Go": "#00ADD8", "JavaScript": "#F1E05A",
    "TypeScript": "#3178C6", "SQL": "#E38C00", "HTML": "#E34C26",
    "CSS": "#563D7C", "Shell": "#89E051",
}
FALLBACK_PALETTE = ["#58A6FF", "#3FB950", "#D29922", "#BC8CFF", "#FF7B72"]


def fetch_json(url, retries=3):
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            if err.code in (403, 429, 500, 502, 503) and attempt < retries:
                reset = err.headers.get("X-RateLimit-Reset")
                wait = max(int(reset) - time.time(), 0) if reset and reset.isdigit() else attempt * 5
                time.sleep(min(max(wait, 2), 60))
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == retries:
                raise
            time.sleep(attempt * 3)


def fetch_all_repos():
    repos = []
    for page in range(1, 6):
        batch = fetch_json(
            f"{API}/users/{USERNAME}/repos?per_page=100&type=owner&sort=pushed&page={page}"
        )
        repos.extend(batch)
        if len(batch) < 100:
            break
    return repos


def fetch_recent_events(window_start):
    events = []
    for page in range(1, 4):
        batch = fetch_json(f"{API}/users/{USERNAME}/events/public?per_page=100&page={page}")
        if not batch:
            break
        events.extend(batch)
        oldest = parse_ts(batch[-1].get("created_at"))
        if len(batch) < 100 or (oldest and oldest < window_start):
            break
    return events


def parse_ts(value):
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def format_date(value):
    dt = parse_ts(value)
    return dt.strftime("%b %d, %Y") if dt else "-"


def truncate(text, max_len):
    text = " ".join((text or "").split())
    return text if len(text) <= max_len else text[: max_len - 1].rstrip() + "..."


# Split short text into two lines for SVG tiles.
def wrap2(text, width):
    text = truncate(text, width * 2)
    if len(text) <= width:
        return text, ""
    cut = text.rfind(" ", 0, width + 1)
    cut = cut if cut > 0 else width
    return text[:cut], truncate(text[cut:].lstrip(), width)


def esc(text):
    return html.escape(str(text), quote=True)


# Simple stroke icons: star, repo, people, pulse, target, code.
def _icon(kind, x, y, color):
    if kind == "star":
        return f'<g transform="translate({x},{y})"><polygon points="{STAR_POINTS}" fill="{color}"/></g>'
    bodies = {
        "repo": '<rect x="-7" y="-6" width="10" height="10" rx="2"/><rect x="-3" y="-2" width="10" height="10" rx="2"/>',
        "people": '<circle cx="0" cy="-3.5" r="2.7"/><path d="M -5 7 C -5 2.5 5 2.5 5 7"/>',
        "pulse": '<polyline points="-8,0 -3,0 -1,-5 2,5 4,0 8,0"/>',
        "target": '<circle cx="0" cy="0" r="6"/><circle cx="0" cy="0" r="3"/><circle cx="0" cy="0" r="1"/>',
        "code": '<polyline points="-6,-4 -10,0 -6,4"/><polyline points="6,-4 10,0 6,4"/>',
    }
    return (
        f'<g transform="translate({x},{y})" stroke="{color}" stroke-width="1.6" fill="none" '
        f'stroke-linecap="round" stroke-linejoin="round">{bodies[kind]}</g>'
    )


def _live_dot(cx, cy, color):
    return (
        f'<circle cx="{cx}" cy="{cy}" r="4" fill="{color}">'
        f'<animate attributeName="opacity" values="1;0.3;1" dur="2.4s" repeatCount="indefinite"/>'
        f"</circle>"
    )


def build_header_svg(t, user):
    bio = esc(truncate(
        user.get("bio")
        or "BSc Computer Science - Addis Ababa, Ethiopia (UTC+3 / EMEA) - FinTech, ERP & Cloud Systems",
        92,
    ))
    location = esc(truncate(user.get("location") or "Addis Ababa, Ethiopia", 32))

    return f"""<svg width="960" height="230" viewBox="0 0 960 230" fill="none" xmlns="http://www.w3.org/2000/svg" role="img">
  <title>Yohannes Mesfin - Engineering Portfolio</title>
  <defs>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="960" y2="230" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['g1']}"/>
      <stop offset="60%" stop-color="{t['g2']}"/>
      <stop offset="100%" stop-color="{t['g1']}"/>
    </linearGradient>
    <linearGradient id="borderGrad" x1="0" y1="0" x2="960" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['blue']}"/>
      <stop offset="50%" stop-color="{t['green']}"/>
      <stop offset="100%" stop-color="{t['purple']}"/>
    </linearGradient>
    <radialGradient id="topGlow" cx="85%" cy="15%" r="50%">
      <stop offset="0%" stop-color="{t['blue']}" stop-opacity="{t['glow_op']}"/>
      <stop offset="100%" stop-color="{t['g1']}" stop-opacity="0"/>
    </radialGradient>
    <pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="1" fill="{t['border']}" opacity="0.4"/>
    </pattern>
  </defs>

  <rect width="960" height="230" rx="14" fill="url(#bgGrad)"/>
  <rect width="960" height="230" rx="14" fill="url(#dots)"/>
  <rect width="960" height="230" rx="14" fill="url(#topGlow)"/>
  <rect x="0.75" y="0.75" width="958.5" height="228.5" rx="13.25" stroke="{t['border']}" stroke-width="1.5"/>
  <rect x="0" y="0" width="960" height="3" rx="1.5" fill="url(#borderGrad)"/>

  <circle cx="28" cy="26" r="5" fill="#FF5F56"/>
  <circle cx="46" cy="26" r="5" fill="#FFBD2E"/>
  <circle cx="64" cy="26" r="5" fill="#27C93F"/>
  <text x="86" y="30" fill="{t['muted']}" font-family="{MONO}" font-size="12">johnmesfn@ubuntu-lts:~/workspace - {location}</text>

  <rect x="740" y="15" width="192" height="24" rx="12" fill="{t['tile']}" stroke="{t['green']}" stroke-width="1"/>
  {_live_dot(756, 27, t['green'])}
  <text x="768" y="31" fill="{t['green']}" font-family="{MONO}" font-size="11" font-weight="600">AVAILABLE FOR REMOTE</text>

  <text x="36" y="88" fill="{t['text']}" font-family="{SANS}" font-size="36" font-weight="800">Yohannes Mesfin</text>
  <text x="36" y="120" fill="{t['blue']}" font-family="{SANS}" font-size="17" font-weight="600">Software Engineer - QA Automation - Technical Support &amp; Operations</text>
  <text x="36" y="150" fill="{t['muted']}" font-family="{SANS}" font-size="14">{bio}</text>

  <g transform="translate(36, 174)" font-family="{MONO}" font-size="11.5" font-weight="600">
    <rect x="0" y="0" width="70" height="26" rx="6" fill="{t['tile']}" stroke="{t['border']}"/>
    <text x="35" y="17" fill="{t['blue']}" text-anchor="middle">Python</text>
    <rect x="80" y="0" width="48" height="26" rx="6" fill="{t['tile']}" stroke="{t['border']}"/>
    <text x="104" y="17" fill="{t['green']}" text-anchor="middle">Go</text>
    <rect x="138" y="0" width="56" height="26" rx="6" fill="{t['tile']}" stroke="{t['border']}"/>
    <text x="166" y="17" fill="{t['yellow']}" text-anchor="middle">SQL</text>
    <rect x="204" y="0" width="72" height="26" rx="6" fill="{t['tile']}" stroke="{t['border']}"/>
    <text x="240" y="17" fill="{t['blue']}" text-anchor="middle">Docker</text>
    <rect x="286" y="0" width="134" height="26" rx="6" fill="{t['tile']}" stroke="{t['border']}"/>
    <text x="353" y="17" fill="{t['purple']}" text-anchor="middle">Robot Framework</text>
    <rect x="430" y="0" width="104" height="26" rx="6" fill="{t['tile']}" stroke="{t['border']}"/>
    <text x="482" y="17" fill="{t['red']}" text-anchor="middle">React / Node</text>
    <rect x="544" y="0" width="96" height="26" rx="6" fill="{t['tile']}" stroke="{t['border']}"/>
    <text x="592" y="17" fill="{t['orange']}" text-anchor="middle">Linux / CI</text>
  </g>
</svg>
"""


def build_skills_svg(t):
    # Left: impact areas with icons. Right: stack pills grouped by category.
    def impact_item(y, color, title, desc):
        return f"""    <g transform="translate(20, {y})">
      {_icon("target", 10, 10, color)}
      <text x="32" y="6" fill="{t['text']}" font-family="{SANS}" font-size="13" font-weight="700">{esc(title)}</text>
      <text x="32" y="24" fill="{t['muted']}" font-family="{SANS}" font-size="11.5">{esc(desc)}</text>
    </g>"""

    def pill(x, y, w, color, label):
        return (
            f'<rect x="{x}" y="{y}" width="{w}" height="24" rx="6" fill="{t["bg"]}" stroke="{t["border"]}"/>'
            f'<text x="{x + w/2}" y="{y + 16}" fill="{color}" font-family="{SANS}" font-size="11" text-anchor="middle">{esc(label)}</text>'
        )

    impact = "\n".join([
        impact_item(50, t["green"], "Technical & Revenue Operations",
                    "Build customer revenue & usage dashboards, track KPIs, bridge tech and business."),
        impact_item(110, t["purple"], "QA Automation & FinTech",
                    "USSD & mobile test suites in Python & Robot Framework on Jenkins CI/CD, JMeter load tests."),
        impact_item(170, t["blue"], "ERP & Billing Validation",
                    "Validated Frappe ERP E-Invoicing, billing accuracy, and regression cycles before releases."),
    ])

    langs = [
        pill(16, 56, 72, t["blue"], "Python"),
        pill(96, 56, 52, t["green"], "Go"),
        pill(156, 56, 82, t["yellow"], "JavaScript"),
        pill(246, 56, 56, t["purple"], "SQL"),
    ]
    testing = [
        pill(16, 120, 128, t["green"], "Robot Framework"),
        pill(152, 120, 72, t["blue"], "Pytest"),
        pill(232, 120, 130, t["red"], "Apache JMeter"),
    ]
    infra = [
        pill(16, 184, 76, t["blue"], "Docker"),
        pill(100, 184, 76, t["orange"], "Jenkins"),
        pill(184, 184, 68, t["yellow"], "Linux"),
        pill(260, 184, 120, t["green"], "React & Node.js"),
    ]

    return f"""<svg width="960" height="320" viewBox="0 0 960 320" fill="none" xmlns="http://www.w3.org/2000/svg" role="img">
  <title>Engineering Skills & Impact</title>
  <rect width="960" height="320" rx="14" fill="{t['bg']}"/>
  <rect x="0.75" y="0.75" width="958.5" height="318.5" rx="13.25" stroke="{t['border']}" stroke-width="1.5"/>

  <g transform="translate(24, 24)">
    <rect x="0" y="0" width="450" height="272" rx="10" fill="{t['tile']}" stroke="{t['border']}"/>
    {_icon("target", 16, 26, t['green'])}
    <text x="34" y="30" fill="{t['green']}" font-family="{MONO}" font-size="11.5" font-weight="700" letter-spacing="0.8">ENGINEERING &amp; OPERATIONS IMPACT</text>
{impact}
  </g>

  <g transform="translate(486, 24)">
    <rect x="0" y="0" width="450" height="272" rx="10" fill="{t['tile']}" stroke="{t['border']}"/>
    {_icon("code", 16, 26, t['blue'])}
    <text x="34" y="30" fill="{t['blue']}" font-family="{MONO}" font-size="11.5" font-weight="700" letter-spacing="0.8">CORE ENGINEERING STACK</text>

    <text x="16" y="50" fill="{t['muted']}" font-family="{MONO}" font-size="10" letter-spacing="0.5">LANGUAGES</text>
    {''.join(langs)}

    <text x="16" y="114" fill="{t['muted']}" font-family="{MONO}" font-size="10" letter-spacing="0.5">TESTING</text>
    {''.join(testing)}

    <text x="16" y="178" fill="{t['muted']}" font-family="{MONO}" font-size="10" letter-spacing="0.5">DEVOPS &amp; INFRA</text>
    {''.join(infra)}
  </g>

  <text x="936" y="312" fill="{t['faint']}" font-family="{MONO}" font-size="10" text-anchor="end">Updated {STAMP}</text>
</svg>
"""


def featured_cards(project_repos):
    tagged, others = [], []
    for r in project_repos:
        topics = {t.lower() for t in r.get("topics", [])}
        (tagged if "featured" in topics else others).append(r)

    def rank(r):
        return (r.get("stargazers_count", 0), r.get("pushed_at") or "", r["name"])

    return (sorted(tagged, key=rank, reverse=True) + sorted(others, key=rank, reverse=True))[:4]


def build_featured_svg(t, cards):
    def badge(x, label, color):
        w = len(label) * 6 + 18
        return (
            f'<rect x="{x}" y="12" width="{w}" height="20" rx="10" fill="{t["bg"]}" stroke="{color}"/>'
            f'<text x="{x + w/2}" y="26" fill="{color}" font-family="{MONO}" font-size="9.5" font-weight="700" text-anchor="middle">{label}</text>'
        )

    tiles = []
    if not cards:
        tiles.append(f"""  <g transform="translate(28, 58)">
    <rect x="0" y="0" width="904" height="110" rx="10" fill="{t['tile']}" stroke="{t['border']}"/>
    <text x="452" y="50" fill="{t['muted']}" font-family="{SANS}" font-size="13" font-weight="600" text-anchor="middle">No public repositories yet</text>
    <text x="452" y="68" fill="{t['faint']}" font-family="{SANS}" font-size="11.5" text-anchor="middle">Push a public repository and add the featured topic to pin it here</text>
  </g>""")

    for idx, r in enumerate(cards):
        x = 28 + (idx % 2) * 460
        y = 58 + (idx // 2) * 124
        lang = r.get("language") or "Code"
        color = LANG_COLORS.get(lang, t["blue"])
        name = esc(truncate(r["name"], 22))
        d1, d2 = wrap2(r.get("description") or "No description yet - see the repository for details.", 64)
        stars = r.get("stargazers_count", 0)
        updated = format_date(r.get("pushed_at"))
        topics = r.get("topics", [])
        pinned = "featured" in {tp.lower() for tp in topics}
        live = (r.get("homepage") or "").strip().startswith(("https://", "http://"))

        badges = badge(370, "PINNED", t["yellow"]) if pinned else ""
        if live:
            badges += badge(312, "LIVE", t["green"])

        pills, px = [], 18
        labels = [(lang, color)] + [
            (truncate(tp, 12), t["muted"])
            for tp in topics if tp.lower() not in ("featured", lang.lower())
        ][:3]
        for label, pc in labels:
            w = round(len(label) * 5.7) + 14
            if px + w > 288:
                break
            pills.append(
                f'<rect x="{px}" y="78" width="{w}" height="20" rx="6" fill="{t["bg"]}" stroke="{t["border"]}"/>'
                f'<text x="{px + w/2}" y="92" fill="{pc}" font-family="{MONO}" font-size="9.5" text-anchor="middle">{esc(label)}</text>'
            )
            px += w + 6

        star = ""
        if stars:
            star = (
                _icon("star", 300, 88, t["yellow"])
                + f'<text x="310" y="92" fill="{t["yellow"]}" font-family="{MONO}" font-size="10.5">{stars}</text>'
            )
        desc2 = (
            f'<text x="18" y="66" fill="{t["muted"]}" font-family="{SANS}" font-size="11.5">{esc(d2)}</text>'
            if d2 else ""
        )
        tiles.append(f"""  <g transform="translate({x}, {y})">
    <rect x="0" y="0" width="444" height="110" rx="10" fill="{t['tile']}" stroke="{t['border']}"/>
    <circle cx="18" cy="22" r="5" fill="{color}"/>
    <text x="32" y="27" fill="{t['blue']}" font-family="{SANS}" font-size="14" font-weight="700">{name}</text>
    {badges}
    <text x="18" y="50" fill="{t['muted']}" font-family="{SANS}" font-size="11.5">{esc(d1)}</text>
    {desc2}
    {''.join(pills)}
    {star}
    <text x="428" y="92" fill="{t['faint']}" font-family="{MONO}" font-size="10" text-anchor="end">{updated}</text>
  </g>""")

    # Empty grid slots invite pinning more projects.
    if cards:
        for idx in range(len(cards), 4):
            x = 28 + (idx % 2) * 460
            y = 58 + (idx // 2) * 124
            tiles.append(f"""  <g transform="translate({x}, {y})">
    <rect x="0.75" y="0.75" width="442.5" height="108.5" rx="10" fill="none" stroke="{t['border']}" stroke-dasharray="5 4"/>
    <text x="222" y="50" fill="{t['muted']}" font-family="{SANS}" font-size="12" font-weight="600" text-anchor="middle">Pin another project here</text>
    <text x="222" y="68" fill="{t['faint']}" font-family="{SANS}" font-size="11" text-anchor="middle">Add the featured topic to any public repository</text>
  </g>""")

    n = len(cards)
    count = f"{n} PROJECT{'S' if n != 1 else ''}"
    return f"""<svg width="960" height="324" viewBox="0 0 960 324" fill="none" xmlns="http://www.w3.org/2000/svg" role="img">
  <title>Featured engineering projects</title>
  <rect width="960" height="324" rx="14" fill="{t['bg']}"/>
  <rect x="0.75" y="0.75" width="958.5" height="322.5" rx="13.25" stroke="{t['border']}" stroke-width="1.5"/>

  <text x="28" y="36" fill="{t['yellow']}" font-family="{MONO}" font-size="12" font-weight="700" letter-spacing="0.8">FEATURED ENGINEERING PROJECTS</text>
  <rect x="812" y="18" width="124" height="24" rx="12" fill="{t['tile']}" stroke="{t['yellow']}" stroke-width="1"/>
  {_icon("star", 830, 30, t['yellow'])}
  <text x="844" y="34" fill="{t['yellow']}" font-family="{MONO}" font-size="10.5" font-weight="600">{count}</text>

{''.join(tiles)}

  <text x="932" y="312" fill="{t['faint']}" font-family="{MONO}" font-size="10" text-anchor="end">github.com/{USERNAME} - {STAMP}</text>
</svg>
"""


# SVGs served as images cannot embed links, so repo links live in a small row under the card.
def build_featured_links(cards):
    if not cards:
        return ""
    links = [f'<a href="{esc(r["html_url"])}"><b>{esc(r["name"])}</b></a>' for r in cards]
    links.append(f'<a href="https://github.com/{USERNAME}?tab=repositories">All repositories</a>')
    return '<p align="center"><sub>' + " &nbsp;·&nbsp; ".join(links) + "</sub></p>"


def build_dashboard_svg(t, public_repos, total_stars, followers, lang_percentages, spark_days):
    events_7d = sum(c for _, c in spark_days)
    active_days = sum(1 for _, c in spark_days if c > 0)

    tiles = [
        (public_repos, "PUBLIC REPOS", "blue", "repo"),
        (total_stars, "TOTAL STARS", "yellow", "star"),
        (followers, "FOLLOWERS", "green", "people"),
        (events_7d, "EVENTS - 7D", "purple", "pulse"),
    ]
    tile_w, gap = 219, 12
    tile_svg = []
    for i, (value, label, ck, icon) in enumerate(tiles):
        x = 24 + i * (tile_w + gap)
        tile_svg.append(f"""  <g transform="translate({x}, 62)">
    <rect x="0" y="0" width="{tile_w}" height="88" rx="10" fill="{t['tile']}" stroke="{t['border']}"/>
    {_icon(icon, tile_w - 26, 26, t[ck])}
    <text x="16" y="52" fill="{t[ck]}" font-family="{SANS}" font-size="30" font-weight="800">{value}</text>
    <text x="16" y="74" fill="{t['muted']}" font-family="{MONO}" font-size="10.5" letter-spacing="0.8">{label}</text>
  </g>""")

    n = len(lang_percentages)
    if n:
        track_x, track_w, seg_gap = 16, 528, 3
        avail = track_w - seg_gap * (n - 1)
        widths = [max(6, round(pct / 100.0 * avail)) for _, pct in lang_percentages]
        segs, legend = [], []
        x = track_x
        for idx, ((lang, pct), w) in enumerate(zip(lang_percentages, widths)):
            w = min(w, track_x + track_w - x)
            if w <= 0:
                break
            color = LANG_COLORS.get(lang, FALLBACK_PALETTE[idx % len(FALLBACK_PALETTE)])
            segs.append(f'<rect x="{x}" y="44" width="{w}" height="14" rx="3" fill="{color}"/>')
            x += w + seg_gap
            lx = 16 + (idx % 2) * 280
            ly = 88 + (idx // 2) * 24
            legend.append(
                f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{color}" stroke="{t["border"]}" stroke-width="1"/>'
                f'<text x="{lx + 16}" y="{ly}" fill="{t["text"]}" font-family="{SANS}" font-size="12.5" font-weight="500">{esc(lang)} <tspan fill="{t["muted"]}">({pct}%)</tspan></text>'
            )
        lang_body = (
            f'<rect x="16" y="44" width="528" height="14" rx="3" fill="{t["track"]}"/>'
            + "".join(segs) + "".join(legend)
        )
    else:
        lang_body = f'<text x="16" y="80" fill="{t["muted"]}" font-family="{SANS}" font-size="13">No public language data yet.</text>'

    max_day = max([c for _, c in spark_days] + [1])
    bars = []
    for i, (day, count) in enumerate(spark_days):
        bx = 16 + i * 47
        h = max(6, int(count / max_day * 64))
        by = 132 - h
        fill = t["green"] if count > 0 else t["track"]
        bars.append(f'<rect x="{bx}" y="{by}" width="26" height="{h}" rx="4" fill="{fill}"/>')
        if count > 0:
            bars.append(
                f'<text x="{bx + 13}" y="{by - 5}" fill="{t["muted"]}" font-family="{MONO}" font-size="9.5" text-anchor="middle">{count}</text>'
            )
        bars.append(
            f'<text x="{bx + 13}" y="148" fill="{t["muted"]}" font-family="{MONO}" font-size="9.5" text-anchor="middle">{day}</text>'
        )

    return f"""<svg width="960" height="352" viewBox="0 0 960 352" fill="none" xmlns="http://www.w3.org/2000/svg" role="img">
  <title>Engineering telemetry - live metrics, languages and activity</title>
  <rect width="960" height="352" rx="14" fill="{t['bg']}"/>
  <rect x="0.75" y="0.75" width="958.5" height="350.5" rx="13.25" stroke="{t['border']}" stroke-width="1.5"/>

  <text x="24" y="34" fill="{t['blue']}" font-family="{MONO}" font-size="12" font-weight="700" letter-spacing="1">ENGINEERING TELEMETRY</text>
  <rect x="814" y="18" width="122" height="24" rx="12" fill="{t['tile']}" stroke="{t['green']}" stroke-width="1"/>
  {_live_dot(830, 30, t['green'])}
  <text x="842" y="34" fill="{t['green']}" font-family="{MONO}" font-size="10.5" font-weight="600">LIVE METRICS</text>

{''.join(tile_svg)}

  <g transform="translate(24, 166)">
    <rect x="0" y="0" width="560" height="160" rx="10" fill="{t['tile']}" stroke="{t['border']}"/>
    <text x="16" y="26" fill="{t['green']}" font-family="{MONO}" font-size="11.5" font-weight="700" letter-spacing="0.8">LANGUAGE DISTRIBUTION</text>
    <text x="544" y="26" fill="{t['faint']}" font-family="{MONO}" font-size="10" text-anchor="end">primary language - public repos</text>
    {lang_body}
  </g>

  <g transform="translate(596, 166)">
    <rect x="0" y="0" width="340" height="160" rx="10" fill="{t['tile']}" stroke="{t['border']}"/>
    <text x="16" y="26" fill="{t['purple']}" font-family="{MONO}" font-size="11.5" font-weight="700" letter-spacing="0.8">7-DAY ACTIVITY</text>
    <text x="324" y="26" fill="{t['muted']}" font-family="{MONO}" font-size="10" text-anchor="end">{active_days}/7 active</text>
    {''.join(bars)}
  </g>

  <text x="24" y="344" fill="{t['faint']}" font-family="{MONO}" font-size="10">github.com/{USERNAME}</text>
  <text x="936" y="344" fill="{t['faint']}" font-family="{MONO}" font-size="10" text-anchor="end">Updated {STAMP}</text>
</svg>
"""


def build_activity_svg(t, recent_repos, activity_items):
    repo_cards = []
    for idx, r in enumerate(recent_repos[:4]):
        y = 58 + idx * 58
        name = esc(truncate(r["name"], 24))
        desc = esc(truncate(r.get("description") or "Active repository", 46))
        lang = r.get("language") or "Code"
        color = LANG_COLORS.get(lang, t["blue"])
        updated = format_date(r.get("pushed_at"))
        stars = r.get("stargazers_count", 0)
        right = f'<text x="402" y="21" fill="{t["muted"]}" font-family="{MONO}" font-size="10.5" text-anchor="end">{updated}</text>'
        if stars:
            right = (
                _icon("star", 296, 17, t["yellow"])
                + f'<text x="306" y="21" fill="{t["yellow"]}" font-family="{MONO}" font-size="10.5">{stars}</text>'
                + right
            )
        repo_cards.append(f"""  <g transform="translate(28, {y})">
    <rect x="0" y="0" width="415" height="48" rx="8" fill="{t['tile']}" stroke="{t['border']}"/>
    <circle cx="16" cy="17" r="4.5" fill="{color}"/>
    <text x="28" y="21" fill="{t['blue']}" font-family="{SANS}" font-size="13" font-weight="700">{name}</text>
    {right}
    <text x="16" y="38" fill="{t['muted']}" font-family="{SANS}" font-size="11.5">{desc}</text>
  </g>""")
    if not repo_cards:
        repo_cards.append(
            f'<text x="28" y="90" fill="{t["muted"]}" font-family="{SANS}" font-size="13">Push a public repository to display recent updates here.</text>'
        )

    timeline = []
    items = activity_items[:4]
    if len(items) > 1:
        timeline.append(
            f'<line x1="494" y1="74" x2="494" y2="{74 + (len(items) - 1) * 58}" stroke="{t["border"]}" stroke-width="2"/>'
        )
    for idx, item in enumerate(items):
        y = 58 + idx * 58
        timeline.append(f"""  <g transform="translate(486, {y})">
    <circle cx="8" cy="16" r="5" fill="{t['bg']}" stroke="{item['color']}" stroke-width="2.5"/>
    <rect x="24" y="0" width="422" height="48" rx="8" fill="{t['tile']}" stroke="{t['border']}"/>
    <text x="38" y="20" fill="{t['text']}" font-family="{MONO}" font-size="11.5" font-weight="700">{esc(truncate(item['repo'], 20))}</text>
    <text x="432" y="20" fill="{t['muted']}" font-family="{MONO}" font-size="10.5" text-anchor="end">{esc(item['date'])}</text>
    <text x="38" y="38" fill="{t['muted']}" font-family="{SANS}" font-size="11.5">{esc(truncate(item['message'], 48))}</text>
  </g>""")
    if not timeline:
        timeline.append(
            f'<text x="486" y="90" fill="{t["muted"]}" font-family="{SANS}" font-size="13">Recent public activity will appear here.</text>'
        )

    return f"""<svg width="960" height="312" viewBox="0 0 960 312" fill="none" xmlns="http://www.w3.org/2000/svg" role="img">
  <title>Recent repositories and live commit feed</title>
  <rect width="960" height="312" rx="14" fill="{t['bg']}"/>
  <rect x="0.75" y="0.75" width="958.5" height="310.5" rx="13.25" stroke="{t['border']}" stroke-width="1.5"/>

  <text x="28" y="36" fill="{t['orange']}" font-family="{MONO}" font-size="12" font-weight="700" letter-spacing="0.8">RECENTLY PUSHED REPOSITORIES</text>
  {''.join(repo_cards)}

  <line x1="464" y1="24" x2="464" y2="288" stroke="{t['track']}" stroke-width="1.5"/>

  <text x="486" y="36" fill="{t['blue']}" font-family="{MONO}" font-size="12" font-weight="700" letter-spacing="0.8">LIVE COMMIT &amp; PUSH TIMELINE</text>
  {''.join(timeline)}

  <text x="932" y="298" fill="{t['faint']}" font-family="{MONO}" font-size="10" text-anchor="end">github.com/{USERNAME} - {STAMP}</text>
</svg>
"""


# Normalize only the footer stamps so timestamps alone never count as a change.
_FOOTER_RES = (
    re.compile(r'(text-anchor="end">Updated )[^<]*'),
    re.compile(rf'(text-anchor="end">github\.com/{USERNAME} - )[^<]*'),
)


def _normalize(svg):
    for rx in _FOOTER_RES:
        svg = rx.sub(lambda m: m.group(1) + STAMP, svg)
    return svg


def sync_card_pair(name, marker, alt, build, readme, stamp, *args, extra=""):
    os.makedirs("assets", exist_ok=True)
    paths = {th: f"assets/{name}-{th}.svg" for th in ("dark", "light")}
    contents = {}
    changed = False
    for th, path in paths.items():
        old = None
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                old = f.read()
        skeleton = build(THEMES[th], *args)
        if old is None or _normalize(old) != _normalize(skeleton):
            changed = True
            contents[th] = skeleton.replace(STAMP, stamp)
        else:
            contents[th] = old

    if changed:
        for th, path in paths.items():
            with open(path, "w", encoding="utf-8") as f:
                f.write(contents[th])
    status = "updated" if changed else "unchanged"
    print(f"{status:9} {name} (dark + light)")

    version = hashlib.sha1((contents["dark"] + contents["light"]).encode("utf-8")).hexdigest()[:8]
    block = (
        f"<!-- {marker}:START -->\n"
        f'<div align="center">\n'
        f"  <picture>\n"
        f'    <source media="(prefers-color-scheme: dark)" srcset="./{paths["dark"]}?v={version}" />\n'
        f'    <img src="./{paths["light"]}?v={version}" alt="{esc(alt)}" width="100%" />\n'
        f"  </picture>\n"
        f"</div>\n"
        + (f"{extra}\n" if extra else "")
        + f"<!-- {marker}:END -->"
    )
    start, end = f"<!-- {marker}:START -->", f"<!-- {marker}:END -->"
    if start not in readme or end not in readme:
        print(f"::warning::marker {marker} missing in README.md - appending block")
        return readme.rstrip() + "\n\n" + block + "\n", status
    pattern = rf"{re.escape(start)}.*?{re.escape(end)}"
    return re.sub(pattern, lambda _m: block, readme, flags=re.DOTALL), status


def main():
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(days=7)

    user = fetch_json(f"{API}/users/{USERNAME}")
    repos = fetch_all_repos()
    events = fetch_recent_events(window_start)

    # Keep your own profile-repo pushes; drop only bot sync events.
    events = [
        e for e in events
        if (e.get("repo") or {}).get("name") != PROFILE_REPO
        or (e.get("actor") or {}).get("login") == USERNAME
    ]

    own_repos = [r for r in repos if not r.get("fork")]
    project_repos = [r for r in own_repos if r["name"].lower() != USERNAME.lower()]
    recent_repos = sorted(
        project_repos, key=lambda r: (r.get("pushed_at") or "", r["name"]), reverse=True
    )[:4]
    total_stars = sum(r.get("stargazers_count", 0) for r in own_repos)
    public_repos = user.get("public_repos", len(repos))
    followers = user.get("followers", 0)

    lang_counts = {}
    for r in own_repos:
        lang = r.get("language")
        if lang:
            lang_counts[lang] = lang_counts.get(lang, 0) + 1
    top_langs = sorted(lang_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
    denom = sum(c for _, c in top_langs) or 1
    lang_percentages = [(lang, round(c / denom * 100, 1)) for lang, c in top_langs]

    days = [(now - timedelta(days=i)).date() for i in range(6, -1, -1)]
    daily = dict.fromkeys(days, 0)
    for ev in events:
        dt = parse_ts(ev.get("created_at"))
        if dt and dt.date() in daily:
            daily[dt.date()] += 1
    spark_days = [(d.strftime("%a"), daily[d]) for d in days]
    events_7d = sum(daily.values())
    active_days = sum(1 for c in daily.values() if c > 0)

    # Build timeline from distinct events; GitHub no longer sends commit messages.
    activity_items, seen = [], set()
    for ev in events:
        etype = ev.get("type")
        payload = ev.get("payload") or {}
        repo_short = ((ev.get("repo") or {}).get("name") or "").split("/")[-1]
        date_str = format_date(ev.get("created_at"))
        item = None
        if etype == "PushEvent":
            branch = (payload.get("ref") or "").rsplit("/", 1)[-1]
            item = {"repo": repo_short, "date": date_str,
                    "message": f"Pushed to {branch}" if branch else "Pushed branch updates",
                    "color": "#3FB950"}
        elif etype == "CreateEvent" and payload.get("ref_type") == "repository":
            item = {"repo": repo_short, "date": date_str,
                    "message": "Created new repository", "color": "#58A6FF"}
        elif etype == "CreateEvent" and payload.get("ref_type") == "branch":
            item = {"repo": repo_short, "date": date_str,
                    "message": f"Created branch {payload.get('ref', '')}".strip(),
                    "color": "#58A6FF"}
        elif etype == "PullRequestEvent":
            action = str(payload.get("action", "updated")).capitalize()
            item = {"repo": repo_short, "date": date_str,
                    "message": f"{action} pull request", "color": "#A371F7"}
        if item:
            key = (item["repo"], item["message"], item["date"])
            if key not in seen:
                seen.add(key)
                activity_items.append(item)
        if len(activity_items) >= 4:
            break

    # Stable fallback date so quiet weeks do not create daily commits.
    if not activity_items:
        activity_items.append(
            {"repo": USERNAME, "date": format_date(user.get("created_at")),
             "message": "Engineering workspace initialized", "color": "#3FB950"}
        )

    with open("README.md", encoding="utf-8") as f:
        original = f.read()
    readme = original
    statuses = {}
    stamp = now.strftime("%b %d, %Y")

    readme, statuses["Header"] = sync_card_pair(
        "header", "HEADER", "Yohannes Mesfin - Engineering Portfolio",
        build_header_svg, readme, stamp, user,
    )
    readme, statuses["Skills"] = sync_card_pair(
        "skills", "SKILLS", "Engineering Skills & Impact - Tech Stack & Operations",
        build_skills_svg, readme, stamp,
    )
    cards = featured_cards(project_repos)
    readme, statuses["Featured projects"] = sync_card_pair(
        "featured", "FEATURED_PROJECTS", "Featured Engineering Projects - Pinned Repositories",
        build_featured_svg, readme, stamp, cards,
        extra=build_featured_links(cards),
    )
    readme, statuses["Dashboard"] = sync_card_pair(
        "dashboard", "DASHBOARD", "Engineering Telemetry - Live Metrics, Languages & Activity",
        build_dashboard_svg, readme, stamp,
        public_repos, total_stars, followers, lang_percentages, spark_days,
    )
    readme, statuses["Activity"] = sync_card_pair(
        "activity", "ACTIVITY_CARD", "Recent Repositories & Live Commit Feed",
        build_activity_svg, readme, stamp, recent_repos, activity_items,
    )

    if readme != original:
        with open("README.md", "w", encoding="utf-8") as f:
            f.write(readme)
        print("updated   README.md")
    else:
        print("unchanged README.md")

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        labels = {"updated": "[UPDATED]", "unchanged": "[UNCHANGED]"}
        lines = ["## Engineering Telemetry Sync", "", "| Card | Status |", "|---|---|"]
        lines += [f"| {k} | {labels[v]} |" for k, v in statuses.items()]
        lines += [
            "",
            f"**Repos:** {public_repos} - **Stars:** {total_stars} - "
            f"**Followers:** {followers} - **Events (7d):** {events_7d} "
            f"({active_days}/7 active days)",
            "",
        ]
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write("\n".join(lines))


if __name__ == "__main__":
    main()