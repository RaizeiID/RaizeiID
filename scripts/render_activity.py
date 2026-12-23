"""Render profile cards from public GitHub data using only the Python standard library."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from html import escape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.request import Request, urlopen

WIDTH = 760
PALETTES = {
    "dark": ("#131a23", "#f1f5f9", "#acbcd0", "#314050", "#ffba68"),
    "light": ("#f7f8fa", "#182431", "#49566a", "#cbd5e1", "#8b4318"),
}


class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.counts = {}
        self.target = None
        self.pieces = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "ContributionCalendar-day" in attrs.get("class", "").split():
            self.days[attrs["id"]] = date.fromisoformat(attrs["data-date"])
        if tag == "tool-tip":
            self.target = attrs.get("for")
            self.pieces = []

    def handle_data(self, data):
        if self.target:
            self.pieces.append(data)

    def handle_endtag(self, tag):
        if tag == "tool-tip" and self.target:
            content = "".join(self.pieces).strip()
            match = re.match(r"(No|[\d,]+) contribution", content)
            if match:
                value = match[1]
                self.counts[self.target] = 0 if value == "No" else int(value.replace(",", ""))
            self.target = None

    def calendar(self):
        if len(self.days) < 350 or self.days.keys() - self.counts.keys():
            raise ValueError("Incomplete public GitHub contribution calendar")
        return sorted((day, self.counts[key]) for key, day in self.days.items())


def get(url, token=None):
    headers = {"User-Agent": "GitHub profile-card renderer", "Accept-Language": "en-US"}
    if token:
        headers["Authorization"] = "Bearer " + token
    with urlopen(Request(url, headers=headers), timeout=25) as response:
        return response.read()


def api(path):
    url = f"https://api.github.com{path}"
    token = os.getenv("GH_TOKEN")
    try:
        return json.loads(get(url, token))
    except HTTPError as error:
        if not token or error.code not in (403, 404):
            raise
    return json.loads(get(url))


def repositories(login):
    result = []
    for page in range(1, 11):
        batch = api(f"/users/{login}/repos?type=owner&per_page=100&page={page}")
        if not isinstance(batch, list):
            raise ValueError("GitHub did not return a public repository list")
        result.extend(p for p in batch if not p["private"] and not p["fork"] and
                      not p["archived"] and p["size"] and p["name"].lower() != login.lower())
        if len(batch) < 100:
            return result
    raise ValueError("Public repository listing exceeded pagination limit")


def streak(days):
    current = longest = run = 0
    for _, count in days:
        run = run + 1 if count else 0
        longest = max(longest, run)
    for _, count in reversed(days if days[-1][1] else days[:-1]):
        if not count:
            break
        current += 1
    return current, longest


def svg(title, height, body, tone="dark"):
    background, foreground, muted, border, accent = PALETTES[tone]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" '
        f'width="{WIDTH}" height="{height}" role="img" aria-label="{escape(title, quote=True)}">'
        f'<title>{escape(title)}</title><rect x=".5" y=".5" width="{WIDTH - 1}" height="{height - 1}" '
        f'rx="15" fill="{background}" stroke="{border}"/>'
        f'<g font-family="system-ui, sans-serif" fill="{foreground}">{body}</g></svg>\n'
    )


def text(value, x, y, size=17, color=None, weight=500, align="start"):
    fill = f' fill="{color}"' if color else ""
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{align}"{fill}>{escape(str(value))}</text>')


def stats_card(days, repos):
    _, _, muted, border, accent = PALETTES["dark"]
    current, longest = streak(days)
    fields = [
        ("KONTRIBUSI", sum(n for _, n in days)),
        ("REPO SUMBER", len(repos)),
        ("BINTANG", sum(p["stargazers_count"] for p in repos)),
        ("STREAK", f"{current} hari"),
        ("TERPANJANG", f"{longest} hari"),
    ]
    body = text("GitHub Stats", 25, 36, 25, weight=680)
    body += text(f"Kalender publik hingga {days[-1][0].isoformat()}", 734, 34, 14, muted, align="end")
    body += f'<path d="M25 51H735" stroke="{border}"/>'
    for i, (label, value) in enumerate(fields):
        x = 25 + i * 145
        body += text(label, x, 81, 13, muted, 650) + text(value, x, 116, 26, accent, 680)
    alt = ", ".join(f"{label.lower()} {value}" for label, value in fields)
    return svg(f"Statistik GitHub: {alt}", 139, body)


def languages_card(totals):
    _, _, muted, border, accent = PALETTES["dark"]
    colors = (accent, "#6dbfba", "#9badff", "#ed9daf", "#b6c46f")
    kept = totals.most_common(5)
    total = sum(totals.values())
    body = text("Top Languages", 25, 35, 25, weight=680)
    body += text("Byte kode pada repo sumber publik", 734, 34, 14, muted, align="end")
    body += f'<rect x="25" y="66" width="710" height="13" rx="6" fill="{border}"/>'
    x = 25.0
    for i, (_, count) in enumerate(kept):
        length = 710 * count / total
        body += f'<rect x="{x:.2f}" y="66" width="{length:.2f}" height="13" rx="3" fill="{colors[i]}"/>'
        x += length
    for i, (language, count) in enumerate(kept):
        at = 25 + 145 * i
        body += f'<circle cx="{at+5}" cy="110" r="4" fill="{colors[i]}"/>'
        body += text(language, at + 15, 115, 14)
        body += text(f"{count/total:.1%}", at + 15, 135, 13, muted)
    if not kept:
        body += text("Belum ada ukuran bahasa yang dilaporkan GitHub.", 25, 114, 16, muted)
    alt = ", ".join(f"{language} {count/total:.1%}" for language, count in kept) or "tanpa data"
    return svg(f"Bahasa teratas: {alt}", 154, body)


def activity_card(days, featured):
    _, _, muted, border, accent = PALETTES["dark"]
    recent = days[-84:]
    weekly = [sum(count for _, count in recent[i:i + 7]) for i in range(0, 84, 7)]
    peak = max(1, *weekly)
    xs = [33 + round(i * 693 / 11) for i in range(12)]
    ys = [132 - round(value * 76 / peak) for value in weekly]
    line = " ".join(f"{x},{y}" for x, y in zip(xs, ys))
    body = text("Activity Graph", 25, 34, 25, weight=680)
    body += text("Kontribusi per pekan · 12 pekan", 734, 34, 14, muted, align="end")
    for y in (57, 82, 107, 132):
        body += f'<path d="M33 {y}H726" stroke="{border}" stroke-width="1"/>'
    body += f'<polygon points="33,132 {line} 726,132" fill="{accent}" opacity=".12"/>'
    body += f'<polyline points="{line}" fill="none" stroke="{accent}" stroke-width="2.5"/>'
    for x, y, value in zip(xs, ys, weekly):
        body += f'<circle cx="{x}" cy="{y}" r="3.5" fill="{accent}"><title>{value}</title></circle>'
    body += text(recent[0][0].isoformat(), 33, 159, 13, muted)
    body += text(recent[-1][0].isoformat(), 726, 159, 13, muted, align="end")
    title = f"Kontribusi per pekan: {', '.join(map(str, weekly))}"
    if not featured:
        return svg(title, 176, body)
    body += f'<path d="M25 181H735" stroke="{border}"/>'
    body += text("AKTIVITAS PROYEK PILIHAN", 25, 207, 14, accent, 680)
    for index, project in enumerate(featured):
        y = 237 + 25 * index
        last_push = (project.get("pushed_at") or "")[:10] or "belum tercatat"
        body += text(project["name"], 25, y, 17, weight=650)
        body += text(f"Push terakhir: {last_push} UTC", 734, y, 14, muted, align="end")
    return svg(title + " dan push terakhir proyek pilihan", 232 + 25 * len(featured), body)


def snake_card(days, tone, animated):
    _, _, muted, border, accent = PALETTES[tone]
    start = days[0][0]
    start -= timedelta(days=(start.weekday() + 1) % 7)
    colors = ("#273342", "#6f4a2e", "#a7683c", "#da8e50", "#ffd18b") if tone == "dark" else (
        "#dce3eb", "#efd1ae", "#d7965d", "#b7672f", "#804221"
    )
    peak = max(1, *(count for _, count in days))
    top = 48
    stride = 13
    cells = []
    columns = {}
    for day, count in days:
        column, row = divmod((day - start).days, 7)
        x, y = 29 + stride * column, top + stride * row
        shade = 0 if count == 0 else min(4, 1 + 4 * count // (peak + 1))
        cells.append(f'<rect x="{x}" y="{y}" width="10" height="10" rx="2" fill="{colors[shade]}"/>')
        strongest = columns.get(column)
        if strongest is None or count > strongest[1]:
            columns[column] = (row, count)
    body = text("Contribution Snake" if animated else "Kalender kontribusi", 25, 30, 21, weight=680)
    body += text(f"{sum(count for _, count in days)} kontribusi terlihat publik", 734, 28, 14, muted, align="end")
    body += "".join(cells)
    if animated:
        walk = [(19, top + 5)]
        for column, (row, _) in columns.items():
            x, y = 34 + stride * column, top + 5 + stride * row
            walk.extend(((x, walk[-1][1]), (x, y)))
        walk.append((walk[-1][0] + 13, walk[-1][1]))
        path = "M" + " L".join(f"{x},{y}" for x, y in walk)
        for i in range(4, -1, -1):
            body += (f'<circle r="{4.6-i*.55:.2f}" fill="{accent}" stroke="{border}" stroke-width=".7">'
                     f'<animateMotion path="{path}" dur="11s" begin="{-1.2+i*.09:.2f}s" repeatCount="indefinite"/>'
                     '</circle>')
    return svg("Animasi kalender kontribusi GitHub" if animated else
               "Kalender kontribusi GitHub versi statis", 153, body, tone)


def render(login, output):
    parser = CalendarParser()
    parser.feed(get(f"https://github.com/users/{login}/contributions").decode("utf-8"))
    days = parser.calendar()
    repos = repositories(login)
    config = json.loads((Path(__file__).resolve().parents[1] / "profile.json").read_text(encoding="utf-8"))
    accent = config["telemetry_accent"]
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", accent):
        raise ValueError("Invalid profile telemetry color")
    PALETTES["dark"] = (*PALETTES["dark"][:4], accent)
    by_name = {entry["name"]: entry for entry in repos}
    featured = [by_name[key] for key in config["featured_repositories"] if key in by_name]
    languages = Counter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        paths = [f'/repos/{p["full_name"]}/languages' for p in repos]
        for counts in pool.map(api, paths):
            languages.update(counts)
    cards = {
        "stats.svg": stats_card(days, repos),
        "languages.svg": languages_card(languages),
        "activity.svg": activity_card(days, featured),
        "snake-dark.svg": snake_card(days, "dark", animated=True),
        "snake-light.svg": snake_card(days, "light", animated=True),
        "snake-static.svg": snake_card(days, "dark", animated=False),
    }
    output.mkdir(parents=True, exist_ok=True)
    for name, content in cards.items():
        (output / name).write_text(content, encoding="utf-8", newline="\n")
    print(f"{login}: {len(days)} public calendar dates, {len(repos)} source repositories, {len(cards)} SVGs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("login")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", args.login):
        parser.error("Expected a GitHub username")
    render(args.login, args.output)
