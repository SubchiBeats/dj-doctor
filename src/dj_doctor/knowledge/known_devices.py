r"""Database of popular USB audio devices and their Windows quirks.

Matching strategy
-----------------
DJ Doctor matches a connected device against this list in two ways:

1. **VID/PID** — the most reliable, parsed from the device's hardware id
   (e.g. ``USB\VID_2B73&PID_0031``). USB Vendor IDs are stable; product IDs vary
   per model. Where a PID below is marked "community-sourced", treat it as
   best-effort — DJ Doctor will still match the device by name as a fallback.
2. **Name** — a case-insensitive substring of the Windows FriendlyName, so a
   "Pioneer DDJ-SB3" still gets matched even if its PID isn't in the table yet.

Known USB Vendor IDs used below
-------------------------------
* ``2B73`` Pioneer DJ            * ``17CC`` Native Instruments
* ``1235`` Focusrite / Novation  * ``194F`` PreSonus
* ``1397`` BEHRINGER (Music Tribe)* ``0582`` Roland
* ``15E4`` Numark / inMusic       * ``06F8`` Hercules (Guillemot)
* ``2708`` Audient

Contributing: append a dict to ``KNOWN_DEVICES``. If you can read your device's
exact VID/PID from Device Manager (Properties -> Details -> Hardware Ids), please
add it — it makes matching bulletproof. See docs/adding-conflicts.md.
"""

from __future__ import annotations

import re
from typing import Any

# driver_type values:
#   "generic"      -> uses the built-in Windows USB Audio class driver (USB Audio 2.0)
#   "manufacturer" -> needs the vendor's own driver / ASIO package installed
DRIVER_GENERIC = "generic"
DRIVER_MANUFACTURER = "manufacturer"


