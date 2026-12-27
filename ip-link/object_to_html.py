#! /usr/bin/env python
"""object_to_html.py

Generate an HTML gallery.
"""

__author__ = "Jerome Hussenet, Cedric Bonhomme"
__version__ = "$Revision: 0.4 $"
__date__ = "$Date: 2009/02/23 $"
__copyright__ = (
    "Copyright (c) 2009-2013 Jerome Hussenet, Copyright (c) 2009-2024 Cédric Bonhomme"
)
__license__ = "GNU General Public License v3 or later (GPLv3+)"

import os
import pickle
from html import escape

from charts import bar_chart
from charts import pie_chart
from charts import top_destinations

HEAD = (
    '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
    "<title>IP-Link</title>\n</head>\n<body>\n<h1>IP-Link Report</h1>\n"
)
FOOTER = (
    "<h6>IP-Link - Copyright (c) 2009-2013 J&eacute;r&ocirc;me Hussenet, "
    "Copyright (c) 2009-2024 C&eacute;dric Bonhomme</h6>\n</body>\n</html>\n"
)


def write_page(file_name, content):
    """Write an HTML page."""
    with open(file_name, "w", encoding="utf-8") as html_file:
        html_file.write(HEAD + content + FOOTER)


def link(ip, dic_ip):
    """Return a link to the details page of an IP, if it has one."""
    ip = escape(ip)
    return f'<a href="./{ip}.details.html">{ip}</a>' if ip in dic_ip else ip


def create_details(ip_src, dic_ip, html_folder):
    """Create the charts and the details page of a source IP."""
    destinations = top_destinations(dic_ip[ip_src].items())
    weights = [weight for _, weight in destinations]
    # the charts use the numbers of the legend
    labels = [str(i) for i in range(1, len(destinations) + 1)]
    prefix = "images/" + ip_src.replace(".", "_")

    if options.verbose:
        print("Creating the HTML page for", ip_src)
    title = "Most contacted IP by " + ip_src
    images = os.path.join(html_folder, prefix)
    bar_chart(title, labels, weights, images + "_hist.png")
    pie_chart(title, labels, weights, images + "_pie.png")

    html = f"<h2>Report for {ip_src}</h2>\n<h3>{title}</h3>\n"
    for kind in ("hist", "pie"):
        html += f'<div><img src="./{prefix}_{kind}.png" alt="{title}" /></div>\n'
    html += "<h3>Legend</h3>\n<ol>\n"
    for ip_dst, weight in destinations:
        html += f"<li>{link(ip_dst, dic_ip)}, weight: {weight}</li>\n"
    html += "</ol>\n"
    write_page(os.path.join(html_folder, ip_src + ".details.html"), html)


def object_to_html(obj_file, html_folder):
    """Generate an HTML gallery.

    Go through all the sources and destinations IP
    in order to create the index and the details pages.
    """
    if options.verbose:
        print("Loading dictionary...")
    with open(obj_file, "rb") as dic_obj:
        dic_ip = pickle.load(dic_obj)

    os.makedirs(os.path.join(html_folder, "images"), exist_ok=True)

    html = ""
    for ip_src in dic_ip:
        html += f"<h2>IP contacted by {link(ip_src, dic_ip)}</h2>\n"
        html += '<table border="1">\n'
        for ip_dst, weight in dic_ip[ip_src].items():
            html += f"<tr><td>{link(ip_dst, dic_ip)}</td><td>{weight}</td></tr>\n"
        html += "</table>\n"
        create_details(ip_src, dic_ip, html_folder)

    if options.verbose:
        print("Creating HTML index...")
    write_page(os.path.join(html_folder, "index.html"), html)


if __name__ == "__main__":
    # Point of entry in execution mode.
    from optparse import OptionParser

    parser = OptionParser()
    parser.add_option("-i", "--input", dest="obj_file", help="Python serialized object")
    parser.add_option("-o", "--output", dest="html_folder", help="Output folder")
    parser.add_option(
        "-q",
        "--quiet",
        action="store_false",
        dest="verbose",
        help="be vewwy quiet (I'm hunting wabbits)",
    )
    parser.set_defaults(obj_file="./data/dic.pyobj", html_folder="./html", verbose=True)

    (options, args) = parser.parse_args()

    # the serialized object can also be given as an argument
    object_to_html(args[0] if args else options.obj_file, options.html_folder)
