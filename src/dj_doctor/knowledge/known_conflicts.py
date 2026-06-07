"""Database of software known to interfere with USB audio on Windows.

Each entry maps a piece of software to the fingerprints DJ Doctor looks for
(Windows service names, process executable names, and optionally registry keys)
plus a plain-English explanation and a fix.

Severity guidance
-----------------
* ``critical`` — known to actively break USB audio device detection / connection.
* ``warning``  — known to cause dropouts, latency spikes, or device contention.
* ``info``     — usually fine, but worth knowing it's running near your audio path.

Contributing
------------
Adding a conflict is just appending a dict to ``KNOWN_CONFLICTS``. Service names
are matched case-insensitively against the Windows *service name* (not the
display name). Process names are matched against the executable name
(``foo.exe``), also case-insensitively. See docs/adding-conflicts.md.
"""

from __future__ import annotations

from typing import Any

# Conflict "types" — used only for grouping/filtering in `list-conflicts`.
TYPE_OPTIMIZER = "optimizer"
TYPE_OEM_AUDIO = "oem_audio"
TYPE_GAMING = "gaming"
TYPE_PERIPHERAL = "peripheral"
TYPE_ANTIVIRUS = "antivirus"
TYPE_WINDOWS = "windows_feature"
TYPE_NETWORK = "network"


