"""The ip-link command."""

import argparse
import logging
import sys
import tempfile
import webbrowser
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from ipaddress import ip_network
from pathlib import Path
from typing import TextIO

from ip_link import __version__
from ip_link.database import is_database
from ip_link.database import read_database
from ip_link.database import write_database
from ip_link.exporters import text
from ip_link.filters import Filters
from ip_link.filters import Network
from ip_link.packets import PROTOCOLS
from ip_link.packets import IPLinkError
from ip_link.packets import Links
from ip_link.packets import Packet
from ip_link.packets import count_links

# The exporters relying on matplotlib, networkx or Pillow are imported when used, to
# keep the other commands fast.

# Pypacker complains when an optional module, useless here, is missing.
logging.getLogger("pypacker").addFilter(lambda record: record.levelno > logging.WARNING)


def read_packets(args: argparse.Namespace) -> Iterator[Packet]:
    """Yield the packets of the input selected by the filters."""
    if is_database(args.input):
        packets = read_database(args.input)
    else:
        from ip_link.capture import read_capture

        packets = read_capture(args.input)
    filters = Filters(
        **{name: getattr(args, name) for name in Filters.__dataclass_fields__}
    )
    return filters.apply(packets)


def read_links(args: argparse.Namespace) -> Links:
    links = count_links(read_packets(args))
    if not links:
        raise IPLinkError("no packet found")
    return links


@contextmanager
def open_output(path: Path | None) -> Iterator[TextIO]:
    if path is None:
        yield sys.stdout
    else:
        with open(path, "w", encoding="utf-8") as output:
            yield output


def cmd_import(args: argparse.Namespace) -> None:
    if args.output.exists():
        if not args.force:
            raise IPLinkError(
                f"{args.output} already exists, use --force to replace it"
            )
        if args.output.samefile(args.input):
            raise IPLinkError("the input and the output are the same file")
        if not is_database(args.output):
            raise IPLinkError(f"{args.output} is not a base, it will not be replaced")
        args.output.unlink()
    count = write_database(read_packets(args), args.output)
    print(f"{count} packets stored in {args.output}", file=sys.stderr)


def cmd_view(args: argparse.Namespace) -> None:
    from ip_link.exporters.view import write_view

    packets = list(read_packets(args))
    if not packets:
        raise IPLinkError("no packet found")
    path = args.output
    if path is None:
        # a new private folder, since the page contains the traffic
        path = Path(tempfile.mkdtemp(prefix="ip-link-")) / "view.html"
    write_view(packets, args.input.name, path)
    print(f"View written in {path}", file=sys.stderr)
    if args.output is None:
        webbrowser.open(path.as_uri())


def cmd_text(args: argparse.Namespace) -> None:
    """Handle the commands writing the links in a text format."""
    links = read_links(args)
    with open_output(args.output) as output:
        args.write(links, output)


def cmd_graphviz(args: argparse.Namespace) -> None:
    links = read_links(args)
    with open_output(args.output) as output:
        text.write_graphviz(links, output, args.grouped)


def cmd_circos(args: argparse.Namespace) -> None:
    from ip_link.exporters.circos import write_circos_data

    links = read_links(args)
    with open_output(args.output) as output:
        totals = text.write_circos(links, output)
    if args.data_dir:
        write_circos_data(totals, args.data_dir)


def cmd_picviz(args: argparse.Namespace) -> None:
    packets = list(read_packets(args))
    if not packets:
        raise IPLinkError("no packet found")
    with open_output(args.output) as output:
        text.write_picviz(packets, output)


def cmd_gexf(args: argparse.Namespace) -> None:
    from ip_link.exporters.gexf import write_gexf

    write_gexf(read_links(args), args.output)


def cmd_chart(args: argparse.Namespace) -> None:
    from ip_link.exporters import charts

    counts: Counter[str] = sum(read_links(args).values(), Counter())
    title = "Most contacted IP"
    if args.src:
        title += " by " + ", ".join(map(format_network, args.src))
    getattr(charts, args.chart)(title, counts, args.top, args.output)


def cmd_scatterplot(args: argparse.Namespace) -> None:
    from ip_link.exporters.charts import scatterplot

    scatterplot(read_links(args), args.output)


def cmd_ports(args: argparse.Namespace) -> None:
    from ip_link.exporters.ports import write_ports_image

    packets = [packet for packet in read_packets(args) if packet.sport is not None]
    if not packets:
        raise IPLinkError("no TCP or UDP packet found")
    write_ports_image(packets, args.output)


def cmd_report(args: argparse.Namespace) -> None:
    from ip_link.exporters.report import write_report

    write_report(read_links(args), args.output, args.top)
    print(f"Report written in {args.output / 'index.html'}", file=sys.stderr)


def parse_time(value: str) -> float:
    """Parse a timestamp or an ISO 8601 date, local unless it has a time zone."""
    try:
        return float(value)
    except ValueError:
        return datetime.fromisoformat(value).timestamp()


def parse_network(value: str) -> Network:
    return ip_network(value, strict=False)


