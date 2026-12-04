#!/usr/bin/env python3
"""Render the GitHub profile cards (cards/*.svg), README.md and a local preview.html.

Stdlib only. Run from anywhere:  python scripts/render_cards.py

Design system (one set of rules for every card):
- Every card exists twice, -light and -dark, and README picks one with <picture>, so the cards
  match GitHub's own light or dark page.
- Same surface, corner radius (20), inner padding (36) and hairline on every card. No gradients,
  no illustrations: type, numbers and one bar chart.
- Type scale: eyebrow 11 caps, body 15, title 22, numbers 40, name 60.
  Sans = Inter Tight, accent = Instrument Serif italic.
- One accent: a lime dot in front of every eyebrow, and the lime scale of the year heatmap.

Daily numbers come from data/activity.json:
  {"label": "...", "unit": "...", "source": "...", "updated": "YYYY-MM-DD",
   "days": [{"date": "YYYY-MM-DD", "count": n}, ...]}
The stats card shows the last 365 days as a GitHub-style heatmap. Without the file it is left out.

Fonts: GitHub shows README images through <img>, so an SVG cannot load web fonts.
Put the woff2 files listed in FONT_FILES in fonts/ and they are embedded as base64.
Without them the cards fall back to system fonts.
"""
import base64
import datetime as dt
import json
import os
import pathlib
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
CARDS = ROOT / "cards"
FONTS = ROOT / "fonts"
ACTIVITY = pathlib.Path(os.environ.get("ACTIVITY_FILE", ROOT / "data" / "activity.json"))  # env: layout tests only

LINKEDIN = "https://www.linkedin.com/in/jonathan-ahlbom/"
SPOTIFY = "https://open.spotify.com/show/033tbgENlXmVD9ok6SQHRh"
APPLE = "https://podcasts.apple.com/us/podcast/delta-samtal-om-ai-och-f%C3%B6r%C3%A4ndring/id1896885698"

# ---------------------------------------------------------------- content
# Only the owner's own words and facts. Change text here, then re-run the script.

HERO_LINES = [
    "I explore the frontier of AI and the interaction between humans and AI:",
    "agentic workflows, processes and the orchestration of agents.",
    "I have run tech teams for many years. Now I run teams of agents.",
]
ROLE = "AI explorer · AI engineer · AI builder · AI leader"

THEMES = [
    ("People & AI", [
        "Human–AI interaction",
        "Human–robot interaction",
        "The interfaces between them",
        "AI leadership",
        "AI engineering",
    ]),
    ("The frontier", [
        "Human–AI communication",
        "Human processes to AI",
        "How AI changes us",
        "Teaching how to use AI",
        "Superintelligence",
        "AGI and Singularity",
    ]),
    ("Building with agents", [
        "Agents, swarms and harness",
        "Agentic workflows",
        "AI software factories",
        "Memory systems and AI wikis",
        "Self-learning systems",
    ]),
]

# Headline: sans part + serif part. Lines follow under it.
BACKGROUND_HEAD = ("An entrepreneur my entire life. ", "7 startups.")
BACKGROUND = [
    "Software and hardware startups, from humanoid robots to transparent solar cells.",
    "Now I work in the middle of the Swedish innovation ecosystem.",
    "In the land between technology and people: how do we interact as humans and how do we interact with AI.",
]
BACKGROUND_TEXT = "".join(BACKGROUND_HEAD) + " " + " ".join(BACKGROUND)

# ---------------------------------------------------------------- design tokens

MODES = {
    "light": {
        "surface": "#f5f5f3", "line": "#e4e4e1", "ink": "#0a0a0a", "soft": "#3a3a3a", "muted": "#6b6b6b",
        "dot": "#ddf247", "dot_ring": "#0a0a0a",
        # Level 1 must stand out clearly from "no activity", as in GitHub's own calendar.
        "heat": ["#e6e6e2", "#d2e670", "#adc526", "#7c8f10", "#4d5a00"],
    },
    "dark": {
        "surface": "#141414", "line": "#262626", "ink": "#f2f2ef", "soft": "#d4d4d4", "muted": "#a3a3a3",
        "dot": "#ddf247", "dot_ring": "none",
        "heat": ["#232323", "#5a6819", "#8da221", "#bad230", "#ddf247"],
    },
}
SANS = "'Inter Tight', 'Helvetica Neue', 'Segoe UI', Arial, sans-serif"
SERIF = "'Instrument Serif', 'Iowan Old Style', Georgia, 'Times New Roman', serif"
FONT_FILES = [
    ("Inter Tight", 400, "normal", "InterTight-Regular.woff2"),
    ("Inter Tight", 500, "normal", "InterTight-Medium.woff2"),
    ("Instrument Serif", 400, "italic", "InstrumentSerif-Italic.woff2"),
]

