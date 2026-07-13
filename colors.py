"""
colors.py

ANSI color codes for terminal output, and the state -> color mapping used
to color-code connection states in the janus display.
"""

RESET = "\033[0m"

COLORS = {
    "green": "\033[32m",
    "cyan": "\033[36m",
    "yellow": "\033[33m",
    "red": "\033[31m",
    "magenta": "\033[35m",
}

# Which color each connection state should render as.
STATE_COLORS = {
    "ESTABLISHED": "green",
    "LISTEN": "cyan",
    "TIME_WAIT": "yellow",
    "SYN_SENT": "yellow",
    "SYN_RECV": "yellow",
    "CLOSE_WAIT": "red",
    "LAST_ACK": "red",
    "CLOSING": "red",
    "CLOSE": "red",
    "FIN_WAIT1": "magenta",
    "FIN_WAIT2": "magenta",
}


def colorize(text: str, state: str, enabled: bool = True) -> str:
    """
    Wrap `text` in the ANSI color associated with `state`.

    `text` should already be padded to its final display width -- coloring
    happens around the padded string so escape codes don't throw off
    column alignment.
    """
    if not enabled:
        return text

    color_name = STATE_COLORS.get(state)
    if color_name is None:
        return text

    return f"{COLORS[color_name]}{text}{RESET}"
