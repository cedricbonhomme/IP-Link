#! /usr/bin/env python
"""sqlite_to_picviz
"""

__author__ = "Jerome Hussenet, Cedric Bonhomme"
__version__ = "$Revision: 0.1 $"
__date__ = "$Date: 2009/03/30 $"
__copyright__ = (
    "Copyright (c) 2009-2013 Jerome Hussenet, Copyright (c) 2009-2024 Cédric Bonhomme"
)
__license__ = "GNU General Public License v3 or later (GPLv3+)"

from datetime import datetime

import sqlite3

from sqlite_query import REQUEST_TYPES
from sqlite_query import build_query


def sqlite_to_picviz(sqlite_file, picviz_file, request_type, parameter):
    """Querys SQLite data base.

    Extracts information from the SQLite base
    and serialize an object containing the result.
    """
    if options.verbose:
        print("DB connect")
    conn = sqlite3.connect(sqlite_file, isolation_level=None)

    query, parameters = build_query("tts, ip_src, ip_dst", request_type, parameter)

    if options.verbose:
        print("Query sent to the base :\n\t" + query, *parameters)
    liste = conn.execute(query, parameters).fetchall()

    if options.verbose:
        print("Creating Picviz file...")
    picviz_header = 'header {\n\ttitle = "IP-Link - Picviz";\n}'
    picviz_axes = (
        'axes {\n\ttimeline t [label="Time"];\n\t'
        'ipv4    i [label="Source IP"];\n\t'
        'ipv4    j [label="Destination IP"];\n}'
    )
    picviz_data = "data {\n"
    picviz = picviz_header + picviz_axes + picviz_data

    for tts, ip_src, ip_dst in liste:
        datetime_time = datetime.fromtimestamp(tts)
        hour = datetime_time.strftime("%H:%M")
        picviz += f'\tt= "{hour}", i= "{ip_src}", j= "{ip_dst}" [color="red"];\n'
    picviz += "}"

    if options.verbose:
        print("Writting file...")
    pic = open(picviz_file, "w")
    pic.write(picviz)
    pic.close()


if __name__ == "__main__":
    # Point of entry in execution mode.
    from optparse import OptionParser

    parser = OptionParser()
    parser.add_option("-i", "--input", dest="sqlite_file", help="SQLite base")
    parser.add_option("-o", "--output", dest="picviz_file", help="Picviz file")
    parser.add_option(
        "-r",
        "--request",
        dest="request_type",
        type="choice",
        choices=REQUEST_TYPES,
        help="type of the request",
    )
    parser.add_option(
        "-p", "--parameter", dest="parameter", help="The parameter of the request"
    )
    parser.add_option(
        "-q",
        "--quiet",
        action="store_false",
        dest="verbose",
        help="be vewwy quiet (I'm hunting wabbits)",
    )
    parser.set_defaults(
        sqlite_file="./data/ip.sql",
        picviz_file="./data/ip.pcv",
        request_type="all",
        parameter="",
        verbose=True,
    )

    (options, args) = parser.parse_args()

    if options.request_type != "all" and options.parameter == "":
        parser.error("Request parameter needed")

    sqlite_to_picviz(
        options.sqlite_file,
        options.picviz_file,
        options.request_type,
        options.parameter,
    )
