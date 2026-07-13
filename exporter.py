"""
exporter.py

Writes a snapshot of Connection objects to disk as JSON or CSV.
"""

import csv
import json
from typing import List

from connection import Connection

FIELDS = [
    "protocol", "local_addr", "local_port", "remote_addr", "remote_port",
    "state", "pid", "process_name", "inode",
]


def _connection_to_dict(c: Connection) -> dict:
    return {field: getattr(c, field) for field in FIELDS}


def export_json(connections: List[Connection], path: str) -> None:
    """Write connections to `path` as a JSON array of objects."""
    data = [_connection_to_dict(c) for c in connections]
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def export_csv(connections: List[Connection], path: str) -> None:
    """Write connections to `path` as CSV with a header row."""
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for c in connections:
            writer.writerow(_connection_to_dict(c))


def export(connections: List[Connection], fmt: str, path: str) -> None:
    """Dispatch to the right exporter based on `fmt` ('json' or 'csv')."""
    if fmt == "json":
        export_json(connections, path)
    elif fmt == "csv":
        export_csv(connections, path)
    else:
        raise ValueError(f"Unknown export format: {fmt}")
