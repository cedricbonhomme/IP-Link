# IP-Link

![IP-Link: see who talks to whom in a network capture](https://raw.githubusercontent.com/cedricbonhomme/IP-Link/master/docs/_static/images/banner.svg)

[IP-Link](https://github.com/cedricbonhomme/IP-Link) visualizes the relationships
between the IP addresses of a network capture. It quickly shows, for a given address,
who it communicates with the most.

![Interactive view](https://raw.githubusercontent.com/cedricbonhomme/IP-Link/master/docs/_static/images/view.png)


## Installation

Python >= 3.11 is required.

```bash
$ pipx install ip-link
```

Or, from a clone of the repository:

```bash
$ git clone https://github.com/cedricbonhomme/IP-Link
$ cd IP-Link/
$ poetry install
$ poetry run ip-link --help
```


## Quick example

```bash
$ sudo tcpdump -p -i any -w capture.pcap
$ ip-link view capture.pcap
```

This opens an interactive page in your browser. The page is a single file, which works
offline and does not send anything.

There are many other outputs: GraphViz, Gephi, Circos, CSV, JSON, charts, etc. For
example, the graph of the HTTPS traffic of an address:

```bash
$ ip-link graphviz capture.pcap --ip 192.168.1.2 --port 443 | dot -Tpng -o graph.png
```

`ip-link --help` lists the commands, and `ip-link COMMAND --help` their options.


## Documentation

The [documentation](https://ip-link.readthedocs.io) contains a tutorial and the
description of all the commands.

The scripts of the versions up to 0.4.1, such as `pcap_to_object.py`, have been replaced
by the `ip-link` command. See
[the equivalent of each script](https://ip-link.readthedocs.io/en/latest/migration.html).


## Donation

If you wish and if you like IP-Link, you can donate:

![GitHub Sponsors](https://img.shields.io/github/sponsors/cedricbonhomme)

Thank you !


## License

This software is licensed under
[GNU General Public License version 3](https://www.gnu.org/licenses/gpl-3.0.html).

Copyright (C) 2010-2026 [Cédric Bonhomme](https://www.cedricbonhomme.org).
