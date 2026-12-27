"""Capture formats, link types and IPv6."""

import gzip
import socket
import sqlite3
import struct

import pytest
from conftest import PACKETS
from conftest import START
from conftest import TCP
from conftest import UDP
from conftest import A
from conftest import B
from conftest import make_ethernet
from conftest import make_ipv4
from conftest import make_payload
from conftest import make_pcap

from ip_link.capture import read_capture
from ip_link.packets import IPLinkError

IPV4, IPV6, ARP = 0x0800, 0x86DD, 0x0806
V6_A, V6_B = "2001:db8::1", "fe80::2"


def make_ipv6(src, dst, protocol, sport, dport, extension=b"", extension_type=None):
    payload = extension + make_payload(protocol, sport, dport)
    following = protocol if extension_type is None else extension_type
    header = struct.pack("!IHBB", 0x60000000, len(payload), following, 64)
    addresses = (socket.inet_pton(socket.AF_INET6, ip) for ip in (src, dst))
    return header + b"".join(addresses) + payload


def make_pcapng(frames, linktype=1, order="<", resolution=6):
    def block(kind, body):
        size = struct.pack(order + "I", len(body) + 12)
        return struct.pack(order + "I", kind) + size + body + size

    data = block(0x0A0D0D0A, struct.pack(order + "IHHq", 0x1A2B3C4D, 1, 0, -1))
    options = struct.pack(order + "HHB3xHH", 9, 1, resolution, 0, 0)
    data += block(1, struct.pack(order + "HHI", linktype, 0, 0) + options)
    data += block(5, bytes(12))  # statistics, to be ignored
    for i, frame in enumerate(frames):
        time, size = (START + i) * 10**resolution, len(frame)
        header = struct.pack(
            order + "IIIII", 0, time >> 32, time & 0xFFFFFFFF, size, size
        )
        data += block(6, header + frame + bytes(-size % 4))
    return data


@pytest.fixture
def read(tmp_path):
    def run(data):
        path = tmp_path / "capture"
        path.write_bytes(data)
        return list(read_capture(path))

    return run


FRAMES = [make_ethernet(make_ipv4(*args)) for args in PACKETS]


@pytest.mark.parametrize(
    "data",
    [
        make_pcap(FRAMES),
        gzip.compress(make_pcap(FRAMES)),
        make_pcapng(FRAMES),
        make_pcapng(FRAMES, order=">", resolution=9),
    ],
    ids=["pcap", "gzip", "pcapng", "pcapng-big-endian"],
)
def test_file_formats(read, data):
    packets = read(data)
    assert [p.timestamp for p in packets] == [START + i for i in range(len(PACKETS))]
    assert [(p.src, p.dst, p.protocol, p.sport, p.dport) for p in packets] == PACKETS
    assert [p.length for p in packets] == [len(frame) for frame in FRAMES]


def test_interrupted_capture(read):
    assert len(read(make_pcap(FRAMES)[:-5])) == len(PACKETS) - 1
    assert len(read(make_pcapng(FRAMES)[:-5])) == len(PACKETS) - 1


@pytest.mark.parametrize(
    "linktype, wrap",
    [
        (1, lambda ethertype, data: make_ethernet(data, ethertype)),
        (
            1,
            lambda ethertype, data: make_ethernet(
                struct.pack("!HH", 5, ethertype) + data, 0x8100
            ),
        ),
        (113, lambda ethertype, data: bytes(14) + struct.pack("!H", ethertype) + data),
        (276, lambda ethertype, data: struct.pack("!H18x", ethertype) + data),
        (101, lambda ethertype, data: data),
        (0, lambda ethertype, data: bytes(4) + data),
    ],
    ids=["ethernet", "vlan", "linux-cooked", "linux-cooked-2", "raw", "loopback"],
)
def test_link_types(read, linktype, wrap):
    frames = [
        wrap(IPV4, make_ipv4(A, B, TCP, 1234, 80)),
        wrap(ARP, bytes(28)),
        wrap(IPV6, make_ipv6(V6_A, V6_B, UDP, 5353, 53)),
    ]
    assert [p[1:6] for p in read(make_pcap(frames, linktype))] == [
        (A, B, TCP, 1234, 80),
        (V6_A, V6_B, UDP, 5353, 53),
    ]


def test_unsupported_link_type(read):
    with pytest.raises(IPLinkError, match="unsupported"):
        read(make_pcap(FRAMES, linktype=147))


def test_ipv6_extensions(read):
    hop_by_hop = bytes([UDP, 0, 1, 4, 0, 0, 0, 0])
    fragments = [struct.pack("!BBHI", UDP, 0, n << 3 | 1, 7) for n in (0, 9)]
    packets = read(
        make_pcap(
            make_ethernet(make_ipv6(V6_A, V6_B, UDP, 7, 8, extension, kind), IPV6)
            for extension, kind in (
                (hop_by_hop, 0),
                (fragments[0], 44),
                (fragments[1], 44),
            )
        )
    )
    # the ports are only in the first fragment
    assert [p[3:6] for p in packets] == [(UDP, 7, 8), (UDP, 7, 8), (UDP, None, None)]


def test_ipv4_fragment(read):
    data = bytearray(make_ipv4(A, B, UDP, 7, 8))
    data[6:8] = struct.pack("!H", 100)
    assert read(make_pcap([make_ethernet(data)]))[0][3:6] == (UDP, None, None)


@pytest.mark.parametrize(
    "command, output",
    [
        ("graphviz", "-"),
        ("picviz", "-"),
        ("circos", "-"),
        ("ports", "ports.png"),
        ("report", "report"),
        ("scatterplot", "scatterplot.svg"),
    ],
)
def test_commands_with_ipv6(ip_link, tmp_path, monkeypatch, command, output):
    monkeypatch.setenv("MPLBACKEND", "Agg")
    path = tmp_path / "capture"
    exchange = [(V6_A, V6_B, TCP, 1234, 80), (V6_B, V6_A, TCP, 80, 1234)]
    frames = [make_ethernet(make_ipv6(*args), IPV6) for args in exchange]
    path.write_bytes(make_pcap(frames))
    if output == "-":
        assert V6_A in ip_link(command, path)
    else:
        ip_link(command, path, "--src", "2001:db8::/32", "-o", tmp_path / output)
        assert (tmp_path / output).exists()


@pytest.mark.parametrize(
    "src", ["../../x", '"><script>', 'fe80::1%"><script>', "", None, 1]
)
def test_base_with_invalid_address(ip_link, capture, tmp_path, src):
    base = tmp_path / "test.db"
    ip_link("import", capture, "-o", base)
    with sqlite3.connect(base) as connection:
        connection.execute("UPDATE packets SET src = ? WHERE rowid = 3", (src,))
    connection.close()
    assert "invalid packet" in ip_link("csv", base, status=1)


def test_other_sqlite_base(ip_link, tmp_path):
    base = tmp_path / "other.db"
    connection = sqlite3.connect(base)
    connection.execute("CREATE TABLE ip_link (tts REAL)")
    connection.close()
    assert "ip-link import" in ip_link("csv", base, status=1)
