import hashlib
import html
import json
import os
import re
import urllib.request
from datetime import datetime, timezone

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


def build_header_svg(user):
    raw_bio = (
        user.get("bio")
        or "BSc Computer Science | Addis Ababa, Ethiopia (UTC+3 / EMEA) | FinTech, ERP & Cloud Systems"
    )
    clean_bio = " ".join(raw_bio.split())[:92]
    bio = html.escape(clean_bio)
    location = html.escape((user.get("location") or "Addis Ababa, Ethiopia")[:32])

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


def sync_header_svg(user, readme_text):
    os.makedirs("assets", exist_ok=True)
    svg_path = "assets/header.svg"
    new_svg = build_header_svg(user)

    old_svg = ""
    if os.path.exists(svg_path):
        with open(svg_path, "r", encoding="utf-8") as f:
            old_svg = f.read()

    if new_svg != old_svg:
        with open(svg_path, "w", encoding="utf-8") as f:
            f.write(new_svg)
        version_tag = hashlib.sha1(new_svg.encode("utf-8")).hexdigest()[:8]
        header_block = f"""<!-- HEADER:START -->
<p align="center">
  <img src="./assets/header.svg?v={version_tag}" alt="Yohannes Mesfin — Recruiter Profile Banner" width="100%" />
</p>
<!-- HEADER:END -->"""
        readme_text = re.sub(
            r"<!-- HEADER:START -->.*?<!-- HEADER:END -->",
            header_block,
            readme_text,
            flags=re.DOTALL,
        )

    return readme_text


