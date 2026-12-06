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
    return dt.strftime("%b %d, %Y")


def truncate(text, max_len):
    text = " ".join((text or "").split())
    return text if len(text) <= max_len else text[: max_len - 1].rstrip() + "…"


def build_header_svg(user):
    raw_bio = (
        user.get("bio")
        or "BSc Computer Science | Addis Ababa, Ethiopia (UTC+3 / EMEA) | FinTech, ERP & Cloud Systems"
    )
    bio = html.escape(truncate(raw_bio, 92))
    location = html.escape(truncate(user.get("location") or "Addis Ababa, Ethiopia", 32))

    return f"""<svg width="960" height="230" viewBox="0 0 960 230" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="960" y2="230" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0D1117"/>
      <stop offset="60%" stop-color="#161B22"/>
      <stop offset="100%" stop-color="#0D1117"/>
    </linearGradient>
    <linearGradient id="borderGrad" x1="0" y1="0" x2="960" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#2F81F7"/>
      <stop offset="50%" stop-color="#3FB950"/>
      <stop offset="100%" stop-color="#A371F7"/>
    </linearGradient>
    <radialGradient id="topGlow" cx="85%" cy="15%" r="50%">
      <stop offset="0%" stop-color="#2F81F7" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#0D1117" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <rect width="960" height="230" rx="14" fill="url(#bgGrad)"/>
  <rect width="960" height="230" rx="14" fill="url(#topGlow)"/>
  <rect x="0.75" y="0.75" width="958.5" height="228.5" rx="13.25" stroke="#30363D" stroke-width="1.5"/>
  <rect x="0" y="0" width="960" height="3" rx="1.5" fill="url(#borderGrad)"/>

  <circle cx="28" cy="26" r="5" fill="#FF5F56"/>
  <circle cx="46" cy="26" r="5" fill="#FFBD2E"/>
  <circle cx="64" cy="26" r="5" fill="#27C93F"/>
  <text x="86" y="30" fill="#8B949E" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12">johnmesfn@ubuntu-lts:~/profile — {location}</text>

  <rect x="748" y="15" width="184" height="24" rx="12" fill="#1F2937" stroke="#3FB950" stroke-width="1"/>
  <circle cx="764" cy="27" r="4" fill="#3FB950"/>
  <text x="776" y="31" fill="#3FB950" font-family="ui-monospace, monospace" font-size="11" font-weight="600">OPEN TO REMOTE ROLES</text>

  <text x="36" y="88" fill="#F0F6FC" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="36" font-weight="800">Yohannes Mesfin</text>
  <text x="36" y="120" fill="#58A6FF" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="17" font-weight="600">Software Engineer  •  QA Automation  •  Technical Support &amp; Operations</text>
  <text x="36" y="150" fill="#8B949E" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="14">{bio}</text>

  <g transform="translate(36, 174)" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11.5" font-weight="600">
    <rect x="0" y="0" width="70" height="26" rx="6" fill="#161B22" stroke="#30363D"/>
    <text x="35" y="17" fill="#58A6FF" text-anchor="middle">Python</text>
    <rect x="80" y="0" width="48" height="26" rx="6" fill="#161B22" stroke="#30363D"/>
    <text x="104" y="17" fill="#3FB950" text-anchor="middle">Go</text>
    <rect x="138" y="0" width="56" height="26" rx="6" fill="#161B22" stroke="#30363D"/>
    <text x="166" y="17" fill="#D29922" text-anchor="middle">SQL</text>
    <rect x="204" y="0" width="72" height="26" rx="6" fill="#161B22" stroke="#30363D"/>
    <text x="240" y="17" fill="#79C0FF" text-anchor="middle">Docker</text>
    <rect x="286" y="0" width="134" height="26" rx="6" fill="#161B22" stroke="#30363D"/>
    <text x="353" y="17" fill="#BC8CFF" text-anchor="middle">Robot Framework</text>
    <rect x="430" y="0" width="104" height="26" rx="6" fill="#161B22" stroke="#30363D"/>
    <text x="482" y="17" fill="#FF7B72" text-anchor="middle">React / Node</text>
    <rect x="544" y="0" width="96" height="26" rx="6" fill="#161B22" stroke="#30363D"/>
    <text x="592" y="17" fill="#FFA657" text-anchor="middle">Linux / CI</text>
  </g>
</svg>
"""


