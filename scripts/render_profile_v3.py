"""Refresh RaizeiID Profile V3 from public GitHub data, or verify the checked-in snapshot."""

import argparse
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html import escape
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote
from xml.etree import ElementTree as XML

from render_activity import CalendarParser, api, get, streak


LOGIN = "RaizeiID"
ROOT = Path(__file__).resolve().parents[1] / "assets/profile-v3"
SNAPSHOT = "telemetry/public-snapshot.json"
WIDTH = 360
PALETTES = {
    "light": {"bg": "#F3F7F6", "text": "#152129", "muted": "#456069",
              "rule": "#CBD9D6", "accent": "#16645B", "warm": "#815416",
              "cells": ("#DCE8E5", "#ABCFC1", "#6BAE9B", "#387F72", "#185C54")},
    "dark": {"bg": "#111820", "text": "#E6EDF3", "muted": "#A8BBC2",
             "rule": "#31424B", "accent": "#8CD7C3", "warm": "#E8C27B",
             "cells": ("#26343D", "#37554F", "#4F7C70", "#63AA96", "#8CD7C3")},
}


def collect():
    observed = datetime.now(timezone.utc).date()
    calendar = CalendarParser()
    calendar.feed(get(f"https://github.com/users/{LOGIN}/contributions").decode("utf-8"))
    days = calendar.calendar()
    if days[-1][0] > observed or (observed - days[-1][0]).days > 3:
        raise ValueError("GitHub calendar is stale or contains future dates")

    repos = {}
    for page in range(1, 21):
        listing = api(f"/users/{LOGIN}/repos?type=owner&per_page=100&page={page}")
        if not isinstance(listing, list):
            raise ValueError("GitHub public repository listing is incomplete")
        for repo in listing:
            if (repo["owner"]["login"].casefold() != LOGIN.casefold()
                    or repo["private"] or repo["visibility"] != "public" or repo["fork"]):
                continue
            name = repo["name"]
            # The public Linguist endpoint excludes languages in known vendor,
            # generated and documentation paths by its rules and repo overrides.
            languages = api(f"/repos/{LOGIN}/{quote(name, safe='')}/languages")
            repos[name] = {"stars": repo["stargazers_count"], "languages": languages}
        if len(listing) < 100:
            break
    else:
        raise ValueError("GitHub public repository listing exceeded the pagination limit")

    if LOGIN not in repos:
        raise ValueError("The named public profile repository is missing from the listing")
    return {
        "observed_utc": observed.isoformat(),
        "sources": {
            "repositories": f"https://api.github.com/users/{LOGIN}/repos",
            "language_bytes": f"https://api.github.com/repos/{LOGIN}/{{repo}}/languages",
            "contribution_calendar": f"https://github.com/users/{LOGIN}/contributions",
        },
        "repositories": repos,
        "calendar": [[day.isoformat(), count] for day, count in days],
    }


def validate(snapshot):
    days = [(date.fromisoformat(day), count) for day, count in snapshot["calendar"]]
    if not 350 <= len(days) <= 375:
        raise ValueError("Expected a complete contribution calendar (approximately one year)")
    if any(new - old != timedelta(days=1) for (old, _), (new, _) in zip(days, days[1:])):
        raise ValueError("GitHub calendar has missing or repeated days")
    if any(type(count) is not int or count < 0 for _, count in days):
        raise ValueError("Invalid contribution count")
    observed = date.fromisoformat(snapshot["observed_utc"])
    if not timedelta(0) <= observed - days[-1][0] <= timedelta(days=3):
        raise ValueError("Calendar date is inconsistent with the observed date")
    repos = snapshot["repositories"]
    if LOGIN not in repos:
        raise ValueError("Profile repository missing")
    for repo in repos.values():
        if type(repo["stars"]) is not int or repo["stars"] < 0:
            raise ValueError("Invalid public star count")
        if any(type(value) is not int or value <= 0 for value in repo["languages"].values()):
            raise ValueError("Invalid language byte count")
    return days, repos


def language_summary(repos):
    usage = Counter()
    bytes_by_language = Counter()
    main_language = Counter()
    for repo in repos.values():
        languages = repo["languages"]
        usage.update(languages.keys())
        bytes_by_language.update(languages)
        if languages:
            peak = max(languages.values())
            main_language.update(key for key, value in languages.items() if value == peak)
    order = sorted(usage, key=lambda key: (-usage[key], -bytes_by_language[key], key.casefold()))
    return [(key, usage[key], bytes_by_language[key], main_language[key]) for key in order]