def build_featured_cards_html(project_repos):
    # Prioritize repos tagged with topic 'featured', then fill with top starred / recently pushed
    tagged = [r for r in project_repos if "featured" in [t.lower() for t in r.get("topics", [])]]
    others = [r for r in project_repos if r not in tagged]

    tagged_sorted = sorted(
        tagged,
        key=lambda r: (r.get("stargazers_count", 0), r.get("pushed_at", "")),
        reverse=True,
    )
    others_sorted = sorted(
        others,
        key=lambda r: (r.get("stargazers_count", 0), r.get("pushed_at", "")),
        reverse=True,
    )

    cards_data = (tagged_sorted + others_sorted)[:4]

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
            desc = html.escape(r.get("description") or "Production-ready repository built with modern engineering practices.")
            stars = r.get("stargazers_count", 0)
            star_str = f" &nbsp;⭐ <b>{stars}</b>" if stars > 0 else ""
            updated = format_date(r.get("pushed_at"))

            # Build tech tags from primary language + GitHub topics (excluding 'featured')
            tags = []
            if r.get("language"):
                tags.append(r["language"])
            for t in r.get("topics", []):
                if t.lower() != "featured" and t.lower() != (r.get("language") or "").lower():
                    tags.append(t)
            if not tags:
                tags = ["Code"]
            tags_html = " &nbsp; ".join(f"<code>{html.escape(t)}</code>" for t in tags[:4])

            homepage = r.get("homepage")
            live_link = f' &nbsp;•&nbsp; <a href="{html.escape(homepage)}">Live Demo ↗</a>' if homepage else ""

            cells.append(f"""    <td width="50%" valign="top">
      <h4>📦 <a href="{url}">{name}</a>{star_str}</h4>
      <p>{desc}</p>
      <p>{tags_html}</p>
      <sub>Updated: {updated}{live_link}</sub>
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
        f"https://api.github.com/users/{USERNAME}/events/public?per_page=30"
    )

    own_repos = [r for r in repos if not r.get("fork")]
    project_repos = [
        r for r in own_repos if r["name"].lower() != USERNAME.lower()
    ] or own_repos

    recent_repos = sorted(
        project_repos,
        key=lambda r: r.get("pushed_at", ""),
        reverse=True,
    )[:5]

    total_stars = sum(r.get("stargazers_count", 0) for r in own_repos)

    lang_counts = {}
    for r in own_repos:
        lang = r.get("language")
        if lang:
            lang_counts[lang] = lang_counts.get(lang, 0) + 1

    top_langs = (
        " • ".join(
            lang
            for lang, _ in sorted(
                lang_counts.items(), key=lambda x: x[1], reverse=True
            )[:4]
        )
        or "Python • Go • JavaScript • SQL"
    )

    repo_rows = []
    for r in recent_repos:
        name = r["name"]
        url = r["html_url"]
        desc = (r.get("description") or "Active repository").replace("|", "-")
        lang = r.get("language") or "Code"
        stars = r.get("stargazers_count", 0)
        badge = f" ⭐ `{stars}`" if stars > 0 else ""
        pushed = format_date(r.get("pushed_at"))
        repo_rows.append(
            f"| [**{name}**]({url}){badge} | {desc} | `{lang}` | {pushed} |"
        )

    if not repo_rows:
        repo_rows.append(
            "| *No public project repos yet* | Push a project to populate automatically | `-` | `-` |"
        )

    activity = []
    for ev in events:
        ev_type = ev.get("type")
        repo_full = ev["repo"]["name"]
        repo_short = repo_full.split("/")[-1]
        repo_url = f"https://github.com/{repo_full}"
        date_str = format_date(ev.get("created_at"))

        if ev_type == "PushEvent":
            commits = ev.get("payload", {}).get("commits", [])
            if commits:
                msg = commits[-1]["message"].splitlines()[0][:72]
                activity.append(
                    f"- 🔨 Pushed **`{msg}`** to [**{repo_short}**]({repo_url}) *({date_str})*"
                )
            else:
                activity.append(
                    f"- 🔨 Pushed updates to [**{repo_short}**]({repo_url}) *({date_str})*"
                )
        elif (
            ev_type == "CreateEvent"
            and ev.get("payload", {}).get("ref_type") == "repository"
        ):
            activity.append(
                f"- ✨ Created repository [**{repo_short}**]({repo_url}) *({date_str})*"
            )
        elif ev_type == "PullRequestEvent":
            action = ev.get("payload", {}).get("action", "updated")
            activity.append(
                f"- 🔀 {action.capitalize()} pull request in [**{repo_short}**]({repo_url}) *({date_str})*"
            )

        if len(activity) >= 5:
            break

    if not activity:
        activity.append("- 🚀 Ready for upcoming commits and open-source contributions!")

    synced_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    live_section = f"""<!-- LIVE_PROFILE:START -->
### 📊 Live Engineering Metrics
| Public Repositories | Total Stars | Followers | Primary Languages |
| :---: | :---: | :---: | :--- |
| `{user.get('public_repos', 0)}` | `{total_stars}` | `{user.get('followers', 0)}` | `{top_langs}` |

### 🚀 Recently Pushed Repositories
| Repository | Description | Stack | Updated |
| :--- | :--- | :---: | :---: |
{chr(10).join(repo_rows)}

### ⚡ Latest Commit & Push Activity
{chr(10).join(activity)}

<sub><i>Auto-synced via GitHub Actions • Last updated: {synced_at}</i></sub>
<!-- LIVE_PROFILE:END -->"""

    featured_section = build_featured_cards_html(project_repos)

    with open("README.md", "r", encoding="utf-8") as f:
        readme = f.read()

    readme = sync_header_svg(user, readme)
    readme = re.sub(
        r"<!-- FEATURED_PROJECTS:START -->.*?<!-- FEATURED_PROJECTS:END -->",
        featured_section,
        readme,
        flags=re.DOTALL,
    )
    readme = re.sub(
        r"<!-- LIVE_PROFILE:START -->.*?<!-- LIVE_PROFILE:END -->",
        live_section,
        readme,
        flags=re.DOTALL,
    )

    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme)


if __name__ == "__main__":
    main()