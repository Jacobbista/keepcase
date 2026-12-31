"""The program with a pretend burner: python tests/pretend.py [film=... extra=a|b iso=... folder=... drives=file] [update=0.7]

`iso` is where an image is saved, `iso-open` the one that is chosen later.
A file that is not given is asked for in the system's window (never with --no-window). `update` pretends that a newer
version is out: it "downloads" it and opens the program again as that version.

The "disc" is a file beside the image, so the check really compares.
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import server                                       # noqa: E402
from server import windows                          # noqa: E402

GIVEN = dict(x.split("=", 1) for x in sys.argv[1:] if "=" in x)
DISC = Path(GIVEN.get("disc", "/tmp/pretend-disc"))


ask = windows.choose


def choose(kind, title, save=None, many=False):
    asked = kind
    if kind == "video":
        kind = "film" if "film" in title.lower() else "extra"
    given = GIVEN.get(kind if save else kind + "-open") or GIVEN.get(kind)
    if not given and "--no-window" not in sys.argv:
        windows.WIN = False
        try:
            return ask(asked, title, save, many)
        finally:
            windows.WIN = True
    return given if save or not given else given.split("|") if many else [given]


def burn(iso, drive, progress):
    for n in range(20):
        time.sleep(0.1)
        progress(n / 20)
    shutil.copy(iso, DISC)
    with open(DISC, "r+b") as f:                     # Windows does not show the last sector
        f.truncate(DISC.stat().st_size - 2048)


real = windows.same
windows.choose, windows.burn = choose, burn


def same(iso, drive, progress):
    windows.WIN = False                             # (a plain file, not a Windows drive)
    try:
        return real(iso, str(DISC), progress, 5)
    finally:
        windows.WIN = True


windows.same = same
windows.WIN = True
ONE = {"letter": "E", "name": "ASUS SBW-06D5H-U", "media": 0x13, "blank": False, "ok": True, "bluray": True,
       "speed": 8990, "total": 11826176, "free": 11826176, "label": "VACANZE", "held": 3400000000}
# drives=file: what is connected, read again at every look (a list as JSON)
windows.drives = lambda: json.loads(Path(GIVEN["drives"]).read_text()) if "drives" in GIVEN else [ONE]
windows.stay_awake = lambda on: None
GIVEN.setdefault("api", "http://127.0.0.1:9")       # a pretend GitHub page, or none
server.update.LATEST, server.update.FILES = GIVEN["api"] + "/latest", GIVEN["api"]
server.FOLDER = Path(GIVEN.get("folder", "/tmp/keepcase-try"))
server.VERSION = GIVEN.get("version", server.VERSION)
if "update" in GIVEN:
    def get(found, space, progress):
        for n in range(1, 41):
            time.sleep(0.15)
            progress(n / 40)

    def restart(pid):
        args = [x for x in sys.argv if not x.startswith("update=")]
        # The new one starts when this one has ended (its end closes the pipe): both use the same work folder.
        wait = "import os, sys; sys.stdin.read(); os.execv(sys.executable, [sys.executable, *sys.argv[1:]])"
        GIVEN["next"] = subprocess.Popen([sys.executable, "-c", wait, *args, f"version={GIVEN['update']}"],
                                         stdin=subprocess.PIPE)

    server.update.look = lambda version: {"version": GIVEN["update"], "url": "pretend"}
    server.update.get, server.update.restart = get, restart
server.WORK = server.FOLDER / "work"
server.FOLDER.parent.mkdir(parents=True, exist_ok=True)
sys.stdout = sys.stderr
server.main()