KNOWN_CONFLICTS: list[dict[str, Any]] = [
    # ----------------------------------------------------------------- optimizers
    {
        "name": "TunedPC",
        "type": TYPE_OPTIMIZER,
        "indicators": {
            "services": ["TunedPCSvc", "TunedPCMaintenance"],
            "processes": ["tunedpc.exe", "tunedpctray.exe"],
            "registry_keys": [r"HKLM\SOFTWARE\TunedPC"],
        },
        "severity": "critical",
        "description": (
            "TunedPC aggressively disables Windows services it considers "
            "'unnecessary', including USB Audio class support, Windows Audio, and "
            "Plug and Play. This stops DJ controllers and audio interfaces from "
            "being detected at all — the #1 cause of a controller that simply "
            "won't show up."
        ),
        "fix": (
            "Open TunedPC -> Services and re-enable 'Windows Audio', 'Windows "
            "Audio Endpoint Builder', 'Plug and Play', and 'Human Interface Device "
            "Service'. Or uninstall TunedPC, then run 'pnputil /scan-devices' (as "
            "admin) to re-detect your gear."
        ),
        "url": "",
    },
    {
        "name": "Advanced SystemCare (IObit)",
        "type": TYPE_OPTIMIZER,
        "indicators": {
            "services": ["AdvancedSystemCareService9", "AscService"],
            "processes": ["advancedsystemcare.exe", "asc.exe", "ascservice.exe"],
            "registry_keys": [r"HKLM\SOFTWARE\IObit\Advanced SystemCare"],
        },
        "severity": "warning",
        "description": (
            "Advanced SystemCare's 'Turbo Boost' and startup/service trimming can "
            "stop audio and Plug-and-Play services, and its real-time monitoring "
            "adds background load that causes dropouts."
        ),
        "fix": (
            "Disable Turbo Boost / Performance Monitor, or quit and disable it from "
            "startup. Re-check that Windows Audio and Plug and Play services are set "
            "to start automatically."
        ),
        "url": "",
    },
    {
        "name": "IObit Driver Booster",
        "type": TYPE_OPTIMIZER,
        "indicators": {
            "services": ["DriverBooster", "DvrBooster"],
            "processes": ["driverbooster.exe", "driverboosterservice.exe"],
        },
        "severity": "warning",
        "description": (
            "Driver Booster can replace your working generic USB-audio or "
            "manufacturer ASIO driver with a mismatched 'updated' one, breaking a "
            "previously stable controller. Audio drivers should be managed by the "
            "manufacturer's installer, not a generic updater."
        ),
        "fix": (
            "Exclude audio/USB devices from Driver Booster, or uninstall it. If a "
            "device broke after an update, roll back the driver in Device Manager "
            "(device -> Properties -> Driver -> Roll Back Driver)."
        ),
        "url": "",
    },
    {
        "name": "Auslogics BoostSpeed",
        "type": TYPE_OPTIMIZER,
        "indicators": {
            "services": ["AuslogicsCoreService", "BoostSpeed"],
            "processes": ["boostspeed.exe", "auslogics.exe"],
        },
        "severity": "warning",
        "description": (
            "BoostSpeed's service and startup optimizer can disable Plug-and-Play "
            "and audio services, and its scheduled maintenance can fire mid-session."
        ),
        "fix": (
            "Disable automatic maintenance and 'service optimization'. Re-enable "
            "Windows Audio, Windows Audio Endpoint Builder, and Plug and Play."
        ),
        "url": "",
    },
    {
        "name": "CCleaner (background monitoring)",
        "type": TYPE_OPTIMIZER,
        "indicators": {
            "services": ["CCleanerPerformanceOptimizationService"],
            "processes": ["ccleaner.exe", "ccleaner64.exe"],
        },
        "severity": "info",
        "description": (
            "CCleaner itself is mostly harmless, but its 'Performance Optimization' "
            "and Active Monitoring features can disable startup entries and add "
            "background activity. Registry cleaning can also remove device entries."
        ),
        "fix": (
            "Turn off Active Monitoring and Performance Optimization. Avoid registry "
            "cleaning on a machine you DJ on — it can strip device configuration."
        ),
        "url": "",
    },
    {
        "name": "Razer Cortex",
        "type": TYPE_GAMING,
        "indicators": {
            "services": ["RzActionSvc", "Razer Cortex Service"],
            "processes": ["razercortex.exe", "rzcortexservice.exe"],
        },
        "severity": "warning",
        "description": (
            "Razer Cortex 'Game Booster' suspends and tweaks background services "
            "and processes to free resources — which can suspend audio services and "
            "kill a controller connection when it kicks in."
        ),
        "fix": (
            "Close Razer Cortex before performing, or remove your DAW/DJ software "
            "from its boosted apps list so it stops managing services around it."
        ),
        "url": "",
    },
    {
        "name": "Wise Game Booster",
        "type": TYPE_GAMING,
        "indicators": {
            "services": [],
            "processes": ["wisegamebooster.exe"],
        },
        "severity": "warning",
        "description": (
            "Stops 'unnecessary' services and processes to free RAM, including audio "
            "and Plug-and-Play services, which can drop a connected interface."
        ),
        "fix": "Restore stopped services or quit Wise Game Booster before a set.",
        "url": "",
    },
    {
        "name": "Game Fire",
        "type": TYPE_GAMING,
        "indicators": {
            "services": ["GameFireService"],
            "processes": ["gamefire.exe"],
        },
        "severity": "warning",
        "description": (
            "Game Fire's 'Gaming Mode' disables services and defers Windows tasks; "
            "the same trimming that helps games can starve a real-time audio path."
        ),
        "fix": "Disable Gaming Mode while DJing, or exit Game Fire entirely.",
        "url": "",
    },
    # ----------------------------------------------------------------- OEM audio
    {
        "name": "Nahimic / A-Volute",
        "type": TYPE_OEM_AUDIO,
        "indicators": {
            "services": ["NahimicService", "Nahimic service", "AWCC.Nahimic"],
            "processes": ["nahimicservice.exe", "nahimicsvc32.exe", "nahimicsvc64.exe"],
        },
        "severity": "warning",
        "description": (
            "Nahimic (A-Volute) audio effects hook the audio stack at a low level. "
            "It is notorious among producers for causing latency spikes, crackle, "
            "and conflicts with ASIO and pro USB interfaces, and for re-enabling "
            "itself after updates."
        ),
        "fix": (
            "Disable the Nahimic service (services.msc -> set to Disabled) or "
            "uninstall 'Nahimic' from Apps & Features. On laptops it may reinstall "
            "via the vendor's update app — disable that too."
        ),
        "url": "",
    },
    {
        "name": "Sonic Studio / Sonic Suite (ASUS)",
        "type": TYPE_OEM_AUDIO,
        "indicators": {
            "services": ["ASUS Sonic Suite", "SonicStudioService", "AsusOptimization"],
            "processes": ["sonicstudio.exe", "sonicsuite.exe"],
        },
        "severity": "warning",
        "description": (
            "ASUS Sonic Studio inserts audio processing (APO) into the audio graph "
            "and can grab exclusive control of endpoints, interfering with USB audio "
            "interfaces and ASIO routing."
        ),
        "fix": (
            "Disable Sonic Studio enhancements, or uninstall 'Sonic Studio' / 'Sonic "
            "Suite'. In Sound settings, turn off audio enhancements for your device."
        ),
        "url": "",
    },
    {
        "name": "Waves MaxxAudio (Dell)",
        "type": TYPE_OEM_AUDIO,
        "indicators": {
            "services": ["WavesSysSvc", "WavesSysSvc64"],
            "processes": ["wavessvc64.exe", "waves maxxaudio.exe", "wavessvc.exe"],
        },
        "severity": "warning",
        "description": (
            "Waves MaxxAudio (bundled on many Dell machines) applies system-wide "
            "audio processing that can clash with USB interfaces, add latency, and "
            "override per-app device routing."
        ),
        "fix": (
            "Disable MaxxAudio enhancements in the Waves app, or uninstall 'Waves "
            "MaxxAudio Pro'. Confirm enhancements are off for your USB device in "
            "Sound Control Panel."
        ),
        "url": "",
    },
    {
        "name": "Dolby Access / Dolby Atmos (APO)",
        "type": TYPE_OEM_AUDIO,
        "indicators": {
            "services": ["DolbyDAXAPI", "DbtSvc"],
            "processes": ["dolby.access.exe", "dax3api.exe", "dolbydax2service.exe"],
        },
        "severity": "info",
        "description": (
            "Dolby's audio processing object can attach to playback endpoints and "
            "occasionally fights with pro audio drivers, though it usually only "
            "affects the built-in speakers, not a dedicated USB interface."
        ),
        "fix": (
            "If you hear processing on your USB device, disable Dolby for that "
            "endpoint in Sound settings, or remove Dolby Access."
        ),
        "url": "",
    },
    {
        "name": "Realtek Audio Background Service",
        "type": TYPE_OEM_AUDIO,
        "indicators": {
            "services": ["RtkAudioService", "RtkAudioUniversalService"],
            "processes": ["ravbg64.exe", "rtkauduservice64.exe", "ravcpl64.exe"],
        },
        "severity": "info",
        "description": (
            "The built-in Realtek HD Audio service is normal, but its enhancements "
            "and 'jack detection' can occasionally reset default devices or apply "
            "effects you don't want on your USB audio path."
        ),
        "fix": (
            "Leave it running, but set your USB interface as the default device and "
            "disable audio enhancements on it. Only disable the Realtek service if "
            "you've confirmed it's causing resets."
        ),
        "url": "",
    },
    # --------------------------------------------------------------- antivirus
    {
        "name": "Webroot SecureAnywhere",
        "type": TYPE_ANTIVIRUS,
        "indicators": {
            "services": ["WRSVC", "WRCoreService", "WRSkyClient"],
            "processes": ["wrsa.exe", "webroot.exe"],
        },
        "severity": "warning",
        "description": (
            "Webroot's real-time shield hooks deeply into the system and has a long "
            "history of high DPC latency and interfering with USB device I/O, which "
            "shows up as audio crackle or dropouts."
        ),
        "fix": (
            "Add your DJ/DAW software to Webroot's allow list, or temporarily "
            "disable real-time protection while performing (offline machine only)."
        ),
        "url": "",
    },
    {
        "name": "Kaspersky real-time scanning",
        "type": TYPE_ANTIVIRUS,
        "indicators": {
            "services": ["AVP", "kavfs", "klnagent"],
            "processes": ["avp.exe", "kavfs.exe"],
        },
        "severity": "warning",
        "description": (
            "Kaspersky's real-time and USB device scanning can lock or delay USB "
            "transfers when a device is plugged in, causing slow detection or "
            "intermittent dropouts."
        ),
        "fix": (
            "Add an exclusion for your audio software and avoid 'scan removable "
            "drives on connection' for your controller. Or pause protection on an "
            "offline performance machine."
        ),
        "url": "",
    },
    {
        "name": "McAfee real-time scanning",
        "type": TYPE_ANTIVIRUS,
        "indicators": {
            "services": ["McAPExe", "mfemms", "McAfeeFramework"],
            "processes": ["mcshield.exe", "mcuicnt.exe"],
        },
        "severity": "info",
        "description": (
            "McAfee real-time scanning adds CPU load and file-system hooks that can "
            "contribute to latency spikes during heavy disk or USB activity."
        ),
        "fix": (
            "Exclude your DJ software folders, or schedule full scans for times you "
            "are not performing."
        ),
        "url": "",
    },
    # -------------------------------------------------------------- peripherals
    {
        "name": "Razer Synapse",
        "type": TYPE_PERIPHERAL,
        "indicators": {
            "services": ["Razer Synapse Service", "RzSDKService"],
            "processes": ["razer synapse service.exe", "razer synapse 3.exe"],
        },
        "severity": "info",
        "description": (
            "Razer Synapse constantly polls USB devices and adds background load. On "
            "crowded USB controllers it can compete for bandwidth with a USB audio "
            "interface on the same root hub."
        ),
        "fix": (
            "Move your audio interface to a USB port on a different root hub from "
            "your Razer gear, and quit Synapse before a set if you see dropouts."
        ),
        "url": "",
    },
    {
        "name": "Corsair iCUE",
        "type": TYPE_PERIPHERAL,
        "indicators": {
            "services": ["CorsairService", "iCUEDevicePluginHost"],
            "processes": ["icue.exe", "corsair.service.exe"],
        },
        "severity": "info",
        "description": (
            "iCUE polls a lot of USB/HID devices for RGB and fan control. Heavy USB "
            "polling on a shared controller can starve a USB audio device of "
            "bandwidth and cause clicks."
        ),
        "fix": (
            "Keep your audio interface on its own USB controller/root hub, and lower "
            "iCUE's polling or close it during performances."
        ),
        "url": "",
    },
    {
        "name": "Logitech G HUB",
        "type": TYPE_PERIPHERAL,
        "indicators": {
            "services": ["LGHUBUpdaterService"],
            "processes": ["lghub.exe", "lghub_agent.exe", "lghub_updater.exe"],
        },
        "severity": "info",
        "description": (
            "G HUB runs several background agents and polls USB devices. It rarely "
            "breaks audio outright but adds to USB and CPU contention on busy hubs."
        ),
        "fix": (
            "Separate audio gear onto its own root hub; close G HUB if you "
            "experience dropouts during sets."
        ),
        "url": "",
    },
    {
        "name": "ASUS Armoury Crate",
        "type": TYPE_PERIPHERAL,
        "indicators": {
            "services": ["ArmouryCrateService", "AsusCertService", "AsSysCtrlService"],
            "processes": ["armourycrate.service.exe", "armourycrate.exe"],
        },
        "severity": "warning",
        "description": (
            "Armoury Crate bundles device polling, performance 'modes', and update "
            "agents that change power/performance behaviour and add background load — "
            "all of which can affect audio stability."
        ),
        "fix": (
            "Set a steady performance mode, disable Armoury Crate auto-start, or "
            "uninstall it with the ASUS Armoury Crate Uninstall Tool."
        ),
        "url": "",
    },
    {
        "name": "MSI Center / Dragon Center",
        "type": TYPE_PERIPHERAL,
        "indicators": {
            "services": ["MSI_Center_Service", "Dragon Center", "MSI_Foundation_Service"],
            "processes": ["msi center.exe", "dragon center.exe"],
        },
        "severity": "warning",
        "description": (
            "MSI Center's 'User Scenario' performance switching changes CPU power "
            "states on the fly, which can introduce latency spikes and audio glitches "
            "while it ramps clocks up and down."
        ),
        "fix": (
            "Pick a fixed performance profile (e.g. 'Extreme Performance') instead of "
            "auto-switching, or close MSI Center while performing."
        ),
        "url": "",
    },
    {
        "name": "SteelSeries GG / Engine",
        "type": TYPE_PERIPHERAL,
        "indicators": {
            "services": ["SteelSeriesGGClient", "SSEngineService"],
            "processes": ["steelseriesgg.exe", "steelseriesengine3.exe", "ssengine.exe"],
        },
        "severity": "info",
        "description": (
            "SteelSeries GG runs background audio (Sonar) and device polling. Its "
            "Sonar virtual audio devices can insert themselves into your audio routing "
            "and grab default-device status from your USB interface."
        ),
        "fix": (
            "If Sonar virtual devices appear as your default, set your real USB "
            "interface as default in Sound settings, or disable Sonar / close "
            "SteelSeries GG during sets."
        ),
        "url": "",
    },
    {
        "name": "iLok / PACE License Services",
        "type": TYPE_OEM_AUDIO,
        "indicators": {
            "services": ["PACE License Services", "PaceLicenseDServices"],
            "processes": ["pacelicenseservices.exe", "ilok license manager.exe"],
        },
        "severity": "info",
        "description": (
            "PACE/iLok protects many plugins and DAWs. It's normal to have it, but a "
            "stale or misbehaving iLok service is a well-known cause of DJ/DAW software "
            "hanging on launch or while scanning audio devices."
        ),
        "fix": (
            "If your software hangs at startup, update iLok License Manager to the "
            "latest version and make sure your iLok dongle/cloud session is active. "
            "Don't disable it if your plugins need it."
        ),
        "url": "https://www.ilok.com/",
    },
    # --------------------------------------------------------------- gaming/GPU
    {
        "name": "NVIDIA GeForce Experience",
        "type": TYPE_GAMING,
        "indicators": {
            "services": ["NvContainerLocalSystem", "NVDisplay.ContainerLocalSystem"],
            "processes": ["nvcontainer.exe", "nvidia geforce experience.exe", "nvsphelper64.exe"],
        },
        "severity": "info",
        "description": (
            "GeForce Experience's in-game overlay and ShadowPlay capture hook audio "
            "and can claim audio endpoints, occasionally causing device contention or "
            "added DPC latency from the GPU driver."
        ),
        "fix": (
            "Disable the in-game overlay / instant replay in GeForce Experience. The "
            "GPU driver itself is fine — it's the overlay that grabs audio."
        ),
        "url": "",
    },
    {
        "name": "AMD Radeon Software (overlay)",
        "type": TYPE_GAMING,
        "indicators": {
            "services": ["AMD External Events Utility", "AMD Crash Defender"],
            "processes": ["radeonsoftware.exe", "amdrsserv.exe", "amddvr.exe"],
        },
        "severity": "info",
        "description": (
            "Radeon Software's overlay and ReLive recording hook audio capture and "
            "can claim endpoints, similar to GeForce Experience."
        ),
        "fix": "Disable the Radeon overlay and ReLive instant replay.",
        "url": "",
    },
    {
        "name": "NVIDIA Broadcast / RTX Voice",
        "type": TYPE_OEM_AUDIO,
        "indicators": {
            "services": [],
            "processes": ["nvidia broadcast.exe", "nvidia rtx voice.exe", "nvidia broadcast ui.exe"],
        },
        "severity": "warning",
        "description": (
            "NVIDIA Broadcast inserts virtual microphone/speaker devices that process "
            "audio through the GPU. These virtual devices can become your default "
            "audio device and route your mix through GPU noise-removal you didn't want."
        ),
        "fix": (
            "Make sure your real USB interface (not 'NVIDIA Broadcast') is the default "
            "playback/recording device in Sound settings, or quit NVIDIA Broadcast "
            "before performing."
        ),
        "url": "",
    },
    # ------------------------------------------------------------ windows feature
    {
        "name": "Xbox Game Bar / Game DVR",
        "type": TYPE_WINDOWS,
        "indicators": {
            "services": ["BcastDVRUserService", "XblGameSave", "XboxGipSvc"],
            "processes": ["gamebar.exe", "gamebarft.exe", "xboxgamebar.exe"],
        },
        "severity": "warning",
        "description": (
            "Xbox Game Bar / Game DVR background recording can claim audio devices "
            "and add capture overhead, leading to stutters or your interface being "
            "grabbed unexpectedly."
        ),
        "fix": (
            "Settings -> Gaming -> Xbox Game Bar: turn it Off; and Captures: turn off "
            "'Record what happened'. Or set 'Game Mode' off if it interferes."
        ),
        "url": "",
    },
    # ------------------------------------------------------------------ network
    {
        "name": "Killer Network Service",
        "type": TYPE_NETWORK,
        "indicators": {
            "services": ["Killer Network Service", "KillerNetworkService", "KAPS"],
            "processes": ["killernetworkservice.exe", "killeranalyticsservice.exe"],
        },
        "severity": "warning",
        "description": (
            "Killer networking drivers/services are a frequent source of high DPC "
            "latency on Windows, which manifests as audio crackle and dropouts even "
            "when you're not using the network heavily."
        ),
        "fix": (
            "Uninstall the Killer Control Center / suite and use the plain Intel/"
            "Realtek/Atheros network driver instead. Verify with LatencyMon."
        ),
        "url": "https://www.resplendence.com/latencymon",
    },
    {
        "name": "Apple Bonjour Service",
        "type": TYPE_NETWORK,
        "indicators": {
            "services": ["Bonjour Service", "mDNSResponder"],
            "processes": ["mdnsresponder.exe"],
        },
        "severity": "info",
        "description": (
            "Bonjour (installed by iTunes / Adobe / Pioneer rekordbox in some "
            "versions) runs an mDNS responder that adds minor background network "
            "activity. Rarely a real problem, but worth knowing it's there."
        ),
        "fix": (
            "Leave it if you use AirPlay/rekordbox device sync; otherwise it can be "
            "disabled in services.msc with no audio impact."
        ),
        "url": "",
    },
]


