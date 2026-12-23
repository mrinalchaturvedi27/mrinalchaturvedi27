#!/usr/bin/env python3
"""Render the commit-grid profile SVGs in assets/ from public GitHub data.

Usage: GITHUB_TOKEN=... python3 scripts/build_readme.py
"""
import datetime as dt
import hashlib
import json
import math
import os
import textwrap
import urllib.request
from html import escape
from pathlib import Path

LOGIN = "mrinalchaturvedi27"
NAME = "Mrinal Chaturvedi"
ROLE = "ML systems, compilers & GPU computing"
PLACE = "IIT Kanpur"
LINKS = {"github": "GitHub", "website": "Website", "x": "X"}

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
G = ["#132018", "#0e4429", "#006d32", "#26a641", "#39d353"]
BG, EDGE, FG, DIM = "#0a120c", "#1b2f21", "#f0fff4", "#8ba793"

# 5x7 glyphs; add letters here if NAME changes.
FONT = {
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "r": "00000 00000 10110 11001 10000 10000 10000",
    "i": "00100 00000 01100 00100 00100 00100 01110",
    "n": "00000 00000 10110 11001 10001 10001 10001",
    "a": "00000 00000 01110 00001 01111 10001 01111",
    "l": "01100 00100 00100 00100 00100 00100 01110",
    "h": "10000 10000 10110 11001 10001 10001 10001",
    "t": "01000 01000 11100 01000 01000 01001 00110",
    "u": "00000 00000 10001 10001 10001 10011 01101",
    "v": "00000 00000 10001 10001 10001 01010 00100",
    "e": "00000 00000 01110 10001 11111 10000 01110",
    "d": "00001 00001 01101 10011 10001 10001 01111",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}

QUERY = """query($login:String!){user(login:$login){
  bio company
  pinnedItems(first:6,types:REPOSITORY){nodes{...on Repository{
    name description stargazerCount primaryLanguage{name color}}}}
  repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{
    languages(first:20){edges{size node{name}}}}}
  contributionsCollection{
    totalCommitContributions totalPullRequestContributions totalIssueContributions
    contributionCalendar{totalContributions weeks{contributionDays{
      date weekday contributionCount contributionLevel}}}}}}"""
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-readme"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]


def sq(x, y, s, fill, extra=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{s:g}" height="{s:g}" rx="{s * .18:.1f}" fill="{fill}"{extra}/>'


def pop(i):
    """Staggered fade-in, i in tenths of a second."""
    return f' class="p" style="animation-delay:{i / 10:.1f}s"'


def text(x, y, s, size=20, fill=FG, bold=False, anchor="start"):
    w = ' font-weight="700"' if bold else ""
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{w}>{escape(str(s))}</text>'


def heading(title, sub, x=40, y=50):
    icon = "".join(sq(x + c * 11, y - 15 + r * 11, 9, G[[2, 3, 4, 1, 2, 4][r * 3 + c]]) for r in range(2) for c in range(3))
    return icon + (f'<text x="{x + 44}" y="{y}" font-size="24" font-weight="700" fill="{FG}">{escape(title)}'
                   f'<tspan dx="12" font-size="18" font-weight="400" fill="{DIM}">{escape(sub)}</tspan></text>')


def save(name, w, h, label, body):
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        f'aria-label="{escape(label, quote=True)}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,\'DejaVu Sans Mono\',monospace">'
        "<style>.p{animation:p .5s ease-out both}@keyframes p{from{opacity:0}to{opacity:1}}"
        "@media(prefers-reduced-motion:reduce){.p{animation:none}}</style>"
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="20" fill="{BG}" stroke="{EDGE}" stroke-width="2"/>'
        f"{body}</svg>\n")


