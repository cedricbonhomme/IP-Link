"""Run the commands on a capture and check what they generate."""

import json
import re
import subprocess
import sys
import time
from xml.dom.minidom import parseString

import networkx
import pytest
from conftest import FLAT_LINKS
from conftest import LINKS
from conftest import START
from conftest import A
from conftest import B
from conftest import C
from PIL import Image


@pytest.fixture(autouse=True)
def no_window(monkeypatch):
    monkeypatch.setenv("MPLBACKEND", "Agg")


def parse_csv(output):
    rows = [line.split(";") for line in output.splitlines()]
    return {(src, dst, int(count)) for src, dst, count in rows}


def color_count(path):
    return len(set(Image.open(path).convert("RGB").get_flattened_data()))


def test_csv(ip_link, capture):
    assert parse_csv(ip_link("csv", capture)) == FLAT_LINKS


def test_output_file(ip_link, capture, tmp_path):
    out = tmp_path / "links.csv"
    assert ip_link("csv", capture, "-o", out) == ""
    assert parse_csv(out.read_text()) == FLAT_LINKS


def local(timestamp):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(timestamp))


@pytest.mark.parametrize("imported", [False, True])
@pytest.mark.parametrize(
    "filters, expected",
    [
        (["--src", B], {(B, A, 1)}),
        (["--dst", C], {(A, C, 2)}),
        (["--ip", B], {(A, B, 10), (B, A, 1)}),
        (["--ip", B, "--ip", C], FLAT_LINKS),
        (["--src", "10.0.0.2/31"], {(B, A, 1), (C, A, 1)}),
        (["--between", C, A], {(A, C, 2), (C, A, 1)}),
        (["--port", "53"], {(A, C, 2)}),
        (["--port", "80"], {(A, B, 10), (B, A, 1)}),
        (["--protocol", "icmp"], {(C, A, 1)}),
        (["--protocol", "17", "--protocol", "ICMP"], {(A, C, 2), (C, A, 1)}),
        (["--limit", "3"], {(A, B, 3)}),
        (["--since", START + 9, "--until", START + 10], {(A, B, 1), (B, A, 1)}),
        (["--since", local(START + 13)], {(C, A, 1)}),
        (["--src", A, "--port", "53", "--limit", "1"], {(A, C, 1)}),
    ],
)
def test_filters(ip_link, capture, tmp_path, imported, filters, expected):
    source = capture
    if imported:
        source = tmp_path / "test.db"
        ip_link("import", capture, "-o", source)
    assert parse_csv(ip_link("csv", source, *filters)) == expected


def test_import_does_not_replace(ip_link, capture, tmp_path):
    base = tmp_path / "test.db"
    ip_link("import", capture, "-o", base)
    assert "--force" in ip_link("import", capture, "-o", base, status=1)
    ip_link("import", capture, "-o", base, "--force", "--src", B)
    assert parse_csv(ip_link("csv", base)) == {(B, A, 1)}
    # only a base can be replaced, even with --force
    content = capture.read_bytes()
    ip_link("import", base, "-o", capture, "--force", status=1)
    ip_link("import", base, "-o", base, "--force", status=1)
    assert capture.read_bytes() == content


@pytest.mark.parametrize(
    "content, message",
    [
        (None, "No such file"),
        (b"", "not a capture"),
        (b"not a capture, but long enough", "not a capture"),
    ],
)
def test_invalid_input(ip_link, tmp_path, content, message):
    path = tmp_path / "input"
    if content is not None:
        path.write_bytes(content)
    assert message in ip_link("csv", path, status=1)


def test_nothing_selected(ip_link, capture):
    assert "no packet" in ip_link("csv", capture, "--src", "192.0.2.1", status=1)


@pytest.mark.parametrize(
    "arguments", [["--src", "x"], ["--since", "x"], ["--protocol", "x"], ["--limit", 0]]
)
def test_invalid_filter(ip_link, capture, arguments):
    with pytest.raises(SystemExit):
        ip_link("csv", capture, *arguments)