def build_stats_chart_svg(public_repos, total_stars, followers, lang_percentages, daily_counts, synced_date):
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

    bar_x = 340
    total_bar_w = 340
    bar_rects = []
    legend_items = []

    for idx, (lang, pct) in enumerate(lang_percentages[:5]):
        color = lang_colors.get(lang, fallback_palette[idx % len(fallback_palette)])
        seg_w = max(8, round((pct / 100.0) * total_bar_w))
        if bar_x + seg_w > 340 + total_bar_w:
            seg_w = (340 + total_bar_w) - bar_x
        if seg_w > 0:
            bar_rects.append(
                f'<rect x="{bar_x}" y="76" width="{seg_w}" height="14" rx="3" fill="{color}"/>'
            )
            bar_x += seg_w + 3

        col = idx % 2
        row = idx // 2
        lx = 340 + (col * 175)
        ly = 116 + (row * 26)
        legend_items.append(
            f'<circle cx="{lx + 6}" cy="{ly - 4}" r="5" fill="{color}"/>'
            f'<text x="{lx + 18}" y="{ly}" fill="#C9D1D9" font-family="system-ui, sans-serif" font-size="12.5" font-weight="500">{html.escape(lang)} <tspan fill="#8B949E">({pct}%)</tspan></text>'
        )

    max_day = max(max(daily_counts.values()) if daily_counts else 1, 1)
    spark_bars = []
    for i, (day_label, count) in enumerate(daily_counts.items()):
        bx = 720 + (i * 30)
        bar_h = max(6, int((count / max_day) * 74))
        by = 148 - bar_h
        fill = "#3FB950" if count > 0 else "#21262D"
        spark_bars.append(
            f'<rect x="{bx}" y="{by}" width="18" height="{bar_h}" rx="4" fill="{fill}"/>'
            f'<text x="{bx + 9}" y="164" fill="#8B949E" font-family="ui-monospace, monospace" font-size="9.5" text-anchor="middle">{day_label}</text>'
        )

    return f"""<svg width="960" height="205" viewBox="0 0 960 205" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect width="960" height="205" rx="14" fill="#0D1117"/>
  <rect x="0.75" y="0.75" width="958.5" height="203.5" rx="13.25" stroke="#30363D" stroke-width="1.5"/>

  <text x="28" y="34" fill="#58A6FF" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12" font-weight="700">ENGINEERING METRICS</text>

  <g transform="translate(28, 52)">
    <rect x="0" y="0" width="88" height="114" rx="10" fill="#161B22" stroke="#30363D"/>
    <text x="44" y="48" fill="#F0F6FC" font-family="system-ui, sans-serif" font-size="26" font-weight="800" text-anchor="middle">{public_repos}</text>
    <text x="44" y="76" fill="#8B949E" font-family="system-ui, sans-serif" font-size="11.5" text-anchor="middle">Public</text>
    <text x="44" y="92" fill="#8B949E" font-family="system-ui, sans-serif" font-size="11.5" text-anchor="middle">Repos</text>

    <rect x="98" y="0" width="88" height="114" rx="10" fill="#161B22" stroke="#30363D"/>
    <text x="142" y="48" fill="#D29922" font-family="system-ui, sans-serif" font-size="26" font-weight="800" text-anchor="middle">{total_stars}</text>
    <text x="142" y="76" fill="#8B949E" font-family="system-ui, sans-serif" font-size="11.5" text-anchor="middle">Total</text>
    <text x="142" y="92" fill="#8B949E" font-family="system-ui, sans-serif" font-size="11.5" text-anchor="middle">Stars</text>

    <rect x="196" y="0" width="88" height="114" rx="10" fill="#161B22" stroke="#30363D"/>
    <text x="240" y="48" fill="#3FB950" font-family="system-ui, sans-serif" font-size="26" font-weight="800" text-anchor="middle">{followers}</text>
    <text x="240" y="76" fill="#8B949E" font-family="system-ui, sans-serif" font-size="11.5" text-anchor="middle">GitHub</text>
    <text x="240" y="92" fill="#8B949E" font-family="system-ui, sans-serif" font-size="11.5" text-anchor="middle">Followers</text>
  </g>

  <line x1="322" y1="26" x2="322" y2="178" stroke="#21262D" stroke-width="1.5"/>

  <text x="340" y="34" fill="#3FB950" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12" font-weight="700">LANGUAGE DISTRIBUTION</text>
  <text x="340" y="56" fill="#8B949E" font-family="system-ui, sans-serif" font-size="12">Codebase share across owned repositories</text>
  <rect x="340" y="76" width="340" height="14" rx="3" fill="#161B22"/>
  {''.join(bar_rects)}
  {''.join(legend_items)}

  <line x1="700" y1="26" x2="700" y2="178" stroke="#21262D" stroke-width="1.5"/>

  <text x="720" y="34" fill="#BC8CFF" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12" font-weight="700">7-DAY ACTIVITY</text>
  <text x="720" y="56" fill="#8B949E" font-family="system-ui, sans-serif" font-size="12">Recent public events</text>
  {''.join(spark_bars)}

  <text x="932" y="191" fill="#484F58" font-family="ui-monospace, monospace" font-size="10" text-anchor="end">Synced: {synced_date}</text>
</svg>
"""


