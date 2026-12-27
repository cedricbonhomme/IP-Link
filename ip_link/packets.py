"""The data shared by all the commands: packets, and links counted from them."""

from collections import Counter
from collections.abc import Iterable
from typing import NamedTuple

PROTOCOLS = {1: "icmp", 2: "igmp", 6: "tcp", 17: "udp", 58: "icmp6", 132: "sctp"}

# {source: {destination: number of packets}}
Links = dict[str, Counter[str]]


class IPLinkError(Exception):
    """An error to report to the user, without traceback."""


class Packet(NamedTuple):
    timestamp: float  # seconds since the epoch
    src: str
    dst: str
    protocol: int
    sport: int | None  # ports are only known for TCP and UDP
    dport: int | None
    length: int  # bytes


def protocol_name(number: int) -> str:
    return PROTOCOLS.get(number, str(number))


def count_links(packets: Iterable[Packet]) -> Links:
    """Count the packets sent by each source to each destination."""
    links: Links = {}
    for packet in packets:
        links.setdefault(packet.src, Counter())[packet.dst] += 1
    return links


def addresses(links: Links) -> list[str]:
    """List all the addresses, sources first."""
    found = dict.fromkeys(links)
    for destinations in links.values():
        found.update(dict.fromkeys(destinations))
    return list(found)
