"""Regenerate the README charts: python3 extensions/pi-shellmode/bench/plot.py."""

import json
from pathlib import Path

BENCH = Path(__file__).resolve().parent
SETUPS = {
    "candidate": "Shellmode",
    "default": "Pi defaults",
    "codemode": "Codemode",
    "direct": "Direct MCP",
    "freehand": "Freehand",
}


def results(model):
    path = BENCH / "results" / f"ab-fresh-{model}-5-5-all" / "runs.jsonl"
    runs = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    for arm, label in SETUPS.items():
        rows = [r for r in runs if r["arm"] == arm]
        solved = sum(r["solved"] for r in rows)
        cost = sum(r["cost_usd"] for r in rows) / solved
        if len(rows) != 120 or cost > 0.80:
            raise ValueError(f"Check the chart scale and run count for {model} {arm}")
        yield label, cost, solved


def chart(background, text, muted, border, blue, green):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 362" width="900" height="362" role="img" aria-labelledby="title desc">',
        '<title id="title">AutomationBench: cost per solved run</title>',
        '<desc id="desc">Bars start at zero and use the same scale for both models. Each setup ran 120 times.</desc>',
        f'<rect x="0.5" y="0.5" width="899" height="361" rx="8" fill="{background}" stroke="{border}"/>',
        f'<g font-family="-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif" font-size="16" fill="{text}">',
        '<text x="24" y="37" font-size="21" font-weight="600">Cost per solved run</text>',
        f'<text x="876" y="36" text-anchor="end" fill="{muted}">AutomationBench · 120 runs per setup</text>',
        f'<path d="M24 94H876M24 305H876M511 60V305" stroke="{border}"/>',
    ]
    for x, model in [(162, "sonnet"), (540, "opus")]:
        svg.append(f'<text x="{x}" y="80" font-size="18" font-weight="600">{model.title()} 5.5</text>')
        svg.append(f'<text x="{x + 336}" y="80" text-anchor="end" fill="{muted}">Solved</text>')
        for i, (label, cost, solved) in enumerate(results(model)):
            y = 116 + 42 * i
            color = green if label == "Shellmode" else blue
            width = round(cost * 260, 1)
            if x == 162:
                svg.append(f'<text x="24" y="{y + 5}" font-weight="600">{label}</text>')
            svg.extend(
                [
                    f'<rect x="{x}" y="{y - 9}" width="{width}" height="18" rx="3" fill="{color}"/>',
                    f'<text x="{x + width + 10:.1f}" y="{y + 5}">${cost:.4f}</text>',
                    f'<text x="{x + 336}" y="{y + 5}" text-anchor="end">{solved}</text>',
                ]
            )
    svg.append(
        f'<text x="24" y="338" fill="{muted}">Cost per solve = total cost of all 120 runs divided by the number of successful runs.</text>'
    )
    return "\n".join([*svg, "</g>", "</svg>", ""])


if __name__ == "__main__":
    assets = BENCH.parent / "docs" / "assets"
    light = chart("#ffffff", "#1f2328", "#59636e", "#d1d9e0", "#0969da", "#1a7f37")
    dark = chart("#0d1117", "#f0f6fc", "#9198a1", "#3d444d", "#58a6ff", "#3fb950")
    (assets / "cost-per-solve.svg").write_text(light, encoding="utf-8")
    (assets / "cost-per-solve-dark.svg").write_text(dark, encoding="utf-8")
