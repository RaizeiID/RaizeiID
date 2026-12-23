"""Render portable, theme-aware SVG branding for the GitHub profile."""
from html import escape
from pathlib import Path
import argparse
import json

WIDTH = 960
MONO = "ui-monospace, Consolas, monospace"
SANS = "system-ui, -apple-system, sans-serif"


def text(x, y, value, size, color, weight=500, font=SANS, spacing=0):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-family="{font}" '
            f'font-size="{size}" font-weight="{weight}" letter-spacing="{spacing}">'
            f'{escape(value)}</text>')


def rect(x, y, width, height, fill, stroke="none", radius=0):
    return (f'<rect x="{x}" y="{y}" width="{width}" height="{height}" '
            f'rx="{radius}" fill="{fill}" stroke="{stroke}"/>')


def svg(title, height, parts):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
            f'viewBox="0 0 {WIDTH} {height}" role="img" aria-labelledby="title">\n'
            f'<title id="title">{escape(title)}</title>\n'
            + "\n".join(parts) + "\n</svg>\n")


def surface(p, height):
    return rect(.5, .5, WIDTH - 1, height - 1, p["base"], p["line"], 12)


def pulse(x, y, p, moving):
    motion = ('<animate attributeName="opacity" values=".15;.7;.15" '
              'dur="4.6s" repeatCount="indefinite"/>' if moving else "")
    return (f'<circle cx="{x}" cy="{y}" r="11" fill="none" stroke="{p["accent"]}" opacity=".35">'
            f'{motion}</circle><circle cx="{x}" cy="{y}" r="4" fill="{p["accent"]}"/>')


def panel_geometry(style, p, moving):
    accent, grid, base = p["accent"], p["line"], p["base"]
    parts = [
        f'<path d="M640 24H921L936 39V204L920 220H641L622 201V42Z" fill="{p["panel"]}" stroke="{grid}"/>',
        f'<path d="M647 42H697M921 54V88M647 201V178M902 201h18" stroke="{accent}" stroke-width="2"/>',
    ]
    if style == "tactical":
        for radius in (26, 54, 77):
            parts.append(f'<circle cx="779" cy="119" r="{radius}" fill="none" stroke="{grid}"/>')
        parts.append(f'<path d="M689 119H898M779 37V203M718 58L843 183M716 182L844 54" stroke="{grid}" stroke-dasharray="4 6"/>')
        motion = ('<animateTransform attributeName="transform" type="rotate" '
                  'from="0 779 119" to="360 779 119" dur="18s" repeatCount="indefinite"/>' if moving else "")
        parts.append(f'<g><path d="M779 119L852 92A78 78 0 0 1 854 128Z" fill="{accent}" opacity=".13"/>'
                     f'<path d="M779 119L855 111" stroke="{accent}" stroke-width="1.5"/>{motion}</g>')
        parts.extend([pulse(798, 78, p, moving), pulse(741, 145, p, moving), pulse(779, 119, p, False)])
        parts.append(rect(867, 177, 22, 5, "#d94654"))
        parts.append(rect(867, 182, 22, 5, "#fff8f7"))
    else:
        parts.append(f'<path d="M677 114H718L740 75H791L812 114H872M677 114L718 156H777L812 114M777 156H883" '
                     f'fill="none" stroke="{grid}" stroke-width="2"/>')
        parts.append(f'<path d="M690 114H718L740 75H791L812 114H864" fill="none" stroke="{accent}" '
                     'stroke-width="2" opacity=".65"/>')
        for x, y in [(677, 114), (740, 75), (812, 114), (777, 156), (872, 114), (883, 156)]:
            parts.append(pulse(x, y, p, moving))
        parts.append(f'<path d="M644 190H918M698 46V193M752 46V193M806 46V193M860 46V193" '
                     f'fill="none" stroke="{grid}" stroke-dasharray="2 7" opacity=".65"/>')
    return parts


