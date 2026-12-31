"""The program: a small server for this computer only, and the window that shows it."""
import base64
import hashlib
import io
import json
import os
import re
import secrets
import shutil
import socketserver
import sys
import threading
import time
import traceback
import webbrowser
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

NAME, VERSION = "Keepcase", "0.6"
LINKS = {"author": "https://www.jacopobennati.com", "code": "https://github.com/Jacobbista/keepcase",
         "github": "https://github.com/Jacobbista",
         "download": "https://github.com/Jacobbista/keepcase/releases/latest"}
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "lib"), str(HERE / ".cache" / "lib")]

import author                                       # noqa: E402
import media                                        # noqa: E402
import menus                                        # noqa: E402
import update                                       # noqa: E402
import windows                                      # noqa: E402

FOLDER = windows.data_folder("Keepcase")
WORK = FOLDER / f"work-{os.getpid()}"
KEY = secrets.token_urlsafe(24)
FILES = {}                                          # id -> what the person chose
PAGES = {}                                          # id -> page of the last "try it"
POOL = ThreadPoolExecutor(3)


class Kept:
    """The last results of something slow."""

    def __init__(self, size):
        self.size, self.items, self.lock = size, OrderedDict(), threading.Lock()

    def get(self, key, make):
        with self.lock:
            if key not in self.items:
                self.items[key] = POOL.submit(make) if make.__name__ == "thumb" else None
            future = self.items[key]
            self.items.move_to_end(key)
            while len(self.items) > self.size:
                self.items.popitem(last=False)
        if future is None:
            value = make()
            with self.lock:
                self.items[key] = value
            return value
        return future.result() if hasattr(future, "result") else future


thumbs, stills = Kept(400), Kept(6)


def thumb_of(info, at, w=420, h=236):
    def thumb():
        try:
            return media.frame(info["path"], min(at, max(0, info["seconds"] - 0.5)), w, h, info)
        except media.MediaError:
            return media.Image.new("RGB", (w, h), (20, 28, 40))
    return thumbs.get((info["path"], round(at, 2), w), thumb)


def picture(im, kind="PNG"):
    out = io.BytesIO()
    im.save(out, kind, **({"compress_level": 1} if kind == "PNG" else {"quality": 85}))
    return f"data:image/{kind.lower()};base64," + base64.b64encode(out.getvalue()).decode()


def scenery(proj):
    """(a picture of the background, its colours)."""
    def make():
        parts = (0.1, 0.5, 0.9) if proj.bg["kind"] == "scene" or proj.bg.get("video") else (0.3,)
        images = list(POOL.map(lambda p: media.still(proj.bg, proj.film, menus.W, menus.H, p), parts))
        back = images[len(images) // 2]
        back.small, back.seen = back.resize((400, 225)), picture(back.resize((1280, 720)), "JPEG")
        return back, menus.palette(images)
    return stills.get(proj.bg_key(), make)


def pages_of(proj, first=False, tpl=None):
    back, look = scenery(proj)

    def thumb(kind, n):
        if kind == "chapter":
            return thumb_of(proj.film, proj.chapters[n] + 3)
        info = proj.extras[n]["info"]
        return thumb_of(info, info["seconds"] * 0.2)
    if not first:                                   # all the small pictures at once, not one by one
        with ThreadPoolExecutor(6) as many:
            list(many.map(lambda x: thumb(*x), [("chapter", i) for i in range(len(proj.chapters))] +
                          [("extra", i) for i in range(len(proj.extras))]))
    menu = proj.menu if tpl is None else {**proj.menu, "tpl": tpl}
    return menus.build(menu, proj.audios, proj.subs, proj.chapters, proj.extras, back, look, thumb, first)


def on_screen(page):
    go = menus.moves(page.buttons)
    return {"id": page.id, "moving": page.moving,
            "buttons": [{"id": b.id, "x": b.x, "y": b.y, "w": b.selected.width, "h": b.selected.height, "label": b.label,
                         "nav": go[b.id], "action": b.action, "audio": b.audio, "sub": b.sub} for b in page.buttons]}


# ---- what the interface can ask --------------------------------------------------------------------

def ask_pick(q):
    """Only the file window; the file is read afterwards (ask_add)."""
    kind = q["kind"]
    paths = windows.choose({"film": "video", "extra": "video"}.get(kind, kind), str(q["title"])[:80], many=kind == "extra")
    return {"all": [offer(p) for p in paths]} if paths else {"none": True}


OFFERED = {}                                        # paths the person gave, by a word only this window knows


def offer(path):
    word = secrets.token_hex(8)
    OFFERED[word] = str(path)
    return word


def ask_add(q):
    return add_file(OFFERED[q["chosen"]], q["kind"])


def ask_sample(_):
    """The short film that comes with the program, to try it with."""
    return add_file(str(HERE / "assets" / "sample.mkv"), "film")


def ask_find(q):
    """A dropped film: used where it is, when it can be found."""
    known = {str(Path(p).parent) for p in OFFERED.values()}
    path = windows.find(Path(str(q["name"])).name, int(q["size"]), float(q["changed"]) / 1000, sorted(known))
    return {"chosen": offer(path)} if path else {"none": True}


def receive(stream, length, name, group):
    """A dropped file that was not found is copied from the browser."""
    name = "".join("_" if c in '<>:"/\\|?*' or ord(c) < 32 else c for c in name).strip(" .") or "file"
    folder = WORK / "dropped" / ("".join(c for c in group if c.isalnum())[:20] or "x")
    folder.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(folder).free < length + 2e9:
        raise media.MediaError("space", f"{(length + 2e9) / 1e9:.0f} GB")
    path, left = folder / name, length
    try:
        with open(path, "wb") as f:
            while left:
                part = stream.read(min(left, 1 << 20))
                if not part:
                    raise media.MediaError("other", "the copy was interrupted")
                f.write(part)
                left -= len(part)
                seen[:] = [time.monotonic(), False]
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return {"chosen": offer(path)}


def tell_tracks(entry):
    entry["out"].update(
        subs=[{k: s.get(k) for k in ("lang", "how", "name", "lines", "end", "state")} for s in entry["subs"]],
        names={lang: {f"{x}{k}": name for x, tracks in (("a", entry["info"]["audios"]), ("s", entry["subs"]))
                      for k, name in enumerate(menus.track_names(tracks, lang))} for lang in menus.TEXT})


def ask_subs(q):
    """The film's subtitles once all their lines have been counted."""
    entry = FILES[q["film"]]
    with JOB.lock:
        if JOB.busy():
            raise media.Cancelled()
    LATEST["subs"].get(q["film"], "", lambda run, _: media.count_lines(run, entry["info"], entry["subs"]))
    tell_tracks(entry)
    return {k: entry["out"][k] for k in ("subs", "names")}


def add_file(path, kind):
    ident = hashlib.sha1((kind + path).encode()).hexdigest()[:12]
    entry = {"path": path, "info": None, "kind": kind}
    out = entry["out"] = {"id": ident, "name": Path(path).name, "stem": Path(path).stem}
    still = Path(path).suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".bmp")
    if kind == "image" or kind == "back" and still:
        try:
            media.Image.open(path).verify()
        except Exception as e:
            raise media.MediaError("not_image", str(e))
    elif kind == "music":
        try:
            entry["length"] = author.bdmvkit.encode.media_seconds(path)
        except Exception as e:
            raise media.MediaError("not_music", str(e))
    else:
        info = entry["info"] = media.probe(path)
        out["info"] = {k: v for k, v in info.items() if k != "path"}
        if kind == "film":
            entry["subs"] = info["subs"] + media.side_subtitles(path, info["seconds"])
            tell_tracks(entry)
            out["scenes"] = media.scenes(info)
    FILES[ident] = entry
    return out


