"""Text formats, written to a file object."""

import csv
import json
from datetime import datetime
from typing import TextIO
from xml.dom.minidom import Document

from ip_link.packets import Links
from ip_link.packets import Packet
from ip_link.packets import addresses


def write_csv(links: Links, output: TextIO) -> None:
    """Write 'source;destination;packets' lines."""
    writer = csv.writer(output, delimiter=";", lineterminator="\n")
    for src, destinations in links.items():
        for dst, count in destinations.items():
            writer.writerow([src, dst, count])


def write_json(links: Links, output: TextIO) -> None:
    """Write a list of nodes and a list of links, as used by D3.js."""
    names = addresses(links)
    index = {name: i for i, name in enumerate(names)}
    json.dump(
        {
            "nodes": [
                {"name": name, "group": 1 if name in links else 2} for name in names
            ],
            "links": [
                {"source": index[src], "target": index[dst], "value": count}
                for src, destinations in links.items()
                for dst, count in destinations.items()
            ],
        },
        output,
    )
    output.write("\n")


def write_xml(links: Links, output: TextIO) -> None:
    document = Document()
    root = document.appendChild(document.createElement("IP-Link"))
    for src, destinations in links.items():
        source = root.appendChild(document.createElement("ip_packet"))
        source.setAttribute("source_ip", src)
        for dst, count in destinations.items():
            element = source.appendChild(document.createElement("ip_packet"))
            element.setAttribute("destination_ip", dst)
            element.setAttribute("weight", str(count))
    document.writexml(output, addindent="  ", newl="\n", encoding="utf-8")


def write_graphviz(links: Links, output: TextIO, grouped: bool = False) -> None:
    """Write a DOT file.

    With 'grouped' the sources and the destinations are drawn in two boxes, so an
    address which is both appears twice.
    """
    output.write("digraph G {\n")
    if grouped:
        output.write("\trankdir=LR;\n\tnode [color=lightblue, style=filled];\n")
        destinations = dict.fromkeys(dst for found in links.values() for dst in found)
        for prefix, label, group in (
            ("src", "Source", links),
            ("dst", "Destination", destinations),
        ):
            output.write(f'\tsubgraph "cluster_{prefix}" {{\n\t\tlabel="{label}";\n')
            for name in group:
                output.write(f'\t\t"{prefix} {name}" [label="{name}"];\n')
            output.write("\t}\n")
        source, target = "src ", "dst "
    else:
        output.write("\tbgcolor=azure;\n\tranksep=10;\n\tcompound=true;\n")
        output.write("\tedge [arrowsize=2, color=gold];\n")
        for name in addresses(links):
            output.write(f'\t"{name}";\n')
        source = target = ""
    for src, found in links.items():
        for dst, count in found.items():
            output.write(f'\t"{source}{src}" -> "{target}{dst}" [label="{count}"];\n')
    output.write("}\n")


def write_circos(links: Links, output: TextIO) -> dict[str, int]:
    """Write the matrix of the addresses which are both source and destination.

    Return the number of packets sent and received by each of these addresses.
    """
    received = {dst for destinations in links.values() for dst in destinations}
    names = [src for src in links if src in received]
    output.write("\t".join(["ip", *names]) + "\n")
    totals = dict.fromkeys(names, 0)
    for src in names:
        row = [src]
        for dst in names:
            if src == dst:
                row.append("-")
                continue
            count = links[src][dst]
            totals[src] += count
            totals[dst] += count
            row.append(str(count))
        output.write("\t".join(row) + "\n")
    return totals


def write_picviz(packets: list[Packet], output: TextIO) -> None:
    """Write a parallel coordinates graph for Picviz."""
    addresses_type = "ipv4"
    if any(":" in packet.src for packet in packets):
        addresses_type = "string"  # Picviz does not support IPv6
    output.write(
        'header {\n\ttitle = "IP-Link - Picviz";\n}\n'
        'axes {\n\ttimeline t [label="Time"];\n'
        f'\t{addresses_type} i [label="Source IP"];\n'
        f'\t{addresses_type} j [label="Destination IP"];\n}}\n'
        "data {\n"
    )
    for packet in packets:
        time = datetime.fromtimestamp(packet.timestamp).strftime("%H:%M")
        output.write(
            f'\tt="{time}", i="{packet.src}", j="{packet.dst}" [color="red"];\n'
        )
    output.write("}\n")