W = 840   # GitHub's README column is about 838 px wide on desktop.
M = 6     # Margin baked into every card, so neighbouring cards get a 12 px gap.
P = 36    # Inner padding, from the card edge. Text starts at M + P.
X0 = M + P
EYEBROW_Y = 54


# ---------------------------------------------------------------- helpers

def esc(s):
    return escape(s, {'"': "&quot;"})


def font_css():
    out = []
    for family, weight, style, name in FONT_FILES:
        path = FONTS / name
        if path.exists():
            data = base64.b64encode(path.read_bytes()).decode()
            out.append(f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:{style};"
                       f"src:url(data:font/woff2;base64,{data}) format('woff2');}}")
    return "".join(out)


def svg(w, h, body, label, css=""):
    style = (font_css() + f".s{{font-family:{SANS}}}"
             + f".f{{font-family:{SERIF};font-style:italic;font-weight:400}}" + css
             + "@media (prefers-reduced-motion: reduce){*{animation:none!important}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(label)}"><title>{esc(label)}</title><style>{style}</style>{body}</svg>\n')


def text(x, y, s, size, fill, cls="s", weight=400, ls=0, anchor="start"):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    l = f' letter-spacing="{ls}"' if ls else ""
    return (f'<text class="{cls}" x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}"{l}{a}>{esc(s)}</text>')


def card(w, h, t):
    return (f'<rect x="{M + 0.5}" y="{M + 0.5}" width="{w - 2 * M - 1}" height="{h - 2 * M - 1}" rx="20" '
            f'fill="{t["surface"]}" stroke="{t["line"]}"/>')


def eyebrow(t, label, right=None, w=W):
    out = (f'<circle cx="{X0 + 3.5}" cy="{EYEBROW_Y - 4}" r="3.5" fill="{t["dot"]}" '
           f'stroke="{t["dot_ring"]}" stroke-width="0.75"/>')
    out += text(X0 + 15, EYEBROW_Y, label.upper(), 11, t["muted"], weight=500, ls=1.4)
    if right:
        out += text(w - M - P, EYEBROW_Y, right.upper(), 11, t["muted"], weight=500, ls=1.4, anchor="end")
    return out


def fmt(n):
    return f"{round(n):,}".replace(",", " ")


# ---------------------------------------------------------------- cards

def hero(t):
    h = 286
    body = card(W, h, t) + eyebrow(t, ROLE)
    body += (f'<text x="{X0 - 2}" y="132" fill="{t["ink"]}"><tspan class="s" font-size="60" font-weight="500" '
             f'letter-spacing="-2">Jonathan </tspan><tspan class="f" font-size="66">Ahlbom</tspan></text>')
    for i, line in enumerate(HERO_LINES):
        body += text(X0, 186 + i * 24, line, 16, t["soft"] if i < 2 else t["muted"])
    return svg(W, h, body, f"Jonathan Ahlbom. {ROLE}. " + " ".join(HERO_LINES))


def levels(counts):
    """GitHub-style levels 0-4: 0 = none, 1-4 = quartiles of the days with activity."""
    nz = sorted(c for c in counts if c > 0)
    if not nz:
        return lambda c: 0
    q = [nz[int(len(nz) * f)] for f in (0.25, 0.5, 0.75)]
    return lambda c: 0 if c <= 0 else 1 + sum(c > x for x in q)


def stats(t, d):
    """One year as a GitHub-style heatmap (columns = weeks from Sunday, rows = days), in our colours."""
    h = 340
    days = {dt.date.fromisoformat(x["date"]): x["count"] for x in d["days"]}
    last = max(days)
    first = last - dt.timedelta(days=364)
    year = [days.get(first + dt.timedelta(days=i), 0) for i in range(365)]
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)  # back to Sunday
    ncols = (last - start).days // 7 + 1
    first = max(min(days), start)  # GitHub's calendar fills its first week; draw what the data has

    total = d.get("total", sum(year))  # GitHub's own "in the last year" number when the data has it
    weekly = [sum(year[i:i + 7]) for i in range(0, 365, 7)]

    body = card(W, h, t) + eyebrow(t, d["label"], right="Last 12 months")
    numbers = [
        (fmt(total), f"{d['unit']} in a year"),
        (fmt(total / 52.14), "a week on average"),
        (fmt(max(weekly)), "in the best week"),
    ]
    col = (W - 2 * X0) / len(numbers)
    for i, (big, small) in enumerate(numbers):
        x = round(X0 + i * col, 1)
        body += text(x, 112, big, 40, t["ink"], cls="f")
        body += text(x, 134, small, 13, t["muted"])

    gx0, gy0 = X0 + 30, 186
    step = (W - X0 - gx0) / ncols
    cell = step - 3
    lvl = levels(year)
    for label_row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        body += text(X0, round(gy0 + label_row * step + cell - 1.5, 1), name, 10, t["muted"])
    last_month = None
    cells = []
    for col_i in range(ncols):
        for row in range(7):
            day = start + dt.timedelta(days=col_i * 7 + row)
            if day > last:
                continue
            if row == 0 or day == start:
                m = day.strftime("%b")
                if day.day <= 7 and m != last_month and col_i < ncols - 2:
                    body += text(round(gx0 + col_i * step, 1), gy0 - 10, m, 10, t["muted"])
                    last_month = m
            c = days.get(day, 0) if day >= first else 0
            fill = t["heat"][lvl(c)] if day >= first else t["heat"][0]
            cells.append(f'<rect x="{gx0 + col_i * step:.1f}" y="{gy0 + row * step:.1f}" '
                         f'width="{cell:.1f}" height="{cell:.1f}" rx="2.5" fill="{fill}"/>')
    body += f'<g class="grid">{"".join(cells)}</g>'

    ly = round(gy0 + 7 * step + 22, 1)
    lx = W - M - P
    sw = 11
    legend_x = lx - 5 * (sw + 3) - 34
    body += text(round(legend_x - 8, 1), round(ly + 9, 1), "Less", 10, t["muted"], anchor="end")
    for i in range(5):
        body += (f'<rect x="{legend_x + i * (sw + 3):.1f}" y="{ly}" width="{sw}" height="{sw}" rx="2.5" '
                 f'fill="{t["heat"][i]}"/>')
    body += text(lx, round(ly + 9, 1), "More", 10, t["muted"], anchor="end")
    body += text(X0, round(ly + 9, 1), d["source"], 10, t["muted"])

    css = ".grid{animation:fade 1.2s ease-out both}@keyframes fade{from{opacity:0}}"
    label = (f'{d["label"]}: {total} {d["unit"]} in the last 12 months, about {total / 52.14:.0f} a week, '
             f'{max(weekly)} in the best week.')
    return svg(W, h, body, label, css)


