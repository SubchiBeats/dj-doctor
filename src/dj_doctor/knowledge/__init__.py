"""Knowledge base: known conflicts, known devices, and fix recommendations.

These modules are plain Python data structures on purpose — contributors can add
an entry without touching any scanner logic. See docs/adding-conflicts.md.
"""

from dj_doctor.knowledge.known_conflicts import (
    KNOWN_CONFLICTS,
    match_processes,
    match_services,
)
from dj_doctor.knowledge.known_devices import KNOWN_DEVICES, find_device

__all__ = [
    "KNOWN_CONFLICTS",
    "match_processes",
    "match_services",
    "KNOWN_DEVICES",
    "find_device",
]
