"""Writes how often MitPlan was downloaded into pluginmaster.json, because Dalamud shows only what is in there."""
import json
import os
import re
import urllib.request

NAME = "MitPlan"
# MitPlan was released here until it got a repository of its own. Those downloads count too.
PLACES = [("Shinoyami/MitPlan", ""), ("Shinoyami/DalamudPlugins", "MitPlan-")]


def releases(repo):
    page = 1
    while True:
        request = urllib.request.Request(f"https://api.github.com/repos/{repo}/releases?per_page=100&page={page}",
                                         headers={"Accept": "application/vnd.github+json", "User-Agent": "plugin-downloads"})
        if token := os.environ.get("GITHUB_TOKEN"):
            request.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(request, timeout=30) as answer:
            found = json.load(answer)
        yield from found
        if len(found) < 100:
            return
        page += 1


def count():
    return sum(file["download_count"] for repo, start in PLACES for release in releases(repo) if release["tag_name"].startswith(start) for file in release["assets"])


def put(text, downloads):
    """Changes only the number, so that the rest of the file stays as it is. It never goes down, as when a release is deleted."""
    plugin = next(x for x in json.loads(text) if x["InternalName"] == NAME)
    if downloads <= plugin.get("DownloadCount", 0):
        return text
    start = re.search(rf'"InternalName"\s*:\s*"{NAME}"', text).end()
    if "DownloadCount" in plugin:
        new = text[:start] + re.sub(r'("DownloadCount"\s*:\s*)\d+', rf"\g<1>{downloads}", text[start:], count=1)
    else:
        indent = re.search(r"[^\n]*$", text[:start])[0].split('"')[0]
        end = "\r\n" if "\r\n" in text else "\n"
        new = f'{text[:start]},{end}{indent}"DownloadCount": {downloads}{text[start:]}'
    assert next(x for x in json.loads(new) if x["InternalName"] == NAME) == {**plugin, "DownloadCount": downloads}
    return new


if __name__ == "__main__":
    with open("pluginmaster.json", encoding="utf-8", newline="") as file:
        old = file.read()
    new = put(old, count())
    if new != old:
        with open("pluginmaster.json", "w", encoding="utf-8", newline="") as file:
            file.write(new)
