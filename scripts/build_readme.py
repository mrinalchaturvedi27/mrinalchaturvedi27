#!/usr/bin/env python3
"""Render the commit-grid profile SVGs in assets/ from public GitHub data.

Usage: GITHUB_TOKEN=... python3 scripts/build_readme.py
"""
import base64
import datetime as dt
import json
import math
import os
import random
import re
import textwrap
import urllib.request
from html import escape
from pathlib import Path

LOGIN = "mrinalchaturvedi27"
NAME = "Mrinal Chaturvedi"
ROLE = "Model optimization, inference & Kubernetes"
EXPLORING = [
    "GPU scheduling on Kubernetes",
    "Small language models for SaaS: lower cost, lower latency",
]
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

QUERY = """query($login:String!,$merged:String!,$reviewed:String!,$after:String){
  merged:search(type:ISSUE,first:100,after:$after,query:$merged){issueCount pageInfo{hasNextPage endCursor} nodes{...on PullRequest{
    title mergedAt repository{name nameWithOwner stargazerCount owner{login avatarUrl(size:112)}}}}}
  reviewed:search(type:ISSUE,first:1,query:$reviewed){issueCount}
  user(login:$login){
  avatarUrl(size:264)
  pinnedItems(first:6,types:REPOSITORY){nodes{...on Repository{
    name description stargazerCount primaryLanguage{name color}}}}
  repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount nodes{name pushedAt
    }}
  contributionsCollection{
    totalCommitContributions totalPullRequestContributions totalIssueContributions
    contributionCalendar{totalContributions weeks{contributionDays{
      date weekday contributionCount contributionLevel}}}}}}"""
MERGED = f"author:{LOGIN} is:pr is:merged is:public -user:{LOGIN} sort:updated-desc"
REVIEWED = f"reviewed-by:{LOGIN} is:pr is:public -author:{LOGIN}"
# Skill map: area -> projects. Upstream repos show their live merged PR count, anything else is my own project.
AREAS = {
    "Kubernetes": ["krkn-ai", "agentcube"],
    "GPU computing": ["webgpu-blas", "wgpu-py"],
    "Compilers & runtimes": ["gkcc", "WasmEdge"],
    "ML & models": ["dipy", "mlpack", "fluxions", "Sign-Language-Benchmark"],
}
# "Currently building" card: repo -> one-liner. Order and dates come from the latest push.
BUILDING = {
    "chartQA": "Cited answers over clinical documents",
    "Ledgerline": "Real-estate documents to checked JSON",
    "gkcc": "Graph-based compiler for tensor ops",
    "invoice-decision-agent": "Approve, hold or reject invoice PDFs",
}
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]


def query(after=None):
    variables = {"login": LOGIN, "merged": MERGED, "reviewed": REVIEWED, "after": after}
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": variables}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-readme"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    return body["data"]


def fetch():
    data = query()
    merged = page = data["merged"]
    while page["pageInfo"]["hasNextPage"]:
        page = query(page["pageInfo"]["endCursor"])["merged"]
        merged["nodes"] += page["nodes"]
    if not merged["nodes"]:
        # Keep yesterday's cards rather than publish an empty section after a search hiccup.
        raise SystemExit("GitHub returned no merged pull requests; leaving the README unchanged")
    return data


