"""Gallery of static HTML pages, with charts for each source."""

from html import escape
from pathlib import Path

from ip_link.exporters.charts import histogram
from ip_link.exporters.charts import pie_chart
from ip_link.packets import Links

HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>IP-Link report</title>
<style>
body { font-family: system-ui, sans-serif; margin: 2rem auto; max-width: 60rem; }
table { border-collapse: collapse; }
td { border-bottom: 1px solid #e7e7e7; padding: .25rem 1rem .25rem 0; }
img { max-width: 100%; }
</style>
</head>
<body>
"""
FOOTER = """<p><small>Generated with
<a href="https://github.com/cedricbonhomme/IP-Link">IP-Link</a>.</small></p>
</body>
</html>
"""


def _slug(address: str) -> str:
    # ':' is not allowed in file names on every system
    return address.replace(":", "-")


def _link(address: str, links: Links) -> str:
    name = escape(address)
    return f'<a href="{_slug(name)}.html">{name}</a>' if address in links else name


def _table(src: str, links: Links) -> str:
    rows = "".join(
        f"<tr><td>{_link(dst, links)}</td><td>{count}</td></tr>\n"
        for dst, count in links[src].most_common()
    )
    return f"<table>\n{rows}</table>\n"


def write_report(links: Links, folder: Path, top: int) -> None:
    """Write an index, and a page for each source."""
    (folder / "images").mkdir(parents=True, exist_ok=True)
    index = "<h1>IP-Link report</h1>\n"
    for src in links:
        title = f"IP contacted by {src}"
        index += f"<h2>IP contacted by {_link(src, links)}</h2>\n{_table(src, links)}"
        page = f'<p><a href="index.html">Index</a></p>\n<h1>{escape(title)}</h1>\n'
        for kind, draw in (("histogram", histogram), ("pie", pie_chart)):
            image = f"images/{_slug(src)}_{kind}.png"
            draw(title, links[src], top, folder / image)
            page += f'<p><img src="{image}" alt="{escape(title)}"></p>\n'
        page += _table(src, links)
        (folder / f"{_slug(src)}.html").write_text(HEAD + page + FOOTER, "utf-8")
    (folder / "index.html").write_text(HEAD + index + FOOTER, "utf-8")
