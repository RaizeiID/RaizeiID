"""Build the responsive Leva dashboard and contribution trail from public data."""
import argparse
from datetime import timedelta
from html import escape
import json
from pathlib import Path
from xml.etree import ElementTree

from render_profile_v3 import collect, label, language_summary, percentage, streak, validate, write

ROOT = Path(__file__).resolve().parents[1] / "assets/profile-v4"
DATA = "data/public-snapshot.json"
FONT = "Cascadia Mono, Consolas, DejaVu Sans Mono, monospace"


def svg(title, width, height, background, content):
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img">',
        f'<title>{escape(title)}</title>',
        f'<rect width="{width}" height="{height}" rx="10" fill="{background}"/>',
        f'<g font-family="{FONT}">', *content, '</g></svg>\n',
    ])


def dashboard(days, repos, theme, mobile):
    width = 360 if mobile else 960
    margin = 16 if mobile else 26
    panel = width if mobile else width // 2
    ink, muted, accent = theme["text"], theme["muted"], theme["primary"]
    rule = theme["border"]
    parts = []

    def text(value, x, y, size=14, color=ink, align="start", weight=500):
        parts.append(label(value, x, y, size, color=color, align=align, weight=weight))

    def line(x, y, end, bottom):
        parts.append(f'<path d="M{x} {y}L{end} {bottom}" stroke="{rule}"/>')

    summary = language_summary(repos)
    sources = sum(bool(repo["languages"]) for repo in repos.values())
    total_bytes = sum(row[2] for row in summary)
    left_height = max(236, 91 + len(summary) * 37)
    right = 0 if mobile else panel
    top = left_height if mobile else 0
    text("Language Matrix", margin, 34, 18, accent, weight=700)
    text("REPOS", panel - margin - 81, 34, 12, muted, "end")
    text("BYTES", panel - margin, 34, 12, muted, "end")
    line(margin, 49, panel - margin, 49)
    marks = {"Python": "Py", "Batchfile": ">_", "PowerShell": "PS", "JavaScript": "JS"}
    for index, (name, count, size, _) in enumerate(summary):
        y = 75 + 37 * index
        parts.append(f'<rect x="{margin}" y="{y-15}" width="25" height="21" rx="4" '
                     f'fill="none" stroke="{accent}" stroke-opacity=".55"/>')
        text(marks.get(name, name[:2]), margin + 12.5, y, 12, accent, "middle", 700)
        visible = name if len(name) < 17 else name[:15] + "…"
        text(visible, margin + 35, y, 14)
        text(f"{count}/{sources}", panel - margin - 81, y, 14, ink, "end")
        text(percentage(size, total_bytes), panel - margin, y, 14, muted, "end")
        track = panel - 2 * margin - 35
        for length, color in [(track, rule), (track * count / sources, accent)]:
            parts.append(f'<rect x="{margin+35}" y="{y+9}" width="{length:.2f}" '
                         f'height="3" rx="1.5" fill="{color}"/>')
    if mobile:
        line(margin, top, width - margin, top)
    else:
        line(panel, 20, panel, left_height - 20)
    text("Signal Telemetry", right + margin, top + 34, 18, accent, weight=700)
    text(days[-1][0].isoformat(), width - margin, top + 34, 12, muted, "end")
    line(right + margin, top + 49, width - margin, top + 49)
    current, longest = streak(days)
    metrics = [
        ("Contributions", sum(n for _, n in days)), ("Active days", sum(n > 0 for _, n in days)),
        ("Source repos", sources), ("Languages", len(summary)),
        ("Streak now", f"{current}d"), ("Best streak", f"{longest}d"),
        ("Stars", sum(r["stars"] for r in repos.values())), ("Last 7 days", sum(n for _, n in days[-7:])),
    ]
    for index, (key, value) in enumerate(metrics):
        x = right + margin + (index % 2) * (panel // 2 - margin + 9)
        y = top + 80 + (index // 2) * 40
        text(key, x, y, 13 if mobile else 14, muted)
        text(value, x + panel // 2 - margin - 10, y, 18 if mobile else 21, ink, "end", 700)

    graph = top + (230 if mobile else left_height)
    line(margin, graph, width - margin, graph)
    text("Weekly contributions", margin, graph + 32, 16, accent, weight=700)
    text("52 WEEKS", width - margin, graph + 32, 12, muted, "end")
    recent = days[-364:]
    weekly = [sum(n for _, n in recent[i:i+7]) for i in range(0, 364, 7)]
    peak = max(1, max(weekly))
    baseline = graph + 126
    for level in range(4):
        y = baseline - 24 * level
        line(margin, y, width - margin, y)
    points = []
    for i, count in enumerate(weekly):
        x = margin + i * (width - 2 * margin) / 51
        y = baseline - 72 * count / peak
        points.append(f"{x:.2f},{y:.2f}")
    coords = " ".join(points)
    parts.extend([
        f'<polygon points="{margin},{baseline} {coords} {width-margin},{baseline}" '
        f'fill="{accent}" fill-opacity=".14"/>',
        f'<polyline points="{coords}" stroke="{accent}" stroke-width="2" '
        'stroke-linejoin="round" fill="none"/>',
    ])
    for point, count in zip(points, weekly):
        if count:
            x, y = point.split(",")
            parts.append(f'<circle cx="{x}" cy="{y}" r="2.4" fill="{theme["highlight"]}">'
                         f'<title>{count}</title></circle>')
    text(recent[0][0].isoformat(), margin, baseline + 22, 12, muted)
    text(recent[-1][0].isoformat(), width - margin, baseline + 22, 12, muted, "end")
    if not mobile:
        text("By weekday", margin, baseline + 52, 13, muted)
    for i, name in enumerate(("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su")):
        count = sum(n for day, n in recent if day.weekday() == i)
        x = margin + (i + .5) * (width - 2 * margin) / 7 if mobile else 190 + i * 116
        text(name, x, baseline + 50, 13, muted, "middle")
        text(count, x if mobile else x + 34, baseline + (68 if mobile else 50), 14, ink, "middle")
    return svg("Language Matrix and Signal Telemetry", width, baseline + (86 if mobile else 70),
               theme["surface"], parts)


def snake(days, variant, theme):
    background, *grid = theme["contribution_grid"]
    start = days[0][0] - timedelta(days=(days[0][0].weekday() + 1) % 7)
    peak = max(value for _, value in days)
    columns = (days[-1][0] - start).days // 7 + 1
    step = 914 / columns
    parts = []
    active = {}
    for day, count in days:
        col, row = divmod((day - start).days, 7)
        x, y = 23 + step * col, 17 + 17 * row
        level = 0 if not count else 1 + 4 * count // (peak + 1)
        parts.append(f'<rect x="{x:.2f}" y="{y}" width="14" height="14" rx="3" '
                     f'fill="{grid[level]}"><title>{day}: {count}</title></rect>')
        if count:
            active.setdefault(col, []).append(y + 7)
    # Follow active cells in column order, then return on the same route.
    walk = [(30, 75)]
    for col, rows in active.items():
        x = 30 + step * col
        walk.append((x, walk[-1][1]))
        walk.extend((x, y) for y in rows)
    walk.append((30 + step * (columns - 1), walk[-1][1]))
    route = "M" + " L".join(f"{x:.2f},{y}" for x, y in walk + walk[-2::-1])
    for i in range(8, -1, -1):
        color = theme["snake"]["head" if not i else "body" if i < 6 else "tail"]
        if variant == "static":
            parts.append(f'<circle cx="{30+(8-i)*step:.2f}" cy="75" r="{7-i*.32:.2f}" fill="{color}"/>')
        else:
            parts.append(f'<circle r="{7-i*.32:.2f}" fill="{color}"><animateMotion '
                         f'path="{route}" begin="{-3+i*.12:.2f}s" dur="20s" '
                         'repeatCount="indefinite"/></circle>')
    return svg(f"Contribution Snake · {variant} · {days[0][0]} to {days[-1][0]}", 960, 150, background, parts)


def render(snapshot, theme):
    days, repos = validate(snapshot)
    if len(days) < 364 or not language_summary(repos):
        raise ValueError("Incomplete public contribution or language data")
    files = {DATA: json.dumps(snapshot, sort_keys=True, indent=2) + "\n"}
    for layout in ("desktop", "mobile"):
        files[f"dashboard/{layout}.svg"] = dashboard(days, repos, theme, layout == "mobile")
    for variant in ("dark", "light", "static"):
        files[f"snake/{variant}.svg"] = snake(days, variant, theme)
    for name, content in files.items():
        if name.endswith(".svg"):
            ElementTree.fromstring(content)
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Verify saved assets offline")
    mode.add_argument("--offline", action="store_true", help="Render from the saved data")
    args = parser.parse_args()
    theme = json.loads((ROOT / "theme.json").read_text(encoding="utf-8-sig"))
    stored = ROOT / DATA
    if args.check or args.offline:
        snapshot = json.loads(stored.read_text(encoding="utf-8"))
    else:
        snapshot = collect()
        if stored.exists():
            old = json.loads(stored.read_text(encoding="utf-8"))
            if all(snapshot[k] == old[k] for k in ("repositories", "calendar")):
                snapshot = old
    for name, content in render(snapshot, theme).items():
        path = ROOT / name
        if args.check:
            if path.read_text(encoding="utf-8") != content:
                raise ValueError(f"Generated asset differs: {name}")
        else:
            write(path, content)
    print("Validated Profile V4 data and five SVGs")


if __name__ == "__main__":
    main()
