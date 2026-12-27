Tutorial
========

Capture the traffic
-------------------

.. code-block:: bash

    $ sudo tcpdump -p -i any -w capture.pcap

You can also use a file saved by Wireshark, or a capture found on Internet.


Explore the traffic
-------------------

.. code-block:: bash

    $ ip-link view capture.pcap

This opens a page in your browser. Use ``-o view.html`` to keep it. The page contains the
traffic: only share it with people who are allowed to see the capture. It works offline
and cannot send anything.

.. image:: _static/images/view.png
   :align: center
   :width: 90%

- Drag the pointer over the timeline to select a period. A click selects everything again.
- Filter by address (``192.168.`` selects all the addresses starting with it), port and
  protocol. The port is the lower of the two ports of the packet, usually the one of the
  service.
- Compare the addresses by number of packets, or by volume.
- Select an address to see its main contacts.
- In the network, drag the addresses to move them, and use the mouse wheel to zoom.

Only the most active addresses are drawn. Choose how many with *IP shown*. The table
contains all the links, up to 500 lines.

The same traffic can be displayed as a wheel, here with an address selected, or as a
matrix:

.. image:: _static/images/view-wheel.png
   :align: center
   :width: 90%


Graph with GraphViz
-------------------

.. code-block:: bash

    $ ip-link graphviz capture.pcap --ip 192.168.1.6 | dot -Tpng -o graph.png

.. image:: _static/images/ip.png
   :align: center
   :width: 80%

GraphViz is slow with large graphs: use the filters to select a part of the traffic. For
example, with a period:

.. code-block:: bash

    $ ip-link graphviz capture.pcap --since 2009-01-15T22:00 --until 2009-01-16T02:00 | dot -Tpng -o graph.png

With ``--grouped``, the sources and the destinations are drawn in two groups.


Graph with Gephi
----------------

.. code-block:: bash

    $ ip-link gexf capture.pcap -o capture.gexf

Then open ``capture.gexf`` with Gephi, which is more suitable for large graphs.


Chord diagram with Circos
-------------------------

Download `Circos <http://www.circos.ca>`_ and the Circos tools, which contain the table
viewer. The required Perl modules can be installed with ``cpan -i module_name``. Here is an
:download:`example of configuration <_static/exemple-configuration-circos.tar.gz>`.

Generate the matrix of the addresses which are both source and destination:

.. code-block:: bash

    $ ip-link circos capture.pcap -o capture.circos

Here is an :download:`example of matrix <_static/tbot.circos>`. Then create the Circos data
files from the matrix, and draw the diagram:

.. code-block:: bash

    $ cat capture.circos | tools/tableviewer/bin/parse-table | tools/tableviewer/bin/make-conf -dir data
    $ ./bin/circos -conf circos.conf

.. image:: _static/images/tBot-Circos.png
   :align: center
   :width: 80%


Most contacted addresses
------------------------

.. code-block:: bash

    $ ip-link histogram capture.pcap --src 192.168.1.6 -o histogram.png

.. image:: _static/images/histogram.png
   :align: center
   :width: 80%

``ip-link piechart`` shows the same information as a pie chart. Without ``--src``, the
traffic of all the sources is used.

To generate these charts for all the sources, in a folder of HTML pages:

.. code-block:: bash

    $ ip-link report capture.pcap -o report


Scatter plot
------------

.. code-block:: bash

    $ ip-link scatterplot capture.pcap -o scatterplot.png

.. image:: _static/images/scatterplot.png
   :align: center
   :width: 80%


Exchanges between ports
-----------------------

.. code-block:: bash

    $ ip-link ports capture.pcap --limit 60 -o ports.png

The outer circle shows the addresses, and the inner one their ports, with the packets
received (*in*) and sent (*out*). Bézier curves link the ports. The image is only readable
with a small number of exchanges, so use the filters. For example, between two addresses:

.. code-block:: bash

    $ ip-link ports capture.pcap --between 192.168.1.2 62.231.97.142 -o ports.png

.. image:: _static/images/ports.png
   :align: center
   :width: 80%


Picviz
------

.. code-block:: bash

    $ ip-link picviz capture.pcap --since 2009-01-16T00:03 --until 2009-01-16T00:05 -o capture.pcv

.. image:: _static/images/picviz1.png
   :align: center


Other tools
-----------

``ip-link csv``, ``ip-link json`` and ``ip-link xml`` write the number of packets of each
link, to use them in a spreadsheet or in your own programs. For example, the ten main
links:

.. code-block:: bash

    $ ip-link csv capture.pcap | sort -t';' -k3 -nr | head
