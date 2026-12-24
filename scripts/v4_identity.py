"""Render the Leva Terminal identity, work notes and navigation with Python 3."""
import json
from html import escape
from pathlib import Path
from textwrap import wrap

ROOT = Path(__file__).resolve().parents[1] / 'assets/profile-v4'
theme = json.loads((ROOT / 'theme.json').read_text())
ink, accent, dim, edge, bg = (theme[k] for k in ('text', 'primary', 'muted', 'border', 'surface'))
mono = "Cascadia Mono,Consolas,DejaVu Sans Mono,monospace"


def text(x, y, value, size=15, color=ink, weight=400, font=mono):
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}">{escape(value)}</text>')


def save(name, width, height, title, rows):
    path = ROOT / (name + '.svg')
    path.parent.mkdir(exist_ok=True)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           f'<title>{escape(title)}</title>',
           f'<rect width="{width}" height="{height}" rx="9" fill="{bg}"/>', *rows, '</svg>']
    path.write_text('\n'.join(svg) + '\n', encoding='utf-8', newline='\n')


def identity(mobile, animated):
    w = 342 if mobile else 920
    x = 16 if mobile else 30
    size = 13 if mobile else 16
    rows = []
    if animated:
        rows.append('<style>@keyframes blink{50%{opacity:.1}}@keyframes drift{50%{transform:translateY(-4px)}}.cursor{animation:blink 1.4s steps(2) infinite}.sleep{animation:drift 4s ease-in-out infinite}</style>')
    # Custom cut-corner lettering on a 36-unit cap height.
    word = ('M0 36V0H23L28 5V15L23 20H2M15 20L29 36 '
            'M39 36L51 0H58L70 36M45 23H64 M81 0H105M93 0V36M81 36H105 '
            'M118 0H146L118 36H146 M184 0H159V36H184M159 17H179 '
            'M197 0H221M209 0V36M197 36H221')
    scale = .78 if mobile else 1
    rows.append(f'<path transform="translate({x+2} 24) scale({scale})" d="{word}" fill="none" stroke="{ink}" stroke-width="5" stroke-linejoin="bevel"/>')
    rows.append(text(x, 79 if mobile else 89, 'CONTENT CREATOR / MODDER / TRAINER', 12 if mobile else 15, accent, 600))
    rows.append(f'<path d="M{x} 105H{w-x}" stroke="{edge}"/>')
    rows.append(f'<path d="M{x} 105h56" stroke="{accent}" stroke-width="2"/>')
    if not mobile:
        rows.append(text(755, 46, 'LEVA TERMINAL', 15, accent, 600))
        rows.append(f'<path d="M510 73h110l8-7 7 13 8-30 8 38 7-14h232" stroke="{edge}" fill="none" stroke-width="2"/>')
        motion = '<animateMotion dur="6s" repeatCount="indefinite" path="M510 73h110l8-7 7 13 8-30 8 38 7-14h232"/>' if animated else ''
        if animated:
            rows.append(f'<circle r="3" fill="{accent}">{motion}</circle>')
    for y, line in [(136, '$ whoami'), (159, 'Raizei'), (192, '$ cat identity.conf')]:
        rows.append(text(x, y, line, size, accent if line.startswith('$') else ink, 600))
    for i, (key, value) in enumerate([('name', 'raizei'), ('role', 'flexible'), ('mode', 'saving energy')]):
        y = 218 + 22*i
        rows.extend([text(x,y,key,size,dim), text(x+size*3.5,y,': '+value,size)])
    rows.append(f'<rect class="cursor" x="{x+size*13.1}" y="250" width="7" height="14" fill="{accent}"/>')
    # Sleeping console companion, drawn in stepped pixels.
    cx, cy, zoom = (260, 200, .68) if mobile else (715, 195, 1.14)
    rows.extend([f'<g transform="translate({cx} {cy}) scale({zoom})">',
                 f'<ellipse cy="57" rx="81" ry="5" fill="{edge}"/>',
                 '<g class="sleep">',
                 f'<path d="M-61 34V-10H-55V-52H-43V-42H-32V-31H-21V-23H21V-31H32V-42H43V-52H55V-10H61V34H51V45H-51V34Z" fill="{accent}"/>',
                 f'<path d="M-48 0H-40V-7H40V0H48V25H40V32H-40V25H-48Z" fill="{theme["background"]}"/>',
                 f'<path d="M-34 9v5h17V9M17 9v5h17V9M-6 20h12" fill="none" stroke="{accent}" stroke-width="4"/>',
                 f'<path d="M-69 0v24h9V0zm129 0v24h9V0zM-41 38v15h21V38zm61 0v15h21V38z" fill="{ink}"/>',
                 text(66,-30,'z',18,dim,700),text(83,-48,'Z',23,accent,700),'</g></g>'])
    variant = 'mobile' if mobile else 'desktop'
    save('identity/'+variant+('' if animated else '-static'),w,288,'Raizei / Leva Terminal',rows)