def test_json(ip_link, capture):
    graph = json.loads(ip_link("json", capture))
    names = [node["name"] for node in graph["nodes"]]
    assert sorted(names) == [A, B, C]
    found = {
        (names[x["source"]], names[x["target"]], x["value"]) for x in graph["links"]
    }
    assert found == FLAT_LINKS


def test_xml(ip_link, capture):
    root = parseString(ip_link("xml", capture)).documentElement
    found = {
        (
            element.parentNode.getAttribute("source_ip"),
            element.getAttribute("destination_ip"),
            int(element.getAttribute("weight")),
        )
        for element in root.getElementsByTagName("ip_packet")
        if element.hasAttribute("destination_ip")
    }
    assert found == FLAT_LINKS


def test_graphviz(ip_link, capture):
    dot = ip_link("graphviz", capture)
    found = re.findall(r'"([\d.]+)" -> "([\d.]+)" \[label="(\d+)"\]', dot)
    assert {(src, dst, int(n)) for src, dst, n in found} == FLAT_LINKS


def test_graphviz_grouped(ip_link, capture):
    dot = ip_link("graphviz", capture, "--grouped")
    found = re.findall(r'"src ([\d.]+)" -> "dst ([\d.]+)" \[label="(\d+)"\]', dot)
    assert {(src, dst, int(n)) for src, dst, n in found} == FLAT_LINKS
    assert dot.count("subgraph") == 2


def test_gexf(ip_link, capture, tmp_path):
    out = tmp_path / "ip.gexf"
    ip_link("gexf", capture, "-o", out)
    edges = networkx.read_gexf(out).edges(data="weight")
    assert set(edges) == FLAT_LINKS


def test_circos(ip_link, capture, tmp_path):
    matrix = ip_link("circos", capture, "--data-dir", tmp_path / "circos")
    assert [line.split("\t") for line in matrix.splitlines()] == [
        ["ip", A, B, C],
        [A, "-", "10", "2"],
        [B, "1", "-", "0"],
        [C, "1", "0", "-"],
    ]
    # packets sent and received by each IP
    karyotype = (tmp_path / "circos/karyotype.txt").read_text().splitlines()
    assert [line.split()[5] for line in karyotype] == ["14", "11", "3"]
    assert len((tmp_path / "circos/colors.conf").read_text().splitlines()) == 3


def test_picviz(ip_link, capture):
    output = ip_link("picviz", capture, "--src", B)
    assert re.findall(r'i="(.*?)", j="(.*?)"', output) == [(B, A)]


@pytest.mark.parametrize("command", ["histogram", "piechart", "scatterplot", "ports"])
def test_images(ip_link, capture, tmp_path, command):
    out = tmp_path / "image.png"
    ip_link(command, capture, "-o", out)
    assert color_count(out) > 2


def test_histogram_values(ip_link, capture, tmp_path):
    out = tmp_path / "histogram.svg"
    ip_link("histogram", capture, "--src", A, "--top", 1, "-o", out)
    svg = out.read_text()
    # the text is drawn as paths, but matplotlib keeps it in comments
    assert f"<!-- {B} -->" in svg
    assert "<!-- 10 -->" in svg
    assert f"<!-- {C} -->" not in svg


def test_ports_needs_ports(ip_link, capture, tmp_path):
    out = tmp_path / "image.png"
    ip_link("ports", capture, "--protocol", "icmp", "-o", out, status=1)
    assert not out.exists()


def test_report(ip_link, capture, tmp_path):
    folder = tmp_path / "report"
    ip_link("report", capture, "-o", folder)
    pages = set(
        re.findall(r'href="([\d.]+\.html)"', (folder / "index.html").read_text())
    )
    assert pages == {f"{ip}.html" for ip in LINKS}
    for page in pages:
        images = re.findall(r'src="(.*?)"', (folder / page).read_text())
        assert len(images) == 2
        assert all((folder / image).is_file() for image in images)


def test_installed_command(capture):
    command = [sys.executable, "-m", "ip_link", "csv", str(capture)]
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    assert parse_csv(result.stdout) == FLAT_LINKS
