#!/usr/bin/env python3
"""Refresh the blog and NuGet lists in README.md (stdlib only)."""
import datetime as dt, json, os, re, sys, urllib.request
import xml.etree.ElementTree as ET

README = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "README.md")

def inject(marker, lines):
    a, b = f"<!-- {marker}:START -->", f"<!-- {marker}:END -->"
    with open(README, encoding="utf-8") as f: s = f.read()
    new = a + "\n" + "\n".join(lines) + "\n" + b
    s = re.sub(re.escape(a) + ".*?" + re.escape(b), lambda _m: new, s, flags=re.S)
    with open(README, "w", encoding="utf-8") as f: f.write(s)

def post_rows(items):
    yield "| Date | Post |"
    yield "|---|---|"
    for title, link, date in items:
        d = date.strftime("%d %b").lstrip("0").replace(" ", "%20")
        yield f"| ![{d}](https://img.shields.io/badge/{d}-ff0080?style=flat-square) | **[{title}]({link})** |"

def posts():
    with urllib.request.urlopen("https://owain.codes/rss", timeout=20) as r: root = ET.fromstring(r.read())
    items = [(it.findtext("title"), it.findtext("link"),
              dt.datetime.strptime(it.findtext("pubDate")[:16], "%a, %d %b %Y")) for it in list(root.iter("item"))[:5]]
    yield from post_rows(items)

def packages():
    u = "https://azuresearch-usnc.nuget.org/query?q=owner:scottishcoder&take=50"
    with urllib.request.urlopen(u, timeout=20) as r: data = json.load(r)["data"]
    yield "| | Package | Version | Downloads |"
    yield "|:-:|---|---|---|"
    medals = ["🥇", "🥈", "🥉"]
    for i, p in enumerate(sorted(data, key=lambda p: -p.get("totalDownloads", 0))):
        n = p["id"]
        yield (f"| {medals[i] if i < 3 else ''} | **[{n}](https://www.nuget.org/packages/{n})** "
               f"| ![v](https://img.shields.io/nuget/v/{n}?style=flat-square&label=&color=7928ca) "
               f"| ![dl](https://img.shields.io/nuget/dt/{n}?style=flat-square&label=&color=00b8b0) |")

if __name__ == "__main__":
    for marker, fn in (("BLOG-POST-LIST", posts), ("NUGET-LIST", packages)):
        try:
            lines = list(fn())
            if lines: inject(marker, lines)
        except Exception as e:
            print(f"{marker} failed, left unchanged: {e}", file=sys.stderr)