def _norm(value: str) -> str:
    return (value or "").strip().lower()


def match_services(running_services: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return conflicts whose service indicators match the running services.

    ``running_services`` is a list of dicts with at least ``name`` (the Windows
    service Name) and optionally ``display_name``, ``state``, ``start_mode``.

    The return value pairs each matched conflict with the concrete service that
    triggered it, so the scanner can show exactly what it found.
    """
    by_name = {_norm(s.get("name", "")): s for s in running_services}
    by_display = {_norm(s.get("display_name", "")): s for s in running_services}

    matches: list[dict[str, Any]] = []
    for conflict in KNOWN_CONFLICTS:
        for svc_name in conflict["indicators"].get("services", []):
            key = _norm(svc_name)
            found = by_name.get(key) or by_display.get(key)
            if found:
                matches.append({"conflict": conflict, "evidence": found})
                break  # one service hit is enough to report the conflict
    return matches


def match_processes(running_processes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return conflicts whose process indicators match the running processes.

    ``running_processes`` is a list of dicts with at least ``name`` (executable
    name like ``foo.exe``).
    """
    running = {_norm(p.get("name", "")) for p in running_processes}
    by_name = {_norm(p.get("name", "")): p for p in running_processes}

    matches: list[dict[str, Any]] = []
    for conflict in KNOWN_CONFLICTS:
        for proc_name in conflict["indicators"].get("processes", []):
            key = _norm(proc_name)
            if key in running:
                matches.append({"conflict": conflict, "evidence": by_name[key]})
                break
    return matches


def conflicts_by_type() -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for conflict in KNOWN_CONFLICTS:
        grouped.setdefault(conflict["type"], []).append(conflict)
    return grouped
