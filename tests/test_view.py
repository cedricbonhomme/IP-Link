import json
import re
import webbrowser

from conftest import PACKETS
from conftest import START
from conftest import TCP
from conftest import A
from conftest import B
from conftest import C

from ip_link.exporters.view import PERIODS
from ip_link.exporters.view import summarize
from ip_link.exporters.view import write_view
from ip_link.packets import Packet


def make_packets(*args):
    return [
        Packet(START + i, src, dst, protocol, sport, dport, 100)
        for i, (src, dst, protocol, sport, dport) in enumerate(args)
    ]


def read_data(path):
    page = path.read_text("utf-8")
    return json.loads(re.search(r'id="data">(.*?)</script>', page, re.S).group(1))


def test_summarize():
    data = summarize(make_packets(*PACKETS), "test")
    assert data["ips"] == [[A, "private"], [B, "private"], [C, "private"]]
    assert data["protocols"] == [[1, "icmp"], [6, "tcp"], [17, "udp"]]
    links = {}
    for period, src, dst, _, port, packets, size in data["rows"]:
        assert 0 <= period < PERIODS
        assert size == 100 * packets
        key = (data["ips"][src][0], data["ips"][dst][0], port)
        links[key] = links.get(key, 0) + packets
    # the port of the service is kept in both directions
    assert links == {(A, B, 80): 10, (B, A, 80): 1, (A, C, 53): 2, (C, A, -1): 1}


def test_periods():
    data = summarize(make_packets(*PACKETS), "test")
    assert data["start"] == START
    assert data["step"] * data["periods"] == len(PACKETS) - 1
    assert max(row[0] for row in data["rows"]) == PERIODS - 1
    # a single packet has no duration
    assert summarize(make_packets(PACKETS[0]), "test")["periods"] == 1


def test_addresses():
    addresses = [
        "fe80::1",
        "224.0.0.251",
        "10.0.0.10",
        "8.8.8.8",
        "10.0.0.9",
        "ff02::1",
    ]
    packets = make_packets(*((ip, A, TCP, 1, 2) for ip in addresses))
    assert summarize(packets, "test")["ips"] == [
        ["8.8.8.8", "public"],
        [A, "private"],
        ["10.0.0.9", "private"],
        ["10.0.0.10", "private"],
        ["224.0.0.251", "group"],
        ["fe80::1", "private"],
        ["ff02::1", "group"],
    ]


def test_title_is_escaped(tmp_path):
    title = "</script><script>alert(1)</script>.pcap"
    write_view(make_packets(*PACKETS), title, tmp_path / "view.html")
    assert "alert(1)</script>" not in (tmp_path / "view.html").read_text()
    assert read_data(tmp_path / "view.html")["title"] == title


def test_page_is_self_contained(ip_link, capture, tmp_path):
    ip_link("view", capture, "-o", tmp_path / "view.html")
    page = (tmp_path / "view.html").read_text("utf-8")
    assert "default-src 'none'" in page
    assert set(re.findall(r"https?://[^\"'\s]+", page)) == {
        "http://www.w3.org/2000/svg"
    }


def test_open_in_browser(ip_link, capture, monkeypatch, tmp_path):
    opened = []
    monkeypatch.setattr(webbrowser, "open", opened.append)
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    ip_link("view", capture, "--src", B)
    (path,) = tmp_path.glob("ip-link-*/view.html")
    assert opened == [path.as_uri()]
    assert len(read_data(path)["rows"]) == 1
