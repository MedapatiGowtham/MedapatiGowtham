#!/usr/bin/env python3
"""Build every SVG card and the README for a GitHub profile from profile.json.

Live data : GITHUB_TOKEN=... python scripts/build_profile.py
Preview   : python scripts/build_profile.py --demo      (sample numbers)

The GIFs require Pillow and DejaVu Sans. Every SVG is self-contained (CSS/SMIL animation, no
scripts, no external fonts or images) so it renders inside a GitHub README.
"""
import argparse
import base64
import datetime as dt
import hashlib
import json
import math
import mimetypes
import os
import random
import textwrap
import urllib.request
from xml.sax.saxutils import escape as _esc

import crane_chart
import animations

W = 880
UI = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
BG, EDGE, TXT, MUT = "#0b0e11", "#1f242b", "#f0f3f6", "#8b949e"
ORG, YEL, GRN = "#ff8a2a", "#ffc933", "#7be0a0"
PASTEL = ["#ff9a52", "#ffa6c1", "#8fe0a0", "#ffd96a"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def esc(s):
    return _esc(str(s))


def darken(hex_color, f):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * f), int(g * f), int(b * f))


def lighten(hex_color, f=0.3):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % tuple(int(c + (255 - c) * f) for c in (r, g, b))


def svg(w, h, body, css="", defs="", label=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">'
        f"<style>text{{font-family:{UI}}}.m{{font-family:{MONO}}}{css}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        f"</style><defs>{defs}</defs>"
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="14" '
        f'fill="{BG}" stroke="{EDGE}"/>{body}</svg>')


def title(t, right="", w=W):
    out = (f'<text x="24" y="34" font-size="14" font-weight="700" fill="{TXT}">'
           f"{esc(t)}</text>")
    if right:
        out += (f'<text class="m" x="{w - 24}" y="34" font-size="10" fill="#5b6570" '
                f'text-anchor="end">{esc(right)}</text>')
    return out


# --------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------
QUERY = """query($login:String!){user(login:$login){
name followers{totalCount} following{totalCount}
repositories(ownerAffiliations:OWNER,isFork:false,first:100){totalCount
nodes{stargazerCount languages(first:6,orderBy:{field:SIZE,direction:DESC}){
edges{size node{name color}}}}}
contributionsCollection{totalCommitContributions totalPullRequestContributions
totalIssueContributions contributionCalendar{totalContributions
weeks{contributionDays{date contributionCount weekday}}}}}}"""


