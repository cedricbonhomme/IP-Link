"""Interactive HTML page, which contains the traffic and does not need a server."""

import json
from importlib.resources import files
from ipaddress import ip_address
from pathlib import Path

from ip_link.packets import Packet
from ip_link.packets import protocol_name

PERIODS = 120


def _kind(address: str) -> str:
    ip = ip_address(address)
    if ip.is_multicast or address == "255.255.255.255":
        return "group"
    return "public" if ip.is_global else "private"


def summarize(packets: list[Packet], title: str) -> dict:
    """Group the packets by period, addresses, protocol and port.

    Only the lower port is kept: it is usually the one of the service, and the other
    one is different for each connection.
    """
    start = min(packet.timestamp for packet in packets)
    duration = max(packet.timestamp for packet in packets) - start
    step = duration / PERIODS or 1
    periods = PERIODS if duration else 1
    addresses = {address for packet in packets for address in (packet.src, packet.dst)}
    ordered = sorted(
        addresses, key=lambda ip: (ip_address(ip).version, int(ip_address(ip)))
    )
    index = {address: i for i, address in enumerate(ordered)}

    rows: dict[tuple, list[int]] = {}
    for packet in packets:
        port = -1
        if packet.sport is not None and packet.dport is not None:
            port = min(packet.sport, packet.dport)
        period = min(int((packet.timestamp - start) / step), periods - 1)
        key = (period, index[packet.src], index[packet.dst], packet.protocol, port)
        total = rows.setdefault(key, [0, 0])
        total[0] += 1
        total[1] += packet.length
    protocols = sorted({packet.protocol for packet in packets})
    return {
        "title": title,
        "start": start,
        "step": step,
        "periods": periods,
        "ips": [[address, _kind(address)] for address in ordered],
        "protocols": [[number, protocol_name(number)] for number in protocols],
        "rows": [[*key, *total] for key, total in rows.items()],
    }


def write_view(packets: list[Packet], title: str, path: Path) -> None:
    data = json.dumps(summarize(packets, title), separators=(",", ":"))
    # the data must not be able to close the <script> element
    data = data.replace("<", "\\u003c")
    template = files("ip_link").joinpath("templates/view.html").read_text("utf-8")
    path.write_text(template.replace("__DATA__", data), "utf-8")
