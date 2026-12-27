#! /usr/bin/env python
"""pcap_to_sqlite

Generate the SQLite base from the pcap file.

Data extracted from the capture are :
 - the timestamp ;
 - destination address ;
 - source address ;
 - destination port ;
 - source port ;
 - protocol (TCP/UDP).

http://sourceforge.net/projects/pylibpcap/
"""

__author__ = "Jerome Hussenet, Cedric Bonhomme"
__version__ = "$Revision: 0.2 $"
__date__ = "$Date: 2012/02/05 $"
__copyright__ = (
    "Copyright (c) 2010-2012 Jerome Hussenet, Copyright (c) 2010-2012 Cedric Bonhomme"
)
__license__ = "GNU General Public License v3 or later (GPLv3+)"

import sqlite3

from pypacker import ppcap
from pypacker.layer12 import ethernet
from pypacker.layer3 import ip
from pypacker.layer4 import tcp
from pypacker.layer4 import udp


def pcap_to_sqlite(pcap_file, sqlite_file):
    """Generate the SQLite base.

    Read the pcap file given in parameter, extracts source and destination IP
    and create the SQLite base.
    """
    reader = ppcap.Reader(filename=pcap_file)

    conn = sqlite3.connect(sqlite_file)
    c = conn.cursor()

    if options.verbose:
        print("Creating table.")
    c.execute(
        """create table ip_link
    (tts real, ip_src text, ip_dst text, prot int1, port_src int4, port_dst int4)"""
    )

    if options.verbose:
        print("Reading pcap and inserting values in the table...")
    stat = {}
    for ts, buf in reader:
        packet = ethernet.Ethernet(buf)
        ip_packet = packet[ip.IP]
        if ip_packet is None:
            continue
        stat[ip_packet.p] = stat.get(ip_packet.p, 0) + 1
        segment = packet[tcp.TCP] or packet[udp.UDP]
        if segment is None:
            continue
        # Pypacker provides timestamps in nanoseconds
        c.execute(
            "insert into ip_link values (?,?,?,?,?,?)",
            (
                ts / 1e9,
                ip_packet.src_s,
                ip_packet.dst_s,
                ip_packet.p,
                segment.sport,
                segment.dport,
            ),
        )

    conn.commit()
    c.close()
    if options.verbose:
        print(stat)


if __name__ == "__main__":
    # Point of entry in execution mode.
    from optparse import OptionParser

    parser = OptionParser()
    parser.add_option("-i", "--input", dest="pcap_file", help="pcap file")
    parser.add_option(
        "-o", "--output", dest="sqlite_file", help="SQLite base to generate"
    )
    parser.add_option(
        "-q",
        "--quiet",
        action="store_false",
        dest="verbose",
        help="be vewwy quiet (I'm hunting wabbits)",
    )
    parser.set_defaults(
        pcap_file="./captures/jubrowska-capture_1.cap",
        sqlite_file="./data/ip.sql",
        verbose=True,
    )

    (options, args) = parser.parse_args()

    pcap_to_sqlite(options.pcap_file, options.sqlite_file)
