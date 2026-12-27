"""Read the packets of a network capture."""

from collections.abc import Iterator
from pathlib import Path

from pypacker import ppcap
from pypacker.layer3 import ip
from pypacker.layer4 import tcp
from pypacker.layer4 import udp
from pypacker.layer12 import ethernet

from ip_link.packets import IPLinkError
from ip_link.packets import Packet


def read_capture(path: Path) -> Iterator[Packet]:
    """Yield the IP packets of a pcap file."""
    try:
        reader = ppcap.Reader(filename=str(path))
    except Exception as e:
        raise IPLinkError(f"{path} is not a capture") from e
    for timestamp, data in reader:
        frame = ethernet.Ethernet(data)
        packet = frame[ip.IP]
        if packet is None:
            continue
        segment = frame[tcp.TCP] or frame[udp.UDP]
        yield Packet(
            timestamp / 1e9,  # Pypacker provides nanoseconds
            packet.src_s,
            packet.dst_s,
            packet.p,
            segment.sport if segment else None,
            segment.dport if segment else None,
            len(data),
        )
