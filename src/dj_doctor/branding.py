"""ASCII banner + shared visual branding for the CLI."""

from dj_doctor import __version__

# Figlet-style wordmark. Kept ASCII-only so it renders on every Windows console
# codepage (no emoji here — those go in the panel border / HTML report).
BANNER = r"""
 ____      _   ____             _
|  _ \    | | |  _ \  ___   ___| |_ ___  _ __
| | | |_  | | | | | |/ _ \ / __| __/ _ \| '__|
| |_| | |_| | | |_| | (_) | (__| || (_) | |
|____/ \___/  |____/ \___/ \___|\__\___/|_|
"""

TAGLINE = "Diagnosing your setup so you can focus on the mix."


def banner_text() -> str:
    """Plain-text banner used by the HTML/JSON reporters and `--no-banner` logs."""
    return f"{BANNER}\n  DJ Doctor v{__version__} — {TAGLINE}\n"
