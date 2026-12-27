How it works
============

Each command reads the packets of the input, applies the filters, then generates its
output. There is no intermediate file.

Captures
--------

Only IP packets are used, IPv4 and IPv6. The capture can come from an Ethernet or Wi-Fi
interface, from ``tcpdump -i any``, or contain raw IP packets. The ports are known for TCP
and UDP only, and are missing from the fragments of a packet, except the first one.

The packets are decoded by `Pypacker <https://gitlab.com/mike01/pypacker>`_.

SQLite base
-----------

Reading a large capture takes time. If you want to generate several visualizations,
import it first, then use the base instead of the capture:

.. code-block:: bash

    $ ip-link import capture.pcap -o capture.db
    $ ip-link view capture.db
    $ ip-link histogram capture.db --src 192.168.1.2

The filters can also be used during the import, to only keep a part of the traffic.

The base has a single table, which you can query with any tool:

.. code-block:: sql

    CREATE TABLE packets (
        timestamp REAL,     -- seconds since 1970
        src TEXT,
        dst TEXT,
        protocol INTEGER,   -- 6 for TCP, 17 for UDP, etc.
        sport INTEGER,      -- NULL without port
        dport INTEGER,
        length INTEGER      -- bytes
    );

For example, the addresses which have contacted the most different addresses:

.. code-block:: bash

    $ sqlite3 capture.db "SELECT src, COUNT(DISTINCT dst) AS contacts
                          FROM packets GROUP BY src ORDER BY contacts DESC LIMIT 10"

Using IP-Link from Python
-------------------------

.. code-block:: python

    from pathlib import Path

    from ip_link.capture import read_capture
    from ip_link.packets import count_links

    links = count_links(read_capture(Path("capture.pcap")))
    print(links["192.168.1.2"].most_common(10))

``links`` contains the number of packets sent by each source to each destination:

.. code-block:: python

    {
        "212.110.251.3": {"212.110.251.5": 20, "212.110.251.12": 16},
        "212.112.245.2": {"212.110.251.3": 48, "80.114.227.3": 2},
        # ...
    }
