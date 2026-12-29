---
title: IP-Link
---

![IP-Link: see who talks to whom in a network capture](_static/images/banner.svg)

The goal of [IP-Link](https://sr.ht/~cedric/ip-link) is to show the
relationships between different IP addresses from network traffic capture,
thus quickly determining for a given address the IP address with which it
communicates the most.

![Interactive view](_static/images/view.png)

# Installation

Python 3.11 or later is required.

```bash
$ pipx install ip-link
```

Or, from a clone of the repository:

```bash
$ git clone https://git.sr.ht/~cedric/ip-link
$ cd ip-link
$ poetry install
$ poetry run ip-link --help
```

# Quick start

```bash
$ sudo tcpdump -p -i any -w capture.pcap
$ ip-link view capture.pcap
```

# Contents

- [Tutorial](tutorial.md)
- [Commands](commands.md), with their filters
- [How it works](how-it-works.md), SQLite base and use from Python
- [Migration from the scripts](migration.md) of the versions up to 0.4.1

# Donation

If you wish and if you like IP-Link, you can donate:

[![GitHub Sponsors](https://img.shields.io/github/sponsors/cedricbonhomme)](https://github.com/sponsors/cedricbonhomme)

Thank you !
