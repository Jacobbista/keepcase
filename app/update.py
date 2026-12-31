"""New versions: found on the program's GitHub page, downloaded and checked here, put in place at the next start.

Only the program's own folder (`app`) is replaced. The launcher does it, because Windows does not let a running
program be moved. A version that needs another Python or ffmpeg has to be downloaded whole.
"""
import hashlib
import json
import re
import shutil
import subprocess
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import media

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LATEST = "https://api.github.com/repos/Jacobbista/keepcase/releases/latest"
FILES = "https://github.com/Jacobbista/keepcase/releases/download/"


def number(version):
    return tuple(int(x) for x in re.findall(r"\d+", version))


def look(version):
    """The newer version there is, or None. `url` is missing when it has to be downloaded whole."""
    try:
        with urllib.request.urlopen(urllib.request.Request(LATEST, headers={"User-Agent": "Keepcase"}), timeout=10) as r:
            last = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:                           # (only pre-releases so far)
            return None
        raise
    if number(last["tag_name"]) <= number(version):
        return None
    found = {"version": last["tag_name"].lstrip("v")}
    try:
        runtime = (HERE / "runtime.txt").read_text().strip()
    except OSError:                                 # (run from the source: there is nothing to replace)
        return found
    for a in last["assets"]:
        digest = a.get("digest") or ""
        if a["name"].endswith(f"-update-{runtime}.zip") and digest.startswith("sha256:") and \
                a["browser_download_url"].startswith(FILES):
            found.update(url=a["browser_download_url"], sha256=digest[7:], size=a["size"])
    return found


def get(found, space, progress):
    """Downloads the new version beside the one in use."""
    part, new, unpacked = Path(space) / "update.zip", ROOT / "app.new", Path(space) / "update"
    seen, done = hashlib.sha256(), 0
    with urllib.request.urlopen(urllib.request.Request(found["url"], headers={"User-Agent": "Keepcase"}), timeout=30) as r, \
            open(part, "wb") as f:
        while piece := r.read(1 << 18):
            f.write(piece)
            seen.update(piece)
            done += len(piece)
            progress(min(1, done / found["size"]))
    if seen.hexdigest() != found["sha256"]:
        raise media.MediaError("update", "checksum")
    shutil.rmtree(unpacked, ignore_errors=True)
    with zipfile.ZipFile(part) as z:
        z.extractall(unpacked)
    if not (unpacked / "app" / "server.py").exists():
        raise media.MediaError("update", "contents")
    # it gets its final name only when it is all there: the launcher takes nothing else
    coming = ROOT / "app.part"
    for old in (coming, new):
        shutil.rmtree(old, ignore_errors=True)
    try:
        shutil.copytree(unpacked / "app", coming)
        coming.rename(new)
    except OSError as e:
        raise media.MediaError("update", str(e))
    part.unlink()
    shutil.rmtree(unpacked, ignore_errors=True)


def restart(pid):
    """Opens the program again once this one, `pid`, has ended."""
    subprocess.Popen([str(ROOT / "Keepcase.exe"), "--after", str(pid)], cwd=ROOT)


def tidy():
    """The version before this one is not needed any more."""
    shutil.rmtree(ROOT / "app.old", ignore_errors=True)
