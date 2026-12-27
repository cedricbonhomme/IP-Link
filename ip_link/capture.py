"""Read the packets of a network capture.

The pcap and pcapng files are read here, since Pypacker does not support pcapng, and
Pypacker decodes the packets.
"""

import gzip
import struct
from collections.abc import Iterator
from pathlib import Path
from typing import BinaryIO
from typing import NamedTuple

from pypacker.layer3 import ip
from pypacker.layer3 import ip6
from pypacker.layer4 import tcp
from pypacker.layer4 import udp
from pypacker.layer12 import ethernet
from pypacker.layer12 import ieee80211
from pypacker.layer12 import radiotap

from ip_link.packets import IPLinkError
from ip_link.packets import Packet

# Link types, see https://www.tcpdump.org/linktypes.html
NULL, ETHERNET, WIFI, LOOP, SLL, RADIOTAP, SLL2 = 0, 1, 105, 108, 113, 127, 276
RAW = (12, 14, 101, 228, 229)
FRAMES = {
    ETHERNET: ethernet.Ethernet,
    WIFI: ieee80211.IEEE80211,
    RADIOTAP: radiotap.Radiotap,
}
SUPPORTED = {NULL, LOOP, SLL, SLL2, *RAW, *FRAMES}

# first bytes of a pcap file: (byte order, timestamp units per second)
PCAP_MAGIC = {
    b"\xd4\xc3\xb2\xa1": ("<", 10**6),
    b"\xa1\xb2\xc3\xd4": (">", 10**6),
    b"\x4d\x3c\xb2\xa1": ("<", 10**9),
    b"\xa1\xb2\x3c\x4d": (">", 10**9),
}
SECTION, INTERFACE, SIMPLE_PACKET, ENHANCED_PACKET = 0x0A0D0D0A, 1, 3, 6
PCAPNG_MAGIC = struct.pack(">I", SECTION)
IPV4_TYPE, IPV6_TYPE, VLAN_TYPES = 0x0800, 0x86DD, (0x8100, 0x88A8)
FRAGMENT_HEADER = 44


class Frame(NamedTuple):
    linktype: int
    timestamp: float
    length: int  # on the network, the data can be truncated
    data: bytes


class Interface(NamedTuple):
    linktype: int
    resolution: int  # timestamp units per second
    offset: int  # seconds


def _read_pcap(file: BinaryIO, magic: bytes) -> Iterator[Frame]:
    order, resolution = PCAP_MAGIC[magic]
    header = file.read(20)
    if len(header) < 20:
        return
    # the upper bits contain other information
    linktype = struct.unpack(order + "I", header[16:])[0] & 0xFFFF
    record = struct.Struct(order + "IIII")
    while len(header := file.read(record.size)) == record.size:
        seconds, fraction, size, length = record.unpack(header)
        data = file.read(size)
        if len(data) < size:
            return  # the capture was interrupted
        yield Frame(linktype, seconds + fraction / resolution, length, data)


def _read_interface(order: str, body: bytes) -> Interface:
    linktype = struct.unpack_from(order + "H", body)[0]
    resolution, offset, position = 10**6, 0, 8
    while position + 4 <= len(body):
        code, size = struct.unpack_from(order + "HH", body, position)
        value = body[position + 4 : position + 4 + size]
        if code == 9 and size == 1:  # if_tsresol
            exponent = value[0] & 0x7F
            resolution = (2 if value[0] & 0x80 else 10) ** exponent
        elif code == 14 and size == 8:  # if_tsoffset
            offset = struct.unpack(order + "q", value)[0]
        elif code == 0:
            break
        position += 4 + size + -size % 4
    return Interface(linktype, resolution, offset)