KNOWN_DEVICES: list[dict[str, Any]] = [
    # --------------------------------------------------------------- Pioneer DJ
    {
        "name": "Pioneer DDJ-SB3",
        "brand": "Pioneer DJ",
        "vid_pid": ["VID_2B73&PID_0031"],
        "driver_type": DRIVER_GENERIC,
        "notes": (
            "Class-compliant on Windows 10/11 — no separate driver needed. If it "
            "won't appear, confirm the generic USB Audio service is enabled and run "
            "'pnputil /scan-devices'."
        ),
        "common_issues": [
            "PC optimizers (e.g. TunedPC) disabling USB audio services",
            "USB selective suspend causing mid-set disconnects",
        ],
    },
    {
        "name": "Pioneer DDJ-400",
        "brand": "Pioneer DJ",
        "vid_pid": ["VID_2B73&PID_0029"],  # community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": (
            "Needs the Pioneer DDJ-400 driver for ASIO/low latency with rekordbox. "
            "Class-compliant audio works without it, but install the driver for best "
            "performance."
        ),
        "common_issues": [
            "Missing Pioneer ASIO driver -> high latency",
            "USB hub power management dropping the link",
        ],
    },
    {
        "name": "Pioneer DDJ-FLX4",
        "brand": "Pioneer DJ",
        "vid_pid": ["VID_2B73&PID_003C"],  # community-sourced
        "driver_type": DRIVER_GENERIC,
        "notes": (
            "Class-compliant; works with rekordbox and Serato out of the box on "
            "Windows 10/11. Use a powered USB port, not a passive hub."
        ),
        "common_issues": ["USB selective suspend", "Underpowered USB hubs"],
    },
    {
        "name": "Pioneer DDJ-REV1",
        "brand": "Pioneer DJ",
        "vid_pid": ["VID_2B73&PID_003D"],  # community-sourced
        "driver_type": DRIVER_GENERIC,
        "notes": "Class-compliant USB audio; designed for Serato DJ Lite/Pro.",
        "common_issues": ["USB selective suspend", "Optimizer software"],
    },
    {
        "name": "Pioneer DDJ-1000",
        "brand": "Pioneer DJ",
        "vid_pid": ["VID_2B73&PID_0017"],  # community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": (
            "Install the Pioneer DDJ-1000 driver for ASIO. Standalone-style mixer "
            "section relies on a stable USB connection — avoid hubs."
        ),
        "common_issues": ["Missing ASIO driver", "USB bandwidth on shared hubs"],
    },
    # ----------------------------------------------------- Native Instruments
    {
        "name": "Traktor Kontrol S2",
        "brand": "Native Instruments",
        "vid_pid": ["VID_17CC&PID_1340", "VID_17CC&PID_1400"],  # mk2/mk3 community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": (
            "Install the Traktor / NI USB driver (Controller Editor + driver). Use "
            "the bundled ASIO driver in Traktor for lowest latency."
        ),
        "common_issues": ["Missing NI driver", "USB selective suspend"],
    },
    {
        "name": "Traktor Kontrol S3",
        "brand": "Native Instruments",
        "vid_pid": ["VID_17CC&PID_1410"],  # community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": "Needs the NI driver; uses NI's ASIO. Keep firmware updated.",
        "common_issues": ["Driver/firmware mismatch", "USB hub power management"],
    },
    {
        "name": "Traktor Kontrol S4",
        "brand": "Native Instruments",
        "vid_pid": ["VID_17CC&PID_1220", "VID_17CC&PID_1420"],  # mk2/mk3 community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": (
            "Install the NI driver. The S4 MK3 draws significant USB power — use the "
            "supplied power adapter and a direct USB port."
        ),
        "common_issues": ["Underpowered USB port", "Missing NI driver"],
    },
    # ----------------------------------------------------------- Focusrite
    {
        "name": "Focusrite Scarlett Solo",
        "brand": "Focusrite",
        "vid_pid": ["VID_1235&PID_8211", "VID_1235&PID_8213"],  # gen2/gen3 community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": (
            "Class-compliant for basic audio, but install Focusrite Control + the "
            "ASIO driver for routing and lowest latency."
        ),
        "common_issues": ["Generic driver instead of Focusrite ASIO", "USB suspend"],
    },
    {
        "name": "Focusrite Scarlett 2i2",
        "brand": "Focusrite",
        "vid_pid": ["VID_1235&PID_8210", "VID_1235&PID_8212"],  # community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": (
            "Most popular interface for producers. Install Focusrite Control; use "
            "the Focusrite USB ASIO driver in your DAW, not ASIO4ALL."
        ),
        "common_issues": ["ASIO4ALL layered over native ASIO", "USB selective suspend"],
    },
    {
        "name": "Focusrite Scarlett 4i4",
        "brand": "Focusrite",
        "vid_pid": ["VID_1235&PID_8216"],  # community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": "Install Focusrite Control + ASIO driver for multi-channel routing.",
        "common_issues": ["Missing Focusrite driver", "USB hub bandwidth"],
    },
    # ------------------------------------------------------------- PreSonus
    {
        "name": "PreSonus AudioBox USB 96",
        "brand": "PreSonus",
        "vid_pid": ["VID_194F&PID_010C", "VID_194F&PID_0101"],  # community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": (
            "Install the Universal Control driver for ASIO. The AudioBox is "
            "bus-powered — give it a direct USB port, not a passive hub."
        ),
        "common_issues": ["Bus-power on weak ports", "Missing Universal Control"],
    },
    # ------------------------------------------------------------- Behringer
    {
        "name": "Behringer U-Phoria UMC22 / UM2",
        "brand": "Behringer",
        "vid_pid": ["VID_1397&PID_00BC", "VID_1397&PID_00CA"],  # community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": (
            "Class-compliant, but for usable latency install the Behringer UMC "
            "ASIO driver — the generic WDM path has high latency."
        ),
        "common_issues": ["High latency on generic driver", "USB suspend"],
    },
    {
        "name": "Behringer U-Phoria UMC202HD / UMC204HD",
        "brand": "Behringer",
        "vid_pid": ["VID_1397&PID_00C0"],  # community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": "Install the Behringer UMC ASIO driver for low latency.",
        "common_issues": ["Generic driver latency", "USB hub power"],
    },
    # --------------------------------------------------------------- Roland
    {
        "name": "Roland DJ-202",
        "brand": "Roland",
        "vid_pid": ["VID_0582&PID_01E8"],  # community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": "Install the Roland DJ-202 driver for ASIO with Serato.",
        "common_issues": ["Missing Roland driver", "USB selective suspend"],
    },
    {
        "name": "Roland DJ-505",
        "brand": "Roland",
        "vid_pid": ["VID_0582&PID_01EA"],  # community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": (
            "Install the Roland DJ-505 driver. Built-in TR drum sequencer relies on "
            "a stable USB link — avoid passive hubs."
        ),
        "common_issues": ["Missing Roland driver", "USB bandwidth"],
    },
    # ------------------------------------------------------------- Denon DJ
    {
        "name": "Denon DJ MC4000",
        "brand": "Denon DJ",
        "vid_pid": ["VID_15E4&PID_1A20"],  # community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": "Install the Denon DJ MC4000 ASIO driver for Serato/VirtualDJ.",
        "common_issues": ["Missing ASIO driver", "USB suspend"],
    },
    {
        "name": "Denon DJ MC7000",
        "brand": "Denon DJ",
        "vid_pid": ["VID_15E4&PID_1A2F"],  # community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": (
            "Dual-USB interface for back-to-back DJing; install the Denon driver and "
            "use both USB ports as intended for the second sound card."
        ),
        "common_issues": ["Only one USB connected", "Missing driver"],
    },
    # ------------------------------------------------------------- Hercules
    {
        "name": "Hercules DJControl Inpulse 300",
        "brand": "Hercules",
        "vid_pid": ["VID_06F8&PID_B107"],  # community-sourced
        "driver_type": DRIVER_GENERIC,
        "notes": (
            "Class-compliant USB audio; works with DJUCED and Serato DJ Lite without "
            "a separate driver on Windows 10/11."
        ),
        "common_issues": ["USB selective suspend", "Passive hubs"],
    },
    {
        "name": "Hercules DJControl Starlight",
        "brand": "Hercules",
        "vid_pid": ["VID_06F8&PID_B110"],  # community-sourced
        "driver_type": DRIVER_GENERIC,
        "notes": "Tiny bus-powered controller, class-compliant. Use a direct port.",
        "common_issues": ["Bus-power on weak ports", "USB suspend"],
    },
    # -------------------------------------------------------------- Audient
    {
        "name": "Audient iD4",
        "brand": "Audient",
        "vid_pid": ["VID_2708&PID_0006"],  # community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": "Install the Audient iD driver for ASIO and the mixer app.",
        "common_issues": ["Missing Audient driver", "USB suspend"],
    },
    {
        "name": "Audient iD14",
        "brand": "Audient",
        "vid_pid": ["VID_2708&PID_0002"],  # community-sourced
        "driver_type": DRIVER_MANUFACTURER,
        "notes": "Install the Audient iD driver for low-latency ASIO and routing.",
        "common_issues": ["Missing Audient driver", "USB hub bandwidth"],
    },
]


