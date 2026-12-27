"""Select packets by time, address, port or protocol."""

from collections.abc import Iterable
from collections.abc import Iterator
from dataclasses import dataclass
from dataclasses import field
from functools import cached_property
from ipaddress import IPv4Network
from ipaddress import IPv6Network
from ipaddress import ip_address
from itertools import islice

from ip_link.packets import Packet

Network = IPv4Network | IPv6Network


class AddressSet:
    """Addresses belonging to one of the networks. An empty set matches everything."""

    def __init__(self, networks: Iterable[Network]):
        self.networks = list(networks)
        self._cache: dict[str, bool] = {}

    def __bool__(self) -> bool:
        return bool(self.networks)

    def __contains__(self, address: str) -> bool:
        if not self.networks:
            return True
        if address not in self._cache:
            ip = ip_address(address)
            self._cache[address] = any(ip in network for network in self.networks)
        return self._cache[address]


@dataclass(frozen=True)
class Filters:
    since: float | None = None
    until: float | None = None
    ip: list[Network] = field(default_factory=list)  # source or destination
    src: list[Network] = field(default_factory=list)
    dst: list[Network] = field(default_factory=list)
    between: tuple[Network, Network] | None = None  # in both directions
    port: list[int] = field(default_factory=list)  # source or destination
    protocol: list[int] = field(default_factory=list)
    limit: int | None = None

    @cached_property
    def _sets(self) -> tuple[AddressSet, ...]:
        first, second = self.between or (None, None)
        return (
            AddressSet(self.ip),
            AddressSet(self.src),
            AddressSet(self.dst),
            AddressSet([first] if first else []),
            AddressSet([second] if second else []),
        )

    def match(self, packet: Packet) -> bool:
        ip, src, dst, first, second = self._sets
        return (
            (self.since is None or packet.timestamp >= self.since)
            and (self.until is None or packet.timestamp <= self.until)
            and (not self.protocol or packet.protocol in self.protocol)
            and (
                not self.port or packet.sport in self.port or packet.dport in self.port
            )
            and packet.src in src
            and packet.dst in dst
            and (packet.src in ip or packet.dst in ip)
            and (
                (packet.src in first and packet.dst in second)
                or (packet.src in second and packet.dst in first)
            )
        )

    def apply(self, packets: Iterable[Packet]) -> Iterator[Packet]:
        return islice(filter(self.match, packets), self.limit)
