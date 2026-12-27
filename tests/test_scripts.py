"""End-to-end tests: run the scripts on a small synthetic capture.

The content of the generated files is checked, not only the exit codes.
"""

import json
import os
import pickle
import re
import socket
import sqlite3
import struct
import subprocess
import sys
import time
from pathlib import Path
from xml.dom.minidom import parse

import pytest
from PIL import Image

SCRIPTS = Path(__file__).parent.parent / "ip-link"
START = 1700000000
A, B, C = "10.0.0.1", "10.0.0.2", "10.0.0.3"
TCP, UDP, ICMP = 6, 17, 1
# (source, destination, protocol, source port, destination port), one per second
PACKETS = (
    [(A, B, TCP, 1234, 80)] * 10
    + [(B, A, TCP, 80, 1234), (A, C, UDP, 5353, 53), (A, C, UDP, 5353, 53)]
    + [(C, A, ICMP, None, None)]
)
EXPECTED = {A: {B: 10, C: 2}, B: {A: 1}, C: {A: 1}}


def make_packet(src, dst, protocol, sport, dport):
    if protocol == TCP:
        payload = struct.pack("!HHIIBBHHH", sport, dport, 0, 0, 0x50, 2, 1024, 0, 0)
    elif protocol == UDP:
        payload = struct.pack("!HHHH", sport, dport, 8, 0)
    else:
        payload = struct.pack("!BBHHH", 8, 0, 0, 1, 1)
    header = struct.pack(
        "!BBHHHBBH4s4s",
        *(0x45, 0, 20 + len(payload), 1, 0, 64, protocol, 0),
        socket.inet_aton(src),
        socket.inet_aton(dst),
    )
    return bytes(12) + b"\x08\x00" + header + payload


def run(script, *args, cwd, check=True):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *map(str, args)],
        cwd=cwd,
        env={**os.environ, "MPLBACKEND": "Agg"},
        capture_output=True,
        text=True,
        check=check,
        timeout=60,
    )


def load(path):
    with open(path, "rb") as obj:
        return pickle.load(obj)


@pytest.fixture(scope="module")
def work(tmp_path_factory):
    """A folder with the capture and the files derived from it."""
    folder = tmp_path_factory.mktemp("ip-link")
    (folder / "data").mkdir()
    with open(folder / "test.pcap", "wb") as pcap:
        pcap.write(struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1))
        for i, args in enumerate(PACKETS):
            packet = make_packet(*args)
            size = len(packet)
            pcap.write(struct.pack("<IIII", START + i, 0, size, size) + packet)
    run("pcap_to_object.py", "-i", "test.pcap", cwd=folder)
    run("pcap_to_sqlite.py", "-i", "test.pcap", cwd=folder)
    run("object_to_csv.py", cwd=folder)
    run("object_to_xml.py", cwd=folder)
    return folder


def test_pcap_to_object(work):
    assert load(work / "data/dic.pyobj") == EXPECTED


def test_pcap_to_sqlite(work):
    rows = sqlite3.connect(work / "data/ip.sql").execute("SELECT * FROM ip_link")
    assert list(rows) == [(START + i, p[0], p[1]) for i, p in enumerate(PACKETS)]


def local(timestamp):
    return time.strftime("%Y-%m-%d-%H-%M-%S", time.localtime(timestamp))


@pytest.mark.parametrize(
    "request_type, parameter, expected",
    [
        ("all", "", EXPECTED),
        ("ip_src", B, {B: {A: 1}}),
        ("ip_dst", C, {A: {C: 2}}),
        ("tts", f"{START + 9}:{START + 10}", {A: {B: 1}, B: {A: 1}}),
        ("time", f"{local(START + 9)}:{local(START + 10)}", {A: {B: 1}, B: {A: 1}}),
        ("ip_src", '" OR "1"="1', {}),
    ],
)
def test_sqlite_to_object(work, tmp_path, request_type, parameter, expected):
    out = tmp_path / "out.pyobj"
    run("sqlite_to_object.py", "-r", request_type, "-p", parameter, "-o", out, cwd=work)
    assert load(out) == expected


def test_sqlite_to_picviz(work, tmp_path):
    out = tmp_path / "ip.pcv"
    run("sqlite_to_picviz.py", "-r", "ip_src", "-p", B, "-o", out, cwd=work)
    assert re.findall(r'i= "(.*?)", j= "(.*?)"', out.read_text()) == [(B, A)]


def test_object_to_csv(work):
    rows = [line.split(";") for line in (work / "data/ip.csv").read_text().split()]
    assert {(s, d, int(w)) for s, d, w in rows} == {
        (s, d, w) for s in EXPECTED for d, w in EXPECTED[s].items()
    }