def label(value, x, y, size=13, *, color=None, weight=500, align="start"):
    fill = f' fill="{color}"' if color else ""
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{align}"{fill}>{escape(str(value))}</text>')


def divider(y, color, start=16, end=344):
    return f'<path d="M{start} {y}H{end}" stroke="{color}"/>'


def card(title, description, body, height, colors, styles=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" '
        f'width="{WIDTH}" height="{height}" role="img" aria-labelledby="title description">\n'
        f'<title id="title">{escape(title)}</title><desc id="description">{escape(description)}</desc>\n'
        f'{styles}<rect x=".5" y=".5" width="359" height="{height - 1}" rx="8" '
        f'fill="{colors["bg"]}" stroke="{colors["rule"]}"/>\n'
        f'<g font-family="ui-monospace, Consolas, monospace" fill="{colors["text"]}">\n'
        + "\n".join(body)
        + "\n</g></svg>\n"
    )


def percentage(part, total):
    share = 100 * part / total
    return "<0.1%" if 0 < share < 0.1 else f"{share:.1f}%"


def language_card(summary, source_count, observed, colors):
    muted, rule, accent = colors["muted"], colors["rule"], colors["accent"]
    body = [
        label("Language", 16, 26, weight=650),
        label("Repos", 253, 26, color=muted, align="end"),
        label("Byte share", 344, 26, color=muted, align="end"),
        divider(39, rule),
    ]
    total = sum(byte_count for _, _, byte_count, _ in summary)
    details = []
    for index, (language, count, byte_count, dominant) in enumerate(summary):
        row = 64 + index * 40
        share = percentage(byte_count, total)
        visible = language if len(language) <= 24 else language[:23] + "…"
        body.extend([
            label(visible, 16, row, 14, weight=650),
            label(count, 253, row, 14, weight=650, align="end"),
            label(share, 344, row, 14, color=muted, align="end"),
            f'<rect x="16" y="{row + 8}" width="237" height="3" rx="1.5" fill="{rule}"/>',
            f'<rect x="16" y="{row + 8}" width="{237 * count / source_count:.3f}" '
            f'height="3" rx="1.5" fill="{accent}"/>',
        ])
        details.append(f"{language}: {count} repositories, {share} of bytes, dominant in {dominant}")
    if not summary:
        body.append(label("No Linguist languages detected.", 16, 66, color=muted))
    y = 56 + max(1, len(summary)) * 40
    body.extend([
        divider(y, rule),
        label(f"{source_count} source repos", 16, y + 22, color=muted),
        label(observed, 344, y + 22, color=muted, align="end"),
    ])
    description = "; ".join(details) or "No public source repositories with measured languages."
    return card("Language Matrix", description, body, y + 34, colors)