def ask_menu(q):
    """The first page in one style, in the parts that the screen moves on their own."""
    proj = author.Project(q, FILES)
    back, look = scenery(proj)
    tpl = proj.menu["tpl"]
    page = pages_of(proj, True)[0]
    b, k = page.buttons[0], 400 / menus.W
    small = back.small.convert("RGBA")
    small.alpha_composite(page.image.resize((400, 225), reducing_gap=2))
    small.alpha_composite(b.selected.resize([max(1, round(v * k)) for v in b.selected.size]), (round(b.x * k), round(b.y * k)))
    own = proj.menu["color"]

    def screen(im):
        return picture(im.resize((1280, 720), menus.Image.BILINEAR))
    return {"small": picture(small.convert("RGB"), "JPEG"), "still": back.seen,
            "over": [screen(page.layers[0]), picture(page.layers[1]), screen(page.layers[3])],
            "head": [*page.layers[2], *page.layers[1].size], **on_screen(page), "first": picture(b.selected),
            "colours": [menus.hexed(menus.fit(menus.unhex(c), tpl, look)) for c in look["pal"]],
            "own": own and menus.hexed(menus.fit(menus.unhex(own), tpl, look))}


def ask_pages(q):
    proj = author.Project(q, FILES)
    made = pages_of(proj)
    stamp = secrets.token_hex(4)
    PAGES.clear()
    PAGES.update({f"{stamp}-{p.id}": p for p in made})
    return {"stamp": stamp, "pages": [on_screen(p) for p in made], "chapters": proj.chapters}


def ask_plan(q):
    proj = author.Project(q, FILES)
    rates, size = proj.plan()
    return {"bytes": size, "ok": min(rates) > 2_000_000, "chapters": len(proj.chapters),
            "subs": len(proj.subs), "audios": len(proj.audios)}


def ask_back(q):
    """The moving background, small, for the screen."""
    proj = author.Project(q, FILES)
    if proj.bg["kind"] == "still":
        return {"still": True}

    def make(run, out):
        media.background(run, proj.bg, proj.film, out, proj.menu_seconds(0)[0], 960, True)
    return {"video": "/seen/" + LATEST["back"].get(proj.bg_key(), ".mp4", make)[0]}


def ask_sound(q):
    """The menu's music as it will be on the disc."""
    proj = author.Project(q, FILES)
    if not proj.music:
        return {"none": True}
    name, level = LATEST["sound"].get(json.dumps(proj.music, sort_keys=True), ".mp3", proj.make_sound)
    return {"sound": "/seen/" + name, "quiet": bool(level) and level[0] < -48}


