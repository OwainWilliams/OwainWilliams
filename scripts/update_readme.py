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

def posts():
    with urllib.request.urlopen("https://owain.codes/rss", timeout=20) as r: root = ET.fromstring(r.read())
    for it in list(root.iter("item"))[:5]:
        d = dt.datetime.strptime(it.findtext("pubDate")[:16], "%a, %d %b %Y").strftime("%d %b %Y")
        yield f"- [{it.findtext('title')}]({it.findtext('link')}) · {d}"

def packages():
    u = "https://azuresearch-usnc.nuget.org/query?q=owner:scottishcoder&take=50"
    with urllib.request.urlopen(u, timeout=20) as r: data = json.load(r)["data"]
    for p in sorted(data, key=lambda p: -p.get("totalDownloads", 0)):
        yield f"- [{p['id']}](https://www.nuget.org/packages/{p['id']}) · v{p.get('version', '?')} · ⬇ {p.get('totalDownloads', 0):,}"

for marker, fn in (("BLOG-POST-LIST", posts), ("NUGET-LIST", packages)):
    try:
        lines = list(fn())
        if lines: inject(marker, lines)
    except Exception as e:
        print(f"{marker} failed, left unchanged: {e}", file=sys.stderr)
