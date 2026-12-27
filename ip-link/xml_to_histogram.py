#! /usr/bin/env python
"""xml_to_histogram.py

Uses pylab Python module to display a histogram wich represent
the IP contacted by a source IP.
"""

__author__ = "Jerome Hussenet, Cedric Bonhomme"
__version__ = "$Revision: 0.1 $"
__date__ = "$Date: 2009/02/22 $"
__copyright__ = (
    "Copyright (c) 2009-2013 Jerome Hussenet, Copyright (c) 2009-2024 Cédric Bonhomme"
)
__license__ = "GNU General Public License v3 or later (GPLv3+)"

from xml.dom.minidom import parse

from charts import bar_chart
from charts import top_destinations


def xml_to_histogram(xml_file, ip_src, image_file=None):
    """Display a histogram.

    The generated histogram corresponds to the 10 IP most contacted by 'ip_src'.
    """
    liste = []
    for source in parse(xml_file).getElementsByTagName("ip_packet"):
        if source.getAttribute("source_ip") == ip_src:
            for ip_dst in source.getElementsByTagName("ip_packet"):
                liste.append(
                    (
                        ip_dst.getAttribute("destination_ip"),
                        ip_dst.getAttribute("weight"),
                    )
                )

    if not liste:
        print("No result for", ip_src)
        return

    labels, weights = zip(*top_destinations(liste))
    bar_chart("IPs contacted by " + ip_src, labels, weights, image_file)


if __name__ == "__main__":
    # Point of entry in execution mode.
    from optparse import OptionParser

    parser = OptionParser()
    parser.add_option("-i", "--input", dest="xml_file", help="XML file")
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
    parser.set_defaults(xml_file="./data/ip.xml", ip_src="192.168.1.1", verbose=True)

    (options, args) = parser.parse_args()

    xml_to_histogram(options.xml_file, options.ip_src, options.image_file)
