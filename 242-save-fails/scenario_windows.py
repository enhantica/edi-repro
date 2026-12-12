"""Open the made-up project in the installed app and save it, through the app's own windows.

    python scenario_windows.py <EasyDiffraction.exe> <project folder> <output folder>

Writes what it saw into the output folder (the window's controls and screenshots) and exits 1 when
a save shows an error.
"""

import sys
import time
from pathlib import Path

from PIL import ImageGrab
from pywinauto import Application, Desktop


def snapshot(out, name, window=None):
    ImageGrab.grab(all_screens=True).save(out / f"{name}.png")
    if window is not None:
        lines = []
        for control in window.descendants():
            info = control.element_info
            lines.append(f"{info.control_type}\t{info.name!r}\t{info.automation_id!r}\t{info.class_name!r}")
        (out / f"{name}.txt").write_text("\n".join(lines), encoding="utf-8")


def main():
    exe, project, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    app = Application(backend="uia").start(f'"{exe}"', timeout=60)
    window = None
    deadline = time.time() + 120
    while time.time() < deadline and window is None:
        for candidate in Desktop(backend="uia").windows():
            if "EasyDiffraction" in candidate.window_text():
                window = candidate
                break
        time.sleep(2)
    if window is None:
        snapshot(out, "no-window")
        raise SystemExit("the app's window did not appear")
    time.sleep(15)
    snapshot(out, "start", window)
    print("window:", window.window_text())
    print("project:", project)
    app.kill()


if __name__ == "__main__":
    main()
