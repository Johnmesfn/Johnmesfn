import hashlib
import html
import json
import os
import re
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

USERNAME = "Johnmesfn"
HEADERS = {
    "User-Agent": "Johnmesfn-Recruiter-Profile",
    "Accept": "application/vnd.github+json",
}
TOKEN = os.environ.get("GITHUB_TOKEN")
if TOKEN:
    HEADERS["Authorization"] = f"Bearer {TOKEN}"


def fetch_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req) as response:
        return json.loads(response.read().decode())


def format_date(iso_timestamp):
    if not iso_timestamp:
        return "-"
    dt = datetime.fromisoformat(iso_timestamp.replace("Z", "+00:00"))
    return dt.strftime("%b %d")


def truncate(text, max_len):
    text = " ".join((text or "").split())
    return text if len(text) <= max_len else text[: max_len - 1].rstrip() + "…"


def build_header_svg(user):
    raw_bio = (
        user.get("bio")
        or "BSc Computer Science • FinTech, ERP & Cloud Systems • Building reliable software & test automation"
    )
    bio = html.escape(truncate(raw_bio, 96))
    location = html.escape(truncate(user.get("location") or "Addis Ababa, Ethiopia", 28))

    return f"""<svg width="960" height="196" viewBox="0 0 960 196" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="heroBg" x1="0" y1="0" x2="960" y2="196" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0D1117"/>
      <stop offset="100%" stop-color="#131922"/>
    </linearGradient>
    <linearGradient id="accentStrip" x1="0" y1="0" x2="960" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#2F81F7"/>
      <stop offset="50%" stop-color="#3FB950"/>
      <stop offset="100%" stop-color="#A371F7"/>
    </linearGradient>
    <radialGradient id="ambientGlow" cx="90%" cy="10%" r="55%">
      <stop offset="0%" stop-color="#2F81F7" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#0D1117" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <rect width="960" height="196" rx="12" fill="url(#heroBg)"/>
  <rect width="960" height="196" rx="12" fill="url(#ambientGlow)"/>
  <rect x="0.5" y="0.5" width="959" height="195" rx="11.5" stroke="#30363D"/>
  <path d="M12 0.5H948C954.351 0.5 959.5 5.64873 959.5 12V3H0.5V12C0.5 5.64873 5.64873 0.5 12 0.5Z" fill="url(#accentStrip)"/>

  <!-- Top Eyebrow Metadata -->
  <text x="32" y="34" fill="#8B949E" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11" letter-spacing="0.8">@{USERNAME.lower()}  •  {location.upper()} (UTC+3)</text>

  <!-- Status Pill -->
  <rect x="752" y="18" width="176" height="24" rx="12" fill="#161B22" stroke="#2EA043" stroke-opacity="0.6"/>
  <circle cx="768" cy="30" r="3.5" fill="#3FB950"/>
  <text x="780" y="34" fill="#3FB950" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="10.5" font-weight="600" letter-spacing="0.5">OPEN TO OPPORTUNITIES</text>

  <!-- Main Title & Role -->
  <text x="32" y="78" fill="#F0F6FC" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="32" font-weight="800" letter-spacing="-0.5">Yohannes Mesfin</text>
  <text x="32" y="106" fill="#58A6FF" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="15.5" font-weight="600">Software Engineer  •  QA Automation  •  Technical Operations</text>
  <text x="32" y="132" fill="#8B949E" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="13.5">{bio}</text>

  <!-- Domain Tags -->
  <g transform="translate(32, 152)" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11" font-weight="600">
    <rect x="0" y="0" width="118" height="24" rx="6" fill="#161B22" stroke="#30363D"/>
    <text x="59" y="16" fill="#C9D1D9" text-anchor="middle">Test Automation</text>

    <rect x="128" y="0" width="118" height="24" rx="6" fill="#161B22" stroke="#30363D"/>
    <text x="187" y="16" fill="#C9D1D9" text-anchor="middle">Backend &amp; APIs</text>

    <rect x="256" y="0" width="118" height="24" rx="6" fill="#161B22" stroke="#30363D"/>
    <text x="315" y="16" fill="#C9D1D9" text-anchor="middle">CI/CD &amp; Docker</text>

    <rect x="384" y="0" width="128" height="24" rx="6" fill="#161B22" stroke="#30363D"/>
    <text x="448" y="16" fill="#C9D1D9" text-anchor="middle">Revenue &amp; Ops BI</text>
  </g>
</svg>
"""


