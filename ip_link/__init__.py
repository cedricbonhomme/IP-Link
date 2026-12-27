"""IP-Link: visualize the relationships between IP addresses of a network capture."""

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version

try:
    __version__ = version("ip-link")
except PackageNotFoundError:  # not installed
    __version__ = "unknown"
