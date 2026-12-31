"""What the program asks of the computer: file windows, disc drives, burning, the app's window."""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import media

HERE, WIN = Path(__file__).resolve().parent, sys.platform == "win32"
KINDS = {"video": ("*.mkv *.mp4 *.m4v *.mov *.avi *.ts *.m2ts *.mts *.mpg *.mpeg *.vob *.wmv *.webm"),
         "image": "*.png *.jpg *.jpeg *.webp *.bmp", "music": "*.mp3 *.m4a *.flac *.wav *.ogg *.aac *.wma",
         "iso": "*.iso"}
KINDS["back"] = KINDS["video"] + " " + KINDS["image"]


def _script(*args, mode=()):
    try:
        return subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", *mode,
                                 "-File", str(HERE / "burn.ps1"), *args], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                errors="replace")
    except OSError as e:
        raise media.MediaError("powershell", str(e))


_asking = None


def choose(kind, title, save=None, many=False):
    """Ask for files in the system's own window: a list, or the path to `save` to; None when it is closed."""
    global _asking
    kinds = KINDS[kind]
    if WIN:
        if _asking and _asking.poll() is None:      # asked again: the window left open is replaced
            old, _asking = _asking, None
            old.kill()
        _asking = p = subprocess.Popen(
            [str(Path(sys.executable).with_name("python.exe")), "-X", "utf8", str(HERE / "pick.py"), "save" if save else "many" if many else "open",
             title, kinds, *([save] if save else [])], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        out = p.communicate()[0].strip()
        if p is not _asking:
            return None
        found = [os.path.normpath(x[5:]) for x in out.splitlines() if x.startswith("PATH ")]
        if found:
            return found[0] if save else found
        if out != "NONE":
            raise media.MediaError("window", out[-400:] or f"exit {p.returncode}")
        return None
    out = subprocess.run(["zenity", "--file-selection", f"--title={title}",
                          *(["--save", f"--filename={save}"] if save else [f"--file-filter={kinds}"]),
                          *(["--multiple", "--separator=\n"] if many else [])], capture_output=True, text=True).stdout.strip()
    return (out if save else out.splitlines()) if out else None


def _answer(p, seconds):
    """What a script printed; it is stopped if it takes too long."""
    try:
        return p.communicate(timeout=seconds)[0]
    except subprocess.TimeoutExpired:
        p.kill()
        raise media.MediaError("powershell", f"no answer in {seconds} s")


def find(name, size, changed, folders):
    """Where a file dropped on the window is: a browser tells its name, size and date, not its folder.
    Looks where people keep films and in the folders open in Explorer. None when it is elsewhere."""
    def same_file(p):
        try:
            st = p.stat()
            return st.st_size == size and abs(st.st_mtime - changed) < 2.5
        except OSError:
            return False

    def look(places, depth):
        for top in places:
            for at, inside, files in os.walk(top):
                if name in files and same_file(Path(at) / name):
                    return str(Path(at) / name)
                deep = len(Path(at).parts) - len(Path(top).parts)
                inside[:] = [] if deep >= depth or time.monotonic() > end else [d for d in inside if d[0] not in ".$"]
    end = time.monotonic() + 3
    home = Path.home()
    places = [Path(f) for f in folders] + [home / d for d in ("Downloads", "Videos", "Desktop", "Movies", "OneDrive/Desktop")]
    found = look(places, 3)
    if not found and WIN:
        try:
            out = _answer(_script("-Do", "folders"), 8)
            end = time.monotonic() + 3
            found = look([x[7:].strip() for x in out.splitlines() if x.startswith("FOLDER ")], 1)
        except media.MediaError as e:
            print("folders:", e)
    return found


def drives():
    """The computer's disc drives and what is in them."""
    if not WIN:
        return []
    out = _answer(_script("-Do", "list"), 60)
    found = [json.loads(x[6:]) for x in out.splitlines() if x.startswith("DRIVE ")]
    if not found:
        print("drives:", out)
    return found


def burn(iso, drive, progress):
    """Write the image. There is no way back once it started, so it cannot be cancelled."""
    p, end = _script("-Do", "burn", "-Drive", drive, "-Iso", str(iso), mode=("-MTA",)), None
    for line in p.stdout:
        word, _, rest = line.strip().partition(" ")
        if word == "PROGRESS":
            done, whole = rest.split()
            progress(int(done) / int(whole))
        elif word in ("DONE", "ERROR"):
            end = (word, rest)
        elif word:
            print("burn:", line.strip())
    p.wait()
    if not end or end[0] != "DONE":
        code, _, detail = (end[1] if end else "burn no answer").partition(" ")
        raise media.MediaError(code, detail)


# After the last file there is only a spare copy of the disc's index (one sector), and Windows may stop before it.
TAIL = 64 * 2048


def _control(d, code):
    if WIN:
        import ctypes
        import msvcrt
        from ctypes import wintypes
        call = ctypes.WinDLL("kernel32").DeviceIoControl
        call.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                         ctypes.c_void_p, ctypes.c_void_p]
        return bool(call(msvcrt.get_osfhandle(d.fileno()), code, None, 0, None, 0, ctypes.byref(wintypes.DWORD()), None))


