# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

IP-Link visualizes relationships between IP addresses found in network traffic captures (pcap). It is a collection of small standalone scripts, not an importable package or a single CLI.

## Commands

```bash
sudo apt install libpcap0.8
poetry install                  # Python >= 3.9
poetry run pre-commit run --all-files   # pyupgrade, reorder-python-imports, black, flake8, pip-audit
poetry run flake8 --max-line-length=125 ip-link/pcap_to_object.py   # lint one file
make -C docs html               # needs docs/requirements.txt (sphinx, sphinx_rtd_theme)
```

The README uses `poetry shell`, which Poetry 2 no longer ships by default; use `poetry run`.

```bash
poetry run pytest                                       # all tests
poetry run pytest tests/test_scripts.py -k d3js         # a single test
```

The tests build a synthetic pcap, run the scripts as subprocesses and check the content of the generated files. There is no CI workflow. To run the pipeline by hand:

```bash
mkdir -p captures data          # both are gitignored; scripts do not create them
poetry run ip-link/pcap_to_object.py -i captures/snif.pcap -o data/dic.pyobj
poetry run ip-link/object_to_graphviz.py -i data/dic.pyobj -o data/ip.dot
dot -Tpng -o data/graphviz.png data/ip.dot
```

## Architecture

Scripts are named `<input>_to_<output>.py` and communicate only through files, by default under `./data/` relative to the current directory:

```
pcap ──pcap_to_object──────────────────────────► dic.pyobj ──object_to_*──► dot, csv, xml, gexf, json, circos, html...
  └──pcap_to_sqlite(.py|.sh)──► ip.sql ──sqlite_to_object──┘                       └─ csv_to_*, xml_to_*, circos_to_data
                                   └──sqlite_to_picviz──► ip.pcv
```

- **The pickled object is the central contract.** It is a mapping `{ip_src: {ip_dst: packet_count}}` (a `defaultdict` of `Counter`). Every top-level `object_to_*` script reads it, so a new visualization is normally a new `object_to_<format>.py`.
- **The SQLite route exists for filtering.** Table `ip_link(tts, ip_src, ip_dst)` keeps timestamps, which the object drops. `sqlite_to_object.py` filters with `-r {all,tts,time,ip_src,ip_dst} -p <parameter>`; ranges are `start:end`, and `time` uses `Y-M-D-h-m-s`.
- **`ip-link/bezier/` is a separate pipeline** with the same file names but incompatible formats: its table adds `prot, port_src, port_dst`, and its object is nested as `{ip_src: {ip_dst: {port_src: {port_dst: count}}}}`. Do not mix its files with the top-level scripts.
- **CSV files** use a `;` delimiter through an `excel_french` dialect that is redefined in each CSV script.
- **Shared helpers:** `charts.py` (matplotlib charts) and `sqlite_query.py` (filters, as parameterized SQL). They are imported as siblings, which works because scripts are run by path.
- `object_to_moowheel.py` and `object_to_scatterplot.py` write by default to `./moowheel/` and `./scatterplot/`, so run them from inside `ip-link/`. `ip-link/moowheel/`, `ip-link/D3js/` and `ip-link/scatterplot/` hold the front-end assets and templates used by the matching exporters.

Most scripts share one shape: a function named after the script, then an `optparse` block under `__main__` with `-i`, `-o`, `-q` and defaults. The functions read the module-global `options` (for `options.verbose`), which is only set under `__main__`, so importing and calling them raises `NameError`.

## Known limits

- **Not runnable:** `object_to_rtgraph` and `rtgraph3d/` are Python 2 code relying on `os.popen3`, `gobject`, `dbus` and the old `visual` module.
- **Not covered by the tests:** `object_to_scatterplot` (needs the external `ploticus` program), `pcap_to_sqlite.sh` (needs `tcpdump` and the `sqlite3` command) and `object_to_graph` (an experiment that only prints counts).
- The pcap importers keep IPv4 over Ethernet only. `bezier/` also drops anything that is not TCP or UDP.
- `pcap_to_sqlite.py` fails if the output base already contains the `ip_link` table.
- `gvgen` does not declare its dependency on `six`, which is why `six` is listed in `pyproject.toml`.
- The locked numpy, matplotlib and Pillow have no wheels for Python >= 3.13, so `poetry install` tries to compile them there. Use Python 3.9 to 3.12.
