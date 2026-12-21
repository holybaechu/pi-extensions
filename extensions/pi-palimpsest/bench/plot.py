"""Regenerate the README charts: python3 extensions/pi-palimpsest/bench/plot.py.

From ab-errands-idle-opus-5-5, side-projects, rep 1. In each arm's final Pi
session, group assistant usage by preceding user message. Take the largest
input + cacheRead + cacheWrite in each group. Keep only counts, not transcripts.
"""

from pathlib import Path

# fmt: off
STOCK = [8688, 15423, 46324, 52116, 71254, 102946, 111259, 113508, 116636, 136638, 140188, 144377, 152428, 154998]
PALIMPSEST = [8611, 15667, 21763, 22319, 33971, 23905, 30548, 33643, 36779, 54737, 42426, 46652, 50761, 54488]
# fmt: on


def chart(background, text, muted, grid, gap, blue, green):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 390" width="900" height="390" role="img" aria-labelledby="title desc">',
        '<title id="title">Peak prompt size per user request</title>',
        '<desc id="desc">Across 14 requests, stock Pi peaked at 154,998 tokens and Pi with Palimpsest at 54,737. Six-minute pauses preceded requests 4, 7, 10 and 13.</desc>',
        f'<rect x="0.5" y="0.5" width="899" height="389" rx="8" fill="{background}" stroke="{grid}"/>',
        f'<g font-family="-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif" font-size="16" fill="{muted}">',
        f'<text x="26" y="38" font-size="21" font-weight="600" fill="{text}">Largest prompt per request · tokens</text>',
        f'<rect x="720" y="22" width="16" height="18" rx="3" fill="{gap}"/>',
        '<text x="745" y="37">6 min pause</text>',
    ]
    for step in (4, 7, 10, 13):
        svg.append(f'<rect x="{80 + (step - 1.5) * 48 - 9}" y="62" width="18" height="272" fill="{gap}"/>')
    for k in (0, 50, 100, 150):
        y = 334 - k * 1.7
        svg.append(f'<path d="M80 {y}H704" stroke="{grid}"/>')
        svg.append(f'<text x="66" y="{y + 5}" text-anchor="end">{k}{"k" if k else ""}</text>')
    for i in range(14):
        svg.append(f'<text x="{80 + i * 48}" y="364" text-anchor="middle">{i + 1}</text>')
    for label, values, color in [("Stock Pi", STOCK, blue), ("Palimpsest", PALIMPSEST, green)]:
        points = [(80 + i * 48, round(334 - v * 0.0017, 1)) for i, v in enumerate(values)]
        coords = " ".join(f"{x},{y}" for x, y in points)
        svg.append(
            f'<polyline points="{coords}" stroke="{color}" stroke-width="3" stroke-linejoin="round" fill="none"/>'
        )
        for x, y in points:
            svg.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}"/>')
        y = points[-1][1]
        svg.append(f'<text x="724" y="{y - 3}" font-size="18" font-weight="600" fill="{color}">{label}</text>')
        svg.append(f'<text x="724" y="{y + 20}">{values[-1]:,} tokens</text>')
    return "\n".join([*svg, "</g>", "</svg>", ""])


if __name__ == "__main__":
    docs = Path(__file__).resolve().parents[1] / "docs"
    light = chart("#ffffff", "#1f2328", "#59636e", "#d1d9e0", "#e6edf3", "#0969da", "#1a7f37")
    dark = chart("#0d1117", "#f0f6fc", "#9198a1", "#3d444d", "#212830", "#58a6ff", "#3fb950")
    (docs / "prompt-size.svg").write_text(light, encoding="utf-8")
    (docs / "prompt-size-dark.svg").write_text(dark, encoding="utf-8")
