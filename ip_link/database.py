"""Store packets in a SQLite base, much faster to read again than a capture."""

import sqlite3
from collections.abc import Iterable
from collections.abc import Iterator
from contextlib import closing
from functools import lru_cache
from ipaddress import ip_address
from pathlib import Path

from ip_link.packets import IPLinkError
from ip_link.packets import Packet

MAGIC = b"SQLite format 3\x00"
SCHEMA = """
CREATE TABLE packets (
    timestamp REAL, src TEXT, dst TEXT, protocol INTEGER,
    sport INTEGER, dport INTEGER, length INTEGER
)
"""


def is_database(path: Path) -> bool:
    with open(path, "rb") as base:
        return base.read(len(MAGIC)) == MAGIC


def write_database(packets: Iterable[Packet], path: Path) -> int:
    """Create the base and return the number of packets stored."""
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute(SCHEMA)
        cursor = connection.executemany(
            "INSERT INTO packets VALUES (?, ?, ?, ?, ?, ?, ?)", packets
        )
        return max(cursor.rowcount, 0)


@lru_cache(maxsize=None)
def _is_address(value: object) -> bool:
    # ip_address() accepts any text after '%' in an IPv6 address
    if not isinstance(value, str) or "%" in value:
        return False
    try:
        ip_address(value)
    except ValueError:
        return False
    return True


def _is_valid(packet: Packet) -> bool:
    return (
        _is_address(packet.src)
        and _is_address(packet.dst)
        and isinstance(packet.timestamp, float)
        and isinstance(packet.protocol, int)
        and isinstance(packet.sport, int | None)
        and isinstance(packet.dport, int | None)
        and isinstance(packet.length, int)
    )


def read_database(path: Path) -> Iterator[Packet]:
    """Yield the packets of a base.

    The content is checked, since the exporters insert it in file names, HTML pages, etc.
    and the base may come from someone else.
    """
    with closing(sqlite3.connect(path)) as connection:
        try:
            rows = connection.execute(
                "SELECT timestamp, src, dst, protocol, sport, dport, length"
                " FROM packets ORDER BY rowid"
            )
            for packet in map(Packet._make, rows):
                if not _is_valid(packet):
                    raise IPLinkError(f"{path} contains an invalid packet: {packet}")
                yield packet
        except sqlite3.DatabaseError as e:
            raise IPLinkError(f"{path} was not created by 'ip-link import'") from e
