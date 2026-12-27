#! /usr/bin/env python
"""sqlite_to_object

Read the data from the base and generate a serialized graph object.

Allows to filter the content of the base.
Filters can be made on:
 - the timestamp ;
 - destination address ;
 - source address.
"""

__author__ = "Jerome Hussenet, Cedric Bonhomme"
__version__ = "$Revision: 0.4 $"
__date__ = "$Date: 2010/12/01 $"
__copyright__ = (
    "Copyright (c) 2009, 2010 Jerome Hussenet, Copyright (c) 2009, 2010 Cedric Bonhomme"
)
__license__ = "GNU General Public License v3 or later (GPLv3+)"

from collections import Counter
from collections import defaultdict

import pickle
import sqlite3

from sqlite_query import REQUEST_TYPES
from sqlite_query import build_query


def sqlite_to_object(sqlite_file, obj_file, request_type, parameter):
    """Querys SQLite data base.

    Extracts information (IP/Port source and IP/Port destination) from the SQLite base
    and serialize an object containing the result.
    """
    if options.verbose:
        print("DB connect")
    conn = sqlite3.connect(sqlite_file, isolation_level=None)

    query, parameters = build_query("ip_src, ip_dst", request_type, parameter)

    if options.verbose:
        print("Query sent to the base :\n\t" + query, *parameters)
    liste = conn.execute(query, parameters).fetchall()

    dic_ip = defaultdict()
    if options.verbose:
        print("Creating object...")
        print("Reading query result...")
    for ip_src, ip_dst in liste:
        if ip_src not in dic_ip:
            dic_ip[ip_src] = Counter()
            dic_ip[ip_src][ip_dst] += 1
        else:
            dic_ip[ip_src][ip_dst] += 1

    if options.verbose:
        print("Serialization...")
    with open(obj_file, "wb") as dic_obj:
        pickle.dump(dic_ip, dic_obj)


if __name__ == "__main__":
    # Point of entry in execution mode.
    from optparse import OptionParser

    parser = OptionParser()
    parser.add_option("-i", "--input", dest="sqlite_file", help="SQLite base")
    parser.add_option(
        "-o", "--output", dest="obj_file", help="The Python serialized object"
    )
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
        obj_file="./data/dic.pyobj",
        request_type="all",
        parameter="",
        verbose=True,
    )

    (options, args) = parser.parse_args()

    if options.request_type != "all" and options.parameter == "":
        parser.error("Request parameter needed")

    sqlite_to_object(
        options.sqlite_file, options.obj_file, options.request_type, options.parameter
    )