def ask_pace(ask):
    q = ask["project"]
    proj = author.Project(q, FILES)
    if JOB.made == made_key(q, proj) and JOB.iso.exists() or ready_disc(ask, q.get("room") or float("inf")):
        return {"seconds": 0}                       # (already converted: only the writing is left)
    with JOB.lock:
        if JOB.busy():
            raise media.Cancelled()
    tried = LATEST["pace"].get(json.dumps([proj.film["path"], proj.test, proj.titles()[0][1], len(proj.extras)]), "",
                               lambda run, _: author.pace(run, proj))[1]
    TRIED[q["film"], proj.test] = tried
    return {"seconds": tried * TIMES.get(f"pace {proj.test}", 1)}


# --- what was being made: it survives a page loaded again and a program closed

def project_file(name, kind=".json"):
    if not re.fullmatch(r"[a-z0-9]{6,20}", str(name)):
        raise media.MediaError("other", "project")
    return FOLDER / "projects" / (name + kind)


def ask_keep(q):
    global CURRENT
    at = project_file(q["id"])
    CURRENT = {"id": q["id"], "state": q["state"], "changed": time.time(),
               "files": {k: {"path": f["path"], "kind": f["kind"]} for k, f in FILES.items() if k in str(q["state"])}}
    keep_disc(q["id"], (load(at) or {}).get("disc"))
    if not at.with_suffix(".jpg").exists() and q["state"]["film"] in FILES:
        POOL.submit(cover, FILES[q["state"]["film"]], at.with_suffix(".jpg"))
    return {}


# --- the disc image saved for a project: where it is, and whether it is still that one

def keep_disc(ident, disc):
    """Writes the open project down, with its disc image."""
    if CURRENT and CURRENT["id"] == ident:
        CURRENT["disc"] = disc
        save(project_file(ident), CURRENT)


