"""Image of the communications between ports, linked with Bézier curves.

The outer circle shows the addresses, the inner one their ports. Each port has a part
for the packets received ("in") and another for the packets sent ("out").
"""

import math
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from dataclasses import field
from itertools import cycle
from pathlib import Path

from PIL import Image
from PIL import ImageDraw
from PIL import ImageFont

from ip_link.packets import Packet

IP_RADIUS = 470
PORT_RADIUS = 420
LINK_RADIUS = 390
# (color, lighter color)
COLORS = (
    ("#ff9900", "#ffcc99"),
    ("#0000ff", "#9999ff"),
    ("#00ff00", "#99ff99"),
    ("#ff0000", "#ff9999"),
    ("#ffff00", "#ffff99"),
    ("#9900ff", "#9999ff"),
    ("#6699ff", "#66ffff"),
)

Endpoint = tuple[str, int]  # address, port
Point = tuple[float, float]


@dataclass
class Port:
    """The arc of a port, and the parts of this arc already used by links."""

    color: str
    start_in: float
    start_out: float
    links_in: dict[Endpoint, tuple[float, float]] = field(default_factory=dict)
    links_out: dict[Endpoint, tuple[float, float]] = field(default_factory=dict)


def _bezier(start: Point, control: Point, end: Point) -> list[Point]:
    """Points of a quadratic Bézier curve."""
    points = []
    for i in range(101):
        t = i / 100
        a, b, c = (1 - t) ** 2, 2 * (1 - t) * t, t**2
        points.append(
            (
                a * start[0] + b * control[0] + c * end[0],
                a * start[1] + b * control[1] + c * end[1],
            )
        )
    return points


class Circle:
    """Drawing primitives, using angles in degrees."""

    def __init__(self, addresses: Iterable[str]) -> None:
        self.font = ImageFont.load_default()
        # the addresses are written around the circle
        margin = max(math.ceil(self.font.getlength(name)) for name in addresses)
        self.center = IP_RADIUS + max(80, margin + 10)
        self.image = Image.new("RGBA", (2 * self.center, 2 * self.center))
        self.draw = ImageDraw.Draw(self.image)

    def point(self, radius: float, angle: float) -> Point:
        radians = math.radians(angle)
        return (
            self.center + radius * math.cos(radians),
            self.center + radius * math.sin(radians),
        )

    def control_point(self, first: float, second: float) -> Point:
        """Pull a curve towards the center: the farther its ends, the closer it gets."""
        x1, y1 = self.point(LINK_RADIUS / 2, first)
        x2, y2 = self.point(LINK_RADIUS / 2, second)
        return (x1 + x2) / 2, (y1 + y2) / 2

    def arc(self, radius: int, start: float, end: float, color: str) -> None:
        """Draw an arc point by point, since Pillow rounds the angles."""
        x, y, m = 0, radius, 5 - 4 * radius
        while x <= y:
            angle = math.degrees(math.atan2(y, x))
            for position, dx, dy in (
                (90 - angle, y, x),
                (angle, x, y),
                (180 - angle, -x, y),
                (90 + angle, -y, x),
                (270 - angle, -y, -x),
                (180 + angle, -x, -y),
                (360 - angle, x, -y),
                (270 + angle, y, -x),
            ):
                if start <= position <= end:
                    self.draw.point((self.center + dx, self.center + dy), fill=color)
            if m > 0:
                y -= 1
                m -= 8 * y
            x += 1
            m += 8 * x + 4

    def separator(self, radius: int, angle: float) -> None:
        points = (*self.point(radius, angle), *self.point(LINK_RADIUS, angle))
        self.draw.line(points, fill="black")

    def text(
        self, radius: int, angle: float, text: str, color: str, rotation: float
    ) -> None:
        """Write a text outside of the circle, in the direction of the radius."""
        _, _, right, bottom = self.font.getbbox(text)
        label = Image.new("RGBA", (math.ceil(right), math.ceil(bottom)))
        ImageDraw.Draw(label).text((0, 0), text, font=self.font, fill=color)
        rotation = round(rotation)
        label = label.rotate(-rotation, expand=True)
        x, y = map(int, self.point(radius, angle))
        if 90 <= rotation < 270:
            x -= label.width
        if 180 <= rotation < 360:
            y -= label.height
        self.image.paste(label, (x, y), mask=label)