def _read_pcapng(file: BinaryIO) -> Iterator[Frame]:
    order = "<"
    interfaces: list[Interface] = []
    header = PCAPNG_MAGIC + file.read(4)
    while len(header) == 8:
        if header[:4] == PCAPNG_MAGIC:
            # a new section, which defines the byte order
            magic = file.read(4)
            order = "<" if magic == b"\x4d\x3c\x2b\x1a" else ">"
            interfaces = []
            size = struct.unpack(order + "I", header[4:])[0] - 12
            kind = SECTION
        else:
            kind, size = struct.unpack(order + "II", header)
            size -= 8
        if size < 4:
            raise IPLinkError("the pcapng file is corrupted")
        body = file.read(size)  # followed by the size of the block, repeated
        if len(body) < size:
            return  # the capture was interrupted
        if kind == INTERFACE:
            interfaces.append(_read_interface(order, body))
        elif kind == ENHANCED_PACKET:
            number, high, low, size, length = struct.unpack_from(order + "IIIII", body)
            interface = interfaces[number]
            timestamp = (high << 32 | low) / interface.resolution + interface.offset
            yield Frame(interface.linktype, timestamp, length, body[20 : 20 + size])
        elif kind == SIMPLE_PACKET:
            # these blocks have no timestamp
            length = struct.unpack_from(order + "I", body)[0]
            yield Frame(interfaces[0].linktype, 0.0, length, body[4:-4][:length])
        header = file.read(8)


def read_frames(path: Path) -> Iterator[Frame]:
    """Yield the frames of a pcap or pcapng file, possibly compressed with gzip."""
    with open(path, "rb") as file:
        compressed = file.read(2) == b"\x1f\x8b"
    try:
        with gzip.open(path) if compressed else open(path, "rb") as file:
            magic = file.read(4)
            if magic in PCAP_MAGIC:
                yield from _read_pcap(file, magic)
            elif magic == PCAPNG_MAGIC:
                yield from _read_pcapng(file)
            else:
                raise IPLinkError(f"{path} is not a capture")
    except (EOFError, gzip.BadGzipFile) as e:
        raise IPLinkError(f"{path} is truncated or corrupted: {e}") from e
    except (struct.error, IndexError) as e:
        raise IPLinkError(f"{path} is corrupted") from e


def _find_ip(linktype: int, data: bytes) -> ip.IP | ip6.IP6 | None:
    """Return the IP packet of a frame."""
    if linktype in FRAMES:
        frame = FRAMES[linktype](data)
        return frame[ip.IP] or frame[ip6.IP6]
    if linktype in (SLL, SLL2):
        position, start = (14, 16) if linktype == SLL else (0, 20)
        ethertype = int.from_bytes(data[position : position + 2])
        while ethertype in VLAN_TYPES:
            ethertype = int.from_bytes(data[start + 2 : start + 4])
            start += 4
        if ethertype not in (IPV4_TYPE, IPV6_TYPE):
            return None
    else:
        start = 4 if linktype in (NULL, LOOP) else 0
    data = data[start:]
    version = data[0] >> 4 if data else None
    if version == 4 and len(data) >= 20:
        return ip.IP(data)
    if version == 6 and len(data) >= 40:
        return ip6.IP6(data)
    return None


def _decode(frame: Frame) -> Packet | None:
    packet = _find_ip(frame.linktype, frame.data)
    if packet is None:
        return None
    if isinstance(packet, ip.IP):
        protocol = packet.p
        fragment = packet.offset
    else:
        protocol, fragment = packet.nxt, 0
        for option in packet.opts:
            if protocol == FRAGMENT_HEADER:
                fragment = int.from_bytes(option.bin()[2:4]) >> 3
            protocol = option.nxt
    segment = None
    if not fragment:  # only the first fragment contains the ports
        segment = packet[tcp.TCP] or packet[udp.UDP]
    return Packet(
        frame.timestamp,
        packet.src_s,
        packet.dst_s,
        protocol,
        segment.sport if segment else None,
        segment.dport if segment else None,
        frame.length,
    )


def read_capture(path: Path) -> Iterator[Packet]:
    """Yield the IP packets of a capture."""
    for frame in read_frames(path):
        if frame.linktype not in SUPPORTED:
            raise IPLinkError(
                f"{path} contains frames of an unsupported type ({frame.linktype})"
            )
        try:
            packet = _decode(frame)
        except Exception:
            # Pypacker can raise almost anything on malformed packets
            continue
        if packet is not None:
            yield packet