def print_of(path):
    """A file's size and three pieces of it: enough to know it again after it was moved."""
    size, found = path.stat().st_size, hashlib.sha1()
    with open(path, "rb") as f:
        for at in (0, size // 2, max(0, size - 2 ** 20)):
            f.seek(at)
            found.update(f.read(2 ** 20))
    return [size, found.hexdigest()]


def disc_of(q):
    """The project's disc image when it is where it was and still what the project says, or None."""
    disc = CURRENT and CURRENT["id"] == q.get("id") and CURRENT.get("disc")
    if not disc:
        return None
    try:
        whole = print_of(Path(disc["path"])) == disc["print"]
    except OSError:
        whole = False
    proj = author.Project({**q["project"], "room": None}, FILES)
    return {**disc, "here": whole, "same": disc["made"] == made_key(q["project"], proj)}


def ask_disc(q):
    """What became of the disc image. `chosen`: the person shows where it is now. `show`: opens its folder."""
    disc = disc_of(q)
    if disc and q.get("chosen"):
        path = Path(OFFERED[q["chosen"]])
        if print_of(path) != disc["print"]:
            raise media.MediaError("not_same")
        keep_disc(q["id"], {k: str(path) if k == "path" else disc[k] for k in ("path", "print", "made", "test")})
        disc = disc_of(q)
    if disc and q.get("show"):
        windows.show(disc["path"])
    if not disc:
        return {"none": True}
    path = Path(disc["path"])
    return {"name": path.name, "folder": str(path.parent), "size": disc["print"][0], "test": disc["test"], "here": disc["here"], "same": disc["same"]}


def ready_disc(q, room):
    """The path of the saved image, when burning it saves the conversion."""
    disc = disc_of(q)
    return Path(disc["path"]) if disc and disc["here"] and disc["same"] and disc["print"][0] <= room else None


def cover(film, to):
    """The picture of a project on the first page."""
    try:
        info = film["info"]
        to.write_bytes(base64.b64decode(picture(thumb_of(info, (film["out"].get("scenes") or [info["seconds"] * 0.2])[0]), "JPEG").split(",")[1]))
    except Exception as e:                          # (a project without a picture is still a project)
        print("no picture:", e)


def ask_kept(q):
    """This run's project, or with `open` a saved one: its files are read again."""
    global CURRENT
    old = load(project_file(q["open"])) if q.get("open") else CURRENT
    if not old:
        if q.get("open"):
            raise media.MediaError("no_project")
        return {"none": True}
    state = old["state"]
    wanted = [state["film"], *(x["id"] for x in state["extras"]), *state["file"].values()]
    found = {}
    for k in dict.fromkeys(wanted):
        f = old["files"].get(k)
        try:
            found[k] = FILES[k]["out"] if k in FILES else add_file(f["path"], f["kind"])
        except (media.MediaError, OSError, TypeError) as e:
            print("not there any more:", f, e)
    if state["film"] not in found:
        raise media.MediaError("moved", (old["files"].get(state["film"]) or {}).get("path", ""))
    CURRENT = old
    return {"id": old["id"], "state": state, "files": found, "lost": len(set(wanted)) - len(found)}


def ask_projects(_):
    """The saved projects, the last one used first."""
    out = []
    for f in (FOLDER / "projects").glob("*.json"):
        p = load(f)
        if p and p.get("state"):
            out.append({"id": f.stem, "title": p["state"].get("title") or "", "changed": p.get("changed") or 0,
                        "burned": p["state"].get("burned"), "picture": f.with_suffix(".jpg").exists()})
    return {"projects": sorted(out, key=lambda p: -p["changed"])}


def ask_forget(q):
    """Takes a project off the list. The person's own files are not touched."""
    for kind in (".json", ".jpg"):
        project_file(q["id"], kind).unlink(missing_ok=True)
    return {}


def ask_leave(_):
    """Back to the first page: no project is open any more."""
    global CURRENT
    CURRENT = None
    return ask_settle({})


def ask_prefs(q):
    if q.get("lang") in menus.TEXT:
        PREFS["lang"] = q["lang"]
        save("prefs.json", PREFS)
    return {**PREFS, "version": VERSION}


def ask_visit(q):
    """Opens one of the program's own links, or one of the notices', in the person's browser."""
    url = q.get("url") or LINKS[q["to"]]
    if url not in LINKS.values() and url not in re.findall(r"https://[^\s,)]+[^\s,).]", (HERE / "THIRD-PARTY.txt").read_text(encoding="utf-8")):
        raise media.MediaError("other", "not a link of this program")
    webbrowser.open(url)
    return {}


NEWS = {"found": None, "at": 0, "ready": False, "again": False}


def ask_update(q):
    """Without anything: is there a newer version? `get` downloads it, `restart` opens it."""
    if q.get("restart"):
        if JOB.busy() or not NEWS["ready"]:
            raise media.MediaError("busy")
        update.restart(os.getpid())
        NEWS["again"] = True
    elif q.get("get"):
        update.get(NEWS["found"], WORK, lambda f: NEWS.update(at=f))
        NEWS["ready"] = True
    elif not q.get("how") and not NEWS["ready"]:
        try:
            NEWS["found"] = update.look(VERSION)
        except (OSError, ValueError, KeyError) as e:
            print("updates:", e)                    # (no internet, or no answer: nothing is wrong here)
            return {"offline": True}
    found = NEWS["found"]
    return {"version": found and found["version"], "whole": bool(found) and "url" not in found, "at": NEWS["at"], "ready": NEWS["ready"]}


def ask_image(q):
    """A disc image to burn as it is: the one given when the program was opened, or one just chosen."""
    if q.get("chosen"):
        path = Path(OFFERED[q["chosen"]])
    elif GIVEN:
        path = Path(GIVEN.pop())
    else:
        return {"none": True}
    size = path.stat().st_size
    with open(path, "rb") as f:                     # a Blu-ray's file system says so in its first sectors
        f.seek(16 * 2048)
        if size % 2048 or b"NSR03" not in f.read(16 * 2048):
            raise media.MediaError("not_disc")
    word = offer(path)
    return {"id": word, "name": path.name, "size": size}


def save(name, what):
    try:
        new = (FOLDER / name).with_suffix(".new")
        new.parent.mkdir(parents=True, exist_ok=True)
        new.write_text(json.dumps(what), encoding="utf-8")
        new.replace(FOLDER / name)
    except OSError as e:
        print("not saved:", name, e)


def load(name):
    try:
        return json.loads((FOLDER / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


CURRENT, PREFS, GIVEN = None, {}, []                # the open project; the language; a disc image to open at the start
# How long things really took here: bytes a second for each drive and kind of disc, and the conversion against its estimate
TIMES, TRIED = {}, {}


def learn(key, value):
    TIMES[key] = value if key not in TIMES else (TIMES[key] + value) / 2
    save("times.json", TIMES)


def speeds(d):
    """(bytes a second written, and read back). "1x" is 2195 sectors a second."""
    top = d["speed"] if d.get("speed", 0) > 500 else 2195 * (2 if d["media"] == 0x13 else 4)
    # (a drive checks a BD-RE while it writes, which takes half of the time)
    return (TIMES.get(f"burn {d['name']} {d['media']}") or top * 2048 * (0.5 if d["media"] == 0x13 else 0.9),
            TIMES.get(f"check {d['name']} {d['media']}") or 2195 * 2048 * 4)


class Latest:
    """Files made for the screen. Only the last one asked for matters: an earlier one still being made is stopped."""

    def __init__(self):
        self.lock, self.work, self.run, self.made = threading.Lock(), threading.Lock(), None, {}

    def get(self, key, kind, make):
        run = media.Runner()
        with self.lock:
            if self.run:
                self.run.cancel()
            self.run = run
        with self.work:
            run.check()
            if key not in self.made:
                (WORK / "seen").mkdir(parents=True, exist_ok=True)
                out = WORK / "seen" / (secrets.token_hex(8) + kind)
                self.made[key] = (out.name, make(run, out))
            return self.made[key]


LATEST = {"subs": Latest(), "pace": Latest(), "back": Latest(), "sound": Latest()}


def made_key(choices, proj):
    """What an image depends on. The room on the disc counts only when it changes the quality."""
    return json.dumps([{k: v for k, v in choices.items() if k != "room"}, proj.plan()[0]], sort_keys=True)


def same_disc(a, b):
    return all(a.get(k) == b.get(k) for k in ("media", "blank", "label", "held", "total"))


class Job:
    """The one long piece of work: make the image, then burn it or save it."""

    def __init__(self):
        self.lock, self.run, self.state = threading.Lock(), None, {"stage": "idle"}
        self.iso, self.made = None, None
        self.conversion, self.slept = 0, False
        self.disc, self.size, self.guess, self.began, self.steps = None, 0, {}, {}, []

    def busy(self):
        return self.state["stage"] not in ("idle", "done", "failed", "cancelled")

    def start(self, q):
        with self.lock:
            if self.busy():
                raise media.MediaError("busy")
            if q.get("image"):
                return self.start_image(q)
            target, drive, found = None, q.get("drive"), None
            if q["mode"] == "iso":
                proj = author.Project({**q["project"], "room": None}, FILES)
                target = windows.choose("iso", str(q["title"])[:80], save=author.label(proj.menu["title"]) + ".iso")
                if not target:
                    return {"none": True}
                target = Path(target if target.lower().endswith(".iso") else target + ".iso")
            else:
                found = next((d for d in ask_drives({})["drives"] if d["letter"] == drive), None)
                proj = author.Project({**q["project"], "room": found and room_of(found)}, FILES)
                check_disc(found, proj.plan()[1])
                if not same_disc(found, q.get("sure") or {}):       # nothing is written on a disc that was not confirmed
                    raise media.MediaError("changed")
                saved = ready_disc(q, room_of(found))
                if saved:                           # converted before, and saved: only the writing is left
                    self.iso, self.made = saved, made_key(q["project"], proj)
            for x in LATEST.values():               # nothing else competes with the conversion
                if x.run:
                    x.run.cancel()
            tried = TRIED.get((q["project"]["film"], proj.test))
            self.expect(found, proj.plan()[1], tried and tried * TIMES.get(f"pace {proj.test}", 1),
                        not target and self.made == made_key(q["project"], proj) and self.iso.exists())
            self.slept = False
            self.run, self.state = media.Runner(), {"stage": next(iter(self.guess)), "at": 0, "mode": q["mode"], "share": self.shares()}
            threading.Thread(target=self.work, args=(proj, q["project"], target, drive, q.get("id")), daemon=True).start()
            return {"job": self.state}

    def start_image(self, q):
        """An image that is already made only has to be written."""
        path, drive = Path(OFFERED[q["image"]["id"]]), q.get("drive")
        found, size = next((d for d in ask_drives({})["drives"] if d["letter"] == drive), None), path.stat().st_size
        check_disc(found, size)
        if not same_disc(found, q.get("sure") or {}):
            raise media.MediaError("changed")
        self.expect(found, size, None, True)
        self.slept, self.run, self.iso, self.made = False, media.Runner(), path, None
        self.state = {"stage": "burn", "at": 0, "mode": "burn", "share": self.shares(), "image": q["image"]}
        threading.Thread(target=self.work, args=(None, None, None, drive), daemon=True).start()
        return {"job": self.state}

    def say(self, stage, at):
        now = time.monotonic()
        if stage not in self.began:
            self.began[stage], self.steps = now, []
        self.steps = [s for s in self.steps if now - s[0] < 90 or s is self.steps[-1]] + [(now, at)]
        self.state = {**self.state, "stage": stage, "at": round(at, 4)}

    def expect(self, disc, size, conversion, ready=False):
        """Seconds each stage should take, from what was measured."""
        self.disc, self.size, self.began, self.steps = disc, size, {}, []
        write, read = speeds(disc) if disc else (1, 1)
        menus_, image = TIMES.get("menus", 45), size / TIMES.get("image", 150e6)
        self.guess = {"prepare": 4, "video": conversion and max(5, conversion - menus_ - image), "menus": menus_, "image": image}
        if disc:
            self.guess.update(burn=size / write + 45, check=size / read + 15)
            if ready:
                self.guess = {k: self.guess[k] for k in ("burn", "check")}

    def shares(self):
        """How much of the expected time each stage takes, for the drawing of the disc. None is too thin to be seen."""
        times = {k: v or 6 * self.guess["menus"] for k, v in self.guess.items()}
        parts = {k: max(0.03, v / sum(times.values())) for k, v in times.items()}
        return {k: round(v / sum(parts.values()), 4) for k, v in parts.items()}

    def left(self):
        """Seconds until the end of the whole work: this stage at the pace of its last minute and a half, the others as expected."""
        stage, at, steps = self.state["stage"], self.state.get("at", 0), self.steps
        if stage not in self.guess or not steps:
            return None
        guess, spent = self.guess[stage], time.monotonic() - self.began[stage]
        gone, done = steps[-1][0] - steps[0][0], steps[-1][1] - steps[0][1]
        if gone > 8 and done > 0.004:
            here = (1 - at) * gone / done
            if guess:                               # (the expected time counts less and less)
                k = min(1, at * 4 + spent / 240)
                here = here * k + max(0, min(guess * (1 - at), guess - spent)) * (1 - k)
        elif guess:
            here = max(min(guess * (1 - at), guess - spent), 5)
        else:
            return None
        later = list(self.guess)[list(self.guess).index(stage) + 1:]
        return round(here + sum(self.guess[k] or 0 for k in later))

    def took(self, stage):
        return max(1, time.monotonic() - self.began.get(stage, time.monotonic()))

    def work(self, proj, choices, target, drive, ident=None):
        windows.stay_awake(True)
        try:
            key = proj and made_key(choices, proj)
            if proj and (target or self.made != key or not self.iso or not self.iso.exists()):
                space = WORK / "job"
                shutil.rmtree(space, ignore_errors=True)
                space.mkdir(parents=True)
                # (a file saved for the person has its name only once it is whole)
                iso = target.with_name(target.name + ".part") if target else space / "disc.iso"
                self.made, self.conversion = None, time.monotonic()
                author.build(self.run, proj, pages_of(proj), iso, space, self.say)
                self.measure(proj, choices, self.conversion, iso)
                if target:
                    iso.replace(target)
                    shutil.rmtree(space, ignore_errors=True)
                else:
                    self.iso, self.made = iso, key
            if target:
                keep_disc(ident, {"path": str(target), "print": print_of(target), "made": key, "test": proj.test})
                self.state = {"stage": "done", "mode": "iso", "path": str(target)}
                return
            self.run.check()
            self.size = self.iso.stat().st_size
            self.still_there(drive)
            self.run.check()
            self.slept = False
            self.say("burn", 0)
            windows.burn(self.iso, drive, lambda f: self.say("burn", f))
            learn(f"burn {self.disc['name']} {self.disc['media']}", self.size / max(self.took("burn") - 45, self.took("burn") * 0.6))
            self.verify(drive)
        except media.Cancelled:
            shutil.rmtree(WORK / "job", ignore_errors=True)
            self.state = {"stage": "cancelled", "image": self.state.get("image")}
        except Exception as e:
            traceback.print_exc()
            code = getattr(e, "code", "other")
            self.state = {"stage": "failed", "code": "slept" if code == "burn" and self.slept else code,
                          "detail": getattr(e, "detail", f"{type(e).__name__}: {e}")[-600:], "during": self.state["stage"],
                          "image": self.state.get("image")}
        finally:
            windows.stay_awake(False)
            if target:
                target.with_name(target.name + ".part").unlink(missing_ok=True)

    def still_there(self, drive):
        """The conversion may take hours: the disc must still be the one that was confirmed."""
        end, found = time.monotonic() + 40, None
        while time.monotonic() < end:               # (a drive that was asleep needs a while)
            self.run.check()
            found = next((d for d in windows.drives() if d["letter"] == drive), None)
            if found and found.get("ok") and same_disc(found, self.disc):
                return check_disc(found, self.size)
            time.sleep(2)
        raise media.MediaError("swapped" if found and found.get("ok") else "no_drive" if not found else "no_disc")

    def woke(self, gap):
        """The computer slept for `gap` seconds: they do not count as work."""
        self.slept, self.steps, self.conversion = True, [], self.conversion + gap
        self.began = {k: v + gap for k, v in self.began.items()}

    def measure(self, proj, choices, began, iso):
        now, marks = time.monotonic(), self.began
        if "menus" in marks and "image" in marks:
            learn("menus", marks["image"] - marks["menus"])
            learn("image", iso.stat().st_size / max(0.5, now - marks["image"]))
        tried = TRIED.get((choices["film"], proj.test))
        if tried:
            learn(f"pace {proj.test}", min(4, max(0.25, (now - began) / tried)))

    def verify(self, drive):
        self.began.pop("check", None)
        self.say("check", 0)
        good = windows.same(self.iso, drive, lambda f: self.say("check", f))
        if good and self.disc:
            learn(f"check {self.disc['name']} {self.disc['media']}", self.size / self.took("check"))
        self.state = {"stage": "done", "mode": "burn", "good": good, "image": self.state.get("image")} if good is not False else \
            {"stage": "failed", "code": "different", "during": "check", "image": self.state.get("image")}

    def recheck(self, drive):
        windows.stay_awake(True)
        try:
            self.verify(drive)
        finally:
            windows.stay_awake(False)

    def again(self, drive):
        """Compare once more, after the disc was taken out and put back."""
        with self.lock:
            if self.busy() or not self.iso:
                raise media.MediaError("busy")
            self.state = {"stage": "check", "at": 0, "mode": "burn", "share": {"check": 1}, "image": self.state.get("image")}
            threading.Thread(target=self.recheck, args=(drive,), daemon=True).start()
        return {}


def ask_settle(_):
    """The person has seen how it ended."""
    if not JOB.busy():
        JOB.state = {"stage": "idle"}
    return {}


def room_of(drive):
    """Bytes that can be written on the disc in a drive."""
    return (drive.get("total" if drive["media"] == 0x13 else "free") or 0) * 2048


def check_disc(drive, size):
    if not drive:
        raise media.MediaError("no_drive")
    if not drive.get("ok"):
        raise media.MediaError("no_disc")
    if drive["media"] not in (0x12, 0x13):
        raise media.MediaError("not_bluray")
    if drive["media"] == 0x12 and not drive["blank"]:
        raise media.MediaError("not_blank")
    if size > room_of(drive):
        raise media.MediaError("too_big")


JOB = Job()
LOOKING = threading.Lock()


def ask_drives(_):
    with LOOKING:                                   # one look at a time, and none while a disc is written
        if JOB.busy():
            raise media.Cancelled()
        return {"drives": [{**d, "write": speeds(d)[0], "read": speeds(d)[1]} for d in windows.drives()], "windows": windows.WIN}


def ask_cancel(_):
    if JOB.state["stage"] not in ("burn", "check") and JOB.run:
        JOB.run.cancel()
    return {}


ASKS = {"pick": ask_pick, "add": ask_add, "find": ask_find, "sample": ask_sample, "menu": ask_menu, "pages": ask_pages, "plan": ask_plan, "back": ask_back, "sound": ask_sound, "pace": ask_pace,
        "drives": ask_drives, "start": JOB.start,
        "cancel": ask_cancel, "again": lambda q: JOB.again(q["drive"]), "state": lambda _: {**JOB.state, "left": JOB.left() if JOB.busy() else None},
        "keep": ask_keep, "subs": ask_subs, "kept": ask_kept, "settle": ask_settle, "projects": ask_projects, "disc": ask_disc, "forget": ask_forget,
        "leave": ask_leave, "prefs": ask_prefs, "visit": ask_visit, "image": ask_image, "update": ask_update}
seen = [time.monotonic(), False]                    # when the window last spoke; whether it said it closes


TYPES = {".mp4": "video/mp4", ".ttf": "font/ttf", ".jpg": "image/jpeg", ".svg": "image/svg+xml", ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".aac": "audio/aac",
         ".flac": "audio/flac", ".wav": "audio/wav", ".ogg": "audio/ogg"}


def ui_file(name):
    return (HERE / "ui" / name).read_text(encoding="utf-8").replace("{{KEY}}", KEY).replace("{{NAME}}", NAME).encode()


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, address):       # (a page that closes in the middle of an answer is nothing)
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, address)

    def server_bind(self):                          # (the usual one looks up this computer's name, slow on Windows)
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def allowed(self, key):
        host = f"127.0.0.1:{self.server.server_port}"
        return self.headers.get("Host") == host and secrets.compare_digest(key or "", KEY) and \
            self.headers.get("Origin", f"http://{host}") == f"http://{host}"

    def send(self, data, kind, code=200, extra=()):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        url = urlparse(self.path)
        key = self.headers.get("X-Key") or parse_qs(url.query).get("k", [""])[0]
        name = url.path.removeprefix("/api/")
        if not self.allowed(key) or length > 1 << 20 and name != "copy":
            self.close_connection = True
            return self.send(b"no", "text/plain", 403)
        seen[:] = [time.monotonic(), name == "bye"]
        if name == "bye":
            return self.send(b"", "text/plain")
        if name != "copy" and name not in ASKS:
            self.close_connection = True
            return self.send(b"no", "text/plain", 404)
        began = time.monotonic()
        try:
            if name == "copy":
                q = parse_qs(url.query)
                out = receive(self.rfile, length, q["name"][0], q.get("group", ["x"])[0])
            else:
                out = ASKS[name](json.loads(self.rfile.read(length) or b"{}"))
            code = 200
        except media.Cancelled:                     # something newer was asked for
            out, code = {"old": True}, 200
        except Exception as e:
            self.close_connection = True
            traceback.print_exc()
            out, code = {"error": getattr(e, "code", "other"),
                         "detail": getattr(e, "detail", f"{type(e).__name__}: {e}")[-600:]}, 500
        if name not in ("state", "drives"):
            print(f"{time.strftime('%H:%M:%S')} {name} {code} {time.monotonic() - began:.1f} s", flush=True)
        self.send(json.dumps(out).encode(), "application/json", code)

    def do_GET(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        if not self.allowed(q.get("k")):
            return self.send(b"no", "text/plain", 403)
        seen[:] = [time.monotonic(), False]
        parts = url.path.strip("/").split("/")
        try:
            if parts == [""]:
                return self.send(ui_file("index.html"), "text/html; charset=utf-8", extra=[
                    ("Content-Security-Policy", "default-src 'self' data: 'unsafe-inline'; frame-ancestors 'none'")])
            if parts[0] == "ui":
                name = Path(parts[1]).name
                return self.send(ui_file(name), "text/css" if name.endswith(".css") else "text/javascript; charset=utf-8")
            if parts[0] == "frame":
                info = FILES[parts[1]]["info"]
                im = thumb_of(info, float(q["t"]), 1280 if q.get("big") else 420, 720 if q.get("big") else 236)
                return self.send(base64.b64decode(picture(im, "JPEG").split(",")[1]), "image/jpeg")
            if parts[0] in ("page", "sel"):
                page = PAGES[parts[1]]
                if parts[0] == "sel":
                    im, kind = next(b for b in page.buttons if b.id == parts[2]).selected, "PNG"
                else:
                    im = page.image.resize((1280, 720)) if page.moving else page.image.convert("RGB").resize((1280, 720))
                    kind = "PNG" if page.moving else "JPEG"
                return self.send(base64.b64decode(picture(im, kind).split(",")[1]), f"image/{kind.lower()}")
            if parts[0] in ("fonts", "atm"):
                return self.file(HERE / "assets" / parts[0] / Path(parts[1]).name)
            if parts[0] == "seen":
                return self.file(WORK / "seen" / Path(parts[1]).name)
            if parts[0] == "project":
                return self.file(project_file(parts[1], ".jpg"))
            if parts == ["notices"]:
                return self.send((HERE / "THIRD-PARTY.txt").read_bytes(), "text/plain; charset=utf-8")
            if parts == ["author.svg"]:
                return self.file(HERE / "assets" / "author.svg")
            if parts[0] == "own":
                return self.file(Path(FILES[parts[1]]["path"]))
            self.send(b"no", "text/plain", 404)
        except (KeyError, StopIteration, FileNotFoundError, IndexError, ValueError):
            self.send(b"no", "text/plain", 404)

    def file(self, path):
        """A file, or the part of it a player asks for."""
        size, start, code, extra = path.stat().st_size, 0, 200, [("Accept-Ranges", "bytes")]
        end = size - 1
        want = self.headers.get("Range", "")
        if want.startswith("bytes=") and "," not in want:
            a, _, b = want[6:].partition("-")
            start = int(a) if a else max(0, size - int(b))
            end = min(end, int(b)) if a and b else end
            if start > end:
                return self.send(b"", "text/plain", 416, [("Content-Range", f"bytes */{size}")])
            code = 206
            extra.append(("Content-Range", f"bytes {start}-{end}/{size}"))
        with open(path, "rb") as f:
            f.seek(start)
            self.send(f.read(end - start + 1), TYPES.get(path.suffix.lower(), "application/octet-stream"), code, extra)


def clean():
    """Takes away what a program stopped halfway left behind. True when no other one is running."""
    alone = True
    for old in FOLDER.glob("work-*"):
        try:
            still = old != WORK and time.time() - (old / "alive").stat().st_mtime < 60
        except OSError:
            still = False
        if still:
            alone = False
        elif old != WORK:
            shutil.rmtree(old, ignore_errors=True)
    return alone


def move_old():
    """The folder this program used before it was called Keepcase becomes this one."""
    old = FOLDER.parent / "MenuDisc"
    try:
        if old.exists() and not any(time.time() - f.stat().st_mtime < 60 for f in old.glob("work-*/alive")):
            if FOLDER.exists():
                shutil.rmtree(old, ignore_errors=True)
            else:
                old.rename(FOLDER)
    except OSError as e:                            # (still open: the next start does it)
        print("old folder:", e)


def old_last():
    """Before 0.6 only the last work was kept: it becomes a project."""
    last = load("last.json")
    if last and last.get("state"):
        name = secrets.token_hex(6)
        save(project_file(name), {**last, "id": name, "changed": time.time()})
    (FOLDER / "last.json").unlink(missing_ok=True)


def main():
    move_old()
    old_last()
    clean()
    update.tidy()
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.stdout is None or windows.WIN and "--no-window" not in sys.argv:           # no console: what happens goes to a file
        sys.stdout = sys.stderr = open(FOLDER / "log.txt", "w", encoding="utf-8", buffering=1)
    TIMES.update(load("times.json") or {})
    PREFS.update(load("prefs.json") or {})
    GIVEN[:] = [a for a in sys.argv[1:] if a.lower().endswith(".iso") and "=" not in a and os.path.exists(a)][:1]
    os.environ["PATH"] = str(HERE.parent / "ffmpeg") + os.pathsep + os.environ.get("PATH", "")
    server = Server(("127.0.0.1", 0), Handler)
    url = f"http://127.0.0.1:{server.server_port}/?k={KEY}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    window, opened = None, time.monotonic()
    if "--no-window" in sys.argv:
        print(url, flush=True)
    else:
        window = windows.open_window(url, FOLDER)
    rounds = 0
    while True:                                     # until the window is closed and nothing is being made
        before = time.monotonic(), time.time()
        time.sleep(1)
        gap = time.monotonic() - before[0]
        (WORK / "alive").touch()
        rounds += 1
        if max(gap, time.time() - before[1]) > 15:  # the computer was asleep: the window could not speak meanwhile
            print(time.strftime("%H:%M:%S"), "awake again", flush=True)
            seen[0], rounds = time.monotonic(), 1
            JOB.woke(gap - 1)
        if rounds % 90 == 0:
            clean()
        quiet = time.monotonic() - seen[0]
        # A window left behind the others may be put to sleep by the browser and say nothing for hours: it still counts.
        # (a browser that was already open takes the window over, and the one started here ends at once: that tells nothing)
        if window and window.poll() is not None and time.monotonic() - opened < 30:
            window = None
        closed = window and window.poll() is not None
        if NEWS["again"]:                           # (the window belongs to this program: it goes with it)
            time.sleep(1)
            if window:
                window.terminate()
            break
        if not JOB.busy() and quiet > (4 if seen[1] else 20 if closed else 12 * 3600):
            break
    shutil.rmtree(WORK, ignore_errors=True)
    if window:                                      # the window's browser keeps files of its own: they go with it
        try:
            window.wait(8)
        except Exception:
            pass
    if clean():
        shutil.rmtree(FOLDER / "window", ignore_errors=True)


if __name__ == "__main__":
    main()
