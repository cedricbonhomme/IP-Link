Commands
========

.. code-block:: bash

    ip-link COMMAND INPUT [-o OUTPUT] [FILTERS]

The input is a capture (pcap or pcapng, possibly compressed with gzip) or a base created
by ``ip-link import``. ``ip-link COMMAND --help`` shows all the options of a command.

.. list-table::
   :header-rows: 1
   :widths: 15 50 35

   * - Command
     - Result
     - Without ``-o``
   * - ``view``
     - Interactive HTML page: network, wheel, matrix and table
     - opened in the browser
   * - ``import``
     - SQLite base, much faster to read again than a capture
     - ``-o`` is required
   * - ``graphviz``
     - Graph for `GraphViz <https://graphviz.org>`_ (DOT)
     - standard output
   * - ``gexf``
     - Graph for `Gephi <https://gephi.org>`_
     - ``-o`` is required
   * - ``circos``
     - Matrix for `Circos <http://www.circos.ca>`_
     - standard output
   * - ``picviz``
     - Parallel coordinates for Picviz
     - standard output
   * - ``csv``
     - ``source;destination;packets`` lines
     - standard output
   * - ``json``
     - Nodes and links, in the format of the examples of D3.js
     - standard output
   * - ``xml``
     - Links grouped by source
     - standard output
   * - ``histogram``
     - Most contacted addresses
     - displayed in a window
   * - ``piechart``
     - Share of the most contacted addresses
     - displayed in a window
   * - ``scatterplot``
     - Packets by source and destination
     - displayed in a window
   * - ``ports``
     - PNG image of the exchanges between ports
     - ``-o`` is required
   * - ``report``
     - Folder of static HTML pages, with charts for each source
     - ``-o`` is required

Some commands have specific options:

- ``import --force`` replaces an existing base;
- ``graphviz --grouped`` separates the sources from the destinations;
- ``circos --data-dir DIR`` also writes ``karyotype.txt`` and ``colors.conf``;
- ``--top N`` sets the number of addresses of ``histogram``, ``piechart`` and of the
  charts of ``report``.


Filters
=======

All the commands accept the same filters. A packet must match all of them.

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Filter
     - Packets selected
   * - ``--since DATE``, ``--until DATE``
     - Sent in this period. The dates use the ISO 8601 format, such as
       ``2009-01-16`` or ``2009-01-16T00:03:00``, and the local time unless they have a
       time zone. Timestamps are also accepted.
   * - ``--ip IP``
     - Sent or received by this address
   * - ``--src IP``, ``--dst IP``
     - Sent by, or to, this address
   * - ``--between IP IP``
     - Exchanged between two addresses, in both directions
   * - ``--port PORT``
     - With this source or destination port
   * - ``--protocol PROTOCOL``
     - ``tcp``, ``udp``, ``icmp``, ``icmp6``, ``igmp``, ``sctp`` or a number
   * - ``--limit N``
     - The first N packets matching the other filters

``IP`` can also be a network, such as ``192.168.1.0/24`` or ``2001:db8::/32``. ``--ip``,
``--src``, ``--dst``, ``--port`` and ``--protocol`` can be repeated, to select the packets
matching any of the values:

.. code-block:: bash

    $ ip-link csv capture.pcap --src 192.168.1.0/24 --port 80 --port 443