def sq(x, y, s, fill, extra=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{s:g}" height="{s:g}" rx="{s * .18:.1f}" fill="{fill}"{extra}/>'


LOOP = 12  # seconds between replays of the looping cards
CSS = f"""
.p{{animation:p .5s ease-out both}}
.l{{animation:l {LOOP}s ease-out infinite both}}
.g{{animation:g {LOOP}s ease-out infinite both;transform-box:fill-box;transform-origin:center}}
.d{{animation:d {LOOP}s ease-out infinite both;transform-box:fill-box;transform-origin:top}}
.w{{stroke-dasharray:1;animation:w .9s ease-out both}}
.n,.s,.c{{opacity:0}}
.c{{animation:c 3s linear both}}
.s{{animation:s 8s linear infinite both}}
.f1,.f2{{animation:f .24s steps(1) infinite}}.f2{{animation-delay:-.12s}}
@keyframes w{{from{{stroke-dashoffset:1}}}}
@keyframes c{{0%,to{{opacity:0}}12%,88%{{opacity:1}}}}
@keyframes p{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes l{{0%,96%,to{{opacity:0}}4%,92%{{opacity:1}}}}
@keyframes g{{0%,96%,to{{opacity:0;transform:scale(.2)}}4%,92%{{opacity:1;transform:scale(1)}}}}
@keyframes d{{0%{{opacity:1;transform:scaleY(0)}}13%,92%{{opacity:1;transform:scaleY(1)}}96%,to{{opacity:0;transform:scaleY(1)}}}}
@keyframes s{{0%,5%,to{{opacity:0}}2%{{opacity:1}}}}
@keyframes f{{0%{{opacity:1}}50%,to{{opacity:0}}}}
"""
STILL = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"


def anim(cls, delay):
    return f' class="{cls}" style="animation-delay:{delay:.2f}s"'


def group(cls, delay, *body):
    return f"<g{anim(cls, delay)}>{''.join(body)}</g>"


def text(x, y, s, size=20, fill=FG, bold=False, anchor="start"):
    w = ' font-weight="700"' if bold else ""
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{w}>{escape(str(s))}</text>'


def heading(title, sub, x=40, y=50):
    icon = "".join(sq(x + c * 11, y - 15 + r * 11, 9, G[[2, 3, 4, 1, 2, 4][r * 3 + c]]) for r in range(2) for c in range(3))
    return icon + (f'<text x="{x + 44}" y="{y}" font-size="24" font-weight="700" fill="{FG}">{escape(title)}'
                   f'<tspan dx="12" font-size="18" font-weight="400" fill="{DIM}">{escape(sub)}</tspan></text>')


def save(name, w, h, label, body, css=""):
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        f'aria-label="{escape(label, quote=True)}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,\'DejaVu Sans Mono\',monospace">'
        f"<style>{CSS}{css}{STILL}</style>"
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="20" fill="{BG}" stroke="{EDGE}" stroke-width="2"/>'
        f"{body}</svg>\n")


def header():
    grid = json.loads((Path(__file__).parent / "avatar_grid.json").read_text())
    # Portrait: commit squares build up from the centre, then dissolve into the illustration.
    photo = base64.b64encode((Path(__file__).parent / "portrait.jpg").read_bytes()).decode()
    rings = {}
    for y, row in enumerate(grid):
        for x, v in enumerate(row):
            rings.setdefault(int(math.hypot(x - 13.5, y - 13.5)), []).append(
                f'<rect x="{34 + x * 12.6:g}" y="{34 + y * 12.6:g}" width="12.8" height="12.8" fill="{BG}"/>'
                + sq(34 + x * 12.6, 34 + y * 12.6, 11, G[int(v)]))
    b = [f'<clipPath id="face"><rect x="34" y="34" width="352" height="352" rx="12"/></clipPath><g clip-path="url(#face)">',
         f'<image x="34" y="34" width="352" height="352" href="data:image/jpeg;base64,{photo}"{anim("p", 1.9)}/>']
    b += [group("c", .1 + r * .07, *cells) for r, cells in sorted(rings.items())]
    b.append("</g>")
    b.append(group("p", 0, text(430, 62, f"~/{LOGIN} $ whoami", 18, DIM)))
    # Name: noise spreads left to right, resolves letter by letter, then a glint sweeps over it.
    rng = random.Random(NAME)  # seeded, so daily rebuilds do not change the file
    pitch = min(9.4, 810 / (len(NAME) * 6))
    ox, oy = 430, 88
    css = ""
    for i, ch in enumerate(NAME):
        cells = [(ox + (i * 6 + c) * pitch, oy + r * pitch, bits[c:c + 1] == "1", c * 7 + r * 5)
                 for r, bits in enumerate(FONT[ch].split()) for c in range(6)]
        size = pitch - 1.3
        shown, solved = .3 + i * .09, 1.6 + i * .17
        a, z = shown / 6 * 100, solved / 6 * 100
        css += (f"@keyframes n{i}{{0%,{a:.1f}%{{opacity:0}}{a + .1:.1f}%,{z:.1f}%{{opacity:1}}{z + .1:.1f}%,to{{opacity:0}}}}"
                f".n{i}{{animation:n{i} 6s linear both}}")
        noise = "".join(f'<g class="f{k}">' + "".join(sq(x, y, size, rng.choice(G[1:])) for x, y, *_ in cells if rng.random() < .5)
                        + "</g>" for k in (1, 2))
        lit = [(x, y, q) for x, y, on, q in cells if on]
        b.append(group("p", shown, *(sq(x, y, size, G[0]) for x, y, *_ in cells)))
        b.append(f'<g class="n n{i}">{noise}</g>')
        b.append(f'<g class="p" style="animation-duration:.1s;animation-delay:{solved:.2f}s">'
                 + "".join(sq(x, y, size, G[4 if q % 4 else 3]) for x, y, q in lit) + "</g>")
        b.append(group("s", 5 + i * .06, *(sq(x, y, size, "#d9ffe2") for x, y, _ in lit)))
    b.append('<g class="p" style="animation-delay:1s">')
    b.append(text(1238, 178, "More", 14, DIM, anchor="end"))
    b += [sq(1106 + i * 17, 166, 13, c) for i, c in enumerate(G)]
    b.append(text(1096, 178, "Less", 14, DIM, anchor="end"))
    b.append(text(430, 246, ROLE, 32, bold=True))
    b.append(text(430, 284, "Currently exploring", 18, DIM))
    for i, topic in enumerate(EXPLORING):
        b += [sq(431, 301 + i * 30, 12, G[4 - i % 2]), text(454, 314 + i * 30, topic, 20)]
    b.append(text(430, 382, f"@{LOGIN}", 20, G[3]) + "</g>")
    save("header", 1280, 420, f"{NAME}: {ROLE}. Currently exploring: {'; '.join(EXPLORING)}", "".join(b), css)


