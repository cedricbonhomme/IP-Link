# IP-Link

![IP-Link: see who talks to whom in a network capture](https://git.sr.ht/~cedric/ip-link/blob/master/docs/_static/images/banner.svg)

[IP-Link](https://sr.ht/~cedric/ip-link) visualizes the relationships
between the IP addresses of a network capture. It quickly shows, for a given address,
who it communicates with the most.

![Interactive view](https://git.sr.ht/~cedric/ip-link/blob/master/docs/_static/images/view.png)


## Installation

Python >= 3.11 is required.

```bash
$ pipx install ip-link
```

Or, from a clone of the repository:

```bash
$ git clone https://git.sr.ht/~cedric/ip-link
$ cd ip-link/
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

The [documentation](https://man.sr.ht/~cedric/ip-link/) contains a tutorial and the
description of all the commands.

The scripts of the versions up to 0.4.1, such as `pcap_to_object.py`, have been replaced
by the `ip-link` command. See
[the equivalent of each script](https://man.sr.ht/~cedric/ip-link/migration.md).


## Contributing

- [project page](https://sr.ht/~cedric/ip-link) and [source code](https://git.sr.ht/~cedric/ip-link) on SourceHut;
- report the bugs on the [ticket tracker](https://todo.sr.ht/~cedric/ip-link);
- send the patches to the [mailing list](https://lists.sr.ht/~cedric/ip-link-devel), with
  [git send-email](https://git-send-email.io), after running the checks:

```bash
$ poetry run pytest
$ poetry run pre-commit run --all-files
$ git config sendemail.to "~cedric/ip-link-devel@lists.sr.ht"
$ git send-email origin/master
```


## Donation

If you wish and if you like IP-Link, you can donate:

[![Liberapay](https://img.shields.io/badge/Liberapay-donate-F6C915?logo=liberapay&logoColor=black)](https://liberapay.com/cedricbonhomme)
[![GitHub Sponsors](https://img.shields.io/github/sponsors/cedricbonhomme)](https://github.com/sponsors/cedricbonhomme)

…or with Bitcoin: `bc1q56u6sj7cvlwu58v5lemljcvkh7v2gc3tv8mj0e`

Thank you !


## License

This software is licensed under
[GNU General Public License version 3](https://www.gnu.org/licenses/gpl-3.0.html).

Copyright (C) 2010-2026 [Cédric Bonhomme](https://www.cedricbonhomme.org).
