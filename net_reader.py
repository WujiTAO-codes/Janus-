"""
net_reader.py

Parses /proc/net/tcp, /proc/net/tcp6, /proc/net/udp, /proc/net/udp6 into
Connection objects.

The hard part: addresses in these files are hex-encoded and byte-reversed
(little-endian), e.g. "0100007F:1F90" -> 127.0.0.1:8080.

IPv4 hex string is 8 chars = 4 bytes, stored least-significant-byte first.
IPv6 hex string is 32 chars = 4 little-endian 32-bit words; each word's
bytes are reversed, but the words themselves stay in order.
"""

import socket
import struct
from typing import List

from connection import Connection, TCP_STATES

PROC_NET_TCP = "/proc/net/tcp"
PROC_NET_TCP6 = "/proc/net/tcp6"
PROC_NET_UDP = "/proc/net/udp"
PROC_NET_UDP6 = "/proc/net/udp6"


def _decode_ipv4(hex_addr: str) -> str:
    """
    Decode a little-endian hex IPv4 address.

    e.g. "0100007F" -> bytes are 01 00 00 7F, read in REVERSE -> 7F 00 00 01
    -> "127.0.0.1"
    """
    raw = bytes.fromhex(hex_addr)
    # struct with "<" (little-endian) unsigned int, then socket.inet_ntoa
    # handles the byte-reversal for us cleanly.
    addr_int = struct.unpack("<I", raw)[0]
    return socket.inet_ntoa(struct.pack(">I", addr_int))


def _decode_ipv6(hex_addr: str) -> str:
    """
    Decode a little-endian hex IPv6 address.

    The 32-char hex string represents 4 x 32-bit words. Each word is
    stored little-endian internally, but the words themselves are in
    the correct order. We byte-swap each 4-byte chunk, then let
    socket.inet_ntop format the result.
    """
    raw = bytes.fromhex(hex_addr)
    # raw is 16 bytes = four 4-byte little-endian words; swap each word.
    words = struct.unpack("<4I", raw)
    fixed = struct.pack(">4I", *words)
    return socket.inet_ntop(socket.AF_INET6, fixed)


def _decode_addr(hex_addr: str) -> str:
    """Dispatch to the right decoder based on hex string length."""
    if len(hex_addr) == 8:
        return _decode_ipv4(hex_addr)
    return _decode_ipv6(hex_addr)


def _parse_line(line: str, protocol: str) -> Connection:
    """Parse a single data line from /proc/net/{tcp,udp}[6] into a Connection."""
    fields = line.split()

    local_hex, local_port_hex = fields[1].split(":")
    remote_hex, remote_port_hex = fields[2].split(":")
    state_hex = fields[3]
    inode = fields[9]

    local_addr = _decode_addr(local_hex)
    remote_addr = _decode_addr(remote_hex)
    local_port = int(local_port_hex, 16)
    remote_port = int(remote_port_hex, 16)

    if protocol.startswith("tcp"):
        state = TCP_STATES.get(state_hex, state_hex)
    else:
        # UDP is connectionless; /proc/net/udp always reports state 07,
        # which is meaningless here, so we just show "-" instead.
        state = "-"

    return Connection(
        protocol=protocol,
        local_addr=local_addr,
        local_port=local_port,
        remote_addr=remote_addr,
        remote_port=remote_port,
        state=state,
        inode=inode,
    )


def _read_proc_net_file(path: str, protocol: str) -> List[Connection]:
    """Read one /proc/net/* file and return all Connections in it."""
    connections = []
    try:
        with open(path, "r") as f:
            lines = f.readlines()
    except FileNotFoundError:
        # e.g. no IPv6 support on this system -> tcp6/udp6 may not exist
        return connections

    # First line is the header (sl, local_address, ...) -> skip it.
    for line in lines[1:]:
        line = line.strip()
        if not line:
            continue
        connections.append(_parse_line(line, protocol))

    return connections


def read_tcp_connections() -> List[Connection]:
    """Read all IPv4 + IPv6 TCP connections."""
    return (
        _read_proc_net_file(PROC_NET_TCP, "tcp")
        + _read_proc_net_file(PROC_NET_TCP6, "tcp6")
    )


def read_udp_connections() -> List[Connection]:
    """Read all IPv4 + IPv6 UDP connections."""
    return (
        _read_proc_net_file(PROC_NET_UDP, "udp")
        + _read_proc_net_file(PROC_NET_UDP6, "udp6")
    )


def read_all_connections() -> List[Connection]:
    """Read every TCP and UDP connection currently on the system."""
    return read_tcp_connections() + read_udp_connections()