def test_object_to_xml(work):
    document = parse(str(work / "data/ip.xml"))
    found = {
        source.getAttribute("source_ip"): {
            d.getAttribute("destination_ip"): int(d.getAttribute("weight"))
            for d in source.childNodes
        }
        for source in document.documentElement.childNodes
    }
    assert found == EXPECTED


def test_object_to_d3js_matrix(work):
    run("object_to_d3js_matrix.py", cwd=work)
    graph = json.loads((work / "data/ip.json").read_text())
    names = [node["name"] for node in graph["nodes"]]
    assert sorted(names) == [A, B, C]
    found = {
        (names[x["source"]], names[x["target"]], x["value"]) for x in graph["links"]
    }
    assert found == {(s, d, w) for s in EXPECTED for d, w in EXPECTED[s].items()}


def test_object_to_gexf(work, tmp_path):
    networkx = pytest.importorskip("networkx")
    out = tmp_path / "ip.gexf"
    run("object_to_gexf.py", "-o", out, cwd=work)
    assert set(networkx.read_gexf(out).nodes) == {A, B, C}


def test_object_to_circos(work):
    run("object_to_circos.py", cwd=work)
    lines = (work / "data/ip.circos").read_text().splitlines()
    assert lines[0].split("\t") == ["ip", A, B, C]
    assert lines[1].split("\t") == [A, "-", "10", "2"]
    run("circos_to_data.py", cwd=work)
    # packets sent and received by each IP
    karyotype = (work / "data/karyotype.txt").read_text().splitlines()
    assert [line.split()[5] for line in karyotype] == ["14", "11", "3"]


@pytest.mark.parametrize("script", ["object_to_graphviz.py", "csv_to_graphviz.py"])
def test_graphviz(work, tmp_path, script):
    out = tmp_path / "ip.dot"
    run(script, "-o", out, cwd=work)
    links = set(re.findall(r'"([\d.]+)"\s*->\s*"([\d.]+)"', out.read_text()))
    assert links == {(s, d) for s in EXPECTED for d in EXPECTED[s]}


def test_object_to_GvGen(work):
    dot = run("object_to_GvGen.py", cwd=work).stdout
    assert dot.count("->") == 4


def test_object_to_moowheel(work, tmp_path):
    out = tmp_path / "moowheel.html"
    run("object_to_moowheel.py", "-o", out, cwd=work)
    data = re.search(r"var wheelData = (\[.*\])", out.read_text()).group(1)
    assert {x["id"]: x["connections"] for x in json.loads(data)} == {
        s: list(EXPECTED[s]) for s in EXPECTED
    }


def red_pixels(path):
    pixels = Image.open(path).convert("RGB").get_flattened_data()
    return sum(1 for pixel in pixels if pixel == (255, 0, 0))


@pytest.mark.parametrize("script", ["csv_to_histogram.py", "xml_to_histogram.py"])
def test_histogram_has_bars(work, tmp_path, script):
    out = tmp_path / "histogram.png"
    run(script, "-s", A, "-o", out, cwd=work)
    assert red_pixels(out) > 1000


def test_csv_to_piechart(work, tmp_path):
    out = tmp_path / "pie.png"
    run("csv_to_piechart.py", "-s", A, "-o", out, cwd=work)
    assert len(set(Image.open(out).convert("RGB").get_flattened_data())) > 2


def test_unknown_source_ip(work):
    result = run("csv_to_histogram.py", "-s", "192.0.2.1", cwd=work)
    assert "No result" in result.stdout


def test_object_to_html(work):
    run("object_to_html.py", cwd=work)
    index = (work / "html/index.html").read_text()
    assert index.startswith("<!DOCTYPE html>")
    pages = set(re.findall(r'href="\./(.*?)"', index))
    assert pages == {ip + ".details.html" for ip in EXPECTED}
    for page in pages:
        images = re.findall(r'src="\./(.*?)"', (work / "html" / page).read_text())
        assert len(images) == 2
        assert all((work / "html" / image).is_file() for image in images)


@pytest.mark.parametrize(
    "request_args, expected",
    [
        ([], {A: {B: {1234: {80: 10}}, C: {5353: {53: 2}}}, B: {A: {80: {1234: 1}}}}),
        (["-r", "ip", "-p", f"{A}:{C}"], {A: {C: {5353: {53: 2}}}}),
        (["-r", "number", "-p", "3"], {A: {B: {1234: {80: 3}}}}),
    ],
)
def test_bezier(work, tmp_path, request_args, expected):
    base, obj, image = (tmp_path / name for name in ("b.sql", "b.pyobj", "b.png"))
    run("bezier/pcap_to_sqlite.py", "-i", "test.pcap", "-o", base, cwd=work)
    run("bezier/sqlite_to_object.py", "-i", base, "-o", obj, *request_args, cwd=work)
    assert load(obj) == expected
    run("bezier/object_to_image.py", "-i", obj, "-o", image, cwd=work)
    assert Image.open(image).getbbox() is not None