def _forget_old(device):
    """Windows looks at the disc anew, instead of remembering what was on it before the burning."""
    if WIN:
        with open(device, "rb", buffering=0) as d:
            _control(d, 0x00090020)                 # FSCTL_DISMOUNT_VOLUME


def _to_the_end(d):
    """Reading may go past the end of the file system, up to the end of what the drive can read."""
    _control(d, 0x00090083)                         # FSCTL_ALLOW_EXTENDED_DASD_IO


def same(iso, drive, progress, wait=90):
    """Read the disc again and compare it with the image. True, False, or None when it cannot be read."""
    device, step, end = rf"\\.\{drive}:" if WIN else drive, 2048 * 512, time.monotonic() + wait
    whole = os.path.getsize(iso)
    while True:                                     # the drive needs a while to look at the new disc
        try:
            _forget_old(device)
            with open(device, "rb", buffering=0) as d, open(iso, "rb") as f:
                _to_the_end(d)
                done = 0
                while done < whole:
                    want, got = f.read(step), b""
                    while len(got) < len(want):
                        part = d.read(len(want) - len(got))
                        if not part and got != want[:len(got)] and done:
                            return False
                        if not part and whole - done - len(got) <= TAIL and got == want[:len(got)]:
                            print("check: all the same, last", whole - done - len(got), "bytes not shown by the drive")
                            progress(1)
                            return True
                        if not part:
                            raise OSError(f"the disc ends too early, at {done + len(got)} of {whole}")
                        got += part
                    if got != want:
                        if done == 0 and time.monotonic() < end:
                            raise OSError("still the old disc")
                        return False
                    done += len(want)
                    progress(done / whole)
                return True
        except OSError as e:
            print("check:", e)
            if time.monotonic() > end:
                return None
            time.sleep(4)


def stay_awake(on):
    """Windows must not go to sleep while a disc is being made."""
    if WIN:
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (0x00000001 if on else 0))


def show(path):
    """Opens the folder of a file, with the file selected."""
    if WIN and os.name == "nt":
        subprocess.Popen(f'explorer.exe /select,"{path}"')
    else:
        subprocess.Popen(["xdg-open", str(Path(path).parent)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def data_folder(name):
    base = os.environ.get("LOCALAPPDATA") if WIN else os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")
    return Path(base) / name


def open_window(url, folder):
    """The interface in a window of its own (Edge is part of Windows), else in the browser."""
    names = [Path(os.environ.get(v, "C:/")) / "Microsoft/Edge/Application/msedge.exe"
             for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")] + [
        Path(os.environ.get(v, "C:/")) / "Google/Chrome/Application/chrome.exe"
        for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")] if WIN else \
        [Path(x) for x in map(shutil.which, ("google-chrome", "chromium", "microsoft-edge")) if x]
    for exe in names:
        if exe.exists():
            return subprocess.Popen([str(exe), f"--app={url}", f"--user-data-dir={folder / 'window'}", "--no-first-run",
                              "--no-default-browser-check", "--disk-cache-size=20000000", "--disable-component-update", "--disable-background-mode", "--autoplay-policy=no-user-gesture-required",
                              "--window-size=1320,900"])
    import webbrowser
    threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
