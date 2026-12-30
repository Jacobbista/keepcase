"""Makes the Windows program, on any system: python3 app/build.py

Result: dist/Keepcase-<version>-windows.zip. Nothing has to be installed first: what is needed is
downloaded once into app/.cache and compared with the checksums below.
"""
import hashlib
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

APP = Path(__file__).resolve().parent
VERSION = re.search(r'VERSION = "Keepcase", "([\d.]+)"', (APP / "server.py").read_text(encoding="utf-8"))[1]
CACHE, DIST = APP / ".cache", APP.parent / "dist"
PYTHON = ("https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip", "py.zip", "9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38")
FFMPEG = ("https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip", "ff.zip", "b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd")
WHEELS = {"bdmvkit==1.0.0": "e79120d502eb1668e337302275dcf6cf611c8d2215d064a84832f287596aa9b3", "udfkit==1.0.0": "78a4165bfbd8ac0a7805093fa88a5a53139860d01be7f290b8f840b37b89edc9", "pillow==13.0.0": "9dda0788a9932776a75d8bcc020076edc308ce2508b51f6739a45e3158b3fc42"}
ZIG = "ziglang==0.17.1"
OURS = ["server.py", "update.py", "windows.py", "pick.py", "author.py", "menus.py", "media.py", "burn.ps1"]


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(url, name, want):
    path = CACHE / name
    if not path.exists():
        print("downloading", url)
        part = path.with_suffix(".part")
        with urllib.request.urlopen(url) as r, open(part, "wb") as f:
            shutil.copyfileobj(r, f)
        part.rename(path)
    if digest(path) != want:
        sys.exit(f"{path} is not the expected file (its checksum differs): delete it and try again")
    return path


def pip(*args):
    subprocess.run([sys.executable, "-m", "pip", "-q", "--disable-pip-version-check", *map(str, args)], check=True)


def wheels():
    out = []
    for need, want in WHEELS.items():
        name = need.split("==")[0]
        found = [p for p in (CACHE / "wheels").glob(f"{name}-*.whl") if digest(p) == want]
        if not found:
            pip("download", "--no-deps", "--only-binary=:all:", "--platform", "win_amd64", "--python-version", "3.13",
                "-d", CACHE / "wheels", need)
            found = [p for p in (CACHE / "wheels").glob(f"{name}-*.whl") if digest(p) == want]
        if not found:
            sys.exit(f"{need}: the downloaded package is not the expected one")
        out.append(found[0])
    return out


def launcher(out):
    zig = CACHE / "zig"
    if not (zig / "ziglang").exists():
        pip("install", "--target", zig, ZIG)
    exe = next(p for p in (zig / "ziglang").glob("zig*") if p.is_file() and p.stem == "zig")
    subprocess.run([exe, "cc", "-target", "x86_64-windows-gnu", "-municode", "-Wl,--subsystem,windows", "-Os", "-s",
                    APP / "launcher.c", APP / "assets" / "icon.rc", "-o", out], check=True, cwd=CACHE)
    for extra in out.parent.glob("*.pdb"):
        extra.unlink()


def main():
    CACHE.mkdir(exist_ok=True)
    DIST.mkdir(exist_ok=True)
    root = CACHE / "Keepcase"
    shutil.rmtree(root, ignore_errors=True)
    (root / "app" / "lib").mkdir(parents=True)
    for name in OURS:
        shutil.copy(APP / name, root / "app")
    shutil.copytree(APP / "ui", root / "app" / "ui")
    shutil.copytree(APP / "assets", root / "app" / "assets", ignore=shutil.ignore_patterns("icon.*"))
    with zipfile.ZipFile(fetch(*PYTHON)) as z:
        z.extractall(root / "python")
    # what this Python may import: its own library, the program and its libraries
    next((root / "python").glob("python3*._pth")).write_text("python313.zip\n.\n..\\app\n..\\app\\lib\n")
    for wheel in wheels():
        with zipfile.ZipFile(wheel) as z:
            z.extractall(root / "app" / "lib")
    licences = root / "licenses"
    licences.mkdir()
    with zipfile.ZipFile(fetch(*FFMPEG)) as z:
        (root / "ffmpeg").mkdir()
        for name in z.namelist():
            short = name.split("/")[-1]
            if short in ("ffmpeg.exe", "ffprobe.exe"):
                (root / "ffmpeg" / short).write_bytes(z.read(name))
            elif short in ("LICENSE", "README.txt"):
                (licences / f"ffmpeg-{short.removesuffix('.txt')}.txt").write_bytes(z.read(name))
    shutil.copy(root / "python" / "LICENSE.txt", licences / "python.txt")
    shutil.copy(APP / "THIRD-PARTY.txt", licences)
    shutil.copy(APP.parent / "LICENSE", licences / "Keepcase.txt")
    shutil.copy(APP / "README.txt", root)
    # an update carries only the program's own folder: the licences go with it
    shutil.copy(APP / "THIRD-PARTY.txt", root / "app")
    shutil.copy(APP.parent / "LICENSE", root / "app" / "LICENSE.txt")
    launcher(root / "Keepcase.exe")
    # what an update cannot replace: a version that changes it has another name here
    fixed = hashlib.sha256(repr((PYTHON, FFMPEG, ZIG)).encode() + (APP / "launcher.c").read_bytes()).hexdigest()[:8]
    (root / "app" / "runtime.txt").write_text(fixed)
    for old in DIST.glob(f"Keepcase-{VERSION}-*.zip"):
        old.unlink()
    pack(DIST / f"Keepcase-{VERSION}-windows.zip", root, Path("Keepcase"))
    pack(DIST / f"Keepcase-{VERSION}-update-{fixed}.zip", root / "app", Path("app"))


def pack(out, folder, inside):
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in sorted(folder.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                z.write(f, inside / f.relative_to(folder))
    print(f"{out}  {out.stat().st_size / 1e6:.0f} MB  sha256 {digest(out)}")


if __name__ == "__main__":
    main()
