# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

IP-Link visualizes the relationships between the IP addresses of a network capture, with a single command: `ip-link COMMAND INPUT [filters]`.

## Commands

```bash
poetry install                                      # Python >= 3.11
poetry run ip-link view capture.pcap                # run the command
poetry run pytest                                   # all tests
poetry run pytest tests/test_commands.py -k circos  # a single test
poetry run pre-commit run --all-files               # pyupgrade, isort, black, flake8, pip-audit
make docs                                           # publish docs/ on man.sr.ht
make release                                        # tag, push and publish on PyPI, after a confirmation
```

The project is hosted on SourceHut: [project page](https://sr.ht/~cedric/ip-link), [code](https://git.sr.ht/~cedric/ip-link), [tickets](https://todo.sr.ht/~cedric/ip-link). Patches are sent to the mailing list. builds.sr.ht is not used, as it needs a paid account: the workflows below only run for what is pushed to the GitHub mirror (remote `github`).

`.github/workflows/tests.yml` runs the tests on every supported Python version. Publishing a GitHub release runs `release.yml`, which uploads the package to PyPI; the tag must be `v` followed by the version of `pyproject.toml`. `make release` does all of this, once the version and `NEWS.md` are updated and committed.

## Architecture

```
capture.py (pcap, pcapng) ──┐
                            ├─► Packet iterator ─► filters.py ─► count_links() ─► exporters/*
database.py (SQLite) ───────┘                                └─► exporters needing packets
```

- `packets.py` defines the two structures shared by everything: `Packet`, and `Links` (`{src: Counter({dst: packets})}`). Most exporters take `Links`; `picviz`, `ports` and `view` need times or ports, so they take packets.
- `cli.py` detects the kind of input from its first bytes, so every command accepts both a capture and a base made by `ip-link import`, with the same filters. A new output is a function in `exporters/` and an `add(...)` call in `build_parser()`. Import matplotlib, networkx and Pillow inside the `cmd_*` functions, to keep the other commands fast.
- `IPLinkError` is for the errors shown to the user without traceback.
- `capture.py` reads the files itself because Pypacker does not support pcapng; Pypacker only decodes the packets. It can raise any exception on malformed packets, which are skipped.
- `database.py` validates what it reads: addresses end up in file names, HTML and DOT files, and a base may come from someone else.

### Interactive view

`exporters/view.py` groups the packets into at most 120 periods and inserts them as JSON in `templates/view.html`, which is plain JavaScript without dependencies or build step. The page contains private traffic, so its Content-Security-Policy forbids all requests: do not load anything from a CDN. Insert text with `textContent`, never `innerHTML`.

The tests only cover the data given to the page. After changing the template, open it in a browser and check the four views, the selection of an address, the timeline and the dark mode.

## Documentation

`docs/` is the [wiki](https://man.sr.ht/~cedric/ip-link/) of the project on man.sr.ht, which serves the root of the `wiki` branch. This branch is generated from `docs/` by `make docs`: never commit to it directly. man.sr.ht only serves Markdown files and images, so link to git.sr.ht for the other files. The title of a page is in its front matter, and its sections start at `#`.

## Conventions

- Tests build synthetic captures (`tests/conftest.py`) and check the content of the outputs, not only the exit code.
- `numpy` is declared twice in `pyproject.toml`, since its recent releases do not support Python 3.11.
- `README.md` is also the page of the project on PyPI: use absolute URLs for its images.
- When a command or an option changes, update `docs/commands.md`. `docs/migration.md` maps the scripts of the versions up to 0.4.1 to the commands.
