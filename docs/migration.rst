Migration from the scripts
==========================

Up to version 0.4.1, IP-Link was a set of scripts exchanging files. A single command now
reads the capture directly:

.. code-block:: bash

    # before
    $ ip-link/pcap_to_object.py -i capture.pcap -o data/dic.pyobj
    $ ip-link/object_to_graphviz.py -i data/dic.pyobj -o data/ip.dot

    # now
    $ ip-link graphviz capture.pcap -o ip.dot

The serialized objects (``.pyobj``) are no longer used, and the old SQLite bases cannot be
read: import the captures again with ``ip-link import``.

Scripts
-------

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Script
     - Command
   * - ``pcap_to_object.py``, ``sqlite_to_object.py``
     - not needed
   * - ``pcap_to_sqlite.py``, ``pcap_to_sqlite.sh``
     - ``ip-link import``
   * - ``object_to_graphviz.py``, ``csv_to_graphviz.py``
     - ``ip-link graphviz``
   * - ``object_to_GvGen.py``
     - ``ip-link graphviz --grouped``
   * - ``object_to_gexf.py``
     - ``ip-link gexf``
   * - ``object_to_circos.py``
     - ``ip-link circos``
   * - ``circos_to_data.py``
     - ``ip-link circos --data-dir DIR``
   * - ``sqlite_to_picviz.py``
     - ``ip-link picviz``
   * - ``object_to_csv.py``
     - ``ip-link csv``
   * - ``object_to_xml.py``
     - ``ip-link xml``
   * - ``object_to_d3js_matrix.py``
     - ``ip-link json``, or ``ip-link view`` for the matrix
   * - ``csv_to_histogram.py -s IP``, ``xml_to_histogram.py -s IP``
     - ``ip-link histogram --src IP``
   * - ``csv_to_piechart.py -s IP``
     - ``ip-link piechart --src IP``
   * - ``object_to_scatterplot.py``
     - ``ip-link scatterplot``, which no longer needs ploticus
   * - ``object_to_html.py``
     - ``ip-link report``
   * - ``object_to_moowheel.py``
     - ``ip-link view``, wheel
   * - ``object_to_rtgraph.py``
     - ``ip-link view``, network
   * - ``object_to_graph.py``
     - removed
   * - The three scripts of the ``bezier`` folder
     - ``ip-link ports``

Filters
-------

The filters of ``sqlite_to_object.py`` and ``sqlite_to_picviz.py`` are now available in all
the commands, with or without a base:

.. list-table::
   :header-rows: 1
   :widths: 60 40

   * - Before
     - Now
   * - ``-r time -p 2009-1-15-22-00-00:2009-1-16-02-00-00``
     - ``--since 2009-01-15T22:00 --until 2009-01-16T02:00``
   * - ``-r tts -p 1231950347:1231950547``
     - ``--since 1231950347 --until 1231950547``
   * - ``-r ip_src -p IP``
     - ``--src IP``
   * - ``-r ip_dst -p IP``
     - ``--dst IP``
   * - ``-r ip -p IP1:IP2`` (``bezier``)
     - ``--between IP1 IP2``
   * - ``-r number -p N`` (``bezier``)
     - ``--limit N``