def telemetry_card(days, repos, language_count, colors):
    muted, rule, accent = colors["muted"], colors["rule"], colors["accent"]
    current, longest = streak(days)
    source_count = sum(bool(repo["languages"]) for repo in repos.values())
    metrics = (
        ("Contributions", sum(count for _, count in days)),
        ("Source repos", source_count),
        ("Stars received", sum(repo["stars"] for repo in repos.values())),
        ("Current streak", f"{current}d"),
        ("Longest streak", f"{longest}d"),
        ("Languages", language_count),
    )
    body = []
    for i, (key, value) in enumerate(metrics):
        x, y = 16 + 111 * (i % 3), 36 + 54 * (i // 3)
        body.extend([label(value, x, y, 22, color=accent, weight=700),
                     label(key, x, y + 19, 12, color=muted)])
    body.extend([divider(126, rule), label("Weekly contributions", 16, 151, 14, weight=650),
                 label("12 weeks", 344, 151, color=muted, align="end")])

    recent = days[-84:]
    week = [sum(value for _, value in recent[start:start + 7]) for start in range(0, 84, 7)]
    top, baseline = 175, 229
    peak = max(1, *week)
    xs = [28 + i * 27 for i in range(12)]
    ys = [round(baseline - value * (baseline - top) / peak, 2) for value in week]
    points = " ".join(f"{x},{y}" for x, y in zip(xs, ys))
    body.extend([
        divider(top, rule, xs[0], xs[-1]),
        divider(202, rule, xs[0], xs[-1]),
        divider(baseline, rule, xs[0], xs[-1]),
        f'<polygon points="{xs[0]},{baseline} {points} {xs[-1]},{baseline}" '
        f'fill="{accent}" opacity=".15"/>',
        f'<polyline points="{points}" fill="none" stroke="{accent}" stroke-width="2" '
        'stroke-linejoin="round" stroke-linecap="round"/>',
    ])
    for x, y, value in zip(xs, ys, week):
        body.append(f'<circle cx="{x}" cy="{y}" r="2.4" fill="{accent}"><title>{value}</title></circle>')
    body.extend([
        label(recent[0][0].isoformat(), 16, 254, color=muted),
        label(recent[-1][0].isoformat(), 344, 254, color=muted, align="end"),
    ])
    description = ", ".join(f"{key}: {value}" for key, value in metrics)
    description += ". Weekly counts, oldest first: " + ", ".join(map(str, week))
    return card("Signal Telemetry", description, body, 270, colors)


def snake_card(days, colors, animated):
    start = days[0][0] - timedelta(days=(days[0][0].weekday() + 1) % 7)
    max_value = max(count for _, count in days)
    body = []
    columns = {}
    for day, count in days:
        column, row = divmod((day - start).days, 7)
        x, y = 18 + 6.1 * column, 16 + 7.4 * row
        shade = 0 if count == 0 else min(4, 1 + 4 * count // (max_value + 1))
        body.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="4.7" height="5.7" '
                    f'rx="1" fill="{colors["cells"][shade]}"/>')
        best = columns.get(column)
        if best is None or count > best[2]:
            columns[column] = (x + 2.35, y + 2.85, count)
    if animated:
        walk = [(16, 19)]
        for x, y, count in columns.values():
            walk.append((x, walk[-1][1]))
            if count:
                walk.append((x, y))
        walk.append((344, walk[-1][1]))
        path = "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in walk)
        # One short pass. Each circle stays hidden outside its own animation.
        for i in range(4, -1, -1):
            body.append(f'<circle class="snake" cx="-10" cy="-10" r="{2.65 - i * .25:.2f}" '
                        f'fill="{colors["warm"]}"><animateMotion path="{path}" '
                        f'begin="{i * .1:.1f}s" dur="5s" fill="remove"/>'
                        f'<set attributeName="cx" to="0" begin="{i * .1:.1f}s" dur="5s"/>'
                        f'<set attributeName="cy" to="0" begin="{i * .1:.1f}s" dur="5s"/></circle>')
    starts, ends = days[0][0], days[-1][0]
    desc = f"GitHub contribution calendar visible to signed-out readers, {starts} to {ends}"
    styles = '<style>@media (prefers-reduced-motion:reduce){.snake{display:none}}</style>' if animated else ""
    return card("Contribution Snake" if animated else "Contribution calendar", desc, body, 81, colors, styles)


def files(snapshot):
    days, repos = validate(snapshot)
    summary = language_summary(repos)
    source_count = sum(bool(repo["languages"]) for repo in repos.values())
    outputs = {SNAPSHOT: json.dumps(snapshot, indent=2, sort_keys=True, ensure_ascii=False) + "\n"}
    for theme, colors in PALETTES.items():
        outputs[f"language-matrix/{theme}.svg"] = language_card(summary, source_count, snapshot["observed_utc"], colors)
        outputs[f"telemetry/{theme}.svg"] = telemetry_card(days, repos, len(summary), colors)
        outputs[f"telemetry/snake-{theme}.svg"] = snake_card(days, colors, True)
        outputs[f"telemetry/snake-{theme}-static.svg"] = snake_card(days, colors, False)
    for path, content in outputs.items():
        if path.endswith(".svg"):
            XML.fromstring(content)
    return outputs


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        temp_path = Path(temporary.name)
        temporary.write(content.encode("utf-8"))
    try:
        temp_path.replace(path)
    finally:
        temp_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the committed snapshot and SVGs offline")
    args = parser.parse_args()
    try:
        snapshot = json.loads((ROOT / SNAPSHOT).read_text(encoding="utf-8")) if args.check else collect()
        outputs = files(snapshot)
        if args.check:
            for path, content in outputs.items():
                if (ROOT / path).read_text(encoding="utf-8") != content:
                    raise ValueError(f"Snapshot output differs: {path}")
        else:
            for path, content in outputs.items():
                write(ROOT / path, content)
        print(f"Profile V3 {'verified' if args.check else 'generated'}: {len(outputs)} files")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Profile V3 data error: {error}\n")


if __name__ == "__main__":
    main()