NOTES = [
    ('AI-Assisted Problem Solving',
     'I use AI to break down complex tasks and solve problems more efficiently.',
     'Saya menggunakan AI untuk mengurai tugas kompleks dan menyelesaikan masalah dengan lebih efisien.'),
    ('Build, Review, Refine',
     'I build workflows and translations with AI, then review, correct, and refine the results.',
     'Saya membangun workflow dan terjemahan dengan bantuan AI, kemudian meninjau dan memperbaiki hasilnya.'),
    ('Learn by Taking Things Apart',
     'I rely on AI to understand complex concepts and study how systems work through reverse engineering.',
     'Saya mengandalkan AI untuk memahami konsep rumit dan mempelajari cara kerja sistem melalui reverse engineering.')
]


def notes(mobile):
    width = 342 if mobile else 920
    x = 14 if mobile else 28
    rows = [text(x,30,'HOW I WORK',16,accent,700)]
    y = 60
    for i, (title, en, idn) in enumerate(NOTES,1):
        rows.extend([text(x,y,f'0{i}',13,accent),text(x+30,y,title,14 if mobile else 16,ink,700)])
        for content, color, size in [(en,ink,14 if mobile else 16),(idn,dim,13 if mobile else 15)]:
            for line in wrap(content,41 if mobile else 112):
                y += 21
                rows.append(text(x if mobile else x+30,y,line,size,color,400,'Segoe UI,Arial,sans-serif'))
        y += 32
    rows.append(f'<path d="M{x} {y-12}H{width-x}" stroke="{edge}"/>')
    rows.append(text(x,y+18,'TOOLCHAIN',15,accent,700))
    groups = [('UI','PyQt5 Â· Gradio'),('CV','OpenCV Â· EasyOCR'),('NP','NumPy'),('CI','GitHub Actions'),('VC','Git Â· VS Code')]
    symbols = {
        'UI': 'M4 5H26V25H4ZM4 11H26M10 11V25',
        'CV': 'M3 15Q15 -1 27 15Q15 31 3 15ZM11 15a4 4 0 1 0 8 0a4 4 0 1 0 -8 0',
        'NP': 'M5 9L15 4L25 9V21L15 26L5 21ZM5 9L15 14L25 9M15 14V26',
        'CI': 'M5 15a10 10 0 1 0 20 0a10 10 0 1 0 -20 0M12 10L20 15L12 20Z',
        'VC': 'M9 6V24M9 18Q21 18 21 9M6 5h6v4H6ZM18 5h6v4h-6ZM6 22h6v4H6Z'
    }
    for i,(symbol,label) in enumerate(groups):
        left = x if mobile else [28,215,426,548,736][i]
        top = y+34+(i*36 if mobile else 0)
        rows.append(f'<rect x="{left}" y="{top}" rx="6" width="30" height="30" stroke="{edge}" fill="{theme["background"]}"/>')
        rows.extend([f'<path transform="translate({left} {top})" d="{symbols[symbol]}" stroke="{accent}" fill="none" stroke-width="1.6"/>',text(left+39,top+20,label,14,ink,500,'Segoe UI,Arial,sans-serif')])
    save('work/'+('mobile' if mobile else 'desktop'),width,y+(226 if mobile else 84),'How I Work / Toolchain',rows)


def navigation():
    icons = {'YouTube':'M3 5H21V19H3ZM10 9L15 12L10 15Z',
             'Discord':'M4 6Q12 2 20 6L23 17L18 20L16 17H8L6 20L1 17ZM8 11v2M16 11v2',
             'Repositories':'M5 3H20V21H5Q1 19 5 16H20M4 4V18M9 7H15'}
    for title,path in icons.items():
        rows = [f'<path transform="translate(7 5) scale(.8)" d="{path}" stroke="{accent}" stroke-width="2" fill="none"/>',
                text(33,20,title,14,ink,600,'Segoe UI,Arial,sans-serif')]
        save('social/'+title.lower(),125 if title=='Repositories' else 97,31,title,rows)


if __name__ == '__main__':
    for compact in (True,False):
        for motion in (True,False):
            identity(compact,motion)
        notes(compact)
    navigation()