def fetch(user, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": user}}).encode(),
        headers={"Authorization": f"bearer {token}",
                 "Content-Type": "application/json", "User-Agent": "profile-builder"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    u = (data.get("data") or {}).get("user")
    if not u:
        raise SystemExit(f"GitHub API error: {data.get('errors') or data}")
    cc = u["contributionsCollection"]
    cal = cc["contributionCalendar"]
    days = {}
    for col, week in enumerate(cal["weeks"]):
        for d in week["contributionDays"]:
            days[(col, d["weekday"])] = (d["date"], d["contributionCount"])
    langs = {}
    stars = 0
    for repo in u["repositories"]["nodes"]:
        stars += repo["stargazerCount"]
        for e in repo["languages"]["edges"]:
            n = e["node"]
            cur = langs.setdefault(n["name"], [0, n["color"] or "#8b949e"])
            cur[0] += e["size"]
    return dict(
        followers=u["followers"]["totalCount"], following=u["following"]["totalCount"],
        repos=u["repositories"]["totalCount"], stars=stars,
        commits=cc["totalCommitContributions"], prs=cc["totalPullRequestContributions"],
        issues=cc["totalIssueContributions"], total=cal["totalContributions"],
        days=days, langs=langs)


def demo_data():
    total, days = crane_chart.demo()
    langs = {"Python": [520, "#3572A5"], "JavaScript": [410, "#f1e05a"],
             "Jupyter Notebook": [230, "#DA5B0B"], "HTML": [150, "#e34c26"],
             "TypeScript": [120, "#3178c6"], "C++": [80, "#f34b7d"],
             "CSS": [60, "#563d7c"]}
    return dict(followers=48, following=12, repos=31, stars=17, commits=412, prs=9,
                issues=4, total=total, days=days, langs=langs)


def streaks(days):
    seq = [days[k][1] for k in sorted(days)]
    longest = run = 0
    for n in seq:
        run = run + 1 if n > 0 else 0
        longest = max(longest, run)
    cur = 0
    trail = seq[:]
    if trail and trail[-1] == 0:      # today may still be empty
        trail.pop()
    for n in reversed(trail):
        if n > 0:
            cur += 1
        else:
            break
    return cur, longest


def weekly(days):
    cols = max(c for c, _ in days) + 1
    return [sum(days[(c, r)][1] for r in range(7) if (c, r) in days) for c in range(cols)]


# --------------------------------------------------------------------------
# Typing helper (SMIL, loops forever)
# --------------------------------------------------------------------------
def typing(uid, text, x, y, size, color, dur=8.0, cls="m"):
    n = max(len(text), 1)
    cw = size * 0.6
    full = n * cw
    vals = [i * cw for i in range(n + 1)] + [full, 0]
    kts = [0.02 + 0.5 * i / n for i in range(n + 1)] + [0.92, 1.0]
    v = ";".join(f"{a:.1f}" for a in vals)
    k = ";".join(f"{a:.3f}" for a in kts)
    cx = ";".join(f"{x + a:.1f}" for a in vals)
    return (
        f'<clipPath id="{uid}"><rect x="{x}" y="{y - size}" width="{full:.1f}" '
        f'height="{size * 1.5:.1f}"><animate attributeName="width" values="{v}" '
        f'keyTimes="{k}" calcMode="discrete" dur="{dur}s" repeatCount="indefinite"/>'
        f'</rect></clipPath>'
        f'<text class="{cls}" x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'textLength="{full:.1f}" lengthAdjust="spacingAndGlyphs" '
        f'clip-path="url(#{uid})">{esc(text)}</text>'
        f'<rect x="{x + full:.1f}" y="{y - size + 2}" width="{size * 0.5:.1f}" '
        f'height="{size:.1f}" fill="{ORG}"><animate attributeName="x" values="{cx}" '
        f'keyTimes="{k}" calcMode="discrete" dur="{dur}s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="1;0;1" dur="1s" '
        f'repeatCount="indefinite"/></rect>')


# --------------------------------------------------------------------------
# Cards
# --------------------------------------------------------------------------
def terminal(cfg, d):
    lines = cfg["terminal"]
    n = len(lines)
    H = 70 + n * 26 + 34
    T = 14.0
    b = [f'<line x1="0" y1="40" x2="{W}" y2="40" stroke="{EDGE}"/>']
    for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        b.append(f'<circle cx="{26 + i * 18}" cy="20" r="5" fill="{c}"/>')
    b.append(f'<text class="m" x="{W // 2}" y="24" font-size="11" fill="#5b6570" '
             f'text-anchor="middle">{esc(cfg["username"])}@github: ~</text>')
    cw = 8.0
    for i, line in enumerate(lines):
        y = 74 + i * 26
        cmd = line.startswith("$")
        full = max(len(line), 1) * cw
        a = 0.03 + 0.80 * i / n
        e = a + 0.045
        uid = f"tl{i}"
        b.append(
            f'<clipPath id="{uid}"><rect x="28" y="{y - 14}" width="{full:.0f}" height="20">'
            f'<animate attributeName="width" values="0;0;{full:.0f};{full:.0f};0" '
            f'keyTimes="0;{a:.3f};{e:.3f};0.96;1" dur="{T}s" repeatCount="indefinite"/>'
            "</rect></clipPath>")
        color = TXT if cmd else (GRN if i % 2 else MUT)
        if cmd:
            b.append(f'<text class="m" x="28" y="{y}" font-size="13" fill="{ORG}" '
                     f'clip-path="url(#{uid})">$<tspan fill="{TXT}">{esc(line[1:])}</tspan></text>')
        else:
            b.append(f'<text class="m" x="28" y="{y}" font-size="13" fill="{color}" '
                     f'clip-path="url(#{uid})">{esc(line)}</text>')
    y = 74 + n * 26
    b.append(f'<text class="m" x="28" y="{y}" font-size="13" fill="{ORG}">$</text>'
             f'<rect x="44" y="{y - 12}" width="8" height="15" fill="{ORG}">'
             '<animate attributeName="opacity" values="1;0;1" dur="1s" '
             'repeatCount="indefinite"/></rect>')
    return svg(W, H, "".join(b), "", "", "Terminal introduction")


TECH = {
    "Python": ("Py", "#3776ab"), "Java": ("Jv", "#e76f00"), "JavaScript": ("JS", "#f7df1e"),
    "TypeScript": ("TS", "#3178c6"), "C++": ("C+", "#00599c"), "C": ("C", "#a8b9cc"),
    "Go": ("Go", "#00add8"), "Solidity": ("So", "#8a8aa0"), "HTML": ("H5", "#e34f26"),
    "CSS": ("C3", "#1572b6"), "React": ("Re", "#61dafb"), "Next.js": ("Nx", "#e6edf3"),
    "Node.js": ("No", "#6cc24a"), "Express": ("Ex", "#c9d1d9"), "Spring Boot": ("Sb", "#6db33f"),
    "FastAPI": ("FA", "#009688"), "Tailwind": ("Tw", "#38bdf8"), "Vue": ("Vu", "#42b883"),
    "MongoDB": ("Mo", "#47a248"), "MySQL": ("My", "#4479a1"), "PostgreSQL": ("Pg", "#6b95c4"),
    "Redis": ("Rd", "#dc382d"), "Docker": ("Dk", "#2496ed"), "Git": ("Gt", "#f05032"),
    "GitHub": ("GH", "#e6edf3"), "Linux": ("Lx", "#fcc624"), "AWS": ("AW", "#ff9900"),
    "Kubernetes": ("K8", "#326ce5"), "OpenAI": ("AI", "#10a37f"), "Gemini": ("Ge", "#8e75b2"),
    "TensorFlow": ("TF", "#ff6f00"), "Kafka": ("Kf", "#c9d1d9"), "Flutter": ("Fl", "#42a5f5"),
    "Figma": ("Fg", "#f24e1e"),
}


def chip(name):
    if name in TECH:
        return TECH[name]
    hue = int(hashlib.md5(name.encode()).hexdigest()[:4], 16) % 360
    return name[:2], f"hsl({hue},65%,60%)"


def grade(d):
    s = d["commits"] * 0.4 + d["prs"] * 3 + d["issues"] * 1.5 + d["stars"] * 2 + d["repos"]
    for t, g in ((800, "S"), (400, "A+"), (200, "A"), (100, "B+"), (40, "B")):
        if s >= t:
            return g
    return "C"


def arc(r0, r1, a0, a1):
    a1 = min(a1, a0 + 2 * math.pi - 0.001)
    big = 1 if a1 - a0 > math.pi else 0
    p = lambda r, a: (r * math.cos(a), r * math.sin(a))  # noqa: E731
    x0, y0 = p(r1, a0)
    x1, y1 = p(r1, a1)
    x2, y2 = p(r0, a1)
    x3, y3 = p(r0, a0)
    return (f"M{x0:.2f},{y0:.2f}A{r1},{r1} 0 {big} 1 {x1:.2f},{y1:.2f}"
            f"L{x2:.2f},{y2:.2f}A{r0},{r0} 0 {big} 0 {x3:.2f},{y3:.2f}Z")


def streak_card(cfg, d):
    H = 140
    cur, longest = streaks(d["days"])
    ratio = min(cur / longest, 1) if longest else 0
    circ = 2 * math.pi * 34
    b = []
    for x, v, lab, sub in ((150, d["total"], "Total Contributions", "last 12 months"),
                           (730, longest, "Longest Streak", "days in a row")):
        b.append(f'<text x="{x}" y="76" font-size="36" font-weight="800" fill="{TXT}" '
                 f'text-anchor="middle">{v}</text>'
                 f'<text x="{x}" y="100" font-size="12" font-weight="600" fill="#d0d7de" '
                 f'text-anchor="middle">{lab}</text>'
                 f'<text x="{x}" y="118" font-size="10" fill="#5b6570" '
                 f'text-anchor="middle">{sub}</text>')
    b.append(f'<line x1="293" y1="30" x2="293" y2="110" stroke="{EDGE}"/>'
             f'<line x1="587" y1="30" x2="587" y2="110" stroke="{EDGE}"/>')
    b.append(f'<circle cx="440" cy="76" r="34" fill="none" stroke="#1b2128" stroke-width="5"/>'
             f'<circle cx="440" cy="76" r="34" fill="none" stroke="{ORG}" stroke-width="5" '
             f'stroke-linecap="round" stroke-dasharray="{circ * ratio:.1f} {circ:.1f}" '
             'transform="rotate(-90 440 76)"/>'
             f'<text x="440" y="86" font-size="28" font-weight="800" fill="{TXT}" '
             f'text-anchor="middle">{cur}</text>'
             '<g transform="translate(440,24)"><animateTransform attributeName="transform" type="translate" '
             'values="440,24;440,22;440,24" dur="1.6s" repeatCount="indefinite"/>'
             f'<path fill="{ORG}" d="M0,-13C7,-4 10,0 10,5.5A10,10 0 0 1 -10,5.5C-10,0 -6,-3 -3.5,-9C-1.5,-5.5 0,-9 0,-13Z"/>'
             f'<path fill="{YEL}" d="M0,-3C3.5,1 5,3 5,6A5,5 0 0 1 -5,6C-5,3 -2.5,1.5 0,-3Z"/></g>'
             f'<text x="440" y="128" font-size="12" font-weight="700" fill="{ORG}" '
             'text-anchor="middle">Current Streak</text>')
    return svg(W, H, "".join(b), "", "", "Contribution streaks")


def activity(cfg, d):
    H = 250
    wk = weekly(d["days"])
    n = len(wk)
    top = max(wk) or 1
    x0, x1, base, mh = 44, 836, 200, 120
    pts = [(x0 + (x1 - x0) * i / max(n - 1, 1), base - mh * v / top) for i, v in enumerate(wk)]
    line = "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = line + f"L{x1},{base}L{x0},{base}Z"
    defs = ('<linearGradient id="ag" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="#ff8a2a" stop-opacity=".75"/>'
            '<stop offset="1" stop-color="#ff8a2a" stop-opacity=".02"/></linearGradient>'
            '<filter id="gl" x="-5%" y="-20%" width="110%" height="140%">'
            '<feGaussianBlur stdDeviation="2.5" result="b"/><feMerge>'
            '<feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
    css = ("@keyframes dr{0%{stroke-dashoffset:1}55%,100%{stroke-dashoffset:0}}"
           ".ln{stroke-dasharray:1;stroke-dashoffset:0;animation:dr 9s ease-in-out infinite}"
           "@keyframes pk{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}"
           ".pk{animation:pk 2.4s ease-in-out infinite}")
    b = [title("Contribution Activity", "weekly totals"),
         f'<path d="{area}" fill="#3a3320" opacity=".8" transform="translate(7,7)"/>',
         f'<path d="{area}" fill="url(#ag)"/>',
         f'<path class="ln" pathLength="1" d="{line}" fill="none" stroke="{ORG}" '
         'stroke-width="2.4" stroke-linejoin="round" filter="url(#gl)"/>',
         f'<line x1="{x0}" y1="{base}" x2="{x1}" y2="{base}" stroke="#2a3139"/>']
    last = -9
    for c in range(n):
        first = next((d["days"][(c, r)][0] for r in range(7) if (c, r) in d["days"]), None)
        if first and dt.date.fromisoformat(first).day <= 7 and c - last >= 3:
            m = dt.date.fromisoformat(first).month
            b.append(f'<text x="{pts[c][0]:.0f}" y="{base + 18}" font-size="10" fill="{MUT}" '
                     f'text-anchor="middle">{MONTHS[m - 1]}</text>')
            last = c
    pi = wk.index(max(wk))
    px, py = pts[pi]
    tx = min(max(px, 60), W - 60)
    b.append(f'<g class="pk"><circle cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="{YEL}"/>'
             f'<rect x="{tx - 38:.0f}" y="{py - 34:.0f}" width="76" height="20" rx="5" '
             'fill="#f3efe6"/>'
             f'<text class="m" x="{tx:.0f}" y="{py - 20:.0f}" font-size="10.5" fill="#14181d" '
             f'text-anchor="middle">peak = {max(wk)}</text></g>')
    return svg(W, H, "".join(b), css, defs, "Contribution activity")


def star_points(cx, cy, r1, r2):
    pts = []
    for k in range(10):
        r = r1 if k % 2 == 0 else r2
        a = -math.pi / 2 + k * math.pi / 5
        pts.append(f"{cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f}")
    return " ".join(pts)


def competitive(cfg, d):
    items = cfg["competitive"][:4]
    H = 164
    gap, pad = 12, 24
    cw = (W - 2 * pad - gap * (len(items) - 1)) / max(1, len(items))
    b = [title("Competitive Programming", "problem-solving profiles")]
    for i, it in enumerate(items):
        x = pad + i * (cw + gap)
        y = 56
        col = PASTEL[i % 4]
        dark = "#1a1a1a"
        b.append(f'<rect x="{x:.0f}" y="{y}" width="{cw:.0f}" height="86" rx="14" fill="{col}"/>'
                 f'<rect x="{x + 14:.0f}" y="{y + 14}" width="30" height="30" rx="8" fill="{dark}"/>'
                 f'<text x="{x + 29:.0f}" y="{y + 35}" font-size="15" font-weight="800" fill="{col}" '
                 f'text-anchor="middle">{esc(it["name"][0])}</text>'
                 f'<text x="{x + 54:.0f}" y="{y + 34}" font-size="13" font-weight="700" '
                 f'fill="{dark}">{esc(it["name"][:14])}</text>'
                 f'<text class="m" x="{x + 14:.0f}" y="{y + 68}" font-size="15" fill="{dark}" '
                 f'fill-opacity=".9">@{esc(it["user"][:18])}</text>')
    return svg(W, H, "".join(b), "", "", "Competitive programming")


def projects(cfg, d):
    items = [p for p in cfg["projects"] if p["name"].strip()][:4]
    rows = (len(items) + 1) // 2
    H = 60 + rows * 138
    pad, gap = 24, 14
    cw = W - 2 * pad if len(items) == 1 else (W - 2 * pad - gap) / 2
    b = [title("Featured Projects", "repository links below")]
    for i, p in enumerate(items):
        x = pad + (i % 2) * (cw + gap)
        y = 54 + (i // 2) * 138
        col = PASTEL[i % 4]
        dark = "#1a1a1a"
        b.append(f'<rect x="{x:.0f}" y="{y}" width="{cw:.0f}" height="124" rx="14" fill="{col}"/>'
                 f'<text class="m" x="{x + 16:.0f}" y="{y + 30}" font-size="14" font-weight="700" '
                 f'fill="{dark}">{esc(p["name"][:34])}</text>'
                 f'<circle cx="{x + cw - 28:.0f}" cy="{y + 27}" r="13" fill="{dark}"/>'
                 f'<path d="M{x + cw - 33:.0f},{y + 32} L{x + cw - 23:.0f},{y + 22} '
                 f'M{x + cw - 31:.0f},{y + 22} H{x + cw - 23:.0f} V{y + 30}" fill="none" '
                 'stroke="#fff" stroke-width="1.8" stroke-linecap="round"/>')
        for j, ln in enumerate(textwrap.wrap(p["desc"], 58)[:2]):
            b.append(f'<text x="{x + 16:.0f}" y="{y + 56 + j * 16}" font-size="11.5" fill="{dark}" '
                     f'fill-opacity=".78">{esc(ln)}</text>')
        tx = x + 16
        for tag in p.get("tags", [])[:5]:
            tw = len(tag) * 6.2 + 18
            if tx + tw > x + cw - 12:
                break
            b.append(f'<rect x="{tx:.0f}" y="{y + 92}" width="{tw:.0f}" height="20" rx="10" '
                     f'fill="{dark}"/><text x="{tx + tw / 2:.0f}" y="{y + 106}" font-size="10" '
                     f'fill="#fff" text-anchor="middle">{esc(tag)}</text>')
            tx += tw + 6
    return svg(W, H, "".join(b), "", "", "Featured projects")


# --------------------------------------------------------------------------
# Upgraded cards
# --------------------------------------------------------------------------
ICON_PIN = "M6,0C2.7,0 1,2.4 1,4.6C1,7.8 6,12 6,12C6,12 11,7.8 11,4.6C11,2.4 9.3,0 6,0ZM6,3a1.7,1.7 0 1 0 0.01,0Z"
ICON_CAP = "M6,1L12,4L6,7L0,4ZM2.4,6.2V8.8C2.4,9.9 9.6,9.9 9.6,8.8V6.2L6,8Z"
ICON_BOOK = ("M0.5,1.5H5.3C5.7,1.5 6,1.8 6,2.2C6,1.8 6.3,1.5 6.7,1.5H11.5V10H6.9"
             "C6.4,10 6.1,10.2 6,10.6C5.9,10.2 5.6,10 5.1,10H0.5Z")


def hero(cfg, d):
    H = 300
    cx, cy, r = 150, 150, 68
    names = [n for items in cfg["stack"].values() for n in items][:8]
    defs = (
        f'<radialGradient id="glow" cx="{cx}" cy="{cy}" r="290" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="#ff8a2a" stop-opacity=".22"/>'
        '<stop offset="1" stop-color="#ff8a2a" stop-opacity="0"/></radialGradient>'
        f'<clipPath id="ph"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
        '<linearGradient id="rg" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#7be0a0"/><stop offset=".5" stop-color="#ffc933"/>'
        '<stop offset="1" stop-color="#ff8a2a"/></linearGradient>'
        '<filter id="rglow" x="-20%" y="-20%" width="140%" height="140%">'
        '<feGaussianBlur stdDeviation="3.5"/></filter>')
    css = (f".tk{{transform-origin:{cx}px {cy}px;animation:spin 60s linear infinite}}"
           f".tk2{{transform-origin:{cx}px {cy}px;animation:spin 34s linear infinite reverse}}"
           ".bd{animation:tw 3.2s ease-in-out infinite}"
           "@keyframes tw{0%,100%{opacity:.55}50%{opacity:1}}"
           "@keyframes spin{to{transform:rotate(360deg)}}")
    b = [f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14" fill="url(#glow)"/>']
    ticks = []
    for i in range(72):
        a = math.radians(i * 5)
        ln = 4 + (i * 7) % 4
        ticks.append(f'<line x1="{cx + 88 * math.cos(a):.1f}" y1="{cy + 88 * math.sin(a):.1f}" '
                     f'x2="{cx + (88 + ln) * math.cos(a):.1f}" y2="{cy + (88 + ln) * math.sin(a):.1f}"/>')
    b.append(f'<g class="tk" stroke="{GRN}" stroke-opacity=".5" stroke-width="2.2" '
             f'stroke-linecap="round">{"".join(ticks)}</g>')
    hi = []
    for i, col in ((3, YEL), (11, ORG), (26, YEL), (40, ORG), (55, GRN), (64, YEL)):
        a = math.radians(i * 5)
        hi.append(f'<line stroke="{col}" x1="{cx + 88 * math.cos(a):.1f}" y1="{cy + 88 * math.sin(a):.1f}" '
                  f'x2="{cx + 104 * math.cos(a):.1f}" y2="{cy + 104 * math.sin(a):.1f}"/>')
    b.append(f'<g class="tk2" stroke-linecap="round" stroke-width="3">{"".join(hi)}</g>')
    b.append(f'<circle cx="{cx}" cy="{cy}" r="{r + 5}" fill="none" stroke="url(#rg)" '
             'stroke-width="5" filter="url(#rglow)" opacity=".7"/>'
             f'<circle cx="{cx}" cy="{cy}" r="{r + 5}" fill="none" stroke="url(#rg)" stroke-width="2.4"/>')
    photo = cfg.get("photo")
    if photo and os.path.exists(photo):
        mime = mimetypes.guess_type(photo)[0] or "image/jpeg"
        data = base64.b64encode(open(photo, "rb").read()).decode()
        b.append(f'<image href="data:{mime};base64,{data}" x="{cx - r}" y="{cy - r}" '
                 f'width="{2 * r}" height="{2 * r}" preserveAspectRatio="xMidYMid slice" '
                 'clip-path="url(#ph)"/>')
    else:
        initials = "".join(w[0] for w in cfg["name"].split()[:2]).upper()
        b.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#171c22"/>'
                 f'<text x="{cx}" y="{cy + 17}" font-size="48" font-weight="800" fill="{ORG}" '
                 f'text-anchor="middle">{esc(initials)}</text>')
    for k, name in enumerate(names):
        a = math.radians(-90 + k * 45)
        bx, by = cx + 130 * math.cos(a), cy + 130 * math.sin(a)
        abbr, col = chip(name)
        b.append(f'<g class="bd" style="animation-delay:-{k * .4:.1f}s">'
                 f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="14" fill="#10151a" stroke="#222a33"/>'
                 f'<text x="{bx:.1f}" y="{by + 3.2:.1f}" font-size="9" font-weight="800" '
                 f'fill="{col}" text-anchor="middle">{esc(abbr)}</text></g>')
    gx, gy = cx + r * math.cos(math.radians(45)), cy + r * math.sin(math.radians(45))
    teeth = "".join(
        f'<line x1="{gx + 6.5 * math.cos(math.radians(k * 45)):.1f}" '
        f'y1="{gy + 6.5 * math.sin(math.radians(k * 45)):.1f}" '
        f'x2="{gx + 9.5 * math.cos(math.radians(k * 45)):.1f}" '
        f'y2="{gy + 9.5 * math.sin(math.radians(k * 45)):.1f}"/>' for k in range(8))
    b.append(f'<circle cx="{gx:.1f}" cy="{gy:.1f}" r="15" fill="#0b0e11" stroke="#222a33" '
             'stroke-width="2"/>'
             f'<g stroke="{ORG}" stroke-width="2.4" stroke-linecap="round">{teeth}</g>'
             f'<circle cx="{gx:.1f}" cy="{gy:.1f}" r="5.2" fill="none" stroke="{YEL}" stroke-width="2"/>')
    b.append(f'<text x="310" y="66" font-size="11" letter-spacing="3" fill="{MUT}">HELLO, I\'M</text>')
    b.append(f'<text x="310" y="114" font-size="42" font-weight="800" fill="{TXT}">'
             f'{esc(cfg["name"])}</text>')
    b.append(typing("tr", cfg["role"], 310, 148, 15, ORG))
    for i, (col, key, icon) in enumerate(((ORG, "location", ICON_PIN), (YEL, "college", ICON_CAP),
                                          (GRN, "learning", ICON_BOOK))):
        y = 182 + i * 22
        b.append(f'<path transform="translate(310,{y - 11})" d="{icon}" fill="{col}" '
                 'fill-rule="evenodd"/>'
                 f'<text x="330" y="{y}" font-size="12.5" fill="#b7c0ca">{esc(cfg[key])}</text>')
    b.append(f'<line x1="310" y1="240" x2="{W - 30}" y2="240" stroke="{EDGE}"/>')
    stats = [(d["repos"], "REPOSITORIES"), (d["followers"], "FOLLOWERS"),
             (d["following"], "FOLLOWING"), (d["total"], "CONTRIBUTIONS")]
    for i, (v, lab) in enumerate(stats):
        x = 310 + i * 138
        b.append(f'<text x="{x}" y="270" font-size="22" font-weight="800" fill="{TXT}">{v}</text>'
                 f'<text x="{x}" y="286" font-size="8.5" letter-spacing="1.5" fill="{MUT}">{lab}</text>')
    return svg(W, H, "".join(b), css, defs, f"{cfg['name']} profile header")


def stack(cfg, d):
    rows = list(cfg["stack"].items())
    H = 64 + len(rows) * 80
    css = (".f{animation:fl 4s ease-in-out infinite}"
           "@keyframes fl{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}")
    defs = ('<radialGradient id="gl" cx=".32" cy=".28" r=".8"><stop offset="0" stop-color="#fff" '
            'stop-opacity=".30"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>')
    b = [title("Tech Stack", "languages · databases · problem solving")]
    k = 0
    for ri, (cat, items) in enumerate(rows):
        cy = 92 + ri * 80
        b.append(f'<line x1="24" y1="{cy + 38}" x2="{W - 24}" y2="{cy + 38}" stroke="#12161b"/>')
        b.append(f'<text x="24" y="{cy + 4}" font-size="10" font-weight="700" '
                 f'letter-spacing="1.2" fill="{ORG}">{esc(cat.upper())}</text>')
        for i, name in enumerate(items[:11]):
            abbr, col = chip(name)
            x = 214 + i * 60
            b.append(
                f'<g class="f" style="animation-delay:-{(k * 0.37) % 4:.2f}s">'
                f'<ellipse cx="{x}" cy="{cy + 25}" rx="14" ry="3" fill="#000" opacity=".45"/>'
                f'<circle cx="{x}" cy="{cy}" r="19" fill="{col}" fill-opacity=".14" '
                f'stroke="{col}" stroke-width="1.8"/>'
                f'<circle cx="{x}" cy="{cy}" r="15" fill="none" stroke="{col}" stroke-opacity=".25"/>'
                f'<circle cx="{x}" cy="{cy}" r="19" fill="url(#gl)"/>'
                f'<text x="{x}" y="{cy + 4.5}" font-size="12" font-weight="800" fill="{col}" '
                f'text-anchor="middle">{esc(abbr)}</text>'
                f'<text x="{x}" y="{cy + 38}" font-size="9" fill="{MUT}" '
                f'text-anchor="middle">{esc(name[:11])}</text></g>')
            k += 1
    return svg(W, H, "".join(b), css, defs, "Tech stack")


def stats_bars(cfg, d):
    w, h = 436, 250
    items = [("Commits", d["commits"], "#e0b040"), ("PRs", d["prs"], "#e8782a"),
             ("Issues", d["issues"], "#6fcf8a"), ("Repos", d["repos"], "#ee86a8"),
             ("Stars", d["stars"], "#a58af0")]
    top = max(v for _, v, _ in items) or 1
    by, hw, hh = 186, 16, 9
    defs = ['<radialGradient id="sh" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#000" '
            'stop-opacity=".75"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>',
            '<radialGradient id="coin" cx=".35" cy=".28" r=".9"><stop offset="0" stop-color="#fff2a8"/>'
            '<stop offset=".45" stop-color="#f5b82e"/><stop offset="1" stop-color="#9a5f06"/>'
            '</radialGradient>',
            '<filter id="bl" x="-30%" y="-30%" width="160%" height="160%">'
            '<feGaussianBlur stdDeviation="2"/></filter>']
    css = ("@keyframes rise{0%{transform:scaleY(.04)}22%,100%{transform:scaleY(1)}}"
           ".bar{animation:rise 9s cubic-bezier(.2,.8,.2,1) infinite}"
           "@keyframes shine{0%,100%{opacity:.25}50%{opacity:.7}}"
           ".shn{animation:shine 3.2s ease-in-out infinite}")
    b = [title(f"{cfg['username']}'s GitHub stats", w=w)]
    for i, (name, v, col) in enumerate(items):
        cx = 62 + i * 62
        bh = max(16, int(118 * v / top))
        defs.append(
            f'<linearGradient id="bl{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" '
            f'stop-color="{lighten(col, .22)}"/><stop offset="1" stop-color="{darken(col, .72)}"/>'
            f'</linearGradient><linearGradient id="br{i}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{darken(col, .62)}"/><stop offset="1" '
            f'stop-color="{darken(col, .36)}"/></linearGradient>')
        L = f"{cx - hw},{by} {cx},{by + hh} {cx},{by + hh - bh} {cx - hw},{by - bh}"
        R = f"{cx},{by + hh} {cx + hw},{by} {cx + hw},{by - bh} {cx},{by + hh - bh}"
        T = f"{cx},{by - hh - bh} {cx + hw},{by - bh} {cx},{by + hh - bh} {cx - hw},{by - bh}"
        b.append(f'<ellipse cx="{cx}" cy="{by + hh}" rx="{hw + 12}" ry="{hh + 5}" fill="url(#sh)"/>')
        b.append(
            f'<g class="bar" style="transform-origin:{cx}px {by + hh}px;animation-delay:{i * .12:.2f}s">'
            f'<polygon points="{L}" fill="url(#bl{i})"/>'
            f'<polygon points="{R}" fill="url(#br{i})"/>'
            f'<polygon points="{T}" fill="{lighten(col, .38)}"/>'
            f'<rect x="{cx - hw + 3}" y="{by - bh + 5}" width="2.6" height="{max(bh - 10, 4)}" '
            'rx="1.3" fill="#fff" opacity=".28"/>'
            f'<polyline points="{cx - hw},{by - bh} {cx},{by + hh - bh} {cx + hw},{by - bh}" '
            f'fill="none" stroke="{lighten(col, .6)}" stroke-opacity=".7" stroke-width=".9"/>'
            f'<line x1="{cx}" y1="{by + hh - bh}" x2="{cx}" y2="{by + hh}" '
            f'stroke="{lighten(col, .4)}" stroke-opacity=".35"/></g>')
        b.append(f'<text x="{cx}" y="{by - hh - bh - 8}" font-size="11" font-weight="700" '
                 f'fill="{TXT}" text-anchor="middle">{v}</text>'
                 f'<text x="{cx}" y="{by + hh + 22}" font-size="10" fill="{MUT}" '
                 f'text-anchor="middle">{name}</text>')
    g = grade(d)
    b.append('<ellipse cx="384" cy="170" rx="28" ry="6" fill="url(#sh)"/>'
             '<circle cx="384" cy="118" r="32" fill="url(#coin)"/>'
             '<circle cx="384" cy="118" r="31" fill="none" stroke="#fff2a8" stroke-width="1.6"/>'
             '<circle cx="384" cy="118" r="25" fill="none" stroke="#a8700a" stroke-width="1.5" '
             'opacity=".8"/>'
             '<path class="shn" d="M364,106A24,24 0 0 1 380,93" fill="none" stroke="#fff" '
             'stroke-width="3.5" stroke-linecap="round"/>'
             f'<text x="385" y="129" font-size="30" font-weight="800" fill="#fff5c0" opacity=".5" '
             f'text-anchor="middle">{g}</text>'
             f'<text x="384" y="128" font-size="30" font-weight="800" fill="#6b4300" '
             f'text-anchor="middle">{g}</text>'
             f'<text x="384" y="192" font-size="9" fill="{MUT}" text-anchor="middle">'
             "activity grade</text>")
    return svg(w, h, "".join(b), css, "".join(defs), "GitHub stats")


def stats_langs(cfg, d):
    w, h = 436, 250
    langs = sorted(d["langs"].items(), key=lambda kv: -kv[1][0])
    tot = sum(v[0] for _, v in langs) or 1
    top = langs[:6]
    rest = sum(v[0] for _, v in langs[6:])
    rows = [(n, v[1], v[0] / tot * 100) for n, v in top]
    if rest:
        rows.append(("Other", "#6b7480", rest / tot * 100))
    r0, r1, sq, th = 34, 76, .56, 16

    def segs(f, stroke=False):
        a = -math.pi / 2
        out = []
        for _, col, pct in rows:
            a1 = a + pct / 100 * 2 * math.pi
            c = darken(col, f) if f < 1 else col
            extra = f' stroke="{BG}" stroke-width="1.2"' if stroke else ""
            out.append(f'<path d="{arc(r0, r1, a, a1)}" fill="{c}"{extra}/>')
            a = a1
        return "".join(out)

    defs = ('<linearGradient id="dg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" '
            'stop-opacity=".30"/><stop offset=".6" stop-color="#fff" stop-opacity=".02"/>'
            '<stop offset="1" stop-color="#000" stop-opacity=".25"/></linearGradient>'
            '<radialGradient id="dsh" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#000" '
            'stop-opacity=".6"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>')
    css = (".sp{animation:spin 70s linear infinite}"
           "@keyframes spin{to{transform:rotate(360deg)}}")
    b = [title("Most Used Languages", w=w),
         f'<ellipse cx="112" cy="{112 + th + 6}" rx="92" ry="34" fill="url(#dsh)"/>']
    for dy in range(th, 0, -2):
        b.append(f'<g transform="translate(112,{112 + dy}) scale(1,{sq})"><g class="sp">'
                 f'{segs(.5)}</g></g>')
    b.append(f'<g transform="translate(112,112) scale(1,{sq})"><g class="sp">{segs(1, True)}</g>'
             f'<path d="{arc(r0, r1, -math.pi / 2, 1.5 * math.pi)}" fill="url(#dg)"/></g>')
    b.append(f'<text x="112" y="116" font-size="11" font-weight="700" fill="{TXT}" '
             f'text-anchor="middle">{len(langs)} langs</text>')
    for i, (n, col, pct) in enumerate(rows):
        y = 74 + i * 24
        b.append(f'<rect x="222" y="{y - 9}" width="10" height="10" rx="3" fill="{col}"/>'
                 f'<text x="240" y="{y}" font-size="11" fill="#d0d7de">{esc(n[:16])}</text>'
                 f'<text x="412" y="{y}" font-size="11" fill="{MUT}" text-anchor="end">'
                 f"{pct:.1f}%</text>")
    return svg(w, h, "".join(b), css, defs, "Most used languages")


TIERS = [("#2a2f36", "#4a525c", "#6b7480"), ("#6e3716", "#cd7f4a", "#f6c19a"),
         ("#6f7882", "#cfd6dd", "#ffffff"), ("#8a5a06", "#f5c542", "#fff3b0")]
RANK = ["C", "B", "A", "S"]


def trophies(cfg, d):
    H = 212
    items = [("Commits", d["commits"], (50, 200, 500)), ("Stars", d["stars"], (1, 10, 50)),
             ("Pull Requests", d["prs"], (1, 10, 50)), ("Repositories", d["repos"], (5, 15, 30)),
             ("Followers", d["followers"], (10, 50, 200)), ("Issues", d["issues"], (1, 10, 50)),
             ("Contributions", d["total"], (100, 500, 1000))]
    defs = ['<linearGradient id="sp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe9a0" '
            'stop-opacity=".16"/><stop offset="1" stop-color="#ffe9a0" stop-opacity="0"/></linearGradient>']
    for t, (dk, md, lt) in enumerate(TIERS):
        defs.append(f'<linearGradient id="tg{t}" x1="0" y1="0" x2="1" y2="0">'
                    f'<stop offset="0" stop-color="{dk}"/><stop offset=".28" stop-color="{lt}"/>'
                    f'<stop offset=".58" stop-color="{md}"/><stop offset="1" stop-color="{dk}"/>'
                    '</linearGradient>')
    b = [title("Trophy Cabinet", "bronze · silver · gold")]
    for i, (name, v, th) in enumerate(items):
        cx = 70 + i * 123
        tier = sum(v >= t for t in th)
        dk, md, lt = TIERS[tier]
        if tier < 3:
            prev = th[tier - 1] if tier else 0
            prog = (v - prev) / (th[tier] - prev)
        else:
            prog = 1
        g = f"url(#tg{tier})"
        b.append(f'<polygon points="{cx - 8},46 {cx + 8},46 {cx + 50},120 {cx - 50},120" fill="url(#sp)"/>'
                 f'<rect x="{cx - 11}" y="40" width="22" height="6" rx="3" fill="#1b2128"/>')
        b.append(
            f'<g transform="translate({cx},119)">'
            f'<ellipse cx="0" cy="-1" rx="18" ry="4" fill="{dk}"/>'
            f'<ellipse cx="0" cy="-4" rx="15" ry="3.6" fill="{g}"/>'
            f'<path d="M-3.5,-6C-3.5,-14 -7,-20 -8,-27L8,-27C7,-20 3.5,-14 3.5,-6Z" fill="{g}"/>'
            f'<ellipse cx="0" cy="-27" rx="9" ry="3.2" fill="{g}"/>'
            f'<path d="M-21,-57C-36,-58 -35,-38 -17,-35" fill="none" stroke="{dk}" stroke-width="5"/>'
            f'<path d="M-21,-57C-36,-58 -35,-38 -17,-35" fill="none" stroke="{g}" stroke-width="3"/>'
            f'<path d="M21,-57C36,-58 35,-38 17,-35" fill="none" stroke="{dk}" stroke-width="5"/>'
            f'<path d="M21,-57C36,-58 35,-38 17,-35" fill="none" stroke="{g}" stroke-width="3"/>'
            f'<path d="M-22,-62C-22,-42 -13,-29 0,-27C13,-29 22,-42 22,-62Z" fill="{g}"/>'
            f'<ellipse cx="0" cy="-62" rx="22" ry="5.5" fill="{dk}"/>'
            f'<ellipse cx="0" cy="-62" rx="22" ry="5.5" fill="none" stroke="{lt}" stroke-width="1.8"/>'
            f'<path d="M-15,-56C-15,-44 -10,-35 -4,-32" fill="none" stroke="#fff" stroke-opacity=".45" '
            'stroke-width="2.6" stroke-linecap="round"/>'
            f'<text x="0" y="-40" font-size="14" font-weight="800" fill="{dk}" '
            f'text-anchor="middle">{RANK[tier]}</text></g>')
        b.append(
            f'<polygon points="{cx - 44},122 {cx - 36},116 {cx + 52},116 {cx + 44},122" fill="#1d242c"/>'
            f'<polygon points="{cx + 44},122 {cx + 52},116 {cx + 52},168 {cx + 44},174" fill="#090b0d"/>'
            f'<rect x="{cx - 44}" y="122" width="88" height="52" fill="#12161b"/>'
            f'<line x1="{cx - 44}" y1="122.5" x2="{cx + 44}" y2="122.5" stroke="#2a3139"/>'
            f'<text x="{cx}" y="144" font-size="11" font-weight="700" fill="{TXT}" '
            f'text-anchor="middle">{name}</text>'
            f'<text x="{cx}" y="162" font-size="12" font-weight="700" fill="{md}" '
            f'text-anchor="middle">{v}</text>'
            f'<rect x="{cx - 28}" y="186" width="56" height="4" rx="2" fill="#1b2128"/>'
            f'<rect x="{cx - 28}" y="186" width="{56 * max(prog, .04):.0f}" height="4" rx="2" '
            f'fill="{md}"/>')
    return svg(W, H, "".join(b), "", "".join(defs), "Trophy cabinet")


def achievements(cfg, d):
    items = [v for v in cfg["achievements"] if v.strip()][:6]
    H = 164
    defs = ('<linearGradient id="hx" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1f2730"/>'
            '<stop offset="1" stop-color="#0c1014"/></linearGradient>'
            '<linearGradient id="rg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7be0a0"/>'
            '<stop offset=".5" stop-color="#ffc933"/><stop offset="1" stop-color="#ff8a2a"/></linearGradient>'
            '<linearGradient id="gs" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff1a8"/>'
            '<stop offset="1" stop-color="#f08a1c"/></linearGradient>'
            '<filter id="sg" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur '
            'stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/>'
            '<feMergeNode in="SourceGraphic"/></feMerge></filter>')
    css = ("@keyframes tw{0%,100%{opacity:.8}50%{opacity:1}}"
           ".tw{animation:tw 2.4s ease-in-out infinite}")
    b = [title("Achievements", "highlights")]
    step = (W - 80) / max(len(items), 1)

    def hexa(cx, cy, r):
        return " ".join(f"{cx + r * math.cos(math.radians(60 * k - 30)):.1f},"
                        f"{cy + r * math.sin(math.radians(60 * k - 30)):.1f}" for k in range(6))

    for i, text in enumerate(items):
        cx = 40 + step * (i + .5)
        cy = 84
        b.append(f'<ellipse cx="{cx:.0f}" cy="{cy + 40}" rx="26" ry="5" fill="#000" opacity=".5"/>'
                 f'<polygon points="{hexa(cx, cy, 36)}" fill="url(#hx)" stroke="url(#rg)" stroke-width="2.4"/>'
                 f'<polygon points="{hexa(cx, cy, 29)}" fill="none" stroke="#2a3139"/>'
                 f'<polygon class="tw" style="animation-delay:-{i * .4:.1f}s" filter="url(#sg)" '
                 f'points="{star_points(cx, cy, 16, 7)}" fill="url(#gs)"/>'
                 f'<circle cx="{cx - 20:.0f}" cy="{cy - 20}" r="1.6" fill="#fff" opacity=".6"/>')
        for j, ln in enumerate(textwrap.wrap(text, 16)[:2]):
            b.append(f'<text x="{cx:.0f}" y="{146 + j * 13}" font-size="10.5" fill="#d0d7de" '
                     f'text-anchor="middle">{esc(ln)}</text>')
    return svg(W, H, "".join(b), css, defs, "Achievements")


# --------------------------------------------------------------------------
# README
# --------------------------------------------------------------------------
BADGES = {"Email": ("D14836", "gmail"), "LinkedIn": ("0077B5", "linkedin"),
          "GitHub": ("181717", "github"), "LeetCode": ("FFA116", "leetcode"),
          "CodeChef": ("5B4638", "codechef"), "GeeksforGeeks": ("298D46", "geeksforgeeks"),
          "HackerRank": ("2EC866", "hackerrank")}


def tech_stack():
    return "<h2>Tech Stack</h2>\n\n<h3>Frontend &amp; Languages</h3>\n<p>\n<img src=\"https://cdn.jsdelivr.net/gh/devicons/devicon@v2.16.0/icons/html5/html5-original.svg\" width=\"28\" height=\"28\" alt=\"HTML\"/> <sub>HTML</sub>&nbsp;&nbsp;&nbsp;\n<img src=\"https://cdn.jsdelivr.net/gh/devicons/devicon@v2.16.0/icons/css3/css3-original.svg\" width=\"28\" height=\"28\" alt=\"CSS\"/> <sub>CSS</sub>&nbsp;&nbsp;&nbsp;\n<img src=\"https://cdn.jsdelivr.net/gh/devicons/devicon@v2.16.0/icons/javascript/javascript-original.svg\" width=\"28\" height=\"28\" alt=\"JavaScript\"/> <sub>JavaScript</sub>&nbsp;&nbsp;&nbsp;\n<img src=\"https://cdn.jsdelivr.net/gh/devicons/devicon@v2.16.0/icons/react/react-original.svg\" width=\"28\" height=\"28\" alt=\"React\"/> <sub>React</sub>&nbsp;&nbsp;&nbsp;\n<img src=\"https://cdn.jsdelivr.net/gh/devicons/devicon@v2.16.0/icons/java/java-original.svg\" width=\"28\" height=\"28\" alt=\"Java\"/> <sub>Java</sub>&nbsp;&nbsp;&nbsp;\n<img src=\"https://cdn.jsdelivr.net/gh/devicons/devicon@v2.16.0/icons/python/python-original.svg\" width=\"28\" height=\"28\" alt=\"Python\"/> <sub>Python</sub>&nbsp;&nbsp;&nbsp;\n<img src=\"https://cdn.jsdelivr.net/gh/devicons/devicon@v2.16.0/icons/c/c-original.svg\" width=\"28\" height=\"28\" alt=\"C\"/> <sub>C</sub>\n</p>\n\n<h3>Backend</h3>\n<p>\n<img src=\"https://cdn.jsdelivr.net/gh/devicons/devicon@v2.16.0/icons/nodejs/nodejs-original.svg\" width=\"28\" height=\"28\" alt=\"Node.js\"/> <sub>Node.js</sub>&nbsp;&nbsp;&nbsp;\n<img src=\"https://cdn.jsdelivr.net/gh/devicons/devicon@v2.16.0/icons/express/express-original.svg\" width=\"28\" height=\"28\" alt=\"Express\"/> <sub>Express</sub>\n</p>\n\n<h3>Databases</h3>\n<p>\n<img src=\"https://cdn.jsdelivr.net/gh/devicons/devicon@v2.16.0/icons/mongodb/mongodb-original.svg\" width=\"28\" height=\"28\" alt=\"MongoDB\"/> <sub>MongoDB</sub>\n</p>\n\n<h3>Cloud</h3>\n<p>\n<img src=\"https://cdn.jsdelivr.net/gh/devicons/devicon@v2.16.0/icons/amazonwebservices/amazonwebservices-original-wordmark.svg\" width=\"44\" height=\"28\" alt=\"AWS\"/> <sub>AWS</sub>\n</p>"


def competitive_table(cfg):
    platforms = {
        "LeetCode": ("leetcode.com/u/", "FFA116", "leetcode"),
        "GeeksforGeeks": ("www.geeksforgeeks.org/profile/", "2F8D46", "geeksforgeeks"),
        "CodeChef": ("www.codechef.com/users/", "5B4638", "codechef"),
    }
    rows = []
    for entry in cfg["competitive"]:
        name, user = entry["name"], entry["user"]
        if name not in platforms or not user:
            continue
        base, color, logo = platforms[name]
        url = esc("https://" + base + user + "/")
        badge = (f"https://img.shields.io/badge/{name.replace(' ', '_').upper()}-{color}"
                 f"?style=for-the-badge&logo={logo}&logoColor=white")
        rows.append(f'<tr><td>{esc(name)}</td><td><a href="{url}"><img src="{badge}" alt="{esc(name)} profile"/></a></td></tr>')
    return ('<h2>🏆 Competitive Programming</h2>\n<table align="center">\n'
            '<tr><th>Platform</th><th>Profile</th></tr>\n' + '\n'.join(rows) + '\n</table>')


def readme(cfg):
    u = cfg["username"]
    badges = []
    for name, url in cfg["links"].items():
        color, logo = BADGES.get(name, ("333333", name.lower()))
        badges.append(f'<a href="{esc(url)}"><img alt="{esc(name)}" src="https://img.shields.io/'
                      f'badge/{name.replace(" ", "_")}-{color}?style=for-the-badge&logo={logo}'
                      '&logoColor=white"/></a>')
    plinks = " · ".join(f'<a href="{esc(p["url"])}">{esc(p["name"])}</a>'
                        for p in cfg["projects"] if p.get("url") and p["name"].strip())
    img = lambda f, w="100%": f'<img src="assets/{f}.svg" width="{w}" alt="{f}"/>'  # noqa: E731
    return f"""<!-- AUTO-GENERATED by scripts/build_profile.py from profile.json. Edit profile.json instead. -->
<div align="center">

<img src="assets/hero.gif" width="100%" alt="{esc(cfg['name'])} — {esc(cfg['college'])}"/>

<img src="https://komarev.com/ghpvc/?username={u}&color=ff8a2a&style=flat-square&label=PROFILE+VIEWS" alt="profile views"/>

</div>

<img src="assets/about-me.gif" width="100%" alt="{esc(' '.join(cfg['chat'][1::2]))}"/>

{tech_stack()}

<p align="center">
{img("stats-bars", "49%")}
{img("stats-langs", "49%")}
</p>

{img("streak")}

{img("crane-contributions")}

{img("activity")}

{img("achievements") if any(v.strip() for v in cfg["achievements"]) else ""}

{competitive_table(cfg)}

<p align="center">
{" ".join(badges)}
</p>

<p align="center"><sub>{esc(cfg["footer"])}</sub></p>
"""


# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="profile.json")
    ap.add_argument("--assets", default="assets")
    ap.add_argument("--demo", action="store_true", help="use sample numbers")
    args = ap.parse_args()

    cfg = json.load(open(args.config, encoding="utf-8"))
    if args.demo:
        d = demo_data()
    else:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if not token:
            raise SystemExit("Set GITHUB_TOKEN, or pass --demo.")
        d = fetch(cfg["username"], token)

    os.makedirs(args.assets, exist_ok=True)
    animations.render(cfg, dict(d, streaks=streaks(d["days"])), args.assets)
    out = {
        "stats-bars": stats_bars(cfg, d), "stats-langs": stats_langs(cfg, d),
        "streak": streak_card(cfg, d), "activity": activity(cfg, d),
        "trophies": trophies(cfg, d), "achievements": achievements(cfg, d),
        "competitive": competitive(cfg, d), "projects": projects(cfg, d),
        "crane-contributions": crane_chart.build(cfg["username"], d["total"], d["days"]),
    }
    for name, content in out.items():
        with open(os.path.join(args.assets, f"{name}.svg"), "w", encoding="utf-8") as f:
            f.write(content)
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme(cfg))
    print(f"wrote {len(out)} SVGs + 3 GIFs + README.md ({d['total']} contributions)")


if __name__ == "__main__":
    main()