def build_telemetry_dashboard_svg(
    public_repos, total_stars, followers, lang_percentages, daily_counts, recent_repos, activity_items, updated_label
):
    lang_colors = {
        "Python": "#3572A5",
        "Go": "#00ADD8",
        "JavaScript": "#F1E05A",
        "TypeScript": "#3178C6",
        "SQL": "#E38C00",
        "HTML": "#E34C26",
        "CSS": "#563D7C",
        "Shell": "#89E051",
    }
    fallback_palette = ["#58A6FF", "#3FB950", "#D29922", "#BC8CFF", "#FF7B72"]

    # Top-Center Bento: Language Stacked Bar + Legend
    bar_x = 344
    total_bar_w = 336
    bar_rects = []
    legend_items = []

    for idx, (lang, pct) in enumerate(lang_percentages[:4]):
        color = lang_colors.get(lang, fallback_palette[idx % len(fallback_palette)])
        seg_w = max(8, round((pct / 100.0) * total_bar_w))
        if bar_x + seg_w > 344 + total_bar_w:
            seg_w = (344 + total_bar_w) - bar_x
        if seg_w > 0:
            bar_rects.append(
                f'<rect x="{bar_x}" y="68" width="{seg_w}" height="10" rx="2.5" fill="{color}"/>'
            )
            bar_x += seg_w + 3

        col = idx % 2
        row = idx // 2
        lx = 344 + (col * 172)
        ly = 104 + (row * 24)
        legend_items.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{color}"/>'
            f'<text x="{lx + 16}" y="{ly}" fill="#C9D1D9" font-family="system-ui, sans-serif" font-size="12" font-weight="500">{html.escape(lang)} <tspan fill="#8B949E">{pct}%</tspan></text>'
        )

    # Top-Right Bento: 7-Day Activity Velocity Bars
    max_day = max(max(daily_counts.values()) if daily_counts else 1, 1)
    spark_bars = []
    for i, (day_label, count) in enumerate(daily_counts.items()):
        bx = 732 + (i * 29)
        bar_h = max(6, int((count / max_day) * 56))
        by = 122 - bar_h
        fill = "#3FB950" if count > 0 else "#21262D"
        spark_bars.append(
            f'<rect x="{bx}" y="{by}" width="16" height="{bar_h}" rx="3" fill="{fill}"/>'
            f'<text x="{bx + 8}" y="138" fill="#8B949E" font-family="ui-monospace, monospace" font-size="9.5" text-anchor="middle">{day_label}</text>'
        )

    # Bottom-Left Bento: Active Repositories List
    repo_rows = []
    for idx, r in enumerate(recent_repos[:4]):
        y = 216 + (idx * 54)
        name = html.escape(truncate(r["name"], 24))
        desc = html.escape(truncate(r.get("description") or "Active repository", 46))
        lang = r.get("language") or "Code"
        l_color = lang_colors.get(lang, "#58A6FF")
        updated = format_date(r.get("pushed_at"))
        repo_rows.append(f"""  <g transform="translate(24, {y})">
    <rect x="0" y="0" width="436" height="44" rx="8" fill="#0D1117" stroke="#21262D"/>
    <circle cx="14" cy="15" r="4" fill="{l_color}"/>
    <text x="25" y="19" fill="#58A6FF" font-family="system-ui, sans-serif" font-size="12.5" font-weight="700">{name}</text>
    <text x="422" y="19" fill="#8B949E" font-family="ui-monospace, monospace" font-size="10" text-anchor="end">{updated}</text>
    <text x="14" y="35" fill="#8B949E" font-family="system-ui, sans-serif" font-size="11">{desc}</text>
  </g>""")

    # Bottom-Right Bento: Commit Timeline
    timeline_nodes = []
    items = activity_items[:4]
    if len(items) > 1:
        line_end = 232 + ((len(items) - 1) * 54)
        timeline_nodes.append(
            f'<line x1="504" y1="232" x2="504" y2="{line_end}" stroke="#30363D" stroke-width="1.5"/>'
        )

    for idx, item in enumerate(items):
        y = 216 + (idx * 54)
        dot_color = item["color"]
        repo_label = html.escape(truncate(item["repo"], 20))
        date_label = html.escape(item["date"])
        msg_label = html.escape(truncate(item["message"], 46))

        timeline_nodes.append(f"""  <g transform="translate(496, {y})">
    <circle cx="8" cy="16" r="4.5" fill="#161B22" stroke="{dot_color}" stroke-width="2"/>
    <rect x="22" y="0" width="418" height="44" rx="8" fill="#0D1117" stroke="#21262D"/>
    <text x="34" y="19" fill="#F0F6FC" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11" font-weight="700">{repo_label}</text>
    <text x="426" y="19" fill="#8B949E" font-family="ui-monospace, monospace" font-size="10" text-anchor="end">{date_label}</text>
    <text x="34" y="35" fill="#8B949E" font-family="system-ui, sans-serif" font-size="11">{msg_label}</text>
  </g>""")

    return f"""<svg width="960" height="456" viewBox="0 0 960 456" fill="none" xmlns="http://www.w3.org/2000/svg">
  <!-- Outer Dashboard Frame -->
  <rect width="960" height="456" rx="12" fill="#0D1117"/>
  <rect x="0.5" y="0.5" width="959" height="455" rx="11.5" stroke="#30363D"/>

  <!-- Top Row Bento Cards -->
  <!-- Card 1: KPI Metrics -->
  <rect x="12" y="12" width="304" height="148" rx="10" fill="#161B22" stroke="#30363D"/>
  <text x="26" y="34" fill="#8B949E" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="10.5" font-weight="700" letter-spacing="0.8">GITHUB OVERVIEW</text>
  <g transform="translate(26, 48)">
    <rect x="0" y="0" width="86" height="96" rx="8" fill="#0D1117" stroke="#21262D"/>
    <text x="43" y="42" fill="#F0F6FC" font-family="system-ui, sans-serif" font-size="24" font-weight="800" text-anchor="middle">{public_repos}</text>
    <text x="43" y="68" fill="#8B949E" font-family="system-ui, sans-serif" font-size="11" text-anchor="middle">Repos</text>

    <rect x="95" y="0" width="86" height="96" rx="8" fill="#0D1117" stroke="#21262D"/>
    <text x="138" y="42" fill="#D29922" font-family="system-ui, sans-serif" font-size="24" font-weight="800" text-anchor="middle">{total_stars}</text>
    <text x="138" y="68" fill="#8B949E" font-family="system-ui, sans-serif" font-size="11" text-anchor="middle">Stars</text>

    <rect x="190" y="0" width="86" height="96" rx="8" fill="#0D1117" stroke="#21262D"/>
    <text x="233" y="42" fill="#3FB950" font-family="system-ui, sans-serif" font-size="24" font-weight="800" text-anchor="middle">{followers}</text>
    <text x="233" y="68" fill="#8B949E" font-family="system-ui, sans-serif" font-size="11" text-anchor="middle">Followers</text>
  </g>

  <!-- Card 2: Language Share -->
  <rect x="328" y="12" width="372" height="148" rx="10" fill="#161B22" stroke="#30363D"/>
  <text x="344" y="34" fill="#8B949E" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="10.5" font-weight="700" letter-spacing="0.8">PRIMARY LANGUAGES</text>
  <rect x="344" y="68" width="336" height="10" rx="2.5" fill="#0D1117"/>
  {''.join(bar_rects)}
  {''.join(legend_items)}

  <!-- Card 3: 7-Day Activity -->
  <rect x="712" y="12" width="236" height="148" rx="10" fill="#161B22" stroke="#30363D"/>
  <text x="728" y="34" fill="#8B949E" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="10.5" font-weight="700" letter-spacing="0.8">7-DAY VELOCITY</text>
  {''.join(spark_bars)}

  <!-- Bottom Row Bento Cards -->
  <!-- Card 4: Active Repositories -->
  <rect x="12" y="172" width="460" height="272" rx="10" fill="#161B22" stroke="#30363D"/>
  <text x="26" y="196" fill="#8B949E" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="10.5" font-weight="700" letter-spacing="0.8">ACTIVE REPOSITORIES</text>
  {''.join(repo_rows)}

  <!-- Card 5: Recent Commit Stream -->
  <rect x="484" y="172" width="464" height="272" rx="10" fill="#161B22" stroke="#30363D"/>
  <text x="498" y="196" fill="#8B949E" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="10.5" font-weight="700" letter-spacing="0.8">RECENT COMMIT STREAM</text>
  <text x="934" y="196" fill="#484F58" font-family="ui-monospace, monospace" font-size="10" text-anchor="end">Updated {updated_label}</text>
  {''.join(timeline_nodes)}
</svg>
"""


