#! /usr/bin/env python
"""csv_to_histogram.py

Uses pylab Python module to display a histogram wich represent
the IP contacted by a source IP.
"""

__author__ = "Jerome Hussenet, Cedric Bonhomme"
__version__ = "$Revision: 0.2 $"
__date__ = "$Date: 2009/02/22 $"
__copyright__ = (
    "Copyright (c) 2009-2013 Jerome Hussenet, Copyright (c) 2009-2024 Cédric Bonhomme"
)
__license__ = "GNU General Public License v3 or later (GPLv3+)"

import csv

from charts import bar_chart
from charts import top_destinations


class excel_french(csv.Dialect):
    delimiter = ";"
    quotechar = '"'
    doublequote = True
    skipinitialspace = False
    lineterminator = "\n"
    quoting = csv.QUOTE_MINIMAL


csv.register_dialect("excel_french", excel_french)


def csv_to_histogram(csv_file, ip_src, image_file=None):
    """Display a histogram.

    The chart corresponds to the 10 IP most contacted by 'ip_src'.
    """
    with open(csv_file, newline="") as csv_obj:
        liste = [
            (row[1], row[2])
            for row in csv.reader(csv_obj, "excel_french")
            if row[0] == ip_src
        ]

    if not liste:
        print("No result for", ip_src)
        return

    labels, weights = zip(*top_destinations(liste))
    bar_chart("IPs contacted by " + ip_src, labels, weights, image_file)


if __name__ == "__main__":
    # Point of entry in execution mode.
    from optparse import OptionParser

    parser = OptionParser()
    parser.add_option("-i", "--input", dest="csv_file", help="CSV file")
    parser.add_option("-s", "--source-ip", dest="ip_src", help="Source IP")
    parser.add_option(
        "-o", "--output", dest="image_file", help="Save to a file instead of displaying"
    )
    parser.add_option(
        "-q",
        "--quiet",
        action="store_false",
        dest="verbose",
        help="be vewwy quiet (I'm hunting wabbits)",
    )
    parser.set_defaults(csv_file="./data/ip.csv", ip_src="192.168.1.1", verbose=True)

    (options, args) = parser.parse_args()

    csv_to_histogram(options.csv_file, options.ip_src, options.image_file)
