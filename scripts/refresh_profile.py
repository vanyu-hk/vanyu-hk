"""Refresh this profile's display of explicitly selected public GitHub projects."""
from datetime import datetime
import json
from pathlib import Path
import re
from urllib.parse import quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError

PROJECTS = [
    ("Blog", "vanyu-hk/vanyu-hk.github.io"),
    ("Vanyu Skill", "vanyu-hk/vanyu-skill"),
    ("Subscription Converter", "vanyu-hk/subscription-converter"),
]
START = "<!-- project-updates:start -->"
END = "<!-- project-updates:end -->"

def api(path):
    request = Request("https://api.github.com/" + path, headers={"Accept":"application/vnd.github+json","User-Agent":"vanyu-profile"})
    with urlopen(request, timeout=15) as response:
        return json.load(response)

def render(fetch=api):
    rows = []
    for label, name in PROJECTS:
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
        rows.append((date, f"| [{label}](https://github.com/{name}) | [{date}](https://github.com/{name}/commit/{sha}) | {int(meta['stargazers_count'])} | {int(meta['forks_count'])} |"))
    return "\n".join(["| Project | Last commit (UTC) | Stars | Forks |","| --- | --- | ---: | ---: |", *[r[1] for r in sorted(rows, key=lambda r:r[0], reverse=True)]])

def update(text, data):
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        raise ValueError("Expected exactly one ordered pair of update markers")
    before, tail = text.split(START, 1)
    _, after = tail.split(END, 1)
    return before + START + "\n" + data + "\n" + END + after

if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "README.md"
    old = path.read_text(encoding="utf-8")
    new = update(old, render())
    if new != old:
        path.write_text(new, encoding="utf-8")
        print("Public repository data updated.")
    else:
        print("No public data changes.")