def hero(c, p, moving):
    parts = [surface(p, 244)]
    for x in range(40, 604, 24):
        for y in range(32, 217, 24):
            parts.append(f'<circle cx="{x}" cy="{y}" r=".8" fill="{p["line"]}" opacity=".55"/>')
    parts.extend([
        f'<path d="M24 39V24H117M24 205V220H126M584 24h16l9 9v38" fill="none" stroke="{p["line"]}"/>',
        f'<path d="M24 24h60M24 220h34" stroke="{p["accent"]}" stroke-width="3"/>',
        text(42, 66, c["eyebrow"], 22, p["accent"], 700, MONO, 1.7),
        text(38, 148, c["name"], 81, p["ink"], 760),
        text(43, 192, c["tagline"], 27, p["dim"]),
    ])
    parts.extend(panel_geometry(c["style"], p, moving))
    return svg(c["name"] + " · " + c["tagline"], 244, parts)


def terminal(c, p, moving):
    height = 159
    parts = [
        surface(p, height),
        f'<path d="M1 40H959" stroke="{p["line"]}"/>',
        pulse(26, 20, p, False),
        text(48, 27, c["terminal_id"], 19, p["dim"], 650, MONO),
        text(28, 84, c["prompt"], 26, p["accent"], 700, MONO),
    ]
    sentence = c["terminal_line"]
    if moving:
        width = len(sentence) * 15.6
        values = ";".join(str(round(i * width / len(sentence), 1)) for i in range(len(sentence) + 1))
        parts.extend([
            '<defs><clipPath id="typing"><rect x="28" y="95" height="46" width="904">'
            f'<animate attributeName="width" values="{values};904" begin="0s" dur="2.2s" '
            'calcMode="discrete" fill="freeze"/></rect></clipPath></defs>',
            '<g clip-path="url(#typing)">',
        ])
    parts.append(text(28, 124, sentence, 24, p["ink"], 550, MONO))
    if moving:
        parts.append("</g>")
    return svg(c["terminal_id"] + " · " + sentence, height, parts)


def badges(c, p, key, columns):
    rows = (len(c[key]) + columns - 1) // columns
    height = 112 * rows
    width = (WIDTH - (columns - 1) * 12) / columns
    parts = []
    for index, (label, value) in enumerate(c[key]):
        row, col = divmod(index, columns)
        x = col * (width + 12)
        y = row * 112
        parts.extend([
            rect(x + .5, y + .5, width - 1, 98, p["panel"], p["line"], 10),
            f'<path d="M{x+17} {y+16}h{width-34}" stroke="{p["accent"]}" opacity=".45"/>',
            text(x + 17, y + 48, label, 20, p["accent"], 700, MONO, .8),
            text(x + 17, y + 78, value, 23, p["ink"], 630),
        ])
    title = " · ".join(f"{a} — {b}" for a, b in c[key])
    return svg(title, height, parts)


def footer(c, p, moving):
    parts = [
        surface(p, 68),
        f'<path d="M687 35h43l9-8 11 16 13-24 12 16h24l9-7h120" fill="none" stroke="{p["line"]}" stroke-width="2"/>',
        text(24, 43, c["footer"], 23, p["ink"], 650, MONO),
    ]
    if moving:
        parts.append(f'<circle r="4.5" fill="{p["accent"]}"><animateMotion dur="6.8s" '
                     'path="M687 35h43l9-8 11 16 13-24 12 16h24l9-7h120" repeatCount="indefinite"/></circle>')
    else:
        parts.append(pulse(928, 28, p, False))
    return svg(c["footer"], 68, parts)


def render(root):
    config = json.loads((root / "profile.json").read_text(encoding="utf-8"))
    output = root / "assets" / "profile-v2"
    output.mkdir(parents=True, exist_ok=True)
    for theme, palette in config["themes"].items():
        for filename, renderer in [("hero", hero), ("terminal", terminal), ("footer", footer)]:
            for moving in (False, True):
                suffix = "" if moving else "-static"
                target = output / f"{filename}-{theme}{suffix}.svg"
                target.write_text(renderer(config, palette, moving), encoding="utf-8", newline="\n")
        for filename, key in [("status", "status"), ("matrix", "technology")]:
            (output / f"{filename}-{theme}.svg").write_text(
                badges(config, palette, key, 3), encoding="utf-8", newline="\n"
            )
    print(f"Rendered {len(list(output.glob('*.svg')))} branding SVGs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    render(parser.parse_args().root.resolve())