CW, CH = 280, 286


def theme(t, n, name, items):
    body = card(CW, CH, t)
    body += (f'<circle cx="{M + 30 + 3.5}" cy="{EYEBROW_Y - 4}" r="3.5" fill="{t["dot"]}" '
             f'stroke="{t["dot_ring"]}" stroke-width="0.75"/>')
    body += text(M + 30 + 15, EYEBROW_Y, f"EXPLORE · PART {n:02d}", 11, t["muted"], weight=500, ls=1.4)
    body += text(M + 30, 96, name, 22, t["ink"], weight=500, ls=-0.4)
    for i, item in enumerate(items):
        y = 132 + i * 23
        body += text(M + 30, y, item, 14, t["soft"])
    return svg(CW, CH, body, f"{name}: " + ", ".join(items) + ".")


def background(t):
    h = 252
    body = card(W, h, t) + eyebrow(t, "Background")
    sans, serif = BACKGROUND_HEAD
    body += (f'<text x="{X0 - 1}" y="112" fill="{t["ink"]}"><tspan class="s" font-size="34" font-weight="500" '
             f'letter-spacing="-0.8">{sans}</tspan><tspan class="f" font-size="38">{serif}</tspan></text>')
    for i, line in enumerate(BACKGROUND):
        body += text(X0, 160 + i * 26, line, 16, t["soft"])
    return svg(W, h, body, "Background. " + BACKGROUND_TEXT)


