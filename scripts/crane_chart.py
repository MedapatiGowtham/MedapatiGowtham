#!/usr/bin/env python3
"""Animated "crane" contribution chart as one self-contained SVG (SMIL, no scripts).

Cycle (20 s, loops forever):
  0.0-7.4 s   crane rests at the right end, picks a block from the platform,
              a light wave scans the grid and tooltips pop up on the busiest days
  7.4-12.9 s  crane travels RIGHT -> LEFT; it stops at 3 random columns, dips its
              claw into the chart and grabs a random contribution block; the
              columns it passes are cleared
  12.9-16.7 s crane travels LEFT -> RIGHT and drops every column back into place
  16.7-18.8 s crane puts the carried block on the platform at the right end

Live data : GITHUB_TOKEN=... python scripts/crane_chart.py --user NAME
Preview   : python scripts/crane_chart.py --user NAME --demo
"""
import argparse
import datetime as dt
import hashlib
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
CX = 868                        # x of the crane when it rests (right of the grid)
LIFT_MAX = 74                   # claw drop to the platform (px)
PALETTE = ["#161b22", "#2d4a22", "#4e8d3a", "#7be0a0", "#ffd24a", "#ff8a2a"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

T = 20.0                        # full cycle in seconds
SCAN_START, SCAN_END = 0.8, 6.8 # light wave crosses the grid
DEPART = 7.4                    # crane leaves the right end
SPEED = 330.0                   # px/s while travelling left
HOLD = 0.95                     # time spent at each grab
PAUSE_LEFT = 0.2
RIGHT_DUR = 3.8                 # trip back to the right end
EASE = "0.42 0 0.58 1"
LINEAR = "0 0 1 1"

QUERY = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{
date contributionCount weekday}}}}}}"""


# --------------------------------------------------------------------------
# data
# --------------------------------------------------------------------------
def fetch(user, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": user}}).encode(),
        headers={"Authorization": f"bearer {token}",
                 "Content-Type": "application/json", "User-Agent": "crane-chart"})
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


# --------------------------------------------------------------------------
# animation helpers
# --------------------------------------------------------------------------
def _bez(x1, y1, x2, y2):
    def X(t):
        return 3 * (1 - t) ** 2 * t * x1 + 3 * (1 - t) * t * t * x2 + t ** 3

    def Y(t):
        return 3 * (1 - t) ** 2 * t * y1 + 3 * (1 - t) * t * t * y2 + t ** 3
    return X, Y


_EX, _EY = _bez(0.42, 0, 0.58, 1)


def time_for_progress(p):
    """Fraction of a segment's time at which the eased motion reaches progress p."""
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if _EY(mid) < p:
            lo = mid
        else:
            hi = mid
    return _EX((lo + hi) / 2)


def pass_time(seg, x):
    t1, t2, x1, x2 = seg
    p = min(max((x - x1) / (x2 - x1), 0.0), 1.0)
    return t1 + (t2 - t1) * time_for_progress(p)


def clean(points):
    """Sort (t, value) points, force strictly increasing times inside [0, T]."""
    pts = sorted(points, key=lambda p: p[0])
    out = []
    for t, v in pts:
        t = min(max(t, 0.0), T)
        if out and t <= out[-1][0]:
            t = out[-1][0] + 0.001
        out.append((t, v))
    if out[0][0] > 0:
        out.insert(0, (0.0, out[0][1]))
    if out[-1][0] < T:
        out.append((T, out[-1][1]))
    else:
        out[-1] = (T, out[-1][1])
    return out


def smil(attr, pts, spline=None, kind="animate", extra=""):
    pts = clean(pts)
    kt = ";".join(f"{t / T:.4f}" for t, _ in pts)
    vals = ";".join(str(v) for _, v in pts)
    mode = ""
    if spline:
        mode = (' calcMode="spline" keySplines="'
                + ";".join(spline for _ in pts[1:]) + '"')
    if kind == "discrete":
        mode = ' calcMode="discrete"'
    if kind == "transform":
        return (f'<animateTransform attributeName="transform" type="translate" '
                f'values="{vals}" keyTimes="{kt}"{mode} dur="{T}s" repeatCount="indefinite"/>')
    return (f'<animate attributeName="{attr}" values="{vals}" keyTimes="{kt}"{mode} '
            f'dur="{T}s" repeatCount="indefinite"{extra}/>')


