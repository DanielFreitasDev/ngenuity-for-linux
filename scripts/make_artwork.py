"""Draws the project artwork: README banners (dark and light) and the social preview image.

The keyboard is drawn from the real key coordinates of the Alloy Origins (layout 104, ANSI),
lit with a rainbow wave; nothing comes from HyperX artwork.

Usage: python3 scripts/make_artwork.py   (Inkscape converts the text to paths, so every viewer
shows the same letters, and renders the PNG preview)
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images"
LAYOUT = json.loads((ROOT / "src/ngenuity_for_linux/layouts/layout104.json").read_text())
ICON = (ROOT / "src/ngenuity_for_linux/data/io.github.danielfreitasdev.NgenuityForLinux.svg").read_text()
RAINBOW = ["#ff2d55", "#ff9f0a", "#ffd60a", "#30d158", "#22d3ee", "#0a84ff", "#bf5af2", "#ff2d55"]
FONT = "'Inter', 'Segoe UI', 'Noto Sans', 'DejaVu Sans', sans-serif"

THEMES = {
    "dark": {
        "background": ("#0b0c10", "#161922"),
        "title": "#f5f6fa",
        "accent": "#c7cbe0",
        "text": "#9aa0b4",
        "case": "#121419",
        "case_edge": "#2b2f3a",
        "key": "#1c1f27",
        "glow_opacity": 0.55,
    },
    "light": {
        "background": ("#f6f7fb", "#e8ebf3"),
        "title": "#12141a",
        "accent": "#3c4152",
        "text": "#4a5065",
        "case": "#1a1c22",
        "case_edge": "#2e323d",
        "key": "#24272f",
        "glow_opacity": 0.35,
    },
}


def keyboard(x0: float, y0: float, width: float, t: dict) -> tuple[str, float]:
    """The keyboard as SVG, scaled to ``width`` and placed at (x0, y0)."""
    min_x = min(k["x"] for k in LAYOUT)
    min_y = min(k["y"] for k in LAYOUT)
    max_x = max(k["x"] + k["w"] for k in LAYOUT)
    max_y = max(k["y"] + k["h"] for k in LAYOUT)
    pad = 12
    scale = width / (max_x - min_x + pad * 2)
    height = (max_y - min_y + pad * 2) * scale
    parts = [
        f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{width:.1f}" height="{height:.1f}" rx="{14 * scale:.1f}" '
        f'fill="{t["case"]}" stroke="{t["case_edge"]}" stroke-width="1.5"/>'
    ]
    caps, lights = [], []
    for key in LAYOUT:
        x = x0 + (key["x"] - min_x + pad - 2) * scale
        y = y0 + (key["y"] - min_y + pad - 2) * scale
        w = (key["w"] + 4) * scale
        h = (key["h"] + 4) * scale
        caps.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{3.2 * scale:.1f}"/>')
        lights.append(
            f'<rect x="{x + w * 0.3:.1f}" y="{y + h * 0.38:.1f}" width="{w * 0.4:.1f}" height="{h * 0.2:.1f}" '
            f'rx="{h * 0.1:.1f}"/>'
        )
    parts.append(f'<g fill="url(#glow)" filter="url(#blur)" opacity="{t["glow_opacity"]}">{"".join(caps)}</g>')
    parts.append(f'<g fill="{t["key"]}" stroke="url(#wave)" stroke-width="1.2">{"".join(caps)}</g>')
    parts.append(f'<g fill="url(#wave)">{"".join(lights)}</g>')
    return "\n".join(parts), height


def gradient(name: str, x1: float, x2: float) -> str:
    stops = "".join(f'<stop offset="{i / (len(RAINBOW) - 1):.3f}" stop-color="{c}"/>' for i, c in enumerate(RAINBOW))
    return f'<linearGradient id="{name}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="0" x2="{x2}" y2="0">{stops}</linearGradient>'


def icon(x: float, y: float, size: float) -> str:
    inner = ICON.split(">", 1)[1].rsplit("</svg>", 1)[0]
    return f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 256 256">{inner}</svg>'


def banner(theme: str, width: int = 1280, height: int = 420, social: bool = False) -> str:
    t = THEMES[theme]
    kb_width = 540 if not social else 700
    kb_x = width - kb_width - (52 if not social else 290)
    kb_y = 124 if not social else 300
    if social:
        kb_x = (width - kb_width) / 2
    drawing, _ = keyboard(kb_x, kb_y, kb_width, t)
    title_x = 64 if not social else width / 2
    anchor = "start" if not social else "middle"
    title_y = 196 if not social else 150
    tagline = (
        ["Lighting effects, key remapping and macros", "for the HyperX Alloy Origins keyboard."]
        if not social
        else ["The open-source HyperX NGENUITY alternative for Linux"]
    )
    lines = "".join(
        f'<text x="{title_x}" y="{title_y + 52 + 34 * i}" text-anchor="{anchor}" font-family="{FONT}" '
        f'font-size="{22 if not social else 24}" fill="{t["text"]}">{line}</text>'
        for i, line in enumerate(tagline)
    )
    badge_y = title_y + 52 + 34 * len(tagline) + 18
    badge = (
        f'<text x="{title_x}" y="{badge_y}" text-anchor="{anchor}" font-family="{FONT}" font-size="17" '
        f'letter-spacing="1.5" fill="{t["accent"]}">OPEN SOURCE · NO ROOT · EN · PT-BR · ES</text>'
        if not social
        else ""
    )
    icon_size = 76
    icon_svg = icon(title_x, title_y - 128, icon_size) if not social else icon(width / 2 - icon_size / 2, 18, icon_size)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="NGENUITY for Linux: lighting effects, key remapping and macros for the HyperX Alloy Origins keyboard">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{t["background"][0]}"/>
      <stop offset="1" stop-color="{t["background"][1]}"/>
    </linearGradient>
    {gradient("wave", kb_x, kb_x + kb_width)}
    {gradient("glow", kb_x, kb_x + kb_width)}
    {gradient("title", title_x if not social else width / 2 - 330, (title_x if not social else width / 2 - 330) + 520)}
    <filter id="blur" x="-20%" y="-40%" width="140%" height="180%"><feGaussianBlur stdDeviation="9"/></filter>
  </defs>
  <rect width="{width}" height="{height}" rx="{0 if social else 20}" fill="url(#bg)"/>
  {drawing}
  {icon_svg}
  <text x="{title_x}" y="{title_y}" text-anchor="{anchor}" font-family="{FONT}" font-size="{54 if not social else 66}" font-weight="800" fill="{t["title"]}">NGENUITY <tspan fill="url(#title)">for Linux</tspan></text>
  {lines}
  {badge}
</svg>
"""


def to_paths(svg: Path) -> None:
    """Turns text into outlines (same letters in every viewer) when Inkscape is available."""
    if shutil.which("inkscape"):
        subprocess.run(
            ["inkscape", str(svg), "--export-text-to-path", "--export-plain-svg", f"--export-filename={svg}"],
            check=True,
            capture_output=True,
        )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        path = OUT / f"banner-{theme}.svg"
        path.write_text(banner(theme))
        to_paths(path)
    social = OUT / "social-preview.svg"
    social.write_text(banner("dark", 1280, 640, social=True))
    if shutil.which("inkscape"):
        subprocess.run(
            ["inkscape", str(social), "--export-type=png", f"--export-filename={OUT / 'social-preview.png'}"],
            check=True,
            capture_output=True,
        )
    social.unlink()
    print(f"artwork written to {OUT}")


if __name__ == "__main__":
    main()