_VID_PID_RE = re.compile(r"VID_([0-9A-Fa-f]{4})&PID_([0-9A-Fa-f]{4})")


def parse_vid_pid(hardware_id: str) -> tuple[str, str] | None:
    """Extract (vid, pid) uppercase hex from a hardware id string, if present."""
    if not hardware_id:
        return None
    match = _VID_PID_RE.search(hardware_id)
    if not match:
        return None
    return match.group(1).upper(), match.group(2).upper()


def find_device(name: str = "", hardware_id: str = "") -> dict[str, Any] | None:
    """Look up a known device by VID/PID (preferred) or FriendlyName substring."""
    parsed = parse_vid_pid(hardware_id)
    if parsed:
        vid, pid = parsed
        token = f"VID_{vid}&PID_{pid}"
        for dev in KNOWN_DEVICES:
            if any(token.lower() == vp.lower() for vp in dev["vid_pid"]):
                return dev

    name_l = (name or "").lower()
    if name_l:
        for dev in KNOWN_DEVICES:
            if dev["name"].lower() in name_l or name_l in dev["name"].lower():
                return dev
        # looser brand+model token match (e.g. "DDJ-SB3")
        for dev in KNOWN_DEVICES:
            model_token = dev["name"].split()[-1].lower()
            if len(model_token) >= 4 and model_token in name_l:
                return dev
    return None