# --------------------------------------------------------------------------
# plan the crane's cycle
# --------------------------------------------------------------------------
def xc(c):
    return X0 + c * PITCH + CELL / 2


def plan(days, user):
    rnd = random.Random(int(hashlib.md5(user.encode()).hexdigest()[:8], 16))
    nonzero = {c: [r for r in range(ROWS) if days.get((c, r), ("", 0))[1] > 0]
               for c in range(COLS)}
    grabs = []
    for lo, hi in ((3, 19), (20, 35), (36, 49)):
        pool = [c for c in range(lo, hi + 1) if nonzero[c]]
        if pool:
            c = rnd.choice(pool)
            grabs.append((c, rnd.choice(nonzero[c])))
    grabs.sort(reverse=True)                       # travelling right -> left

    left_end, right_end = xc(0), CX
    segs, arrivals = [], []                         # segs: (t1, t2, x1, x2)
    t, x = DEPART, right_end
    for c, r in grabs:
        xt = xc(c)
        dur = max(0.6, abs(x - xt) / SPEED)
        segs.append((t, t + dur, x, xt))
        t += dur
        arrivals.append(t)
        segs.append((t, t + HOLD, xt, xt))
        t += HOLD
        x = xt
    dur = max(0.6, abs(x - left_end) / SPEED)
    segs.append((t, t + dur, x, left_end))
    t += dur
    segs.append((t, t + PAUSE_LEFT, left_end, left_end))
    t += PAUSE_LEFT
    right_seg = (t, t + RIGHT_DUR, left_end, right_end)
    segs.append(right_seg)
    t_arrive_right = t + RIGHT_DUR
    return grabs, arrivals, segs, right_seg, t_arrive_right