def merged_counts(prs):
    counts = {}
    for pr in prs:
        counts[pr["repository"]["name"]] = counts.get(pr["repository"]["name"], 0) + 1
    return counts


def pr_label(n):
    return f"{n} merged PR" + ("" if n == 1 else "s")


def embed(url):
    """Download an image as a data URI, because GitHub blocks external images inside SVGs."""
    with urllib.request.urlopen(url, timeout=30) as r:
        return f"data:{r.headers.get_content_type()};base64,{base64.b64encode(r.read()).decode()}"


def logo(url, x, y, s):
    return (f'<clipPath id="logo"><rect x="{x}" y="{y}" width="{s}" height="{s}" rx="10"/></clipPath>'
            f'<image x="{x}" y="{y}" width="{s}" height="{s}" clip-path="url(#logo)" '
            f'href="{embed(url)}"/>'
            f'<rect x="{x}" y="{y}" width="{s}" height="{s}" rx="10" fill="none" stroke="{EDGE}" stroke-width="2"/>')


def upstream(prs, total):
    """Cards for merged pull requests in other people's projects; returns (slug, owner) pairs."""
    owners = {}
    for pr in prs:
        owners.setdefault(pr["repository"]["owner"]["login"], []).append(pr)
    top = lambda ps: max((p["repository"] for p in ps), key=lambda r: r["stargazerCount"])
    rank = lambda kv: -len(kv[1]) * math.log10(top(kv[1])["stargazerCount"] + 10)
    owners = sorted(owners.items(), key=rank)[:6]
    b = [heading("Merged upstream", "accepted by open-source maintainers", y=58),
         text(1238, 60, f"{total} merged PRs", 26, G[4], True, "end")]
    save("upstream", 1280, 100, f"{total} pull requests merged into other open-source projects", "".join(b))
    out = []
    for n, (owner, ps) in enumerate(owners):
        repo, t = top(ps), .6 + n * .25
        title = owner if len({p["repository"]["name"] for p in ps}) > 1 else repo["name"]
        k = repo["stargazerCount"]
        stars = f"{k / 1000:.1f}k" if k >= 1000 else str(k)
        latest = max(ps, key=lambda p: p["mergedAt"])["title"].strip()
        # Drop prefixes such as "feat(cli): " or "TST/DOC: ".
        latest = re.sub(r"^[A-Za-z/]+(\([^)]*\))?!?:\s*", "", latest) or latest
        note = "Latest: " + latest[0].upper() + latest[1:]
        b = [logo(repo["owner"]["avatarUrl"], 30, 26, 60), text(106, 50, title, 26, bold=True), text(600, 50, f"★ {stars}", 18, DIM, anchor="end"),
             text(106, 80, textwrap.shorten(note, 48, placeholder="..."), 17, DIM)]
        b += [sq(30 + i * 17, 107, 14, G[4 if i % 3 else 3], anim("g", t + i * .05)) for i in range(min(len(ps), 26))]
        b.append(text(600, 121, f"{len(ps)} merged", 18, G[4], True, "end"))
        slug = "upstream-" + owner.lower()
        save(slug, 630, 144, f"{title}: {len(ps)} merged pull requests. {note}", "".join(b))
        out.append((slug, owner, title))
    return out


