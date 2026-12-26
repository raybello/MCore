"""Compare the last source change with the commit recorded by Plane sync."""
import os
import re
import subprocess
import urllib.error
import urllib.request
import json


def status(source, pid, cfg):
    if not pid:
        return "Missing page ID"
    key = os.getenv("PLANE_API_KEY")
    if not key:
        return "Unchecked (offline)"
    url = f"https://plane.raybello.com/api/v1/workspaces/voltpak/projects/{cfg['project']}/pages/{pid}/"
    request = urllib.request.Request(url, headers={"X-API-Key": key, "User-Agent": "pm-client/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            html = json.load(response).get("description_html") or ""
    except urllib.error.HTTPError as error:
        return "Missing page" if error.code == 404 else "Plane unavailable"
    except (OSError, ValueError):
        return "Plane unavailable"
    stamp = re.search(r'Built from(?:\s|</?em>)*<a [^>]*?/commit/([0-9a-f]{7,40})["/]', html)
    if not stamp:
        return "Missing build stamp"
    built = stamp[1]
    latest = subprocess.check_output(["git", "log", "-1", "--format=%H", "--", source], text=True).strip()
    code = subprocess.run(["git", "merge-base", "--is-ancestor", latest, built], stderr=subprocess.DEVNULL).returncode
    label = {0: "Current", 1: "Stale"}.get(code, "Unknown commit")
    return f"{label} · source {latest[:8]} · Plane {built[:8]}"
