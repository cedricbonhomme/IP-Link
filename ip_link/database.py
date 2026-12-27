"""Store packets in a SQLite base, much faster to read again than a capture."""

import sqlite3
from collections.abc import Iterable
from collections.abc import Iterator
from contextlib import closing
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


def read_database(path: Path) -> Iterator[Packet]:
    with closing(sqlite3.connect(path)) as connection:
        try:
            rows = connection.execute(
                "SELECT timestamp, src, dst, protocol, sport, dport, length"
                " FROM packets ORDER BY rowid"
            )
        except sqlite3.DatabaseError as e:
            raise IPLinkError(f"{path} was not created by 'ip-link import'") from e
        yield from map(Packet._make, rows)
