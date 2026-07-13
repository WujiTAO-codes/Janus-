"""
socket_owner.py

Builds a mapping of {socket_inode: (pid, process_name)} by scanning every
process's open file descriptors in /proc/[pid]/fd/.

Nothing in /proc/net/tcp tells you which process owns a connection -- only
the socket's inode number. A process that owns a socket has an fd entry
that's a symlink pointing at "socket:[<inode>]". By scanning every process's
fd directory and picking out those symlinks, we can build the reverse
mapping from inode -> pid.

This inherently requires reading other users' /proc/[pid]/fd directories,
which the kernel restricts -- PermissionError is expected and just means
"not our process, skip it", not a bug.
"""

import os
import re
from typing import Dict, Tuple

# Matches fd symlink targets like "socket:[12345]" and captures the inode.
_SOCKET_RE = re.compile(r"socket:\[(\d+)\]")


def _read_process_name(pid: str) -> str:
    """Read a process's short name from /proc/[pid]/comm."""
    try:
        with open(f"/proc/{pid}/comm", "r") as f:
            return f.read().strip()
    except (FileNotFoundError, ProcessLookupError, PermissionError):
        return "?"


def build_inode_to_pid_map() -> Dict[str, Tuple[int, str]]:
    """
    Scan /proc/[pid]/fd/ for every running process and build a map of
    socket inode (str) -> (pid, process_name).

    Processes we don't have permission to inspect, or that exit mid-scan,
    are silently skipped -- this is normal, not an error condition.
    """
    inode_to_owner: Dict[str, Tuple[int, str]] = {}

    for entry in os.listdir("/proc"):
        # Only interested in numeric entries -- those are PIDs.
        if not entry.isdigit():
            continue
        pid = entry

        fd_dir = f"/proc/{pid}/fd"
        try:
            fd_names = os.listdir(fd_dir)
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            # Process exited, or it's not ours to inspect -- skip.
            continue

        process_name = None  # lazily resolved, only if we find a socket fd

        for fd_name in fd_names:
            fd_path = f"{fd_dir}/{fd_name}"
            try:
                target = os.readlink(fd_path)
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                # fd closed between listdir() and readlink(), or no access.
                continue

            match = _SOCKET_RE.match(target)
            if not match:
                continue

            inode = match.group(1)
            if process_name is None:
                process_name = _read_process_name(pid)

            inode_to_owner[inode] = (int(pid), process_name)

    return inode_to_owner