def build_activity_card_svg(recent_repos, activity_items, synced_at):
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

    # Left Column: Recently Pushed Repositories (4 sleek mini-cards)
    repo_cards = []
    for idx, r in enumerate(recent_repos[:4]):
        y = 58 + (idx * 58)
        name = html.escape(truncate(r["name"], 24))
        desc = html.escape(truncate(r.get("description") or "Active repository", 46))
        lang = r.get("language") or "Code"
        l_color = lang_colors.get(lang, "#58A6FF")
        updated = format_date(r.get("pushed_at"))
        repo_cards.append(f"""  <g transform="translate(28, {y})">
    <rect x="0" y="0" width="415" height="48" rx="8" fill="#161B22" stroke="#30363D"/>
    <circle cx="16" cy="17" r="4.5" fill="{l_color}"/>
    <text x="28" y="21" fill="#58A6FF" font-family="system-ui, sans-serif" font-size="13" font-weight="700">{name}</text>
    <text x="402" y="21" fill="#8B949E" font-family="ui-monospace, monospace" font-size="10.5" text-anchor="end">{updated}</text>
    <text x="16" y="38" fill="#8B949E" font-family="system-ui, sans-serif" font-size="11.5">{desc}</text>
  </g>""")

    if not repo_cards:
        repo_cards.append(
            '<text x="28" y="90" fill="#8B949E" font-family="system-ui, sans-serif" font-size="13">Push a public repository to display recent updates here.</text>'
        )

    # Right Column: Visual Git Commit Timeline (4 timeline nodes)
    timeline_nodes = []
    items = activity_items[:4]
    if len(items) > 1:
        line_end = 74 + ((len(items) - 1) * 58)
        timeline_nodes.append(
            f'<line x1="494" y1="74" x2="494" y2="{line_end}" stroke="#30363D" stroke-width="2"/>'
        )

    for idx, item in enumerate(items):
        y = 58 + (idx * 58)
        dot_color = item["color"]
        repo_label = html.escape(truncate(item["repo"], 20))
        date_label = html.escape(item["date"])
        msg_label = html.escape(truncate(item["message"], 48))

        timeline_nodes.append(f"""  <g transform="translate(486, {y})">
    <circle cx="8" cy="16" r="5" fill="#0D1117" stroke="{dot_color}" stroke-width="2.5"/>
    <rect x="24" y="0" width="422" height="48" rx="8" fill="#161B22" stroke="#30363D"/>
    <text x="38" y="20" fill="#F0F6FC" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11.5" font-weight="700">{repo_label}</text>
    <text x="432" y="20" fill="#8B949E" font-family="ui-monospace, monospace" font-size="10.5" text-anchor="end">{date_label}</text>
    <text x="38" y="38" fill="#C9D1D9" font-family="system-ui, sans-serif" font-size="11.5">{msg_label}</text>
  </g>""")

    return f"""<svg width="960" height="312" viewBox="0 0 960 312" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect width="960" height="312" rx="14" fill="#0D1117"/>
  <rect x="0.75" y="0.75" width="958.5" height="310.5" rx="13.25" stroke="#30363D" stroke-width="1.5"/>

  <text x="28" y="36" fill="#FFA657" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12" font-weight="700">RECENTLY PUSHED REPOSITORIES</text>
  {''.join(repo_cards)}

  <line x1="464" y1="24" x2="464" y2="288" stroke="#21262D" stroke-width="1.5"/>

  <text x="486" y="36" fill="#58A6FF" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12" font-weight="700">LIVE COMMIT &amp; PUSH TIMELINE</text>
  {''.join(timeline_nodes)}

  <text x="932" y="298" fill="#484F58" font-family="ui-monospace, monospace" font-size="10" text-anchor="end">Auto-synced via GitHub Actions • {synced_at}</text>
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
<p><i>Push a public repository (or add the <code>featured</code> topic to any repo) to display project cards here automatically.</i></p>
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
                    135,
                )
            )
            lang = r.get("language") or "Code"
            lang_enc = urllib.parse.quote(lang)
            lang_badge = f'<img src="https://img.shields.io/badge/{lang_enc}-161B22?style=flat-square&logo={lang.lower()}&logoColor=58A6FF" alt="{html.escape(lang)}" />'

            stars = r.get("stargazers_count", 0)
            star_badge = (
                f' <img src="https://img.shields.io/badge/Stars-{stars}-161B22?style=flat-square&logo=github&logoColor=D29922" alt="Stars" />'
                if stars > 0
                else ""
            )
            updated = format_date(r.get("pushed_at"))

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
                f' &nbsp;•&nbsp; <a href="{html.escape(homepage)}"><b>Live Demo ↗</b></a>'
                if homepage
                else ""
            )

            cells.append(f"""    <td width="50%" valign="top">
      <h4><a href="{url}">{name}</a></h4>
      <p>{lang_badge}{star_badge} &nbsp; {topic_pills}</p>
      <p>{desc}</p>
      <sub>Updated {updated}{live_link}</sub>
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

    sorted_langs = sorted(lang_counts.items(), key=lambda x: x[1], reverse=True)[:5]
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
                "date": now.strftime("%b %d, %Y"),
                "message": "Automated profile dashboard initialized",
                "color": "#3FB950",
            }
        )

    synced_at = now.strftime("%Y-%m-%d %H:%M UTC")
    synced_short = now.strftime("%b %d, %Y")

    with open("README.md", "r", encoding="utf-8") as f:
        readme = f.read()

    readme = sync_svg_asset(
        "assets/header.svg",
        build_header_svg(user),
        "HEADER",
        "Yohannes Mesfin — Recruiter Profile Banner",
        readme,
    )
    readme = sync_svg_asset(
        "assets/stats-chart.svg",
        build_stats_chart_svg(
            user.get("public_repos", 0),
            total_stars,
            user.get("followers", 0),
            lang_percentages,
            daily_counts,
            synced_short,
        ),
        "STATS_CHART",
        "Live Engineering Metrics & Language Chart",
        readme,
    )
    readme = sync_svg_asset(
        "assets/activity-card.svg",
        build_activity_card_svg(recent_repos, activity_items, synced_at),
        "ACTIVITY_CARD",
        "Recent Repositories & Live Commit Feed",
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