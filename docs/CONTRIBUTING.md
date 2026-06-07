# Contributing to DJ Doctor

Thanks for helping make DJ Doctor better for the whole DJ/producer community! 🎧

DJ Doctor's superpower is its **knowledge base** — the more real-world conflicts
and devices it knows about, the more useful it is. You do **not** need to be a
Python pro to contribute. Adding a known conflict or a known device is just
adding a dictionary entry to a list.

## Ways to contribute

1. **Add a known conflict** — software that breaks/interferes with USB audio.
   See [adding-conflicts.md](adding-conflicts.md).
2. **Add a known device** — a controller/interface and its quirks.
   See [adding-conflicts.md](adding-conflicts.md#adding-a-device).
3. **Improve a fix recommendation** — clearer steps, a better command.
4. **Write a new scanner module** — a new category of check.
5. **Report a bug** or share a scan that misdiagnosed something.

## Golden rule: DJ Doctor is read-only

DJ Doctor **never modifies the system**. Every fix is presented as instructions
the user runs themselves. Pull requests that make the tool change services,
registry keys, drivers, or power settings will not be merged. Diagnosis and
recommendation only — that's what keeps the tool trustworthy.

## Dev setup

```powershell
git clone https://github.com/SubchiBeats/dj-doctor.git
cd dj-doctor
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

Run the tool:

```powershell
dj-doctor scan
# or, without installing the console script:
python -m dj_doctor scan
```

Run the tests (they mock all OS calls, so they pass on any platform):

```powershell
pytest
```

Lint:

```powershell
ruff check .
```

## Adding a new scanner module

1. Create `src/dj_doctor/scanner/my_check.py`.
2. Expose `LABEL`, `ICON`, and a `scan() -> CategoryResult` function.
   - Keep the *analysis* in a pure `analyze(data)` function so it's testable.
   - Gather raw data in a separate function that may raise `PlatformError`.
   - In `scan()`, wrap the gather call in `try/except PlatformError` and emit a
     `Severity.SKIPPED` finding on failure (graceful degradation).
3. Register it in `src/dj_doctor/scanner/__init__.py` (`SCANNERS` + `_MODULES`).
4. Add a test in `tests/` that feeds `analyze()` mock data.

## Pull request checklist

- [ ] `pytest` passes
- [ ] `ruff check .` is clean
- [ ] New knowledge-base entries follow the existing structure
- [ ] The tool still only **reads** — no system modifications
- [ ] You added/updated a test if you changed logic

## Code of conduct

Be kind. We're all here because a controller wouldn't connect five minutes
before a set, and we want to spare the next person that panic.
