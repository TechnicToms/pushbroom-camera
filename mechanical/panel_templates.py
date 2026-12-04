#!/usr/bin/env python3
"""1:1 cutting templates for the flat body panels (3 mm black PVC foam, cut by hand).

Reads the PANELS echo of panels.scad (outline and holes come from body_std.scad, so the templates follow every change
of the body) and writes one A4 SVG per panel plus an overview drawing into docs/mechanics/panels/.
Print the templates at 100 % (actual size) and check the 100 mm bar before cutting.

Usage: panel_templates.py <panels.echo> <output dir>   (build.sh runs it)
"""
import json
import sys
from pathlib import Path

A4 = (210.0, 297.0)
FONT = 'font-family="Helvetica, Arial, sans-serif"'


def load(echo_file):
    text = Path(echo_file).read_text()
    return json.loads(text.split("PANELS = ", 1)[1].strip())


def fmt(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def template(p, material):
    name, w, l, holes = p
    x0 = (A4[0] - w) / 2
    y0 = 28.0
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{A4[0]}mm" height="{A4[1]}mm" '
           f'viewBox="0 0 {A4[0]} {A4[1]}" {FONT}>',
           f'<rect width="{A4[0]}" height="{A4[1]}" fill="#fff"/>',
           f'<text x="{A4[0] / 2}" y="9" font-size="5" font-weight="bold" text-anchor="middle">Panel {name}</text>',
           f'<text x="{A4[0] / 2}" y="15" font-size="3.2" text-anchor="middle">{material}, {fmt(w)} x {fmt(l)} mm, '
           f'outside face, print at 100 % (actual size)</text>',
           f'<text x="{A4[0] / 2}" y="20" font-size="3.2" text-anchor="middle">glue onto the outside face, cut on the '
           f'line, drill at the crosses</text>',
           f'<text x="{A4[0] / 2}" y="{y0 - 2}" font-size="3" text-anchor="middle">FRONT edge (front wall)</text>',
           f'<text x="{A4[0] / 2}" y="{y0 + l + 4.5}" font-size="3" text-anchor="middle">BACK edge (back wall)</text>',
           f'<rect x="{x0}" y="{y0}" width="{w}" height="{l}" fill="none" stroke="#000" stroke-width="0.25"/>']
    # labels of neighbouring holes alternate between two rows, so they never overlap
    stagger = {}
    for end in (True, False):
        row = sorted((h for h in holes if (h[1] < l / 2) == end), key=lambda h: h[0])
        for k, h in enumerate(row):
            stagger[tuple(h)] = 4.0 * (k % 2)
    for u, v, d in holes:
        cx, cy = x0 + u, y0 + v
        kind = "M3" if d < 4 else "M4"
        out += [f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{d / 2}" fill="none" stroke="#000" stroke-width="0.2"/>',
                f'<path d="M{cx - 3:.2f} {cy:.2f} H{cx + 3:.2f} M{cx:.2f} {cy - 3:.2f} V{cy + 3:.2f}" '
                f'stroke="#000" stroke-width="0.12"/>']
        dy = stagger[(u, v, d)]
        ty = cy + 6.5 + dy if v < l / 2 else cy - 4.5 - dy
        out.append(f'<text x="{cx:.2f}" y="{ty:.2f}" font-size="2.2" text-anchor="middle">{kind} Ø{fmt(d)} '
                   f'({fmt(u)}, {fmt(v)})</text>')
    out.append(f'<text x="{x0 + w / 2}" y="{y0 + l / 2}" font-size="2.6" text-anchor="middle" fill="#555">'
               f'hole positions (from left edge, from front edge) in mm</text>')
    # 100 mm check bar
    by = A4[1] - 12
    bx = (A4[0] - 100) / 2
    out.append(f'<path d="M{bx} {by} H{bx + 100}" stroke="#000" stroke-width="0.3"/>')
    for k in range(11):
        h = 3 if k % 5 == 0 else 1.6
        out.append(f'<path d="M{bx + 10 * k} {by} V{by - h}" stroke="#000" stroke-width="0.2"/>')
    out.append(f'<text x="{A4[0] / 2}" y="{by + 4.5}" font-size="3" text-anchor="middle">this bar must measure '
               f'100 mm</text>')
    out.append("</svg>")
    return "\n".join(out)


def overview(panels, material):
    s, gap, top = 0.5, 12, 22
    x = 10
    body = []
    for name, w, l, holes in panels:
        body.append(f'<text x="{x + w * s / 2}" y="{top - 6}" font-size="5" text-anchor="middle">{name}</text>')
        body.append(f'<text x="{x + w * s / 2}" y="{top - 1}" font-size="4" text-anchor="middle" fill="#555">'
                    f'{fmt(w)} x {fmt(l)}</text>')
        body.append(f'<rect x="{x}" y="{top + 2}" width="{w * s}" height="{l * s}" fill="#2b2b2b" stroke="#000" '
                    f'stroke-width="0.4"/>')
        for u, v, d in holes:
            body.append(f'<circle cx="{x + u * s:.2f}" cy="{top + 2 + v * s:.2f}" r="1.3" '
                        f'fill="{"#fff" if d < 4 else "#d9531e"}"/>')
        x += w * s + gap
    width, height = x, top + 2 + max(p[2] for p in panels) * s + 16
    return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" width="{width * 2:.0f}" height="{height * 2:.0f}" '
                      f'viewBox="0 0 {width:.1f} {height:.1f}" {FONT}>',
                      f'<rect width="{width:.1f}" height="{height:.1f}" fill="#fff"/>', *body,
                      f'<text x="10" y="{height - 6:.1f}" font-size="4" fill="#555">{material}, seen from outside, '
                      f'front edge at the top, scale 1:2. White dots are the M3 panel screws, orange dots on the '
                      f'bottom panel the M4 base screws.</text>',
                      "</svg>"])


def main():
    panels = load(sys.argv[1])
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    material = "3 mm black PVC foam"
    for i, p in enumerate(panels):
        slug = p[0].split()[0]
        (out / f"panel_{i}_{slug}.svg").write_text(template(p, material))
    (out / "panels_overview.svg").write_text(overview(panels, material))
    print(f"panels: {len(panels)} templates and the overview in {out}")


if __name__ == "__main__":
    main()
