"""What every test needs: the program's modules, and a folder of its own instead of the person's."""
import os
import sys
import tempfile
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"
_folder = tempfile.TemporaryDirectory(prefix="keepcase-test-", ignore_cleanup_errors=True)
FOLDER = Path(_folder.name)

# the program looks here for its data folder: saved projects of who runs the tests are never touched
os.environ["XDG_CACHE_HOME"] = os.environ["LOCALAPPDATA"] = str(FOLDER)
sys.path.insert(0, str(APP))
import server                                       # noqa: E402

DISC = {"letter": "E", "name": "Burner", "media": 0x13, "blank": False, "ok": True, "bluray": True, "speed": 8990,
        "total": 11826176, "free": 11826176, "label": "OLD", "held": 3400000000}


def film(**more):
    """What is known of a film, without a file."""
    return {"path": "film.mkv", "seconds": 7200.0, "width": 1920, "height": 1080, "fps": "film", "index": 0, "hdr": False,
            "bps": 12_000_000, "interlaced": False, "subs": [], "chapters": [],
            "audios": [{"n": 0, "stream": 1, "lang": "eng", "codec": "ac3", "ch": 6, "rate": 48000, "name": "", "use": None, "said": ""}],
            **more}


def choices(film_id, **more):
    """What the interface sends for a film with nothing special chosen."""
    return {"film": film_id, "audios": [0], "subs": [], "names": {}, "extras": [], "room": 0, "lang": "en", "tpl": 0, "font": "",
            "animation": "none", "title": "A film", "logo": None, "col": 0, "color": None, "test": False,
            "pages": {"chapters": True, "setup": True, "extra": True}, "bg": {"kind": "still", "t": 2},
            "music": {"kind": "", "effect": "none", "fade": False}, **more}
