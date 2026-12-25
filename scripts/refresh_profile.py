"""Refresh this profile's display of explicitly selected public GitHub projects."""
from datetime import datetime
import json
from pathlib import Path
import re
from urllib.parse import quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError

PROJECTS = [
    ("Blog", "博客", "vanyu-hk/vanyu-hk.github.io"),
    ("Vanyu Skill", "Vanyu Skill", "vanyu-hk/vanyu-skill"),
    ("Subscription Converter", "订阅转换工具", "vanyu-hk/subscription-converter"),
]
START = "<!-- project-updates:start -->"
END = "<!-- project-updates:end -->"
EN_START = "<!-- english-updates:start -->"
EN_END = "<!-- english-updates:end -->"

def api(path):
    request = Request("https://api.github.com/" + path, headers={"Accept":"application/vnd.github+json","User-Agent":"vanyu-profile"})
    with urlopen(request, timeout=15) as response:
        return json.load(response)

def collect(fetch=api):
    rows = []
    for en, zh, name in PROJECTS:
        try:
            meta = fetch("repos/" + name)
        except HTTPError as exc:
            if exc.code == 404:
                continue  # do not publish a row for an inaccessible repository
            raise
        if meta.get("private") is not False or meta.get("full_name") != name:
            continue
        branch = quote(meta["default_branch"], safe="")
        head = fetch("repos/" + name + "/commits/" + branch)
        sha = head["sha"]
        if not re.fullmatch(r"[0-9a-f]{40,64}", sha):
            raise ValueError("Unexpected commit identifier")
        date = datetime.fromisoformat(head["commit"]["committer"]["date"].replace("Z","+00:00")).date().isoformat()
        rows.append((date, en, zh, name, sha, int(meta["stargazers_count"]), int(meta["forks_count"])))
    return sorted(rows, key=lambda r:r[0], reverse=True)

def render_rows(rows, language):
    headers = {"en": "| Project | Last commit (UTC) | Stars | Forks |",
               "zh": "| 项目 | 最新提交（UTC） | 星标 | Fork 数 |"}
    lines = [headers[language], "| --- | --- | ---: | ---: |"]
    for date, en, zh, name, sha, stars, forks in rows:
        label = zh if language == "zh" else en
        lines.append(f"| [{label}](https://github.com/{name}) | [{date}](https://github.com/{name}/commit/{sha}) | {stars} | {forks} |")
    return "\n".join(lines)

def render(fetch=api, language="en"):
    return render_rows(collect(fetch), language)


def update(text, data, start=START, end=END):
    if text.count(start) != 1 or text.count(end) != 1 or text.index(start) > text.index(end):
        raise ValueError("Expected exactly one ordered pair of update markers")
    before, tail = text.split(start, 1)
    _, after = tail.split(end, 1)
    return before + start + "\n" + data + "\n" + end + after

def update_profile(text, rows):
    """Refresh both languages on the same profile page."""
    return update(update(text, render_rows(rows, "zh")),
                  render_rows(rows, "en"), EN_START, EN_END)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    rows = collect()
    changed = False
    # Validate both sections before writing either file.
    edits = []
    for filename, language in [("README.md", "zh"), ("README.en.md", "en")]:
        path = root / filename
        old = path.read_text(encoding="utf-8")
        new = update_profile(old, rows) if language == "zh" else update(old, render_rows(rows, language))
        if new != old:
            edits.append((path, new))
    for path, new in edits:
        path.write_text(new, encoding="utf-8")
        changed = True
    print("Public repository data updated." if changed else "No public data changes.")
