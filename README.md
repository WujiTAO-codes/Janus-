# janus

A live terminal view of every TCP/UDP connection on a Linux system — and which
process owns each one — read directly from `/proc`, with zero external
dependencies.

Named after the Roman god of doorways and transitions, who looks both ways at
once: `janus` watches both sides of every connection, local and remote.

```
janus - live connections (refresh: 2.0s, sort: state) - 6 shown - Ctrl+C to quit

PROTO LOCAL                   REMOTE                  STATE        OWNER
------------------------------------------------------------------------
tcp   192.0.2.2:2024          192.0.2.1:41402         ESTABLISHED  process_api (1)
tcp   0.0.0.0:2025            0.0.0.0:0               LISTEN       process_api (1)
tcp   0.0.0.0:2024            0.0.0.0:0               LISTEN       process_api (1)
tcp   192.0.2.2:2024          192.0.2.1:38968         TIME_WAIT    unknown
```

## What it does

- Lists every open TCP and UDP connection (IPv4 and IPv6) on the system
- Shows local address:port, remote address:port, and connection state
  (`ESTABLISHED`, `LISTEN`, `TIME_WAIT`, etc.)
- Resolves **which process owns each connection** (PID + process name) —
  something `/proc/net/tcp` doesn't tell you directly
- Auto-refreshes on a configurable interval, like `top`
- Filters by protocol, state, or port
- Color-codes connection states for fast scanning
- Exports a snapshot to JSON or CSV

## How it works

Everything comes from plain text files under `/proc` — no `netstat`, no
`ss`, no third-party libraries.

### 1. Reading connections (`net_reader.py`)

`/proc/net/tcp` and `/proc/net/udp` list every socket on the system, one
line each. The tricky part: addresses are **hex-encoded and
byte-reversed**. For example:

```
0100007F:1F90
```

decodes to `127.0.0.1:8080`. The IP portion (`0100007F`) is a little-endian
4-byte integer — read the bytes in reverse order to get `7F.00.00.01` →
`127.0.0.1`. The port portion (`1F90`) is plain big-endian hex → `8080`.
IPv6 (`/proc/net/tcp6`) follows the same idea across four 32-bit words.

Connection state is also hex-encoded (`0A` = `LISTEN`, `01` =
`ESTABLISHED`, etc.) using the codes from the Linux kernel's
`tcp_states.h`.

### 2. Finding the owning process (`socket_owner.py`)

Nothing in `/proc/net/tcp` tells you which PID owns a given connection —
only a socket **inode number**. To resolve ownership, `janus` scans every
process's open file descriptors in `/proc/[pid]/fd/`. A process that owns a
socket has an fd entry that's a symlink pointing at `socket:[<inode>]`.

By walking every PID's `fd` directory and collecting these symlinks, janus
builds a reverse map of `inode → (pid, process name)`, then cross-references
it against each connection's inode. Processes owned by other users are
silently skipped (expected — the kernel restricts access to another user's
`/proc/[pid]/fd`), and connections with no resolvable owner (e.g. sockets in
`TIME_WAIT`, which the kernel keeps around after the owning process is gone)
show up as `unknown`.

## Requirements

- Linux (relies on `/proc/net/*` and `/proc/[pid]/fd/`, so it will not run
  on macOS or Windows)
- Python 3.7+
- No third-party packages — standard library only

## Installation

```bash
git clone https://github.com/WujiTAO-codes/Janus-.git
cd Janus-
python3 main.py
```

## Usage

```bash
python3 main.py                        # live view, refreshes every 2s
python3 main.py --interval 5            # refresh every 5 seconds
python3 main.py --proto tcp              # only show TCP connections
python3 main.py --state established       # only show ESTABLISHED connections
python3 main.py --port 443                  # only show connections on port 443
python3 main.py --sort pid                    # sort by owning PID
python3 main.py --once                          # print one snapshot and exit
python3 main.py --no-color                        # disable ANSI colors (for piping)
python3 main.py --export json                       # export snapshot to janus_snapshot.json
python3 main.py --export csv --export-file out.csv    # export to a custom path
```

Press `Ctrl+C` to exit the live view.

### CLI reference

| Flag | Description | Default |
|---|---|---|
| `-i`, `--interval` | Refresh interval in seconds | `2.0` |
| `-p`, `--proto` | Filter by protocol: `tcp`, `udp`, `all` | `all` |
| `-s`, `--state` | Filter by connection state (case-insensitive) | none |
| `--port` | Filter to connections matching this local or remote port | none |
| `--sort` | Sort by `state`, `pid`, `local`, `remote`, or `proto` | `state` |
| `--once` | Print a single snapshot and exit | off |
| `--no-color` | Disable color-coded states | off |
| `--export` | Export a snapshot as `json` or `csv`, then exit | none |
| `--export-file` | Output path for `--export` | `janus_snapshot.<format>` |

## Project structure

```
janus/
├── connection.py    # Connection data class + TCP state-code lookup table
├── net_reader.py     # Parses /proc/net/{tcp,udp}[6], decodes hex addresses
├── socket_owner.py    # Maps socket inodes -> owning PID/process name
├── colors.py           # ANSI color mapping for connection states
├── exporter.py           # JSON/CSV snapshot export
└── main.py                 # CLI args, filtering, sorting, live refresh loop
```

## Notes on permissions

Resolving ownership for **all** processes on the system typically requires
root, since `/proc/[pid]/fd/` for another user's process is not readable
without elevated privileges:

```bash
sudo python3 main.py
```

Without `sudo`, janus still works — it will just show `unknown` for
connections owned by processes you don't have permission to inspect.

## License

MIT
