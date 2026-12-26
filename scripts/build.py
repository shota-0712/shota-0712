"""assets/ の header・stats・snake を作る。標準ライブラリだけで動く。

GITHUB_TOKEN と GITHUB_LOGIN を環境変数で渡す。
"""
import json
import os
import urllib.request
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
BG, TEXT, MUTED, ACCENT = "#0a1722", "#f2f7f8", "#93a7b1", "#35c2cf"
LEVELS = {
    "NONE": "#142634", "FIRST_QUARTILE": "#12495a", "SECOND_QUARTILE": "#1a7285",
    "THIRD_QUARTILE": "#279dad", "FOURTH_QUARTILE": ACCENT,
}
FONT = "ui-sans-serif,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"


def wave(y, amp, color, sec, op):
    """横に2周期ぶん描き、1周期ずらすと継ぎ目なく繰り返す。"""
    d = f"M0 {y}" + "".join(f" q240 {-amp} 480 0 t480 0" for _ in range(2)) + " V300 H0Z"
    return f'<path class="w" style="animation-duration:{sec}s" d="{d}" fill="{color}" opacity="{op}"/>'


def header():
    lines = ["From data to decisions.", "From ideas to products.", "Causal inference / Bayesian statistics", "Next.js / TypeScript / Supabase"]
    each, total = 4, 4 * len(lines)
    q = 100 / len(lines)
    typed = "".join(
        f'<text class="t" x="480" y="172" text-anchor="middle" font-size="30" fill="#d9f3f7" style="animation-delay:{i * each}s">{t}</text>'
        for i, t in enumerate(lines))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 300" font-family="{FONT}">
<style>
.w{{animation:w linear infinite}}@keyframes w{{to{{transform:translateX(-960px)}}}}
.t{{opacity:0;animation:t {total}s linear infinite}}
@keyframes t{{0%{{opacity:1;clip-path:inset(0 100% 0 0);animation-timing-function:steps(28)}}{q * .35:.1f}%{{opacity:1;clip-path:inset(0 0 0 0)}}{q - 1:.1f}%{{opacity:1;clip-path:inset(0 0 0 0)}}{q:.1f}%,100%{{opacity:0;clip-path:inset(0 0 0 0)}}}}
@media(prefers-reduced-motion:reduce){{.w,.t{{animation:none}}.t:nth-of-type(2){{opacity:1}}}}
</style>
<defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="#07131f"/><stop offset="1" stop-color="#0d3b4f"/></linearGradient><clipPath id="r"><rect width="960" height="300" rx="14"/></clipPath></defs>
<g clip-path="url(#r)"><rect width="960" height="300" fill="url(#g)"/>
{wave(236, 60, "#15627a", 17, .55)}{wave(252, 46, "#1c8aa0", 12, .5)}{wave(270, 34, "#35c2cf", 8, .55)}
<text x="480" y="118" text-anchor="middle" font-size="64" font-weight="700" letter-spacing="-1.5" fill="#fff">Shota Horie</text>
{typed}</g>
</svg>
'''


def stats(user):
    c = user["contributionsCollection"]
    days = [d for w in c["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    best = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        best = max(best, run)
    nums = [(c["contributionCalendar"]["totalContributions"], "contributions"),
            (sum(1 for d in days if d["contributionCount"]), "active days"), (best, "longest streak")]
    left = "".join(
        f'<text x="{40 + i * 150}" y="118" font-size="44" font-weight="700" fill="{TEXT}">{n:,}</text><text x="{40 + i * 150}" y="146" font-size="16" fill="{MUTED}">{t}</text>'
        for i, (n, t) in enumerate(nums))
    month = {}
    for d in days:
        month[d["date"][:7]] = month.get(d["date"][:7], 0) + d["contributionCount"]
    last = sorted(month)[-12:]
    peak = max(month[m] for m in last) or 1
    bars = "".join(
        f'<rect x="{522 + i * 34}" y="{140 - max(2, 76 * month[m] / peak):.1f}" width="22" height="{max(2, 76 * month[m] / peak):.1f}" rx="3" fill="{ACCENT if month[m] else LEVELS["NONE"]}"/>'
        f'<text x="{533 + i * 34}" y="160" text-anchor="middle" font-size="13" fill="{MUTED}">{int(m[5:])}</text>'
        for i, m in enumerate(last))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 184" font-family="{FONT}">
<rect width="960" height="184" rx="14" fill="{BG}"/>
<text x="40" y="46" font-size="17" fill="{ACCENT}">Last 12 months</text><text x="520" y="46" font-size="17" fill="{ACCENT}">Contributions by month</text>
{left}{bars}
</svg>
'''


def fetch():
    q = ("query($l:String!){user(login:$l){contributionsCollection{contributionCalendar"
         "{totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": q, "variables": {"l": os.environ["GITHUB_LOGIN"]}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-readme"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    return body["data"]["user"]


def snake(cal):
    weeks, s, x0, y0 = cal["weeks"], 16, 56, 36
    path = [(w, d) for w in range(len(weeks)) for d in (range(7) if w % 2 == 0 else range(6, -1, -1))]
    order = {c: i for i, c in enumerate(path)}
    sec, last = 48, len(path) - 1

    def pct(i):
        return i / last * 94  # 残り6%で草を元に戻す

    cells, css = [], []
    for w, week in enumerate(weeks):
        for day in week["contributionDays"]:
            d, lv = day["weekday"], day["contributionLevel"]
            i, anim = order[(w, d)], ""
            if lv != "NONE":
                p = pct(i)
                css.append(f'@keyframes c{i}{{0%,{p:.2f}%{{fill:{LEVELS[lv]}}}{p + .1:.2f}%,97%{{fill:{LEVELS["NONE"]}}}100%{{fill:{LEVELS[lv]}}}}}')
                anim = f' style="animation:c{i} {sec}s linear infinite"'
            cells.append(f'<rect x="{x0 + w * s}" y="{y0 + d * s}" width="12" height="12" rx="2.5" fill="{LEVELS[lv]}"{anim}/>')
    turns = [i for i, (_, d) in enumerate(path) if d in (0, 6)]
    css.append("@keyframes m{" + "".join(
        f"{pct(i):.2f}%{{transform:translate({path[i][0] * s}px,{path[i][1] * s}px)}}" for i in turns)
        + f"100%{{transform:translate({path[-1][0] * s}px,{path[-1][1] * s}px)}}}}")
    lag = sec * .94 / last
    body = "".join(
        f'<rect class="s" x="{x0 + k * .6:.1f}" y="{y0 + k * .6:.1f}" width="{12 - k * 1.2:.1f}" height="{12 - k * 1.2:.1f}" rx="3.5" fill="{TEXT}" style="animation-delay:{k * lag:.3f}s"/>'
        for k in range(5))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 180" font-family="{FONT}">
<style>.s{{animation:m {sec}s linear infinite}}{"".join(css)}@media(prefers-reduced-motion:reduce){{rect{{animation:none!important}}.s{{display:none}}}}</style>
<rect width="960" height="180" rx="14" fill="{BG}"/>
{"".join(cells)}{body}
</svg>
'''


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    user = fetch()
    (ASSETS / "snake.svg").write_text(snake(user["contributionsCollection"]["contributionCalendar"]))
    (ASSETS / "stats.svg").write_text(stats(user))
    (ASSETS / "header.svg").write_text(header())