# ---------------------------------------------------------------- README + preview

def load_weekly():
    if not ACTIVITY.exists():
        return None
    return json.loads(ACTIVITY.read_text(encoding="utf-8"))


def pic(slug, alt, width="100%", mode=None):
    if mode:
        return f'<img src="./cards/{slug}-{mode}.svg" width="{width}" alt="{esc(alt)}" />'
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="./cards/{slug}-dark.svg" />'
            f'<img src="./cards/{slug}-light.svg" width="{width}" alt="{esc(alt)}" /></picture>')


def block(weekly, mode=None):
    lines = ['<div align="center">',
             f'<a href="{LINKEDIN}">' + pic("hero", f"Jonathan Ahlbom. {ROLE}. " + " ".join(HERO_LINES),
                                            mode=mode) + "</a><br>"]
    if weekly:
        lines.append(pic("stats", f'{weekly["label"]}, day by day for the last 12 months', mode=mode) + "<br>")
    lines.append("".join(pic(f"theme-{i + 1}", f"{name}: " + ", ".join(items), "33.333%", mode)
                         for i, (name, items) in enumerate(THEMES)) + "<br>")
    lines.append(pic("background", "Background. " + BACKGROUND_TEXT, mode=mode))
    lines += [
        "</div>",
        "",
        '<p align="center">',
        f'<a href="{LINKEDIN}">LinkedIn</a> &nbsp;·&nbsp; '
        f'Podcast <i>Delta</i> (in Swedish) on <a href="{SPOTIFY}">Spotify</a> and <a href="{APPLE}">Apple Podcasts</a>',
        "</p>",
    ]
    if weekly:
        lines.append(f'<p align="center"><sub>Activity updated {weekly["updated"]}.</sub></p>')
    return "\n".join(lines) + "\n"


README_HEAD = """<!-- The cards are SVG images drawn by scripts/render_cards.py. Edit the script, not the SVGs.
     Keep the block below free of blank lines and keep the theme cards on one line with no
     spaces between them, or GitHub adds gaps. -->
"""

PREVIEW = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Profile preview</title>
<style>
body{{margin:0;font:14px -apple-system,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif;display:flex;gap:24px;justify-content:center;padding:24px;background:#888}}
.col{{width:838px;padding:24px;border-radius:6px}}
.dark{{background:#0d1117;color:#e6edf3;border:1px solid #30363d}} .light{{background:#fff;color:#1f2328;border:1px solid #d1d9e0}}
.col p{{text-align:center}} a{{color:#4493f8;text-decoration:none}} img{{vertical-align:top}} sub{{font-size:12px;opacity:.7}}
h6{{margin:0 0 12px;font-weight:400;opacity:.6}}
</style></head><body>
<div class="col dark"><h6>GitHub dark</h6>{dark}</div>
<div class="col light"><h6>GitHub light</h6>{light}</div>
</body></html>
"""


def main():
    CARDS.mkdir(exist_ok=True)
    for old in CARDS.glob("*.svg"):
        old.unlink()
    weekly = load_weekly()
    count = 0
    for mode, t in MODES.items():
        files = {"hero": hero(t), "background": background(t)}
        for i, (name, items) in enumerate(THEMES):
            files[f"theme-{i + 1}"] = theme(t, i + 1, name, items)
        if weekly:
            files["stats"] = stats(t, weekly)
        for slug, content in files.items():
            (CARDS / f"{slug}-{mode}.svg").write_text(content, encoding="utf-8")
            count += 1
    (ROOT / "README.md").write_text(README_HEAD + block(weekly), encoding="utf-8")
    (ROOT / "preview.html").write_text(
        PREVIEW.format(dark=block(weekly, "dark"), light=block(weekly, "light")), encoding="utf-8")
    embedded = [n for _, _, _, n in FONT_FILES if (FONTS / n).exists()]
    print(f"wrote {count} cards, README.md, preview.html; weekly data: {'yes' if weekly else 'no'}; "
          f"fonts embedded: {embedded or 'none (system fallback)'}")


if __name__ == "__main__":
    main()
