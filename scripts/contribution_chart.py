"""Draw the last year of GitHub contributions as an SVG.

Reads the contributionCalendar GraphQL response on stdin, writes the SVG to stdout.
"""

import json
import math
import sys
from datetime import date

WIDTH, HEIGHT = 840, 270
LEFT, RIGHT, TOP, BASE = 28, WIDTH - 28, 90, 226
BG, EDGE, INK, MUTED, BLUE = "#1a1b26", "#292e42", "#c0caf5", "#9aa5ce", "#7aa2f7"
FONT = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace"


def weekly_totals(weeks):
    """Total each finished calendar week.

    Blocks counted back from today would regroup past days on every run, so old peaks
    would change daily. The last week always holds today, so it is never finished.
    """
    finished = [week["contributionDays"] for week in weeks[:-1] if len(week["contributionDays"]) == 7]
    return [(date.fromisoformat(days[-1]["date"]), sum(day["contributionCount"] for day in days)) for days in finished]


def smooth_path(points):
    """Monotone cubic curve: it never rises above or dips below the real values."""
    step = points[1][0] - points[0][0]
    slopes = [(b[1] - a[1]) / step for a, b in zip(points, points[1:])]
    inner = [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(slopes, slopes[1:])]
    tangents = [slopes[0], *inner, slopes[-1]]
    path = f"M{points[0][0]:.1f},{points[0][1]:.1f}"
    for (x0, y0), (x1, y1), m0, m1 in zip(points, points[1:], tangents, tangents[1:]):
        third = step / 3
        path += f"C{x0 + third:.1f},{y0 + m0 * third:.1f} {x1 - third:.1f},{y1 - m1 * third:.1f} {x1:.1f},{y1:.1f}"
    return path


def text(x, y, content, size, fill=MUTED, anchor="start", weight=400):
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
        f'text-anchor="{anchor}" font-weight="{weight}">{content}</text>'
    )


def render(total, weeks):
    values = [value for _, value in weeks]
    ceiling = max(100, math.ceil(max(values) / 100) * 100)
    points = [
        (LEFT + i * (RIGHT - LEFT) / (len(values) - 1), BASE - value / ceiling * (BASE - TOP))
        for i, value in enumerate(values)
    ]
    line = smooth_path(points)
    peak = values.index(max(values))
    peak_x, peak_y = points[peak]
    peak_anchor = "start" if peak_x < LEFT + 60 else "end" if peak_x > RIGHT - 60 else "middle"
    months = "".join(
        text(points[i][0], BASE + 22, weeks[i][0].strftime("%b"), 11, anchor="middle")
        for i in range(1, len(weeks) - 1)
        if weeks[i][0].month != weeks[i - 1][0].month
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{total:,} GitHub contributions in the last year">
<defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BLUE}" stop-opacity=".55"/><stop offset="1" stop-color="{BLUE}" stop-opacity=".03"/></linearGradient></defs>
<style>text{{font-family:{FONT}}}</style>
<rect x=".5" y=".5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="10" fill="{BG}" stroke="{EDGE}"/>
<text x="{LEFT}" y="46" font-size="26" font-weight="600" fill="{INK}">{total:,}<tspan dx="10" font-size="13" font-weight="400" fill="{MUTED}">contributions in the last year</tspan></text>
<line x1="{LEFT}" x2="{RIGHT}" y1="{BASE}" y2="{BASE}" stroke="{EDGE}"/>
<path d="{line}L{RIGHT},{BASE}L{LEFT},{BASE}Z" fill="url(#fill)"/>
<path d="{line}" fill="none" stroke="{BLUE}" stroke-width="2" stroke-linejoin="round"/>
<circle cx="{peak_x:.1f}" cy="{peak_y:.1f}" r="5" fill="{BLUE}" stroke="{BG}" stroke-width="2"/>
{text(peak_x, peak_y - 13, f"{values[peak]:,} in one week", 12, INK, peak_anchor)}
{months}
</svg>
"""


def main():
    calendar = json.load(sys.stdin)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    sys.stdout.write(render(calendar["totalContributions"], weekly_totals(calendar["weeks"])))


if __name__ == "__main__":
    main()
