#!/usr/bin/env python3
"""Generate an animated "crane" contribution chart as one self-contained SVG.

Live data : GITHUB_TOKEN=... python scripts/crane_chart.py --user MedapatiGowtham
Preview   : python scripts/crane_chart.py --user MedapatiGowtham --demo

Only the standard library is used. The SVG relies on CSS animation only (no
scripts, fonts or external images), so it renders inside a GitHub README.
"""
import argparse
import datetime as dt
import json
import os
import random
import urllib.request
from xml.sax.saxutils import escape

COLS, ROWS = 53, 7
CELL, PITCH = 12, 15
X0, Y0 = 52, 96                 # top-left of the grid
W, H = 900, 262                 # canvas
BEAM = 54                       # y of the crane's top beam
CX = 868                        # x of the crane (right of the grid)
SWEEP = 16.0                    # seconds for the light wave to cross the grid
LIFT_MAX = 74                   # how far the claw drops (px)
PALETTE = ["#161b22", "#2d4a22", "#4e8d3a", "#7be0a0", "#ffd24a", "#ff8a2a"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

QUERY = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{
date contributionCount weekday}}}}}}"""


def fetch(user, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": user}}).encode(),
        headers={"Authorization": f"bearer {token}",
                 "Content-Type": "application/json",
                 "User-Agent": "crane-chart"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    user_data = (data.get("data") or {}).get("user")
    if not user_data:
        raise SystemExit(f"GitHub API error: {data.get('errors') or data}")
    cal = user_data["contributionsCollection"]["contributionCalendar"]
    days = {}
    for col, week in enumerate(cal["weeks"]):
        for d in week["contributionDays"]:
            days[(col, d["weekday"])] = (d["date"], d["contributionCount"])
    return cal["totalContributions"], days


def demo(seed=7):
    rnd = random.Random(seed)
    today = dt.date.today()
    start = today - dt.timedelta(days=364)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)   # back to Sunday
    days, total = {}, 0
    for i in range(COLS * ROWS):
        d = start + dt.timedelta(days=i)
        if d > today:
            break
        busy = 0.55 if (d.month in (1, 2, 3, 7, 8)) else 0.18
        n = rnd.randint(1, 14) if rnd.random() < busy else 0
        days[(i // 7, i % 7)] = (d.isoformat(), n)
        total += n
    return total, days


def level(n, top):
    if n <= 0:
        return 0
    return min(5, 1 + int(5 * n / max(top, 1) - 0.0001))


def fmt_date(iso):
    d = dt.date.fromisoformat(iso)
    return f"{MONTHS[d.month - 1]} {d.day}"


def build(user, total, days):
    top = max((n for _, n in days.values()), default=1)
    gw = COLS * PITCH
    gh = ROWS * PITCH
    out = []
    add = out.append

    add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img" aria-label="{escape(str(total))} '
        f'contributions in the last year">')
    add(f"<title>{total} contributions in the last year by {escape(user)}</title>")

    # ---------- styles ----------
    css = [
        "text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}",
        ".ttl{font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;"
        "font-weight:700}",
        f".wave{{animation:sweep {SWEEP}s linear infinite}}",
        "@keyframes sweep{0%{transform:translateX(0)}"
        f"100%{{transform:translateX({gw + 90}px)}}}}",
        f".tip{{opacity:0;animation:tip {SWEEP}s linear infinite}}",
        "@keyframes tip{0%{opacity:0}1%{opacity:1}6%{opacity:1}7%{opacity:0}"
        "100%{opacity:0}}",
        ".lift{animation:lift 6s ease-in-out infinite}",
        "@keyframes lift{0%,8%{transform:translateY(0)}"
        f"42%,52%{{transform:translateY({LIFT_MAX}px)}}"
        "90%,100%{transform:translateY(0)}}",
        ".cube{fill:#7be0a0;opacity:0;animation:show 6s linear infinite,cubec 18s steps(1) infinite}",
        "@keyframes show{0%,50%{opacity:0}52%,92%{opacity:1}94%,100%{opacity:0}}",
        "@keyframes cubec{0%{fill:#7be0a0}33.3%{fill:#ffd24a}66.6%{fill:#ff8a2a}}",
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}",
    ]
    for i, c in enumerate(PALETTE):
        css.append(f".l{i}{{fill:{c}}}")
    add("<style>" + "".join(css) + "</style>")

    # ---------- defs ----------
    add("<defs>"
        '<linearGradient id="wv" x1="0" x2="1" y1="0" y2="0">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity=".30"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="gc"><rect x="{X0 - 6}" y="{Y0 - 4}" width="{gw + 12}" '
        f'height="{gh + 8}" rx="6"/></clipPath>'
        f'<clipPath id="cc"><rect x="{CX - 14}" y="{BEAM + 3}" width="28" '
        f'height="{H}"/></clipPath></defs>')

    # ---------- card ----------
    add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="14" '
        'fill="#0b0e11" stroke="#1f242b"/>')
    add(f'<text class="ttl" x="24" y="34" font-size="15" fill="#f0f3f6">'
        f'{total} contributions in the last year</text>')
    add(f'<text x="{W - 24}" y="34" font-size="10" fill="#5b6570" '
        f'text-anchor="end">@{escape(user)}</text>')

    # ---------- labels ----------
    last_label_col = -10
    for col in range(COLS):
        first = next((days[(col, r)][0] for r in range(ROWS) if (col, r) in days), None)
        if not first:
            continue
        d = dt.date.fromisoformat(first)
        prev = next((days[(col - 1, r)][0] for r in range(ROWS)
                     if (col - 1, r) in days), None)
        new_month = prev is None or dt.date.fromisoformat(prev).month != d.month
        if new_month and col - last_label_col >= 3:
            add(f'<text x="{X0 + col * PITCH}" y="{Y0 - 8}" font-size="10" '
                f'fill="#8b949e">{MONTHS[d.month - 1]}</text>')
            last_label_col = col
    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        add(f'<text x="24" y="{Y0 + row * PITCH + 10}" font-size="9" '
            f'fill="#6b7480">{name}</text>')

    # ---------- cells ----------
    for (col, row), (_, n) in sorted(days.items()):
        add(f'<rect class="l{level(n, top)}" x="{X0 + col * PITCH}" '
            f'y="{Y0 + row * PITCH}" width="{CELL}" height="{CELL}" rx="3"/>')

    # ---------- light wave ----------
    add(f'<g clip-path="url(#gc)"><rect class="wave" x="{X0 - 90}" y="{Y0 - 4}" '
        f'width="90" height="{gh + 8}" fill="url(#wv)"/></g>')

    # ---------- tooltips for the busiest days, timed to the wave ----------
    ranked = sorted(((n, c, r, d) for (c, r), (d, n) in days.items() if n > 0),
                    reverse=True)
    picked = []
    for n, c, r, d in ranked:
        if all(abs(c - pc) >= 5 for _, pc, _, _ in picked):
            picked.append((n, c, r, d))
        if len(picked) == 8:
            break
    tip_w, tip_h = 196, 24
    ty = Y0 + gh + 14
    for n, c, r, d in picked:
        xc = X0 + c * PITCH + CELL / 2
        delay = (xc - X0 + 45) / (gw + 90) * SWEEP - 0.01 * SWEEP
        tx = min(max(xc - tip_w / 2, 24), W - 24 - tip_w)
        word = "contribution" if n == 1 else "contributions"
        add(f'<g class="tip" style="animation-delay:{delay:.2f}s">'
            f'<line x1="{xc:.1f}" y1="{Y0 + gh}" x2="{xc:.1f}" y2="{ty}" '
            'stroke="#f3efe6" stroke-opacity=".6"/>'
            f'<rect x="{tx:.1f}" y="{ty}" width="{tip_w}" height="{tip_h}" rx="5" '
            'fill="#f3efe6"/>'
            f'<text x="{tx + tip_w / 2:.1f}" y="{ty + 16}" font-size="11" '
            f'fill="#14181d" text-anchor="middle">{n} {word} on {fmt_date(d)}</text></g>')

    # ---------- crane ----------
    add(f'<rect x="22" y="{BEAM}" width="{W - 44}" height="3" rx="1.5" fill="#2a3139"/>')
    for px in (22, W - 22):
        add(f'<rect x="{px - 1}" y="{BEAM}" width="2" height="{H - BEAM - 20}" '
            'fill="#151a20"/>')
    # platform with a few blocks to pick up
    add(f'<rect x="{CX - 24}" y="{LIFT_MAX + BEAM + 49}" width="48" height="5" '
        'rx="2" fill="#2a3139"/>')
    for dx, col in ((-20, "#4e8d3a"), (-6, "#ffd24a"), (8, "#ff8a2a")):
        add(f'<rect x="{CX + dx}" y="{LIFT_MAX + BEAM + 40}" width="10" height="9" '
            f'rx="2" fill="{col}"/>')
    # cable + claw (moves down and up)
    hub = BEAM + 20
    add('<g clip-path="url(#cc)"><g class="lift">'
        f'<line x1="{CX}" y1="{BEAM - 120}" x2="{CX}" y2="{hub}" '
        'stroke="#9aa3ad" stroke-width="1.5"/>'
        f'<rect x="{CX - 6}" y="{hub}" width="12" height="7" rx="2" fill="#ffc933"/>'
        f'<path d="M{CX - 5},{hub + 7} C{CX - 14},{hub + 14} {CX - 12},{hub + 23} '
        f'{CX - 3},{hub + 25}" fill="none" stroke="#ff8a2a" stroke-width="2.5" '
        'stroke-linecap="round"/>'
        f'<path d="M{CX + 5},{hub + 7} C{CX + 14},{hub + 14} {CX + 12},{hub + 23} '
        f'{CX + 3},{hub + 25}" fill="none" stroke="#ff8a2a" stroke-width="2.5" '
        'stroke-linecap="round"/>'
        f'<rect class="cube" x="{CX - 4}" y="{hub + 16}" width="8" height="8" rx="2"/>'
        '</g></g>')
    # trolley on top of the beam
    add(f'<rect x="{CX - 18}" y="{BEAM - 12}" width="36" height="16" rx="3" fill="#ffc933"/>'
        f'<rect x="{CX - 18}" y="{BEAM - 12}" width="36" height="5" rx="3" fill="#ffe27a"/>'
        f'<rect x="{CX - 7}" y="{BEAM - 6}" width="14" height="5" rx="1" fill="#20262d"/>'
        f'<circle cx="{CX - 10}" cy="{BEAM + 4}" r="3" fill="#20262d" stroke="#ffc933"/>'
        f'<circle cx="{CX + 10}" cy="{BEAM + 4}" r="3" fill="#20262d" stroke="#ffc933"/>')

    # ---------- footer + legend ----------
    add(f'<text x="24" y="{H - 10}" font-size="10" fill="#5b6570">'
        'Every commit is a block the crane puts in place.</text>')
    more_x = W - 24
    sq_end = more_x - 34
    sq_start = sq_end - len(PALETTE) * PITCH + 3
    add(f'<text x="{sq_start - 6}" y="{H - 10}" font-size="10" fill="#5b6570" '
        'text-anchor="end">Less</text>')
    for i in range(len(PALETTE)):
        add(f'<rect class="l{i}" x="{sq_start + i * PITCH}" y="{H - 20}" '
            f'width="{CELL}" height="{CELL}" rx="3"/>')
    add(f'<text x="{more_x}" y="{H - 10}" font-size="10" fill="#5b6570" '
        'text-anchor="end">More</text>')

    add("</svg>")
    return "".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True)
    ap.add_argument("--out", default="assets/crane-contributions.svg")
    ap.add_argument("--demo", action="store_true", help="use sample data")
    args = ap.parse_args()

    if args.demo:
        total, days = demo()
    else:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if not token:
            raise SystemExit("Set GITHUB_TOKEN, or pass --demo for sample data.")
        total, days = fetch(args.user, token)

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(build(args.user, total, days))
    print(f"wrote {args.out} ({total} contributions)")


if __name__ == "__main__":
    main()