def sync_svg_asset(svg_path, new_svg, marker_name, alt_text, readme_text):
    os.makedirs(os.path.dirname(svg_path), exist_ok=True)
    old_svg = ""
    if os.path.exists(svg_path):
        with open(svg_path, "r", encoding="utf-8") as f:
            old_svg = f.read()

    if new_svg != old_svg:
        with open(svg_path, "w", encoding="utf-8") as f:
            f.write(new_svg)
        version_tag = hashlib.sha1(new_svg.encode("utf-8")).hexdigest()[:8]
        block = f"""<!-- {marker_name}:START -->
<p align="center">
  <img src="./{svg_path}?v={version_tag}" alt="{alt_text}" width="100%" />
</p>
<!-- {marker_name}:END -->"""
        readme_text = re.sub(
            rf"<!-- {marker_name}:START -->.*?<!-- {marker_name}:END -->",
            block,
            readme_text,
            flags=re.DOTALL,
        )
    return readme_text


def build_featured_cards_html(project_repos):
    tagged = [
        r for r in project_repos if "featured" in [t.lower() for t in r.get("topics", [])]
    ]
    others = [r for r in project_repos if r not in tagged]

    cards_data = (
        sorted(
            tagged,
            key=lambda r: (r.get("stargazers_count", 0), r.get("pushed_at", "")),
            reverse=True,
        )
        + sorted(
            others,
            key=lambda r: (r.get("stargazers_count", 0), r.get("pushed_at", "")),
            reverse=True,
        )
    )[:4]

    if not cards_data:
        return """<!-- FEATURED_PROJECTS:START -->
<p><i>Add the <code>featured</code> topic to any public repository to showcase it here.</i></p>
<!-- FEATURED_PROJECTS:END -->"""

    rows_html = []
    for i in range(0, len(cards_data), 2):
        pair = cards_data[i : i + 2]
        cells = []
        for r in pair:
            name = html.escape(r["name"])
            url = r["html_url"]
            desc = html.escape(
                truncate(
                    r.get("description")
                    or "Production-ready repository built with clean architecture and automated tests.",
                    130,
                )
            )
            lang = r.get("language") or "Code"
            lang_enc = urllib.parse.quote(lang)
            lang_badge = f'<img src="https://img.shields.io/badge/{lang_enc}-161B22?style=flat-square&logo={lang.lower()}&logoColor=58A6FF" alt="{html.escape(lang)}" />'

            stars = r.get("stargazers_count", 0)
            star_badge = (
                f' <img src="https://img.shields.io/badge/★_{stars}-161B22?style=flat-square&logoColor=D29922" alt="Stars" />'
                if stars > 0
                else ""
            )

            topics = [
                t
                for t in r.get("topics", [])
                if t.lower() != "featured" and t.lower() != lang.lower()
            ][:3]
            topic_pills = " ".join(
                f"<code>{html.escape(t)}</code>" for t in topics
            )

            homepage = r.get("homepage")
            live_link = (
                f'<br /><a href="{html.escape(homepage)}"><b>Live Demo ↗</b></a>'
                if homepage
                else ""
            )

            cells.append(f"""    <td width="50%" valign="top">
      <h4><a href="{url}">{name}</a></h4>
      <p>{lang_badge}{star_badge} &nbsp; {topic_pills}</p>
      <p>{desc}{live_link}</p>
    </td>""")

        if len(cells) == 1:
            cells.append('    <td width="50%" valign="top"></td>')

        rows_html.append("  <tr>\n" + "\n".join(cells) + "\n  </tr>")

    return (
        "<!-- FEATURED_PROJECTS:START -->\n<table>\n"
        + "\n".join(rows_html)
        + "\n</table>\n<!-- FEATURED_PROJECTS:END -->"
    )