# --------------------------------------------------------------------------
def build(user, total, days):
    top = max((n for _, n in days.values()), default=1)
    gw, gh = COLS * PITCH, ROWS * PITCH
    grabs, arrivals, segs, right_seg, t_arr_r = plan(days, user)
    left_moves = [s for s in segs if s[2] > s[3] and s[1] < right_seg[0]]
    grab_cols = {c: ta for (c, _), ta in zip(grabs, arrivals)}

    out = []
    add = out.append
    add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img" aria-label="{escape(str(total))} '
        f'contributions in the last year">')
    add(f"<title>{total} contributions in the last year by {escape(user)}</title>")
    css = ["text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}",
           ".ttl{font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;font-weight:700}"]
    for i, c in enumerate(PALETTE):
        css.append(f".l{i}{{fill:{c}}}")
    add("<style>" + "".join(css) + "</style>")
    add("<defs>"
        '<linearGradient id="wv" x1="0" x2="1" y1="0" y2="0">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity=".30"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="gc"><rect x="{X0 - 6}" y="{Y0 - 4}" width="{gw + 12}" '
        f'height="{gh + 8}" rx="6"/></clipPath>'
        f'<clipPath id="cc"><rect x="{CX - 14}" y="{BEAM + 3}" width="28" height="{H}"/>'
        "</clipPath></defs>")

    add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="14" '
        'fill="#0b0e11" stroke="#1f242b"/>')
    add(f'<text class="ttl" x="24" y="34" font-size="15" fill="#f0f3f6">'
        f'{total} contributions in the last year</text>')
    add(f'<text x="{W - 24}" y="34" font-size="10" fill="#5b6570" '
        f'text-anchor="end">@{escape(user)}</text>')

    # labels
    last = -10
    for col in range(COLS):
        first = next((days[(col, r)][0] for r in range(ROWS) if (col, r) in days), None)
        if not first:
            continue
        d = dt.date.fromisoformat(first)
        prev = next((days[(col - 1, r)][0] for r in range(ROWS) if (col - 1, r) in days), None)
        if (prev is None or dt.date.fromisoformat(prev).month != d.month) and col - last >= 3:
            add(f'<text x="{X0 + col * PITCH}" y="{Y0 - 8}" font-size="10" fill="#8b949e">'
                f'{MONTHS[d.month - 1]}</text>')
            last = col
    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        add(f'<text x="24" y="{Y0 + row * PITCH + 10}" font-size="9" fill="#6b7480">{name}</text>')

    # cells, one group per column: cleared when the crane passes going left,
    # dropped back into place when the crane passes going right
    for col in range(COLS):
        cells = [(r, days[(col, r)][1]) for r in range(ROWS) if (col, r) in days]
        if not cells:
            continue
        if col in grab_cols:
            t_clear = grab_cols[col] + 0.35
        else:
            mv = next((s for s in left_moves if s[3] <= xc(col) <= s[2]), None)
            t_clear = (pass_time(mv, xc(col)) if mv else DEPART) + 0.05
        t_back = pass_time(right_seg, xc(col))
        t_fade_end = t_clear + 0.25
        t_back = max(t_back, t_fade_end + 0.02)
        op = [(0, 1), (t_clear, 1), (t_fade_end, 0), (t_back, 0), (t_back + 0.4, 1), (T, 1)]
        ty = [(0, "0 0"), (t_fade_end, "0 0"), (t_back, "0 -22"), (t_back + 0.4, "0 0"), (T, "0 0")]
        add("<g>" + smil("opacity", op) + smil("", ty, kind="transform"))
        for r, n in cells:
            add(f'<rect class="l{level(n, top)}" x="{X0 + col * PITCH}" '
                f'y="{Y0 + r * PITCH}" width="{CELL}" height="{CELL}" rx="3"/>')
        add("</g>")

    # light wave
    shift = gw + 90
    add(f'<g clip-path="url(#gc)"><rect x="{X0 - 90}" y="{Y0 - 4}" width="90" '
        f'height="{gh + 8}" fill="url(#wv)">'
        + smil("", [(0, "0 0"), (SCAN_START, "0 0"), (SCAN_END, f"{shift} 0"), (T, f"{shift} 0")],
               kind="transform") + "</rect></g>")

    # tooltips on the busiest days, timed to the wave
    ranked = sorted(((n, c, r, d) for (c, r), (d, n) in days.items() if n > 0), reverse=True)
    picked = []
    for n, c, r, d in ranked:
        if all(abs(c - pc) >= 11 for _, pc, _, _ in picked):
            picked.append((n, c, r, d))
        if len(picked) == 6:
            break
    tip_w, tip_h, ty0 = 196, 24, Y0 + gh + 14
    for n, c, r, d in picked:
        x = xc(c)
        tp = SCAN_START + (x - X0 + 45) / shift * (SCAN_END - SCAN_START)
        tx = min(max(x - tip_w / 2, 24), W - 24 - tip_w)
        word = "contribution" if n == 1 else "contributions"
        op = [(0, 0), (tp - 0.1, 0), (tp, 1), (tp + 0.8, 1), (tp + 0.9, 0), (T, 0)]
        add(f'<g opacity="0">' + smil("opacity", op)
            + f'<line x1="{x:.1f}" y1="{Y0 + gh}" x2="{x:.1f}" y2="{ty0}" '
              'stroke="#f3efe6" stroke-opacity=".6"/>'
              f'<rect x="{tx:.1f}" y="{ty0}" width="{tip_w}" height="{tip_h}" rx="5" fill="#f3efe6"/>'
              f'<text x="{tx + tip_w / 2:.1f}" y="{ty0 + 16}" font-size="11" fill="#14181d" '
              f'text-anchor="middle">{n} {word} on {fmt_date(d)}</text></g>')

    # beam, posts, platform
    add(f'<rect x="22" y="{BEAM}" width="{W - 44}" height="3" rx="1.5" fill="#2a3139"/>')
    for px in (22, W - 22):
        add(f'<rect x="{px - 1}" y="{BEAM}" width="2" height="{H - BEAM - 20}" fill="#151a20"/>')
    add(f'<rect x="{CX - 24}" y="{LIFT_MAX + BEAM + 49}" width="48" height="5" rx="2" fill="#2a3139"/>')
    for dx, col in ((-20, "#4e8d3a"), (-6, "#ffd24a"), (8, "#ff8a2a")):
        add(f'<rect x="{CX + dx}" y="{LIFT_MAX + BEAM + 40}" width="10" height="9" rx="2" fill="{col}"/>')

    # crane x(t)
    pts_x = [(0, CX - CX), (DEPART, 0)]
    splines = []
    xs = [(0.0, 0.0), (DEPART, 0.0)]
    for t1, t2, x1, x2 in segs:
        xs.append((t2, x2 - CX))
    xs.append((T, 0.0))
    xs = clean(xs)
    # one spline per interval: eased while moving, linear while holding
    kinds = []
    for i in range(1, len(xs)):
        kinds.append(EASE if abs(xs[i][1] - xs[i - 1][1]) > 0.5 else LINEAR)
    kt = ";".join(f"{t / T:.4f}" for t, _ in xs)
    vals = ";".join(f"{v:.1f} 0" for _, v in xs)
    crane_anim = (f'<animateTransform attributeName="transform" type="translate" values="{vals}" '
                  f'keyTimes="{kt}" calcMode="spline" keySplines="{";".join(kinds)}" '
                  f'dur="{T}s" repeatCount="indefinite"/>')

    # claw height and carried block
    dy = [(0, 0), (1.0, 0), (2.5, LIFT_MAX), (3.1, LIFT_MAX), (5.3, 0)]
    cube_op = [(0, 0), (3.0, 0), (3.1, 1), (5.5, 1), (5.6, 0)]
    cube_fill = [(0, PALETTE[3])]
    for i, ((c, r), ta) in enumerate(zip(grabs, arrivals)):
        dyg = (Y0 + r * PITCH + CELL / 2) - (BEAM + 40)
        dy += [(ta, 0), (ta + 0.3, dyg), (ta + 0.45, dyg), (ta + 0.75, 0)]
        n = days[(c, r)][1]
        cube_fill.append((ta + 0.35, PALETTE[level(n, top)]))
        if i == 0:
            cube_op += [(ta + 0.3, 0), (ta + 0.38, 1)]
    if grabs:
        cube_op += [(t_arr_r + 1.15, 1), (t_arr_r + 1.25, 0)]
    dy += [(t_arr_r + 0.2, 0), (t_arr_r + 1.0, LIFT_MAX), (t_arr_r + 1.2, LIFT_MAX), (t_arr_r + 2.0, 0)]
    dy_vals = [(t, f"0 {v:.1f}") for t, v in dy]

    hub = BEAM + 20
    add("<g>" + crane_anim)
    add('<g clip-path="url(#cc)"><g>'
        + smil("", dy_vals, spline=EASE, kind="transform")
        + f'<line x1="{CX}" y1="{BEAM - 120}" x2="{CX}" y2="{hub}" stroke="#9aa3ad" stroke-width="1.5"/>'
        f'<rect x="{CX - 6}" y="{hub}" width="12" height="7" rx="2" fill="#ffc933"/>'
        f'<path d="M{CX - 5},{hub + 7} C{CX - 14},{hub + 14} {CX - 12},{hub + 23} {CX - 3},{hub + 25}" '
        'fill="none" stroke="#ff8a2a" stroke-width="2.5" stroke-linecap="round"/>'
        f'<path d="M{CX + 5},{hub + 7} C{CX + 14},{hub + 14} {CX + 12},{hub + 23} {CX + 3},{hub + 25}" '
        'fill="none" stroke="#ff8a2a" stroke-width="2.5" stroke-linecap="round"/>'
        f'<rect x="{CX - 4}" y="{hub + 16}" width="8" height="8" rx="2" fill="{PALETTE[3]}" opacity="0">'
        + smil("opacity", cube_op)
        + smil("fill", cube_fill, kind="discrete")
        + "</rect></g></g>")
    add(f'<rect x="{CX - 18}" y="{BEAM - 12}" width="36" height="16" rx="3" fill="#ffc933"/>'
        f'<rect x="{CX - 18}" y="{BEAM - 12}" width="36" height="5" rx="3" fill="#ffe27a"/>'
        f'<rect x="{CX - 7}" y="{BEAM - 6}" width="14" height="5" rx="1" fill="#20262d"/>'
        f'<circle cx="{CX - 10}" cy="{BEAM + 4}" r="3" fill="#20262d" stroke="#ffc933"/>'
        f'<circle cx="{CX + 10}" cy="{BEAM + 4}" r="3" fill="#20262d" stroke="#ffc933"/>')
    add("</g>")

    # footer + legend
    add(f'<text x="24" y="{H - 10}" font-size="10" fill="#5b6570">'
        'The crane takes blocks from the year and drops every day back into place.</text>')
    more_x = W - 24
    sq_end = more_x - 34
    sq_start = sq_end - len(PALETTE) * PITCH + 3
    add(f'<text x="{sq_start - 6}" y="{H - 10}" font-size="10" fill="#5b6570" text-anchor="end">Less</text>')
    for i in range(len(PALETTE)):
        add(f'<rect class="l{i}" x="{sq_start + i * PITCH}" y="{H - 20}" width="{CELL}" height="{CELL}" rx="3"/>')
    add(f'<text x="{more_x}" y="{H - 10}" font-size="10" fill="#5b6570" text-anchor="end">More</text>')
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
