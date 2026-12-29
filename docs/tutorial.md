---
title: Tutorial
---

# Capture the traffic

```bash
$ sudo tcpdump -p -i any -w capture.pcap
```

You can also use a file saved by Wireshark, or a capture found on Internet.

# Explore the traffic

```bash
$ ip-link view capture.pcap
```

This opens a page in your browser. Use `-o view.html` to keep it. The page contains the
traffic: only share it with people who are allowed to see the capture. It works offline
and cannot send anything.

![Interactive view](_static/images/view.png)

- Drag the pointer over the timeline to select a period. A click selects everything again.
- Filter by address (`192.168.` selects all the addresses starting with it), port and
  protocol. The port is the lower of the two ports of the packet, usually the one of the
  service.
- Compare the addresses by number of packets, or by volume.
- Select an address to see its main contacts.
- In the network, drag the addresses to move them, and use the mouse wheel to zoom.

Only the most active addresses are drawn. Choose how many with *IP shown*. The table
contains all the links, up to 500 lines.

The same traffic can be displayed as a wheel, here with an address selected, or as a
matrix:

![Interactive view, wheel with an address selected](_static/images/view-wheel.png)

# Graph with GraphViz

```bash
$ ip-link graphviz capture.pcap --ip 192.168.1.6 | dot -Tpng -o graph.png
```

![Graph drawn by GraphViz](_static/images/ip.png)

GraphViz is slow with large graphs: use the filters to select a part of the traffic. For
example, with a period:

```bash
$ ip-link graphviz capture.pcap --since 2009-01-15T22:00 --until 2009-01-16T02:00 | dot -Tpng -o graph.png
```

With `--grouped`, the sources and the destinations are drawn in two groups.

# Graph with Gephi

```bash
$ ip-link gexf capture.pcap -o capture.gexf
```

Then open `capture.gexf` with Gephi, which is more suitable for large graphs.

# Chord diagram with Circos

Download [Circos](http://www.circos.ca) and the Circos tools, which contain the table
viewer. The required Perl modules can be installed with `cpan -i module_name`. Here is an
[example of configuration](https://git.sr.ht/~cedric/ip-link/blob/master/docs/_static/exemple-configuration-circos.tar.gz).

Generate the matrix of the addresses which are both source and destination:

```bash
$ ip-link circos capture.pcap -o capture.circos
```

Here is an [example of matrix](https://git.sr.ht/~cedric/ip-link/blob/master/docs/_static/tbot.circos).
Then create the Circos data files from the matrix, and draw the diagram:

```bash
$ cat capture.circos | tools/tableviewer/bin/parse-table | tools/tableviewer/bin/make-conf -dir data
$ ./bin/circos -conf circos.conf
```

![Chord diagram drawn by Circos](_static/images/tBot-Circos.png)

# Most contacted addresses

```bash
$ ip-link histogram capture.pcap --src 192.168.1.6 -o histogram.png
```

![Histogram of the most contacted addresses](_static/images/histogram.png)

`ip-link piechart` shows the same information as a pie chart. Without `--src`, the
traffic of all the sources is used.

To generate these charts for all the sources, in a folder of HTML pages:

```bash
$ ip-link report capture.pcap -o report
```

# Scatter plot

```bash
$ ip-link scatterplot capture.pcap -o scatterplot.png
```

![Scatter plot](_static/images/scatterplot.png)

# Exchanges between ports

```bash
$ ip-link ports capture.pcap --limit 60 -o ports.png
```

The outer circle shows the addresses, and the inner one their ports, with the packets
received (*in*) and sent (*out*). Bézier curves link the ports. The image is only readable
with a small number of exchanges, so use the filters. For example, between two addresses:

```bash
$ ip-link ports capture.pcap --between 192.168.1.2 62.231.97.142 -o ports.png
```

![Exchanges between ports](_static/images/ports.png)

# Picviz

```bash
$ ip-link picviz capture.pcap --since 2009-01-16T00:03 --until 2009-01-16T00:05 -o capture.pcv
```

![Parallel coordinates drawn by Picviz](_static/images/picviz1.png)

# Other tools

`ip-link csv`, `ip-link json` and `ip-link xml` write the number of packets of each
link, to use them in a spreadsheet or in your own programs. For example, the ten main
links:

```bash
$ ip-link csv capture.pcap | sort -t';' -k3 -nr | head
```
