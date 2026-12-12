"""Open the made-up project in the installed app and save it four ways, through the app's own windows.

    python scenario_windows.py <EasyDiffraction.exe> <project folder> <output folder>

Each step leaves a screenshot and the window's controls in the output folder. Exits 1 when a save
shows an error, naming it.
"""

import sys
import time
from pathlib import Path

from PIL import ImageGrab
from pywinauto import Application, Desktop, keyboard

OUT = Path(".")
STEP = [0]


def snapshot(name, window=None):
    STEP[0] += 1
    stem = OUT / f"{STEP[0]:02d}-{name}"
    ImageGrab.grab(all_screens=True).save(f"{stem}.png")
    lines = []
    for top in Desktop(backend="uia").windows():
        lines.append(f"== window {top.window_text()!r}")
        try:
            for control in top.descendants():
                info = control.element_info
                if info.name or info.automation_id:
                    lines.append(f"{info.control_type}\t{info.name!r}\t{info.automation_id!r}")
        except Exception as error:  # a window can close while it is read
            lines.append(f"(unreadable: {error})")
    Path(f"{stem}.txt").write_text("\n".join(lines), encoding="utf-8")


def find(window, name, timeout=30):
    # A control by its QML object name, the last part of its automation id.
    deadline = time.time() + timeout
    while time.time() < deadline:
        for control in window.descendants():
            if control.element_info.automation_id.endswith(name):
                return control
        time.sleep(1)
    snapshot(f"missing-{name}")
    raise SystemExit(f"no control named {name}")


def visible(window, name):
    return any(c.element_info.automation_id.endswith(name) for c in window.descendants())


def click(window, name, timeout=30):
    control = find(window, name, timeout)
    try:
        control.invoke()
    except Exception:
        control.click_input()
    time.sleep(2)


def dialog(title, timeout=30):
    deadline = time.time() + timeout
    while time.time() < deadline:
        for top in Desktop(backend="uia").windows():
            if top.window_text() == title:
                return top
            for child in top.children():
                if child.window_text() == title:
                    return child
        time.sleep(1)
    snapshot("missing-dialog")
    raise SystemExit(f"no dialog titled {title!r}")


def choose_folder(title, folder):
    # Windows' folder chooser: the path typed into its folder box, then its accept button.
    chooser = dialog(title)
    snapshot("chooser")
    edits = chooser.descendants(control_type="Edit")
    named = [edit for edit in edits if edit.window_text().rstrip(":") in ("Folder", "File name")]
    box = (named or edits)[-1]
    box.set_edit_text(str(folder))
    snapshot("chooser-typed")
    keyboard.send_keys("{ENTER}")
    time.sleep(2)
    chooser = dialog(title)
    snapshot("chooser-entered")
    for button in chooser.descendants(control_type="Button"):
        if button.window_text() in ("Open", "Select Folder", "Save", "Choose"):
            button.click_input()
            break
    time.sleep(3)


def choose_target(title, target):
    # Windows' save chooser: the new place typed as the file name, accepted with Enter.
    chooser = dialog(title)
    snapshot("save-chooser")
    edits = chooser.descendants(control_type="Edit")
    named = [edit for edit in edits if edit.element_info.name.rstrip(":").replace("&", "") == "File name"]
    box = (named or edits)[0]
    box.set_focus()
    keyboard.send_keys("^a{BACKSPACE}")
    keyboard.send_keys(str(target), with_spaces=True)
    snapshot("save-chooser-typed")
    keyboard.send_keys("{ENTER}")
    time.sleep(3)


def save_error(window):
    # The message of the app's "The project was not saved" dialog, or None.
    for control in window.descendants():
        if control.element_info.automation_id.endswith("save.error.message"):
            return control.window_text() or "The project was not saved"
    return None


def dismiss_error(window):
    for control in window.descendants(control_type="Button"):
        if control.window_text() == "OK" and "ErrorDialog" in control.element_info.automation_id:
            control.click_input()
            time.sleep(2)
            return
    keyboard.send_keys("{ESC}")
    time.sleep(2)


def outcome(window, label, results):
    time.sleep(5)
    snapshot(label, window)
    error = save_error(window)
    results.append((label, error))
    print(f"{label}: {'error: ' + error if error else 'saved'}")
    if error:
        dismiss_error(window)


def main():
    global OUT
    exe, project, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    OUT.mkdir(parents=True, exist_ok=True)
    app = Application(backend="uia").start(f'"{exe}"', timeout=60)
    window = None
    deadline = time.time() + 120
    while time.time() < deadline and window is None:
        for candidate in Desktop(backend="uia").windows():
            if "EasyDiffraction" in candidate.window_text():
                window = candidate
        time.sleep(2)
    if window is None:
        snapshot("no-window")
        raise SystemExit("the app's window did not appear")
    time.sleep(10)
    results = []
    try:
        click(window, "home.start")
        click(window, "project.load")
        click(window, "project.load.folder")
        choose_folder("Open an edi project folder", project)
        time.sleep(15)
        snapshot("opened", window)
        window.set_focus()
        keyboard.send_keys("^s")
        outcome(window, "save", results)
        targets = project.parent / "saved"
        targets.mkdir(exist_ok=True)
        for kind in ("folder", "zip", "copy"):
            click(window, "project.saveAs")
            if kind == "copy":
                # "Save a copy" is a box applying to the folder and zip entries.
                click(window, "project.saveAs.copy")
                if not visible(window, "project.saveAs.folder"):
                    click(window, "project.saveAs")
                click(window, "project.saveAs.folder")
            else:
                click(window, f"project.saveAs.{kind}")
            target = targets / ("as.zip" if kind == "zip" else f"as {kind}")
            choose_target(find_title(), target)
            outcome(window, f"save as {kind}", results)
            print(f"  {target} exists: {target.exists()}; in saved: {sorted(p.name for p in targets.iterdir())}")
    finally:
        app.kill()
    failed = [(label, error) for label, error in results if error]
    print("results:", results)
    if failed:
        raise SystemExit(f"saving failed: {failed}")


def find_title():
    # The title of whichever chooser the app opened last.
    for top in Desktop(backend="uia").windows():
        for candidate in [top, *top.children()]:
            title = candidate.window_text()
            if (candidate.element_info.control_type == "Window" and title and "EasyDiffraction" not in title
                    and title != "The project was not saved"):
                return title
    return ""


if __name__ == "__main__":
    main()