def _draw_ports(
    circle: Circle, start: float, scale: float, received: Counter, sent: Counter
) -> dict[int, Port]:
    ports = {}
    for number, colors in zip(dict.fromkeys([*received, *sent]), cycle(COLORS)):
        middle = start + received[number] * scale
        end = middle + sent[number] * scale
        half = start + (end - start) / 2
        circle.arc(PORT_RADIUS, start, end, colors[0])
        circle.text(PORT_RADIUS, half, str(number), colors[0], half)
        circle.arc(PORT_RADIUS, start, middle, colors[1])
        circle.arc(PORT_RADIUS, middle, end, colors[0])
        for angle in (start, middle, end):
            circle.separator(PORT_RADIUS, angle)
        if received[number]:
            half_in = start + (middle - start) / 2
            circle.text(PORT_RADIUS, half_in, "in", colors[1], half_in)
        if sent[number]:
            half_out = middle + (end - middle) / 2
            circle.text(PORT_RADIUS, half_out, "out", colors[0], half)
        ports[number] = Port(colors[0], start, middle)
        start = end
    return ports


def write_ports_image(packets: Iterable[Packet], path: Path) -> None:
    links: Counter[tuple[Endpoint, Endpoint]] = Counter()
    received: dict[str, Counter[int]] = {}
    sent: dict[str, Counter[int]] = {}
    for packet in packets:
        source, target = (packet.src, packet.sport), (packet.dst, packet.dport)
        links[source, target] += 1
        for address in (packet.src, packet.dst):
            received.setdefault(address, Counter())
            sent.setdefault(address, Counter())
        sent[packet.src][packet.sport] += 1
        received[packet.dst][packet.dport] += 1

    circle = Circle(received)
    # each packet is counted twice: when sent and when received
    scale = 360 / (2 * links.total())
    ports: dict[Endpoint, Port] = {}
    start = 0.0
    for address, colors in zip(received, cycle(COLORS)):
        found = _draw_ports(circle, start, scale, received[address], sent[address])
        ports.update({(address, number): port for number, port in found.items()})
        end = start + (received[address].total() + sent[address].total()) * scale
        circle.arc(IP_RADIUS, start, end, colors[0])
        circle.separator(IP_RADIUS, start)
        circle.separator(IP_RADIUS, end)
        half = start + (end - start) / 2
        circle.text(IP_RADIUS, half, address, colors[0], half)
        start = end

    # give to each link a part of the arcs of its two ports
    for (source, target), count in links.items():
        port = ports[target]
        port.links_in[source] = (port.start_in, port.start_in + count * scale)
        port.start_in += count * scale
        port = ports[source]
        port.links_out[target] = (port.start_out, port.start_out + count * scale)
        port.start_out += count * scale
    for port in ports.values():
        for found, color_of in (
            (port.links_in, lambda endpoint: ports[endpoint].color),
            (port.links_out, lambda endpoint, port=port: port.color),
        ):
            for endpoint, (first, last) in found.items():
                color, half = color_of(endpoint), first + (last - first) / 2
                circle.arc(LINK_RADIUS, first, last, color)
                circle.text(LINK_RADIUS, half, str(endpoint[1]), color, half)

    for source, target in links:
        start_out, end_out = ports[source].links_out[target]
        start_in, end_in = ports[target].links_in[source]
        control = circle.control_point(
            (start_out + end_out) / 2, (start_in + end_in) / 2
        )
        first = _bezier(
            circle.point(LINK_RADIUS, start_in),
            control,
            circle.point(LINK_RADIUS, end_out),
        )
        second = _bezier(
            circle.point(LINK_RADIUS, start_out),
            control,
            circle.point(LINK_RADIUS, end_in),
        )
        circle.draw.polygon(first + second, fill=ports[source].color)
        circle.draw.line(second + first, fill="black")
    circle.image.save(path, "png")
