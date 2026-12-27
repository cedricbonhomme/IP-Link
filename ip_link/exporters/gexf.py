"""Graph for Gephi."""

from pathlib import Path

import networkx

from ip_link.packets import Links


def write_gexf(links: Links, path: Path) -> None:
    graph = networkx.DiGraph()
    for src, destinations in links.items():
        for dst, count in destinations.items():
            graph.add_edge(src, dst, weight=count)
    networkx.write_gexf(graph, path)
