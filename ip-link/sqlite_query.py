"""sqlite_query

Build the queries used by the scripts which filter the SQLite base.
"""
from datetime import datetime

REQUEST_TYPES = ("all", "tts", "time", "ip_src", "ip_dst")


def _time_to_tts(value):
    """Convert a local date (Y-M-D-h-m-s) to a timestamp."""
    return datetime.strptime(value, "%Y-%m-%d-%H-%M-%S").timestamp()


def build_query(columns, request_type, parameter):
    """Return the SQL query and its parameters.

    'columns' must be a trusted string. Ranges are given as 'begin:end'.
    """
    query = "SELECT " + columns + " FROM ip_link"
    if request_type == "all":
        return query, ()
    if request_type in ("ip_src", "ip_dst"):
        return query + " WHERE " + request_type + " = ?", (parameter,)
    if request_type in ("tts", "time"):
        convert = float if request_type == "tts" else _time_to_tts
        begin, end = parameter.split(":")
        return query + " WHERE tts >= ? AND tts <= ?", (convert(begin), convert(end))
    raise ValueError("unknown type of request: " + request_type)
