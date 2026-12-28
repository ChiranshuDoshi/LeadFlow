"""Draw docs/dashboard_preview.svg from the reporting views.

This is a preview of the Power BI report for machines without Power BI.

    python3 scripts/dashboard_preview.py
"""
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent


def query(sql: str) -> list[list[str]]:
    out = subprocess.run(
        ["docker", "compose", "exec", "-T", "postgres", "psql", "-U", "leadflow",
         "-d", "leadflow", "-At", "-F", "|", "-c", sql],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout
    return [line.split("|") for line in out.splitlines() if line]


def text(x, y, value, size=13, weight=400, fill="#1f2933", anchor="start"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}">{escape(str(value))}</text>')


def bars(x, y, title, rows):
    parts = [text(x, y, title, 15, 600)]
    for i, (label, value) in enumerate(rows):
        top = y + 18 + i * 28
        parts.append(text(x, top + 14, label.replace("_", " ")))
        parts.append(f'<rect x="{x + 125}" y="{top}" width="{value * 210:.1f}" height="18" '
                     f'rx="3" fill="#2f6f8f"/>')
        parts.append(text(x + 132 + value * 210, top + 14, f"{value:.0%}", 12))
    return parts


def main() -> None:
    total, median, p95, match, conversion = query(
        "SELECT count(*),"
        " percentile_cont(0.5) WITHIN GROUP (ORDER BY routing_seconds),"
        " percentile_cont(0.95) WITHIN GROUP (ORDER BY routing_seconds),"
        " avg(enrichment_matched::int), avg(is_converted::int) FROM leadflow.v_leads")[0]
    cards = [("Leads", total), ("Median routing", f"{float(median):.2f} s"),
             ("p95 routing", f"{float(p95):.2f} s"),
             ("Enrichment match", f"{float(match):.0%}"), ("Conversion", f"{float(conversion):.0%}")]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="860" height="330" '
           'font-family="Helvetica, Arial, sans-serif">',
           '<rect width="860" height="330" fill="#ffffff"/>',
           text(20, 30, "LeadFlow - lead lifecycle (synthetic data)", 18, 700)]
    for i, (label, value) in enumerate(cards):
        x = 20 + i * 166
        svg.append(f'<rect x="{x}" y="46" width="154" height="66" rx="6" fill="#eef3f6"/>')
        svg.append(text(x + 12, 68, label, 12, fill="#52606d"))
        svg.append(text(x + 12, 98, value, 22, 700))
    for x, title, view, column in [
        (20, "Conversion by source", "v_conversion_by_source", "conversion_rate"),
        (440, "Enrichment match rate by source", "v_enrichment_match", "match_rate"),
    ]:
        rows = query(f"SELECT source, {column} FROM leadflow.{view} ORDER BY 2 DESC")
        svg += bars(x, 148, title, [(name, float(value)) for name, value in rows])
    (ROOT / "docs" / "dashboard_preview.svg").write_text("\n".join(svg + ["</svg>"]) + "\n")
    print("wrote docs/dashboard_preview.svg")


if __name__ == "__main__":
    main()
