#!/usr/bin/env python3
"""Refresh the activity, blog and NuGet lists in README.md (stdlib only)."""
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
    yield "|:-:|---|"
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

EMOJI = {"PullRequestEvent": "🔀", "IssuesEvent": "🐛", "ReleaseEvent": "🚀", "CreateEvent": "✨", "PushEvent": "⬆️"}

def describe(e):
    """One short markdown line for an event, or None to skip it."""
    t, repo, pl = e["type"], e["repo"]["name"], e["payload"]
    link = f"**[{repo.split('/')[-1]}](https://github.com/{repo})**"
    if t == "PullRequestEvent":
        pr = pl["pull_request"]
        if pl["action"] == "opened": verb = "Opened PR"
        elif pl["action"] == "closed" and pr.get("merged"): verb = "Merged PR"
        else: return None
        return t, repo, f"{verb} [{pr['title']}]({pr['html_url']}) in {link}"
    if t == "IssuesEvent" and pl["action"] == "opened":
        i = pl["issue"]; return t, repo, f"Opened issue [{i['title']}]({i['html_url']}) in {link}"
    if t == "ReleaseEvent" and pl["action"] == "published":
        r = pl["release"]; return t, repo, f"Released [{r.get('name') or r['tag_name']}]({r['html_url']}) in {link}"
    if t == "CreateEvent" and pl["ref_type"] == "repository":
        return t, repo, f"Created {link}"
    if t == "PushEvent":
        return t, repo, f"Pushed to {link}"
    return None

def activity():
    req = urllib.request.Request("https://api.github.com/users/OwainWilliams/events/public?per_page=100",
                                 headers={"User-Agent": "readme-updater"})
    if os.environ.get("GITHUB_TOKEN"): req.add_header("Authorization", f"Bearer {os.environ['GITHUB_TOKEN']}")
    with urllib.request.urlopen(req, timeout=20) as r: events = json.load(r)
    yield from activity_rows(events)

def activity_rows(events, limit=6):
    seen, out = set(), []
    for e in events:
        d = describe(e)
        if not d or d[:2] in seen: continue      # one line per (kind, repo)
        seen.add(d[:2])
        day = dt.datetime.strptime(e["created_at"], "%Y-%m-%dT%H:%M:%SZ").strftime("%d %b")
        out.append(f"- {EMOJI[d[0]]} {d[2]} · {day}")
        if len(out) == limit: break
    yield from out

def wrapped_card():
    """Save the Wrapped card into the repo: GitHub's image proxy often fails to load it directly."""
    u = "https://git-wrapped.com/api/github/wrapped-card?username=OwainWilliams&theme=0"
    with urllib.request.urlopen(u, timeout=30) as r: data = r.read()
    if not data.startswith(b"\x89PNG"): raise ValueError("not a PNG")
    os.makedirs(os.path.join(os.path.dirname(README), "assets"), exist_ok=True)
    with open(os.path.join(os.path.dirname(README), "assets", "wrapped-card.png"), "wb") as f: f.write(data)

if __name__ == "__main__":
    try: wrapped_card()
    except Exception as e: print(f"wrapped card failed, left unchanged: {e}", file=sys.stderr)
    for marker, fn in (("ACTIVITY-LIST", activity), ("BLOG-POST-LIST", posts), ("NUGET-LIST", packages)):
        try:
            lines = list(fn())
            if lines: inject(marker, lines)
        except Exception as e:
            print(f"{marker} failed, left unchanged: {e}", file=sys.stderr)
