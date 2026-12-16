#!/usr/bin/env python3
"""Merge the individual SideStore sources into one apps.json.

Fetches each upstream source; if one fails, keeps that app's previous
entry from the existing merged apps.json so a transient failure does
not drop an app from the source.
"""
import json
import pathlib
import sys
import urllib.request

SOURCES = [
    "https://raw.githubusercontent.com/ggjff/weiguang/main/apps.json",
    "https://raw.githubusercontent.com/ggjff/zhijian/main/apps.json",
    "https://raw.githubusercontent.com/ggjff/zupu/main/apps.json",
    "https://raw.githubusercontent.com/ggjff/jianya/main/apps.json",
]

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "apps.json"


def fetch(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "sidestore-source-sync",
                      "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def main():
    previous = {}
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8"))
            for app in old.get("apps", []):
                previous[app.get("bundleIdentifier")] = app
        except Exception:
            pass

    apps = []
    seen = set()
    failures = []
    for url in SOURCES:
        try:
            data = fetch(url)
            entries = data.get("apps") or []
            if not entries:
                raise ValueError("no apps in source")
        except Exception as exc:
            failures.append(f"{url}: {exc}")
            entries = []
            repo = url.split("/")[4]
            for app in previous.values():
                blob = json.dumps(app)
                if f"/{repo}/" in blob and app.get("bundleIdentifier") not in seen:
                    entries.append(app)
        for app in entries:
            bid = app.get("bundleIdentifier")
            if bid and bid not in seen:
                seen.add(bid)
                apps.append(app)

    if not apps:
        print("no apps collected, keeping existing apps.json", file=sys.stderr)
        return 1

    merged = {
        "name": "叶子🍃",
        "identifier": "com.ggjff.yezi.source",
        "subtitle": "微光 / 知简 / 足扑 / 简雅",
        "description": "叶子🍃自写应用的 SideStore 源，每次发布新版自动同步。",
        "iconURL": "https://raw.githubusercontent.com/ggjff/zhijian/main/Resources/Assets.xcassets/AppIcon.appiconset/icon-1024.png",
        "website": "https://github.com/ggjff/yezi-source",
        "sourceURL": "https://raw.githubusercontent.com/ggjff/yezi-source/main/apps.json",
        "apps": apps,
        "news": [],
    }
    OUT.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    for app in apps:
        ver = app.get("version") or (
            (app.get("versions") or [{}])[0].get("version"))
        print(app.get("name"), ver)
    for failure in failures:
        print("WARN", failure, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
