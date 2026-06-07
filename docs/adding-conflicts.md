# Adding to the knowledge base

DJ Doctor ships with two community-extensible databases. Adding to them is the
single most valuable contribution you can make — and it's just editing a Python
list.

---

## Adding a conflict

A "conflict" is software known to interfere with USB audio: optimizers, OEM
audio suites, gaming boosters, antivirus, peripheral software, etc.

Edit **`src/dj_doctor/knowledge/known_conflicts.py`** and append an entry to the
`KNOWN_CONFLICTS` list:

```python
{
    "name": "Example Optimizer",
    "type": TYPE_OPTIMIZER,          # see the TYPE_* constants at the top of the file
    "indicators": {
        "services": ["ExampleOptSvc"],      # Windows *service names* (not display names)
        "processes": ["exampleopt.exe"],    # executable names, lowercase, with .exe
        "registry_keys": [r"HKLM\SOFTWARE\ExampleOpt"],  # optional
    },
    "severity": "critical",          # "critical" | "warning" | "info"
    "description": (
        "One or two plain-English sentences: what it does and why it breaks "
        "USB audio. Write it for a DJ, not an engineer."
    ),
    "fix": (
        "Exact steps and/or a command the user can run themselves. Mention if it "
        "needs an Administrator terminal."
    ),
    "url": "",                        # optional reference link
},
```

### How matching works

- **Service names** are matched case-insensitively against the Windows service
  `Name` *and* `DisplayName`. To find a service's real name: open
  `services.msc`, double-click the service, and read "Service name" (not the
  display name at the top).
- **Process names** are matched case-insensitively against the running
  executable name. Find it in Task Manager → Details tab → the "Name" column.
- Reporting a conflict only requires **one** indicator to match. List a few for
  robustness (different versions use different service/process names).

### Choosing a severity

| Severity   | Use when…                                                            |
|------------|----------------------------------------------------------------------|
| `critical` | It actively breaks device **detection or connection**.               |
| `warning`  | It causes **dropouts, latency, or contention**, but the device works.|
| `info`     | Usually fine, but worth knowing it's near your audio path.           |

> A conflict that is *installed but its service is stopped* is automatically
> downgraded to INFO at scan time — you don't need to handle that yourself.

### Tips for a good entry

- Keep `description` to ~1–2 sentences in plain English.
- Make `fix` genuinely actionable — a command beats "disable it somehow".
- Prefer the chipset/vendor's own remedy over "uninstall everything".

---

## Adding a device

A "device" is a USB controller/interface DJ Doctor can recognise and annotate
with model-specific notes.

Edit **`src/dj_doctor/knowledge/known_devices.py`** and append to `KNOWN_DEVICES`:

```python
{
    "name": "Brand Model X",
    "brand": "Brand",
    "vid_pid": ["VID_1234&PID_5678"],     # see below for how to find this
    "driver_type": DRIVER_GENERIC,        # DRIVER_GENERIC or DRIVER_MANUFACTURER
    "notes": "Does it need a driver? Any port/power gotchas? Keep it short.",
    "common_issues": ["USB selective suspend", "Missing ASIO driver"],
},
```

### Finding your device's VID/PID (the reliable way)

1. Plug in the device.
2. Open **Device Manager**.
3. Find your device (often under "Sound, video and game controllers" or
   "Audio inputs and outputs", sometimes "Universal Serial Bus controllers").
4. Right-click → **Properties** → **Details** tab.
5. In the Property dropdown choose **Hardware Ids**.
6. You'll see something like `USB\VID_2B73&PID_0031&...`. The `VID_xxxx&PID_xxxx`
   part is what goes in `vid_pid`.

> If you can't get the exact PID, you can still add the device — DJ Doctor will
> fall back to matching by **name**. But a verified VID/PID is best, and it lets
> `dj-doctor check-device 2B73:0031` work.

### `driver_type`

- `DRIVER_GENERIC` — the device is **class-compliant** and uses the built-in
  Windows USB Audio driver. No separate install needed (e.g. many entry-level
  Pioneer controllers).
- `DRIVER_MANUFACTURER` — the device performs best (or only) with the vendor's
  own driver/ASIO package installed.

---

## Test your addition

```powershell
pytest
```

The knowledge-base tests check that every entry is well-formed (required fields,
lowercase `.exe` process names, real descriptions/fixes). If they fail, the
error message tells you exactly which field is off.

Then open a pull request — thank you! 🙏
