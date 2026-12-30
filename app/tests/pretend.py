"""The program with a pretend file window and a pretend burner: python tests/pretend.py film=... extra=a|b iso=... drives=file api=http://...

The "disc" is a file beside the image, so the check really compares.
"""
import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import server                                       # noqa: E402
from server import windows                          # noqa: E402

GIVEN = dict(x.split("=", 1) for x in sys.argv[1:] if "=" in x)
DISC = Path(GIVEN.get("disc", "/tmp/pretend-disc"))


def choose(kind, title, save=None, many=False):
    if kind == "video":
        kind = "film" if "film" in title.lower() else "extra"
    given = GIVEN.get(kind)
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
server.FOLDER = Path(GIVEN["folder"])
server.WORK = server.FOLDER / "work"
server.FOLDER.parent.mkdir(parents=True, exist_ok=True)
sys.stdout = sys.stderr
server.main()