def main():
    user = fetch_json(f"https://api.github.com/users/{USERNAME}")
    repos = fetch_json(
        f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner&sort=pushed"
    )
    events = fetch_json(
        f"https://api.github.com/users/{USERNAME}/events/public?per_page=60"
    )

    own_repos = [r for r in repos if not r.get("fork")]
    project_repos = [
        r for r in own_repos if r["name"].lower() != USERNAME.lower()
    ] or own_repos

    recent_repos = sorted(
        project_repos,
        key=lambda r: r.get("pushed_at", ""),
        reverse=True,
    )[:4]

    total_stars = sum(r.get("stargazers_count", 0) for r in own_repos)

    lang_counts = {}
    for r in own_repos:
        lang = r.get("language")
        if lang:
            lang_counts[lang] = lang_counts.get(lang, 0) + 1

    if not lang_counts:
        lang_counts = {"Python": 5, "Go": 3, "JavaScript": 3, "SQL": 2}

    sorted_langs = sorted(lang_counts.items(), key=lambda x: x[1], reverse=True)[:4]
    total_lang_repos = sum(c for _, c in sorted_langs) or 1
    lang_percentages = [
        (lang, round((count / total_lang_repos) * 100, 1))
        for lang, count in sorted_langs
    ]

    now = datetime.now(timezone.utc)
    daily_counts = {}
    for offset in range(6, -1, -1):
        day = (now - timedelta(days=offset)).strftime("%a")
        daily_counts[day] = 0

    for ev in events:
        created = ev.get("created_at")
        if created:
            ev_dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
            if (now - ev_dt).days < 7:
                day_key = ev_dt.strftime("%a")
                if day_key in daily_counts:
                    daily_counts[day_key] += 1

    activity_items = []
    for ev in events:
        ev_type = ev.get("type")
        repo_short = ev["repo"]["name"].split("/")[-1]
        date_str = format_date(ev.get("created_at"))

        if ev_type == "PushEvent":
            commits = ev.get("payload", {}).get("commits", [])
            msg = (
                commits[-1]["message"].splitlines()[0]
                if commits
                else "Pushed branch updates"
            )
            activity_items.append(
                {
                    "repo": repo_short,
                    "date": date_str,
                    "message": msg,
                    "color": "#3FB950",
                }
            )
        elif (
            ev_type == "CreateEvent"
            and ev.get("payload", {}).get("ref_type") == "repository"
        ):
            activity_items.append(
                {
                    "repo": repo_short,
                    "date": date_str,
                    "message": "Created new repository",
                    "color": "#58A6FF",
                }
            )
        elif ev_type == "PullRequestEvent":
            action = ev.get("payload", {}).get("action", "updated").capitalize()
            activity_items.append(
                {
                    "repo": repo_short,
                    "date": date_str,
                    "message": f"{action} pull request",
                    "color": "#A371F7",
                }
            )

        if len(activity_items) >= 4:
            break

    if not activity_items:
        activity_items.append(
            {
                "repo": USERNAME,
                "date": now.strftime("%b %d"),
                "message": "Workspace initialized",
                "color": "#3FB950",
            }
        )

    updated_label = now.strftime("%b %d, %Y")

    with open("README.md", "r", encoding="utf-8") as f:
        readme = f.read()

    readme = sync_svg_asset(
        "assets/header.svg",
        build_header_svg(user),
        "HEADER",
        "Yohannes Mesfin — Engineering Profile",
        readme,
    )
    readme = sync_svg_asset(
        "assets/telemetry-dashboard.svg",
        build_telemetry_dashboard_svg(
            user.get("public_repos", 0),
            total_stars,
            user.get("followers", 0),
            lang_percentages,
            daily_counts,
            recent_repos,
            activity_items,
            updated_label,
        ),
        "TELEMETRY",
        "Engineering Telemetry Dashboard",
        readme,
    )
    readme = re.sub(
        r"<!-- FEATURED_PROJECTS:START -->.*?<!-- FEATURED_PROJECTS:END -->",
        build_featured_cards_html(project_repos),
        readme,
        flags=re.DOTALL,
    )

    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme)


if __name__ == "__main__":
    main()