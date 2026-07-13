"""
main.py

janus - a live view of every TCP/UDP connection on the system and which
process owns it.

Usage:
    python3 main.py                     # live view, refreshes every 2s
    python3 main.py --interval 5        # refresh every 5 seconds
    python3 main.py --proto tcp         # only show TCP connections
    python3 main.py --state established # only show ESTABLISHED connections
    python3 main.py --sort pid          # sort by owning PID
    python3 main.py --once              # print one snapshot and exit
"""

import argparse
import sys
import time
from typing import List

from colors import colorize
from connection import Connection
from exporter import export
from net_reader import read_tcp_connections, read_udp_connections
from socket_owner import build_inode_to_pid_map

CLEAR_SCREEN = "\033[H\033[J"

SORT_KEYS = {
    "state": lambda c: c.state,
    "pid": lambda c: (c.pid is None, c.pid),   # unknown (None) sorts last
    "local": lambda c: (c.local_addr, c.local_port),
    "remote": lambda c: (c.remote_addr, c.remote_port),
    "proto": lambda c: c.protocol,
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="janus - live TCP/UDP connections and their owning processes"
    )
    parser.add_argument(
        "--interval", "-i", type=float, default=2.0,
        help="refresh interval in seconds (default: 2.0)",
    )
    parser.add_argument(
        "--proto", "-p", choices=["tcp", "udp", "all"], default="all",
        help="filter by protocol (default: all)",
    )
    parser.add_argument(
        "--state", "-s", default=None,
        help="filter by connection state, case-insensitive (e.g. ESTABLISHED, LISTEN)",
    )
    parser.add_argument(
        "--port", type=int, default=None,
        help="filter to connections where local or remote port matches",
    )
    parser.add_argument(
        "--sort", choices=SORT_KEYS.keys(), default="state",
        help="sort key (default: state)",
    )
    parser.add_argument(
        "--once", action="store_true",
        help="print a single snapshot and exit, instead of live-refreshing",
    )
    parser.add_argument(
        "--no-color", action="store_true",
        help="disable color-coded states (useful when piping output)",
    )
    parser.add_argument(
        "--export", choices=["json", "csv"], default=None,
        help="write a single snapshot to a file in this format, then exit "
             "(implies --once)",
    )
    parser.add_argument(
        "--export-file", default=None,
        help="output path for --export (default: janus_snapshot.<format>)",
    )
    return parser.parse_args()


def gather_connections(proto: str) -> List[Connection]:
    """Read connections for the requested protocol(s) and attach owners."""
    connections: List[Connection] = []
    if proto in ("tcp", "all"):
        connections += read_tcp_connections()
    if proto in ("udp", "all"):
        connections += read_udp_connections()

    owners = build_inode_to_pid_map()
    for c in connections:
        if c.inode in owners:
            c.pid, c.process_name = owners[c.inode]

    return connections


def apply_filters(
    connections: List[Connection], state: str, port: int
) -> List[Connection]:
    """Apply --state and --port filters, if given."""
    if state:
        state_upper = state.upper()
        connections = [c for c in connections if c.state.upper() == state_upper]
    if port is not None:
        connections = [
            c for c in connections
            if c.local_port == port or c.remote_port == port
        ]
    return connections


def render(
    connections: List[Connection], sort_key: str, interval: float, color: bool = True
) -> str:
    """Build the full text output for one screen of the display."""
    connections = sorted(connections, key=SORT_KEYS[sort_key])

    header = (
        f"{'PROTO':6}{'LOCAL':24}{'REMOTE':24}{'STATE':13}{'OWNER'}"
    )
    lines = [
        f"janus - live connections (refresh: {interval}s, sort: {sort_key}) "
        f"- {len(connections)} shown - Ctrl+C to quit",
        "",
        header,
        "-" * len(header),
    ]

    for c in connections:
        # Pad the state to its column width FIRST, then wrap in color codes --
        # otherwise the invisible ANSI escape bytes get counted by the :13
        # padding and every column after STATE drifts out of alignment.
        state_padded = f"{c.state:13}"
        state_field = colorize(state_padded, c.state, enabled=color)

        lines.append(
            f"{c.protocol:6}{c.local:24}{c.remote:24}{state_field}{c.owner}"
        )

    if not connections:
        lines.append("(no connections match current filters)")

    return "\n".join(lines)


def main() -> None:
    args = parse_args()

    try:
        while True:
            connections = gather_connections(args.proto)
            connections = apply_filters(connections, args.state, args.port)

            if args.export:
                path = args.export_file or f"janus_snapshot.{args.export}"
                export(connections, args.export, path)
                print(f"Exported {len(connections)} connections to {path}")
                break

            output = render(
                connections, args.sort, args.interval, color=not args.no_color
            )

            if args.once:
                print(output)
                break

            sys.stdout.write(CLEAR_SCREEN)
            sys.stdout.write(output + "\n")
            sys.stdout.flush()
            time.sleep(args.interval)

    except KeyboardInterrupt:
        print("\njanus stopped.")
        sys.exit(0)


if __name__ == "__main__":
    main()