def header():
    grid = json.loads((Path(__file__).parent / "avatar_grid.json").read_text())
    b = [sq(34 + x * 12.6, 34 + y * 12.6, 11, G[int(v)]) for y, row in enumerate(grid) for x, v in enumerate(row)]
    b.append(text(430, 62, f"~/{LOGIN} $ whoami", 18, DIM))
    pitch = min(9.4, 810 / (len(NAME) * 6))
    ox, oy = 430, 88
    for col in range(len(NAME) * 6 - 1):
        ch, cx = NAME[col // 6], col % 6
        for r, bits in enumerate(FONT[ch].split()):
            on = cx < 5 and bits[cx] == "1"
            fill = G[4 if (col * 7 + r * 5) % 4 else 3] if on else G[0]
            b.append(sq(ox + col * pitch, oy + r * pitch, pitch - 1.3, fill, pop(col // 6) if on else ""))
    b.append(text(1238, 178, "More", 14, DIM, anchor="end"))
    b += [sq(1106 + i * 17, 166, 13, c) for i, c in enumerate(G)]
    b.append(text(1096, 178, "Less", 14, DIM, anchor="end"))
    b.append(text(430, 246, ROLE, 32, bold=True))
    b.append(f'<path d="M441 297c-6-8-9-12-9-17a9 9 0 0 1 18 0c0 5-3 9-9 17z" fill="none" stroke="{G[3]}" stroke-width="2"/>'
             f'<circle cx="441" cy="280" r="3" fill="{G[3]}"/>')
    b.append(text(462, 290, PLACE, 22, DIM))
    b.append(text(430, 332, f"@{LOGIN}", 20, G[3]))
    save("header", 1280, 420, f"{NAME}: {ROLE}. {PLACE}", "".join(b))


def about(user, langs, total):
    rows = [(user["bio"] or ROLE, "now"),
            ("Writing " + ", ".join(n for n, _ in langs[:3]), str(dt.date.today().year)),
            ("Building at " + user["company"] if user["company"] else ROLE, "base"),
            (f"{total:,} contributions in the last year", "last 12 months")]
    b = [heading("About", "git log --graph"),
         f'<rect x="26" y="76" width="1228" height="276" rx="10" fill="none" stroke="{EDGE}" stroke-width="2"/>',
         text(50, 116, "$ git log --graph --oneline --decorate", 18, DIM),
         f'<path d="M64 164V326" stroke="{G[3]}" stroke-width="3"/>']
    for i, (msg, when) in enumerate(rows):
        y = 172 + i * 52
        b.append(sq(55, y - 15, 18, G[4 if i == 0 else 3]))
        head = f'<tspan fill="{G[4]}" font-weight="700">(HEAD -&gt; main) </tspan>' if i == 0 else ""
        b.append(f'<text x="94" y="{y}" font-size="20" fill="{FG}"><tspan fill="{G[3]}">{hashlib.sha1(msg.encode()).hexdigest()[:7]} </tspan>'
                 f"{head}{escape(msg)}</text>")
        b.append(text(1230, y, when, 18, DIM, anchor="end"))
    save("about", 1280, 376, "About: " + "; ".join(m for m, _ in rows), "".join(b))


def stats(c):
    items = [("Commits", c["totalCommitContributions"]), ("PRs", c["totalPullRequestContributions"]),
             ("Issues", c["totalIssueContributions"])]
    peak = max(max(n for _, n in items), 1)
    b = [heading("Stats", "last 12 months", 30)]
    for i, (label, n) in enumerate(items):
        x = 80 + i * 180
        h = math.ceil(9 * math.log1p(n) / math.log1p(peak)) if n else 0
        for r in range(h):
            b += [sq(x + k * 22, 294 - r * 22, 19, G[1 + min(3, r * 4 // 9)], pop(r)) for k in range(3)]
        b.append(text(x + 32, 306 - h * 22, f"{n:,}", 20, bold=True, anchor="middle"))
        b.append(text(x + 32, 350, label, 18, DIM, anchor="middle"))
    b += [sq(26 + i * 10, 320, 7, G[0]) for i in range(58)]
    b.append(text(600, 380, "log scale", 14, DIM, anchor="end"))
    save("stats", 630, 400, "Last 12 months: " + ", ".join(f"{n} {l}" for l, n in items), "".join(b))


def languages(langs):
    top = langs[:5]
    whole = sum(n for _, n in top) or 1
    # Largest remainder, so the squares always add up to 100.
    exact = [n * 100 / whole for _, n in top]
    pct = [int(e) for e in exact]
    for i in sorted(range(len(top)), key=lambda i: pct[i] - exact[i])[:100 - sum(pct)]:
        pct[i] += 1
    colors = [G[4], G[3], G[2], G[1], DIM]
    cells = [colors[i] for i, p in enumerate(pct) for _ in range(p)]
    b = [heading("Languages", "by code size", 30)]
    b += [sq(34 + i % 10 * 25, 84 + i // 10 * 25, 21, c, pop(i // 10)) for i, c in enumerate(cells)]
    for i, ((name, _), p) in enumerate(zip(top, pct)):
        y = 110 + i * 41
        name = {"Jupyter Notebook": "Jupyter"}.get(name, name)
        b += [sq(316, y - 15, 18, colors[i]), text(346, y, name, 19), text(596, y, f"{p}%", 19, bold=True, anchor="end")]
    b.append(text(34, 366, "1 square = 1%", 15, DIM))
    save("languages", 630, 400, "Languages: " + ", ".join(f"{n} {p}%" for (n, _), p in zip(top, pct)), "".join(b))


def streaks(days):
    """Return (current, longest) as lists of ISO dates."""
    runs, run = [], []
    for d in days:
        if d["contributionCount"]:
            run.append(d["date"])
        elif run:
            runs.append(run)
            run = []
    # A day with no commits yet does not break the current streak.
    current = run or (runs[-1] if runs and runs[-1][-1] == days[-2]["date"] else [])
    return current, max(runs + [run], key=len)


def span(dates):
    if not dates:
        return "no active streak"
    a, z = (dt.date.fromisoformat(d) for d in (dates[0], dates[-1]))
    f = lambda d: f"{d:%b} {d.day}"
    return f"{f(a)}, {a.year}" if a == z else f"{f(a)} - {f(z)}, {z.year}"


def contributions(cal):
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    current, longest = streaks(days)
    b = [heading("Contributions", "last 12 months")]
    x0, y0, p = 96, 112, 15.1
    last_x, prev = -99, None
    for i, w in enumerate(weeks):
        x = x0 + i * p
        month = w["contributionDays"][0]["date"][:7]
        if month != prev and x - last_x > 42:
            b.append(text(x, 100, dt.date.fromisoformat(month + "-01").strftime("%b"), 14, DIM))
            last_x = x
        prev = month
        for d in w["contributionDays"]:
            mark = f' stroke="{FG}" stroke-width="1.5"' if d["date"] in longest else ""
            b.append(sq(x, y0 + d["weekday"] * p, 12.4, G[LEVELS.index(d["contributionLevel"])], mark + pop(i // 4)))
    b += [text(86, y0 + r * p + 11, n, 14, DIM, anchor="end") for r, n in ((1, "Mon"), (3, "Wed"), (5, "Fri"))]
    b += [sq(96, 236, 13, G[3], f' stroke="{FG}" stroke-width="1.5"'), text(118, 248, "longest streak", 14, DIM)]
    b += [text(764, 248, "Less", 14, DIM, anchor="end"), text(860, 248, "More", 14, DIM)]
    b += [sq(772 + i * 17, 236, 13, c) for i, c in enumerate(G)]
    total = cal["totalContributions"]
    b.append(text(96, 290, f"{total:,} contributions in the last year", 18))
    b += [sq(928, 82 + i * 11, 6, G[0]) for i in range(21)]
    unit = lambda n: f"{n} day" + ("" if n == 1 else "s")
    start = dt.date.fromisoformat(days[0]["date"])
    for i, (label, value, note, color) in enumerate((
            ("Total contributions", f"{total:,}", f"{start:%b} {start.day}, {start.year} - Present", FG),
            ("Current streak", unit(len(current)), span(current), FG),
            ("Longest streak", unit(len(longest)), span(longest), G[3]))):
        y = 92 + i * 80
        b += [text(960, y, label, 16, DIM), text(960, y + 28, value, 28, color, True), text(960, y + 48, note, 14, DIM)]
    save("contributions", 1280, 330, f"{total} contributions in the last year. Current streak {unit(len(current))}, "
         f"longest {unit(len(longest))}", "".join(b))


def projects(repos):
    bar = "".join(sq(796 + i * 17, 42, 13, G[min(4, i * 5 // 26)]) for i in range(26))
    save("projects", 1280, 100, "Projects", heading("Projects", "click a card to open it", y=58) + bar)
    for r in repos:
        name = r["name"]
        size = min(26, int(480 / (len(name) * .61)))
        b = [f'<path d="M34 32h18v28H38a4 4 0 0 0-4 4zM34 64V32" fill="none" stroke="{G[3]}" stroke-width="2.5"/>',
             text(70, 52, name, size, bold=True), text(70, 78, textwrap.shorten(f"{LOGIN}/{name}", 54, placeholder="..."), 15, DIM)]
        b += [sq(566 + c * 13, 26 + q * 13, 11, G[min(4, 1 + q + c)]) for q in range(3) for c in range(3)]
        lines = textwrap.wrap(r["description"] or "No description yet.", 52)
        if len(lines) > 2:
            lines = [lines[0], textwrap.shorten(" ".join(lines[1:]), 52, placeholder="...")]
        b += [text(30, 118 + i * 26, l, 18) for i, l in enumerate(lines)]
        lang = r["primaryLanguage"]
        if lang:
            b += [sq(30, 170, 14, lang["color"] or DIM), text(52, 183, lang["name"], 16, DIM)]
        b.append(text(600, 183, f"★ {r['stargazerCount']}", 16, DIM, anchor="end"))
        save(f"project-{name.lower()}", 630, 210, f"{name}: {r['description'] or ''}", "".join(b))


def links():
    arrow = [(2, 0), (3, 0), (4, 0), (3, 1), (4, 1), (2, 2), (4, 2), (1, 3), (0, 4)]
    for slug, title in LINKS.items():
        b = [sq(36 + i % 2 * 26, 34 + i // 2 * 26, 22, G[[2, 3, 3, 4][i]]) for i in range(4)]
        b.append(text(108, 70, title, 32, bold=True))
        b += [sq(330 + x * 10, 35 + y * 10, 8, G[3]) for x, y in arrow]
        save(f"link-{slug}", 410, 118, title, "".join(b))


def readme(repos):
    user = f"https://github.com/{LOGIN}"
    img = lambda n, alt, w: f'<img src="./assets/{n}.svg" alt="{escape(alt, quote=True)}" width="{w}">'
    urls = {"github": user, "website": f"https://{LOGIN}.github.io/MY-PORTFOLIO/", "x": "https://x.com/moon_chat7"}
    cards = "\n".join(f'  <a href="{user}/{r["name"]}">{img("project-" + r["name"].lower(), r["name"], "49%")}</a>' for r in repos)
    socials = "\n".join(f'  <a href="{urls[s]}">{img("link-" + s, t, "32%")}</a>' for s, t in LINKS.items())
    (ROOT / "README.md").write_text(f"""<!-- Generated by scripts/build_readme.py; edit that file, not this one. -->
<p align="center">
  {img("header", f"{NAME}, {ROLE}", "100%")}
  {img("about", "About me", "100%")}
  {img("stats", "GitHub stats", "49%")}
  {img("languages", "Languages", "49%")}
  {img("contributions", "Contribution calendar and streaks", "100%")}
  {img("projects", "Projects", "100%")}
</p>
<p align="center">
{cards}
</p>
<p align="center">
{socials}
</p>
""")


def main():
    user = fetch()
    sizes = {}
    for repo in user["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    langs = sorted(sizes.items(), key=lambda kv: -kv[1])
    c = user["contributionsCollection"]
    repos = [r for r in user["pinnedItems"]["nodes"] if r]
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("project-*.svg"):
        old.unlink()
    header()
    about(user, langs, c["contributionCalendar"]["totalContributions"])
    stats(c)
    languages(langs)
    contributions(c["contributionCalendar"])
    projects(repos)
    links()
    readme(repos)


if __name__ == "__main__":
    main()
