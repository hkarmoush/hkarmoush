"""Refresh the open-source blocks in README.md.

- OSS-BADGES: merged-PR count badges per project.
- RECENT-PRS: table of the most recently merged PRs to tracked projects.
"""
import json
import re
import subprocess
import urllib.parse

USER = "hkarmoush"
README = "README.md"
RECENT_LIMIT = 8

# (label, simple-icons logo, repos counted under this badge)
PROJECTS = [
    ("Firefox iOS", "firefoxbrowser", ["mozilla-mobile/firefox-ios"]),
    ("dart-lang/tools", "dart", ["dart-lang/tools"]),
    ("Genkit", "firebase", ["genkit-ai/genkit", "genkit-ai/genkit-python"]),
    ("VoiceStudio", "huggingface", ["debpalash/VoiceStudio"]),
    ("Flutter", "flutter", ["flutter/flutter", "flutter/packages", "flutter/devtools"]),
    ("Sentry Dart", "sentry", ["getsentry/sentry-dart"]),
    ("CodeEdit", "swift", ["CodeEditApp/CodeEdit"]),
    ("IINA", "apple", ["iina/iina"]),
]
TRACKED = {repo for _, _, repos in PROJECTS for repo in repos}


def search(query, per_page=100):
    out = subprocess.check_output(
        ["gh", "api", "-X", "GET", "search/issues",
         "-f", f"q={query}", "-f", f"per_page={per_page}"],
        text=True,
    )
    return json.loads(out)


def repo_filter(repos):
    return " ".join(f"repo:{r}" for r in repos)


def badge(label, logo, repos, count):
    img = (
        "https://img.shields.io/badge/"
        f"{urllib.parse.quote(label.replace('-', '--'), safe='')}-"
        f"{count}%20merged-58A6FF?style=for-the-badge&logo={logo}&logoColor=white&labelColor=333333"
    )
    query = urllib.parse.quote(f"author:{USER} is:pr is:merged {repo_filter(repos)}", safe="")
    link = f"https://github.com/search?q={query}&type=pullrequests"
    return f'  <a href="{link}"><img src="{img}" alt="{label}: {count} merged" /></a>'


def badges_block():
    rows = []
    for label, logo, repos in PROJECTS:
        count = search(f"author:{USER} type:pr is:merged {repo_filter(repos)}", 1)["total_count"]
        if count:
            rows.append((count, badge(label, logo, repos, count)))
    rows.sort(key=lambda r: -r[0])
    return '<p align="center">\n' + "\n".join(r[1] for r in rows) + "\n</p>"


def recent_block():
    # Search sorts by update time, not merge time: fetch wide, re-sort by closed_at.
    items = search(f"author:{USER} type:pr is:merged -user:{USER}")["items"]
    items = [i for i in items if i["repository_url"].split("/repos/")[1] in TRACKED]
    items.sort(key=lambda i: i["closed_at"], reverse=True)
    lines = ["<table>", "  <tr><th>Project</th><th>Pull request</th><th>Merged</th></tr>"]
    for i in items[:RECENT_LIMIT]:
        repo = i["repository_url"].split("/repos/")[1]
        title = i["title"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        lines.append(
            f'  <tr><td><a href="https://github.com/{repo}">{repo}</a></td>'
            f'<td><a href="{i["html_url"]}">{title}</a></td>'
            f'<td>{i["closed_at"][:10]}</td></tr>'
        )
    lines.append("</table>")
    return "\n".join(lines)


def fill(text, name, block):
    start, end = f"<!-- {name}:START -->", f"<!-- {name}:END -->"
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    return pattern.sub(lambda _: f"{start}\n{block}\n{end}", text)


def main():
    with open(README, encoding="utf-8") as f:
        text = f.read()
    text = fill(text, "OSS-BADGES", badges_block())
    text = fill(text, "RECENT-PRS", recent_block())
    with open(README, "w", encoding="utf-8") as f:
        f.write(text)


if __name__ == "__main__":
    main()
