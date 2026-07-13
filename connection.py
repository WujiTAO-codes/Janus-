"""
connection.py

Defines the Connection data class: represents a single network connection
(TCP or UDP socket) parsed from /proc/net/*.

This module owns the TCP state-code lookup table, since "what does state
0A mean" is a property of the data model, not of how we read the file.
"""

from dataclasses import dataclass
from typing import Optional


# /proc/net/tcp encodes connection state as a hex byte. This table comes
# straight from the Linux kernel source (include/net/tcp_states.h).
TCP_STATES = {
    "01": "ESTABLISHED",
    "02": "SYN_SENT",
    "03": "SYN_RECV",
    "04": "FIN_WAIT1",
    "05": "FIN_WAIT2",
    "06": "TIME_WAIT",
    "07": "CLOSE",
    "08": "CLOSE_WAIT",
    "09": "LAST_ACK",
    "0A": "LISTEN",
    "0B": "CLOSING",
}


@dataclass
class Connection:
    protocol: str        # "tcp", "tcp6", "udp", "udp6"
    local_addr: str       # e.g. "127.0.0.1"
    local_port: int
    remote_addr: str
    remote_port: int
    state: str          # human-readable, e.g. "ESTABLISHED" or "-" for UDP
    inode: str          # socket inode number (as string, matched against fd symlinks)

    pid: Optional[int] = None
    process_name: Optional[str] = None

    @property
    def local(self) -> str:
        """Local address formatted as address:port."""
        return f"{self.local_addr}:{self.local_port}"

    @property
    def remote(self) -> str:
        """Remote address formatted as address:port."""
        return f"{self.remote_addr}:{self.remote_port}"

    @property
    def owner(self) -> str:
        """Owning process formatted as 'name (pid)', or 'unknown' if unmatched."""
        if self.pid is None:
            return "unknown"
        name = self.process_name or "?"
        return f"{name} ({self.pid})"