def skill_map(prs, avatar):
    counts = merged_counts(prs)
    cx, cy, r = 640, 340, 66
    wire = lambda x1, y1, x2, y2, color, width, t: (
        f'<path pathLength="1" d="M{x1:g} {y1:g}C{(x1 + x2) / 2:g} {y1:g} {(x1 + x2) / 2:g} {y2:g} {x2:g} {y2:g}" '
        f'fill="none" stroke="{color}" stroke-width="{width}"{anim("w", t)}/>')
    wires, nodes = [], []
    for a, (area, names) in enumerate(AREAS.items()):
        side = 1 if a % 2 else -1
        hx, hy, t = cx + side * 170, (200, 478)[a // 2], .5 + a * .2
        wires.append(wire(cx, cy, hx, hy, G[3], 3, t))
        half = len(area) * 5.3 + 16
        nodes.append(group("p", t + .5, f'<rect x="{hx - half:g}" y="{hy - 20}" width="{half * 2:g}" height="40" rx="10" '
                           f'fill="{G[1]}" stroke="{G[3]}" stroke-width="2"/>', text(hx, hy + 6, area, 17, bold=True, anchor="middle")))
        for i, name in enumerate(names):
            n = counts.get(name, 0)
            x, y, u = cx + side * 325, hy + (i - (len(names) - 1) / 2) * (64 if len(names) > 2 else 92), t + .8 + i * .15
            wires.append(wire(hx + side * half, hy, x, y, G[3] if n else G[2], 2, u))
            # One bright square per merged PR; own projects are a darker 2x2 tile.
            shown = min(n, 25) or 4
            cols = math.ceil(math.sqrt(shown))
            rows = math.ceil(shown / cols)
            w, h = cols * 11 + 9, rows * 11 + 9
            cells = "".join(sq(x - w / 2 + 5.5 + k % cols * 11, y - h / 2 + 5.5 + k // cols * 11, 9, G[4 if n else 2]) for k in range(shown))
            lx, end = x + (40 if side > 0 else -48), "start" if side > 0 else "end"
            nodes.append(group("p", u + .6, f'<rect x="{x - w / 2:g}" y="{y - h / 2:g}" width="{w}" height="{h}" rx="6" fill="{BG}" '
                               f'stroke="{G[3] if n else G[2]}" stroke-width="2"/>', cells, text(lx, y - 1, name, 17, bold=True, anchor=end),
                               text(lx, y + 19, pr_label(n) if n else "my project", 14, G[4] if n else DIM, anchor=end)))
    face = (f'<clipPath id="me"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath><circle cx="{cx}" cy="{cy}" r="{r}" fill="{BG}"/>'
            f'<image x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" clip-path="url(#me)" href="{embed(avatar)}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{G[4]}" stroke-width="3"/>')
    legend = [sq(944, 36, 14, G[4]), text(966, 49, "merged upstream", 15, DIM), sq(1130, 36, 14, G[2]), text(1152, 49, "my project", 15, DIM)]
    save("map", 1280, 630, "Skill map. " + "; ".join(f"{a}: {', '.join(n)}" for a, n in AREAS.items()),
         "".join([heading("Skill map", "how my work connects"), *legend, *wires, *nodes, group("p", .1, face)]))


def stats(c, merged, reviewed, repos):
    items = [("Commits", c["totalCommitContributions"]), ("PRs", c["totalPullRequestContributions"]),
             ("Merged*", merged), ("Reviews*", reviewed), ("Repos", repos)]
    peak = max(max(n for _, n in items), 1)
    b = [heading("Stats", "activity: last 12 months", 30)]
    for i, (label, n) in enumerate(items):
        x = 50 + i * 117
        h = math.ceil(9 * math.log1p(n) / math.log1p(peak)) if n else 0
        for r in range(h):
            b += [sq(x + k * 22, 294 - r * 22, 19, G[1 + min(3, r * 4 // 9)], anim("g", .4 + i * .25 + r * .09)) for k in range(3)]
        b.append(group("l", .5 + i * .25 + h * .09, text(x + 32, 306 - h * 22, f"{n:,}", 20, bold=True, anchor="middle")))
        b.append(text(x + 32, 350, label, 18, DIM, anchor="middle"))
    b += [sq(26 + i * 10, 320, 7, G[0]) for i in range(58)]
    b.append(text(30, 380, "* all-time", 14, DIM))
    b.append(text(600, 380, "log scale", 14, DIM, anchor="end"))
    save("stats", 630, 400, "GitHub stats: " + ", ".join(f"{n} {l}" for l, n in items), "".join(b))


def building(repos):
    now = sorted((r for r in repos if r["name"] in BUILDING), key=lambda r: r["pushedAt"], reverse=True)[:4]
    b = [heading("Currently building", "by last push", 30)]
    for i, r in enumerate(now):
        y, t = 108 + i * 76, .8 + i * .35
        day = dt.date.fromisoformat(r["pushedAt"][:10])
        icon = [sq(32 + k % 2 * 15, y - 14 + k // 2 * 15, 13, G[[2, 3, 3, 4][k]], anim("g", t + k * .12)) for k in range(4)]
        b += icon + [group("l", t + .1, text(78, y, r["name"], 21, bold=True), text(600, y, f"{day:%b} {day.day}", 17, DIM, anchor="end")),
                     group("l", t + .3, text(78, y + 26, BUILDING[r["name"]], 17, DIM))]
    save("building", 630, 400, "Currently building: " + "; ".join(f"{r['name']}, {BUILDING[r['name']]}" for r in now), "".join(b))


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
    last_x, prev, outline = -99, None, []
    for i, w in enumerate(weeks):
        x = x0 + i * p
        month = w["contributionDays"][0]["date"][:7]
        if month != prev and x - last_x > 42:
            b.append(text(x, 100, dt.date.fromisoformat(month + "-01").strftime("%b"), 14, DIM))
            last_x = x
        prev = month
        b.append(f"<g{anim('p', .2 + i * .045)}>")
        for d in w["contributionDays"]:
            y = y0 + d["weekday"] * p
            b.append(sq(x, y, 12.4, G[LEVELS.index(d["contributionLevel"])]))
            if d["date"] in longest:
                outline.append(sq(x, y, 12.4, "none", f' stroke="{FG}" stroke-width="1.5"' + anim("p", 3 + len(outline) * .25)))
        b.append("</g>")
    b += outline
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
        b.append(group("p", 1 + i * .5, text(960, y, label, 16, DIM), text(960, y + 28, value, 28, color, True),
                       text(960, y + 48, note, 14, DIM)))
    save("contributions", 1280, 330, f"{total} contributions in the last year. Current streak {unit(len(current))}, "
         f"longest {unit(len(longest))}", "".join(b))


def projects(repos):
    bar = "".join(sq(796 + i * 17, 42, 13, G[min(4, i * 5 // 26)], anim("g", 1.2 + i * .05)) for i in range(26))
    save("projects", 1280, 100, "Projects", heading("Projects", "click a card to open it", y=58) + bar)
    for n, r in enumerate(repos):
        name, t = r["name"], 1.4 + n * .3
        size = min(26, int(480 / (len(name) * .61)))
        b = [f'<path d="M34 32h18v28H38a4 4 0 0 0-4 4zM34 64V32" fill="none" stroke="{G[3]}" stroke-width="2.5"/>',
             text(70, 52, name, size, bold=True), text(70, 78, textwrap.shorten(f"{LOGIN}/{name}", 54, placeholder="..."), 15, DIM)]
        b += [sq(566 + c * 13, 26 + q * 13, 11, G[min(4, 1 + q + c)], anim("g", t + (q + c) * .12)) for q in range(3) for c in range(3)]
        lines = textwrap.wrap(r["description"] or "No description yet.", 52)
        if len(lines) > 2:
            lines = [lines[0], textwrap.shorten(" ".join(lines[1:]), 52, placeholder="...")]
        b += [group("l", t + .3 + i * .2, text(30, 118 + i * 26, l, 18)) for i, l in enumerate(lines)]
        lang = r["primaryLanguage"]
        if lang:
            b += [sq(30, 170, 14, lang["color"] or DIM), text(52, 183, lang["name"], 16, DIM)]
        b.append(text(600, 183, f"★ {r['stargazerCount']}", 16, DIM, anchor="end"))
        save(f"project-{name.lower()}", 630, 210, f"{name}: {r['description'] or ''}", "".join(b))


def links():
    arrow = [(2, 0), (3, 0), (4, 0), (3, 1), (4, 1), (2, 2), (4, 2), (1, 3), (0, 4)]
    for slug, title in LINKS.items():
        b = [sq(36 + i % 2 * 26, 34 + i // 2 * 26, 22, G[[2, 3, 3, 4][i]], anim("p", .3 + i * .12)) for i in range(4)]
        b.append(group("p", .8, text(108, 70, title, 32, bold=True)))
        b += [sq(330 + x * 10, 35 + y * 10, 8, G[3], anim("p", 1 + (x + 4 - y) * .08)) for x, y in arrow]
        save(f"link-{slug}", 410, 118, title, "".join(b))


def readme(repos, ups):
    user = f"https://github.com/{LOGIN}"
    img = lambda n, alt, w: f'<img src="./assets/{n}.svg" alt="{escape(alt, quote=True)}" width="{w}">'
    urls = {"github": user, "website": f"https://{LOGIN}.github.io/MY-PORTFOLIO/", "x": "https://x.com/moon_chat7"}
    search = lambda o: (f"https://github.com/search?type=pullrequests&amp;q=author%3A{LOGIN}+is%3Apr+is%3Amerged"
                        + (f"+org%3A{o}" if o else f"+-user%3A{LOGIN}"))
    merged = "\n".join(f'  <a href="{search(o)}">{img(s, t + " merged pull requests", "49%")}</a>' for s, o, t in ups)
    cards = "\n".join(f'  <a href="{user}/{r["name"]}">{img("project-" + r["name"].lower(), r["name"], "49%")}</a>' for r in repos)
    socials = "\n".join(f'  <a href="{urls[s]}">{img("link-" + s, t, "32%")}</a>' for s, t in LINKS.items())
    (ROOT / "README.md").write_text(f"""<!-- Generated by scripts/build_readme.py; edit that file, not this one. -->
<p align="center">
  {img("header", f"{NAME}, {ROLE}", "100%")}
  {img("map", "Skill map: how my work connects", "100%")}
  <a href="{search("")}">{img("upstream", "Pull requests merged upstream", "100%")}</a>
</p>
<p align="center">
{merged}
</p>
<p align="center">
  {img("stats", "GitHub stats", "49%")}
  {img("building", "Currently building", "49%")}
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
    data = fetch()
    user, merged = data["user"], data["merged"]
    prs = [p for p in merged["nodes"] if p]
    c = user["contributionsCollection"]
    repos = [r for r in user["pinnedItems"]["nodes"] if r]
    OUT.mkdir(exist_ok=True)
    for old in [*OUT.glob("project-*.svg"), *OUT.glob("upstream-*.svg")]:
        old.unlink()
    header()
    owned = user["repositories"]
    stats(c, merged["issueCount"], data["reviewed"]["issueCount"], owned["totalCount"])
    building(owned["nodes"])
    contributions(c["contributionCalendar"])
    projects(repos)
    links()
    ups = upstream(prs, merged["issueCount"])
    skill_map(prs, user["avatarUrl"])
    readme(repos, ups)


if __name__ == "__main__":
    main()
