## Release History


### 1.0.1 (2026-12-29)

- the project is now hosted on [SourceHut](https://sr.ht/~cedric/ip-link);
- the documentation is now on [man.sr.ht](https://man.sr.ht/~cedric/ip-link/);
- the links of the package and of the generated reports have been updated.


### 1.0.0 (2026-12-27)

- a single `ip-link` command replaces all the scripts, see the
  [migration guide](https://man.sr.ht/~cedric/ip-link/migration.md);
- new interactive view (`ip-link view`), which replaces MooWheel, the D3.js page and the
  3D graph;
- the same filters for all the commands: date, address or network, port, protocol;
- support of IPv6, pcapng and the captures made with `tcpdump -i any`;
- the image of the exchanges between ports uses curves going through the center;
- GvGen and ploticus are no longer needed;
- Python 3.11 or later is required.


### 0.4.1 (2022-01-27)

- various bugfixes.


### 0.4.0 (2022-01-21)

- major update of project dependencies and settings.


### 0.3.0 (2018-09-30)

- the majority of scripts are now working with Python 3;
- pypacker is now used in order to parse pcap files;
- the tutorial has been updated.


### 0.2.0 (2012-02-05)

- This version introduces the generation of Bézier curves;
- It is now possible to see the relations between IP and ports;
- The tutorial has been updated.


### 0.1.0 (2010-03-18)

- First official release of IP-Link.
