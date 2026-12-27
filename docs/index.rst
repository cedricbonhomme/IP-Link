.. IP-Link documentation master file, created by
   sphinx-quickstart on Wed Jul 25 18:04:28 2012.
   You can adapt this file completely to your liking, but it should at least
   contain the root `toctree` directive.

Welcome to IP-Link's documentation!
===================================

.. image:: _static/images/logo.svg
   :align: right
   :width: 128px
   :alt: Logo of IP-Link

The goal of `IP-Link <https://github.com/cedricbonhomme/IP-Link>`_ is to show the
relationships between different IP addresses from network traffic capture,
thus quickly determining for a given address the IP address with which it
communicates the most.

.. image:: _static/images/view.png
   :align: center
   :width: 90%


Installation
============

Python 3.11 or later is required.

.. code-block:: bash

    $ pipx install git+https://github.com/cedricbonhomme/IP-Link

Or, from a clone of the repository:

.. code-block:: bash

    $ git clone https://github.com/cedricbonhomme/IP-Link
    $ cd IP-Link
    $ poetry install
    $ poetry run ip-link --help


Quick start
===========

.. code-block:: bash

    $ sudo tcpdump -p -i any -w capture.pcap
    $ ip-link view capture.pcap


.. toctree::
    :maxdepth: 2
    :caption: Contents

    tutorial
    commands
    how-it-works
    migration


Donation
========

If you wish and if you like IP-Link, you can donate:

.. image:: https://img.shields.io/github/sponsors/cedricbonhomme
    :target: https://github.com/sponsors/cedricbonhomme
    :alt: GitHub Sponsors

Thank you !
