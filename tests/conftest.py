"""A small synthetic capture shared by the tests."""

import socket
import struct

import pytest

from ip_link.cli import main

START = 1700000000
A, B, C = "10.0.0.1", "10.0.0.2", "10.0.0.3"
TCP, UDP, ICMP = 6, 17, 1
# (source, destination, protocol, source port, destination port), one per second
PACKETS = [
    *[(A, B, TCP, 1234, 80)] * 10,
    (B, A, TCP, 80, 1234),
    (A, C, UDP, 5353, 53),
    (A, C, UDP, 5353, 53),
    (C, A, ICMP, None, None),
]
LINKS = {A: {B: 10, C: 2}, B: {A: 1}, C: {A: 1}}
FLAT_LINKS = {(src, dst, n) for src, found in LINKS.items() for dst, n in found.items()}


def make_payload(protocol, sport, dport):
    if protocol == TCP:
        return struct.pack("!HHIIBBHHH", sport, dport, 0, 0, 0x50, 2, 1024, 0, 0)
    if protocol == UDP:
        return struct.pack("!HHHH", sport, dport, 8, 0)
    return struct.pack("!BBHHH", 8, 0, 0, 1, 1)


def make_ipv4(src, dst, protocol, sport=None, dport=None):
    payload = make_payload(protocol, sport, dport)
    header = struct.pack(
        "!BBHHHBBH4s4s",
        *(0x45, 0, 20 + len(payload), 1, 0, 64, protocol, 0),
        socket.inet_aton(src),
        socket.inet_aton(dst),
    )
    return header + payload


def make_ethernet(packet, ethertype=0x0800):
    return bytes(12) + struct.pack("!H", ethertype) + packet


def make_pcap(frames, linktype=1):
    data = struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, linktype)
    for i, frame in enumerate(frames):
        data += struct.pack("<IIII", START + i, 0, len(frame), len(frame)) + frame
    return data


@pytest.fixture
def capture(tmp_path):
    path = tmp_path / "test.pcap"
    path.write_bytes(make_pcap(make_ethernet(make_ipv4(*args)) for args in PACKETS))
    return path


@pytest.fixture
def ip_link(capsys):
    """Run a command and return its standard output."""

    def run(*args, status=0):
        assert main([str(arg) for arg in args]) == status
        captured = capsys.readouterr()
        return captured.err if status else captured.out

    return run
