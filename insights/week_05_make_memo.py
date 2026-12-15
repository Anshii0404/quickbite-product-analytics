"""QuickBite: week 5, session 1 - build the two-page findings memo.

    python insights/week_05_make_memo.py

Reads the chart numbers from the week 3 views (so the charts can never drift from the data), fills the memo text
in insights/week_05_findings_memo.html.j2, writes insights/findings_memo.html, and prints it to
insights/findings_memo.pdf with Microsoft Edge (headless). Needs the local quickbite database (password from
pgpass.conf, as for the tests) and Edge, which Windows 11 includes.

To change the wording, edit the .j2 template and run this script again. tests/test_week05_findings_memo.py checks
the numbers in the memo against the database and the findings log.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TEMPLATE = "week_05_findings_memo.html.j2"
HTML_OUT = HERE / "findings_memo.html"
PDF_OUT = HERE / "findings_memo.pdf"

ACCENT, GREY, RED = "#2F5597", "#A6A6A6", "#C00000"

# One query per chart; each returns (label, value) rows in display order.
QUERIES = {
    "payment": """
        SELECT CASE device_os WHEN 'android' THEN 'Android' ELSE 'iOS' END || ' Tier ' || city_tier,
               ROUND(100.0 * SUM(payment_success) / SUM(checkout_start), 1)
        FROM vw_session_funnel
        WHERE session_date < '2026-11-23' AND city_tier IS NOT NULL
        GROUP BY device_os, city_tier ORDER BY device_os, city_tier""",
    "experiment": """
        SELECT 'Control (current)', control FROM vw_experiment_results WHERE role = 'primary'
        UNION ALL
        SELECT 'One-tap', treatment FROM vw_experiment_results WHERE role = 'primary'""",
    "channels": """
        SELECT INITCAP(REPLACE(acquisition_channel, '_', ' ')), ROUND(100.0 * AVG(d30_retained::int), 1)
        FROM vw_user_churn
        WHERE signup_ts >= '2026-01-01' AND signup_ts < '2026-12-01'
        GROUP BY 1 ORDER BY 2 DESC""",
    "late": """
        SELECT CASE late_so_far WHEN '2+' THEN '2 or more' ELSE late_so_far END,
               ROUND(100.0 * SUM(last_orders) / SUM(orders), 2)
        FROM vw_order_churn GROUP BY late_so_far ORDER BY late_so_far""",
    "stores": """
        SELECT store_name || ' (T' || city_tier || ')', ROUND(SUM(delivered_orders) / 90.0, 1)
        FROM vw_store_daily WHERE order_date >= '2026-10-03'
        GROUP BY store_name, city_tier ORDER BY 2 DESC""",
}


def psql_exe():
    found = shutil.which("psql")
    if found:
        return found
    default = Path(r"C:\Program Files\PostgreSQL\16\bin\psql.exe")
    if default.exists():
        return str(default)
    sys.exit("psql not found: install PostgreSQL 16 or add it to PATH")


def query(sql):
    args = [psql_exe(), "-U", "postgres", "-h", "localhost", "-d", "quickbite", "-X", "-w",
            "-v", "ON_ERROR_STOP=1", "-At", "-F", "|", "-c", sql]
    res = subprocess.run(args, capture_output=True, text=True, timeout=120)
    if res.returncode != 0:
        sys.exit(f"psql failed: {res.stderr.strip()}")
    return [(label, float(value)) for label, value in
            (line.split("|") for line in res.stdout.strip().splitlines() if line)]


def chart_data():
    return {name: query(sql) for name, sql in QUERIES.items()}


def bar_chart(rows, unit="%", max_value=100.0, highlight=(), red=(), line=None, line_label="",
              decimals=1, width=330, label_width=118):
    """A small horizontal bar chart as inline SVG (no chart library needed)."""
    bar_h, gap, top = 15, 6, 4
    plot_w = width - label_width - 44
    height = top + len(rows) * (bar_h + gap) + (14 if line is not None else 2)
    parts = [f'<svg class="chart" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
             f'role="img" xmlns="http://www.w3.org/2000/svg">']
    for i, (label, value) in enumerate(rows):
        y = top + i * (bar_h + gap)
        w = max(1.0, plot_w * value / max_value)
        colour = RED if label in red else ACCENT if label in highlight else GREY
        parts.append(f'<text x="{label_width - 6}" y="{y + bar_h - 4}" text-anchor="end" class="lbl">'
                     f'{escape(label)}</text>')
        parts.append(f'<rect x="{label_width}" y="{y}" width="{w:.1f}" height="{bar_h}" fill="{colour}"/>')
        parts.append(f'<text x="{label_width + w + 4:.1f}" y="{y + bar_h - 4}" class="val">'
                     f'{value:.{decimals}f}{unit}</text>')
    if line is not None:
        x = label_width + plot_w * line / max_value
        bottom = top + len(rows) * (bar_h + gap)
        parts.append(f'<line x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{bottom}" stroke="#000" '
                     f'stroke-dasharray="3 2" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{bottom + 11}" text-anchor="middle" class="lbl">{line_label}</text>')
    parts.append("</svg>")
    return "".join(parts)


def charts(data):
    stores = data["stores"]
    return {
        "chart_payment": bar_chart(data["payment"], red={"Android Tier 2"}),
        "chart_experiment": bar_chart(data["experiment"], highlight={"One-tap"}, decimals=2),
        "chart_channels": bar_chart(data["channels"], highlight={"Instagram"}),
        "chart_late": bar_chart(data["late"], max_value=6.0, highlight={"2 or more"}, decimals=2),
        "chart_stores": bar_chart(stores, unit="", max_value=150.0, line=100, line_label="break-even 100",
                                  red={label for label, value in stores if value < 100}, label_width=150),
    }


def render():
    env = Environment(loader=FileSystemLoader(HERE), undefined=StrictUndefined, autoescape=False)
    html = env.get_template(TEMPLATE).render(**charts(chart_data()))
    HTML_OUT.write_text(html, encoding="utf-8")
    return HTML_OUT


def edge_exe():
    for candidate in [shutil.which("msedge"),
                      r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                      r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]:
        if candidate and Path(candidate).exists():
            return candidate
    sys.exit("Microsoft Edge not found: open insights/findings_memo.html and print it to PDF by hand")


def print_pdf(html_path):
    with tempfile.TemporaryDirectory() as profile:  # a throwaway profile, so the user's Edge is not touched
        args = [edge_exe(), "--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer",
                f"--user-data-dir={profile}", f"--print-to-pdf={PDF_OUT}", html_path.resolve().as_uri()]
        subprocess.run(args, capture_output=True, timeout=120)
    if not PDF_OUT.exists() or PDF_OUT.stat().st_size == 0:
        sys.exit("Edge did not write the PDF")
    return PDF_OUT


if __name__ == "__main__":
    if PDF_OUT.exists():
        os.remove(PDF_OUT)
    pdf = print_pdf(render())
    print(f"wrote {HTML_OUT.relative_to(ROOT)} and {pdf.relative_to(ROOT)} ({pdf.stat().st_size:,} bytes)")