def format_network(network: Network) -> str:
    single = network.num_addresses == 1
    return str(network.network_address if single else network)


def parse_protocol(value: str) -> int:
    names = {name: number for number, name in PROTOCOLS.items()}
    return names[value.lower()] if value.lower() in names else int(value)


def parse_positive(value: str) -> int:
    number = int(value)
    if number < 1:
        raise ValueError(value)
    return number


# names used in the error messages of argparse
parse_time.__name__ = "date"
parse_network.__name__ = "address"
parse_protocol.__name__ = "protocol"
parse_positive.__name__ = "number"


def filters_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument(
        "input", type=Path, help="capture, or base created by 'ip-link import'"
    )
    group = parser.add_argument_group(
        "filters",
        "IP can be an address or a network, such as 192.168.1.0/24. --ip, --src,"
        " --dst, --port and --protocol can be repeated to select more packets.",
    )
    group.add_argument(
        "--since",
        type=parse_time,
        metavar="DATE",
        help="ISO 8601 date (2009-01-16T00:03) or timestamp",
    )
    group.add_argument("--until", type=parse_time, metavar="DATE")
    for name, help_text in (
        ("ip", "source or destination"),
        ("src", "source"),
        ("dst", "destination"),
    ):
        group.add_argument(
            f"--{name}",
            type=parse_network,
            action="append",
            default=[],
            metavar="IP",
            help=help_text,
        )
    group.add_argument(
        "--between",
        type=parse_network,
        nargs=2,
        metavar="IP",
        help="exchanges between two IP, in both directions",
    )
    group.add_argument(
        "--port",
        type=int,
        action="append",
        default=[],
        help="source or destination port",
    )
    group.add_argument(
        "--protocol",
        type=parse_protocol,
        action="append",
        default=[],
        help=f"{', '.join(PROTOCOLS.values())} or a number",
    )
    group.add_argument(
        "--limit",
        type=parse_positive,
        metavar="N",
        help="stop after N selected packets",
    )
    return parser


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ip-link",
        description="Visualize the relationships between the IP of a network capture.",
        epilog="Use 'ip-link COMMAND --help' for the options of a command.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(metavar="COMMAND", required=True)
    filters = filters_parser()

    def add(name, function, help_text, output=None, **defaults):
        command = commands.add_parser(
            name, help=help_text, description=help_text, parents=[filters]
        )
        command.set_defaults(function=function, **defaults)
        command.add_argument(
            "-o",
            "--output",
            type=Path,
            required=output is None,
            help=output or "output file",
        )
        return command

    stdout = "output file (default: standard output)"
    window = "PNG, SVG or PDF file (default: display in a window)"

    add(
        "view",
        cmd_view,
        "Interactive HTML page: network, wheel, matrix and table",
        "HTML file (default: open a temporary file in the browser)",
    )
    command = add(
        "import", cmd_import, "Store packets in a SQLite base, faster to read"
    )
    command.add_argument("--force", action="store_true", help="replace the output")

    command = add("graphviz", cmd_graphviz, "Graph for GraphViz (DOT)", stdout)
    command.add_argument(
        "--grouped",
        action="store_true",
        help="separate the sources from the destinations",
    )
    add("gexf", cmd_gexf, "Graph for Gephi")
    command = add("circos", cmd_circos, "Matrix for the Circos table viewer", stdout)
    command.add_argument(
        "--data-dir",
        type=Path,
        metavar="DIR",
        help="also write karyotype.txt and colors.conf in this folder",
    )
    add("picviz", cmd_picviz, "Parallel coordinates for Picviz", stdout)
    add(
        "csv", cmd_text, "Number of packets for each link", stdout, write=text.write_csv
    )
    add("json", cmd_text, "Nodes and links, for D3.js", stdout, write=text.write_json)
    add("xml", cmd_text, "Links grouped by source", stdout, write=text.write_xml)

    for name, chart, top, help_text in (
        ("histogram", "histogram", 10, "Histogram of the most contacted IP"),
        ("piechart", "pie_chart", 6, "Pie chart of the most contacted IP"),
    ):
        command = add(name, cmd_chart, help_text, window, chart=chart)
        command.add_argument(
            "--top",
            type=parse_positive,
            default=top,
            metavar="N",
            help="number of IP to show (default: %(default)s)",
        )
    add("scatterplot", cmd_scatterplot, "Packets by source and destination", window)
    add("ports", cmd_ports, "PNG image of the exchanges between ports")

    command = add("report", cmd_report, "Folder of HTML pages, with charts for each IP")
    command.add_argument(
        "--top",
        type=parse_positive,
        default=6,
        metavar="N",
        help="number of IP in the charts (default: %(default)s)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        args.function(args)
    except BrokenPipeError:
        # the reader of the standard output stopped, for instance with 'head'
        sys.stderr.close()
        return 1
    except (IPLinkError, OSError) as e:
        print(f"ip-link: error: {e}", file=sys.stderr)
        return 1
    return 0
