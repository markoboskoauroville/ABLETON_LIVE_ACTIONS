#!/usr/bin/env python3
"""The resting menu-bar mark is drawn in the kit orange #e9853b (Marko, 26.12.2026, v50).
Asks a built app (default: build, else /Applications; or give the .app path) for a pixel of the mark it really draws.
Opens no window, makes no status item. Never run it on a build older than v50: that one ignores the flag and starts the app."""
import pathlib, plistlib, subprocess, sys
NAME = "Ableton Live Assistant (Mantra)"
built = pathlib.Path(__file__).resolve().parent.parent / "build" / (NAME + ".app")
app = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else built if built.exists() else pathlib.Path("/Applications") / (NAME + ".app")
exe = app / "Contents/MacOS/AbletonLiveActions"
if b"--print-bar-colour" not in exe.read_bytes():
    sys.exit(f"FAIL: {app} has no --print-bar-colour (built before v50); not started")
r = subprocess.run([str(exe), "--print-bar-colour"], capture_output=True, text=True, timeout=15)
got = r.stdout.strip()
if r.returncode != 0 or got != "#e9853b":
    sys.exit(f"FAIL: resting menu-bar colour is {got or r.stderr.strip()!r} (exit {r.returncode}), wanted #e9853b")
print("PASS: resting menu-bar colour #e9853b")
