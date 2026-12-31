"""From the person's choices to the image of the disc."""
import json
import re
import shutil
import unicodedata
from pathlib import Path

import bdmvkit.disc
import bdmvkit.encode
import bdmvkit.nav
from bdmvkit import Disc, MenuButton
from bdmvkit.hdmv import if_equal, if_not_equal, jump_title, move, set_streams
from bdmvkit.hdmv import _cmd
from PIL import Image
from udfkit import bluray

import media
import menus

CAPACITY = 25_025_314_816                           # bytes of a single-layer BD
OVERHEAD = 1.055                                    # transport stream around the pictures and the sound
BEST = 20_000_000
TEST, TEST_EXTRA = 300, 60                          # seconds of a test disc's film and extras
MAX_EXTRAS, MAX_SETUPS = 8, 36
MUSIC = ("piano", "orch", "arch")
MUSIC_MAX = 90
SCENE = 88                                          # seconds of a scene's sound, in turns of 22

# ---- the viewer's sound and subtitles, kept in the player's registers so that every start of the
# film uses them (bdmvkit alone sets the title's own subtitles again at each start)
AUDIO_REG, SUB_REG, SETUP_REG = 40, 41, 42


class Navigation(bdmvkit.nav.Navigation):
    def _setups(self):
        return [m.id for m in self.program.menus if m.id.startswith("setup_")]

    def link(self, action, override=None, audio=None, subtitle=None):
        if audio and subtitle is not None:          # a choice on the audio and subtitles page
            page = self._setups().index(action.split(":")[1])
            return [move(AUDIO_REG, audio), move(SUB_REG, subtitle), move(SETUP_REG, page),
                    set_streams(audio, subtitle), *self.go(action)]
        if action == "menu:setup_1_0":              # opens on what was chosen before
            out = []
            for k, ident in enumerate(self._setups()):
                out += [if_equal(SETUP_REG, k), jump_title(self.menu_number(ident))]
            return out
        return super().link(action, override, audio, subtitle)

    def _start(self, title):
        if title.id != "1":
            return [set_streams(1, 0)]
        # Set Stream with register operands: the flags are in the command, the numbers in the registers
        sound = 0x80000000 | AUDIO_REG << 16
        return [if_equal(SUB_REG, 0), _cmd(0x51, 0x40, sound, 0, 0x01),
                if_not_equal(SUB_REG, 0), _cmd(0x51, 0x40, sound | 0xC000 | SUB_REG, 0, 0x01)]

    def objects(self, menus=None):
        out = super().objects(menus)
        out[self.first_play][:0] = [move(AUDIO_REG, 1), move(SUB_REG, 0), move(SETUP_REG, 0)]
        return out


bdmvkit.nav.Navigation = bdmvkit.disc.Navigation = Navigation
_run = None                                         # what cancels the job while bdmvkit works


def _picture(path, size=None, ffmpeg=None):
    if _run:
        _run.check()
    im = Image.open(path).convert("RGBA")
    if size and im.size != tuple(size):
        im = im.resize(size)
    return im.width, im.height, im.tobytes()


bdmvkit.encode.picture = _picture                   # (its own starts two programs for each button)


# ---- the project --------------------------------------------------------------------------------

def even(seconds, limit=None):
    """Chapters at regular intervals, for a film that has none."""
    seconds = min(seconds, limit or seconds)
    n = 8 if seconds >= 480 else 4 if seconds >= 40 else 1
    return [round(seconds * k / n, 3) for k in range(n)]


class Project:
    """The interface's choices (`p`) with the files they name (`files`: id -> what is known of it)."""

    def __init__(self, p, files):
        self.film = files[p["film"]]["info"]
        self.test = bool(p.get("test"))
        self.room = min(CAPACITY, int(p.get("room") or CAPACITY))           # bytes of the disc in the burner
        self.limit = TEST if self.test and self.film["seconds"] > TEST else None
        self.seconds = min(self.film["seconds"], self.limit or 1e9)
        self.audios = [a for a in self.film["audios"] if a["n"] in p["audios"]][:8] or self.film["audios"][:1]
        every = files[p["film"]]["subs"]
        self.subs = [every[k] for k in p["subs"] if every[k]["how"]]
        self.subs = self.subs[:max(0, MAX_SETUPS // max(1, len(self.audios)) - 1)]
        found = [c for c in self.film["chapters"] if c < self.seconds - 5]
        if len(found) > 1:
            step = -(-len(found) // 64)
            self.chapters = ([0.0] if found[0] > 1 else []) + found[::step]
            self.chapters[0] = 0.0
        else:
            self.chapters = even(self.film["seconds"], self.limit)
        self.extras = [{"name": x["name"][:60] or "Extra", "info": files[x["id"]]["info"]}
                       for x in p["extras"][:MAX_EXTRAS]]
        self.menu = {"lang": p["lang"] if p["lang"] in menus.TEXT else "en", "tpl": int(p["tpl"]) % menus.STYLES, "font": p.get("font"), "title": p["title"][:80],
                     "logo": files[p["logo"]]["path"] if p.get("logo") else None, "col": int(p.get("col") or 0),
                     "color": p["color"] if re.fullmatch(r"#[0-9a-fA-F]{6}", p.get("color") or "") else None,
                     "pages": {k: bool(p["pages"].get(k)) for k in ("chapters", "setup", "extra")}}
        given = p.get("names") or {}
        for key, letter, tracks, use in (("audio_names", "a", self.film["audios"], self.audios), ("sub_names", "s", every, self.subs)):
            auto = menus.track_names(tracks, self.menu["lang"])
            self.menu[key] = [str(given.get(f"{letter}{k}") or auto[k])[:60] for k, x in enumerate(tracks) if any(x is y for y in use)]
        self.animation = p.get("animation") if p.get("animation") in menus.ANIMATIONS else "none"
        b = p["bg"]
        self.bg = {"kind": b["kind"]}
        if b["kind"] == "atm":
            self.bg["atm"] = int(b["atm"]) % 5
        elif b["kind"] in ("file", "zoom") and b.get("file"):
            f = files[b["file"]]
            self.bg.update(path=f["path"], video=bool(f.get("info")), info=f.get("info"))
            if f.get("info"):
                self.bg["t"] = max(0.0, min(float(b.get("t") or 0), f["info"]["seconds"] - 1))
        else:
            self.bg["kind"] = b["kind"] if b["kind"] in ("still", "scene", "zoom") else "still"
            self.bg["t"] = max(0.0, min(float(b.get("t") or 0), self.film["seconds"] - 1))
        m = p["music"]
        self.music = None
        look = {"effect": m.get("effect", "none"), "fade": bool(m.get("fade"))}
        if m["kind"] == "scene":                    # what is heard in the very clip behind the menu, or nothing
            src = self.bg["info"] if self.bg.get("video") else self.film if "t" in self.bg else None
            track = (self.audios if src is self.film else src["audios"])[:1] if src else []
            if track:
                self.music = {"kind": "scene", "path": src["path"], "stream": track[0]["stream"], "t": self.bg["t"], "whole": src["seconds"], **look}
        elif m["kind"] == "own" and m.get("file"):
            self.music = {"kind": "own", "path": files[m["file"]]["path"], **look}
        elif m["kind"] in MUSIC:
            self.music = {"kind": m["kind"], "path": str(media.HERE / "assets" / "music" / f"{m['kind']}.mp3"), **look}

    def music_seconds(self):
        if not self.music:
            return 0
        return SCENE if self.music["kind"] == "scene" else min(MUSIC_MAX, bdmvkit.encode.media_seconds(self.music["path"]))

    def make_sound(self, run, out):
        """The music as a file; returns how loud a scene is."""
        period, loops = self.menu_seconds(self.music_seconds())
        if self.music["kind"] != "scene":
            period, loops = period * loops, 1
        return media.sound(run, self.music, period, loops, out)

    def bg_key(self):
        return json.dumps([self.film["path"], {k: v for k, v in self.bg.items() if k != "info"}])

    def menu_seconds(self, length):
        """(length of the background's loop, how many times it plays) for music `length` long."""
        total = length or 22
        loops = max(1, round(total / 22))
        return round(total / loops * 24000 / 1001) * 1001 / 24000, loops

    def titles(self):
        return [(self.film, self.seconds, self.audios)] + \
            [(x["info"], min(x["info"]["seconds"], TEST_EXTRA if self.test else 1e9), x["info"]["audios"][:1])
             for x in self.extras]

    def plan(self):
        """(video bits a second of each title, bytes of the whole disc)."""
        parts = []
        for info, seconds, audios in self.titles():
            other = sum(a[2] for a in media.audio_plan({**info, "audios": audios}))
            parts.append((seconds, other + (60_000 * len(self.subs) if info is self.film else 0),
                          min(BEST, max(8_000_000, 2 * info["bps"]))))
        menus_room = 400_000_000
        room = (self.room * 0.975 - menus_room) * 8 / OVERHEAD - sum(s * o for s, o, _ in parts)
        k = max(0.0, min(1.0, room / sum(s * v for s, _, v in parts)))
        rates = [int(v * k) for _, _, v in parts]
        size = sum(s * (o + r) for (s, o, _), r in zip(parts, rates)) * OVERHEAD / 8 + menus_room / 4
        return rates, int(size)


def pace(run, proj):
    """Seconds this computer takes for the whole conversion, from a try on a few seconds of the film."""
    import time
    film, length = proj.film, min(8, proj.film["seconds"] / 2)
    began = time.monotonic()
    fps = media.FPS[film["fps"]]
    args = bdmvkit.encode.video_args(fps, bitrate=proj.plan()[0][0])
    args[args.index("medium")] = "veryfast" if proj.test else "fast"
    run.ffmpeg(["-ss", f"{film['seconds'] * 0.4:.2f}", "-t", length, "-i", film["path"], "-map", f"0:{film['index']}", "-vf",
                media.pre(film) + bdmvkit.encode.fit_filter(fps), *args, "-f", "null", "-"])
    # (starting takes a moment, so a short try is a little slower than the whole film; the menus take about a minute)
    return (time.monotonic() - began) / length * sum(x[1] for x in proj.titles()) + 60


def label(title):
    text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z0-9]+", "_", text).strip("_")[:30] or "FILM"


def entrance(run, page, kind, loop, period, work):
    """The clip played once before the menu: it ends on the picture the menu starts with."""
    count = round(menus.ENTRY * 24000 / 1001)
    for k in range(count):
        run.check()
        menus.entrance(page, kind, k * menus.ENTRY / (count - 1)).save(work / f"in{k:03d}.png", compress_level=1)
    seen, clip = work / "entry.mp4", work / f"title{len(list(work.glob('title*.m2ts'))) + 1}.m2ts"
    run.ffmpeg(["-ss", f"{period - count * 1001 / 24000:.3f}", "-i", loop, "-framerate", "24000/1001", "-i", work / "in%03d.png",
                "-filter_complex", "[0:v]setpts=PTS-STARTPTS[a];[a][1:v]overlay=format=auto,format=yuv420p[v]", "-map", "[v]", "-frames:v", count,
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", seen])
    media.encode_title(run, {**media.probe(str(seen)), "audios": []}, clip, [0.0], BEST, [])
    for f in work.glob("in*.png"):
        f.unlink()
    return clip


def turning(run, page, light, loop, over, period, loops, work):
    """The menu's moving picture: one turn drawn, then repeated."""
    turn, out, extra, graph = work / "turn.mp4", work / "main.mp4", [], "[0:v][1:v]overlay=format=auto"
    if light:                                       # a ray of light crosses the title once each turn
        count = round(menus.SWEEP * 24000 / 1001)
        for k in range(count):
            menus.ray(page, k / (count - 1)).save(work / f"ray{k:03d}.png", compress_level=1)
        x, y = page.layers[2]
        extra = ["-framerate", "24000/1001", "-i", work / "ray%03d.png"]
        graph = f"[2:v]setpts=PTS+3/TB[r];[0:v][1:v]overlay=format=auto[p];[p][r]overlay=x={x}:y={y}:format=auto:eof_action=pass"
    run.ffmpeg(["-i", loop, "-i", over, *extra, "-filter_complex", graph + ",format=yuv420p[v]", "-map", "[v]", "-c:v", "libx264",
                "-preset", "veryfast", "-crf", "15", "-bf", "0", "-t", f"{period:.3f}", turn])
    run.ffmpeg(["-stream_loop", loops - 1, "-i", turn, "-c", "copy", "-t", f"{period * loops:.3f}", out])
    return out


def build(run, proj, pages, iso, work, say):
    """Make the image `iso`. `pages`: menus.build's; `say(stage, fraction)` tells how it goes."""
    global _run
    work = Path(work)
    rates, size = proj.plan()
    if min(rates) < 2_000_000:
        raise media.MediaError("too_long")
    for place, need in ((work, size * (2.1 if Path(iso).anchor == work.anchor else 1.05)), (Path(iso).parent, size)):
        if shutil.disk_usage(place).free < need:
            raise media.MediaError("space", f"{need / 1e9:.0f} GB")
    _run = run
    try:
        say("prepare", 0)
        texts = media.extract_texts(run, proj.film, proj.subs, work, proj.limit, lambda f: say("prepare", f * 0.6))
        font, sups = menus.font("Inter", 50, 500), []
        for k, (sub, srt) in enumerate(zip(proj.subs, texts)):
            if srt:
                sups.append(work / f"sub{k}.sup")
                media.text_to_pgs(run, srt, sups[-1], proj.limit, font, proj.menu["sub_names"][k])
            else:
                sups.append(sub["n"])
            say("prepare", 0.6 + 0.4 * (k + 1) / len(texts))
        titles, disc = proj.titles(), Disc(first_play="menu:main", title_key="menu:main")
        whole, done = sum(s for _, s, _ in titles), 0
        ids = {page.id for page in pages}
        for n, ((info, seconds, audios), rate) in enumerate(zip(titles, rates)):
            clip = work / f"title{n + 1}.m2ts"
            use = {**info, "audios": audios}
            chapters = proj.chapters if not n else [0.0]
            media.encode_title(run, use, clip, chapters, rate, sups if not n else [], seconds, proj.test,
                               lambda f, d=done, s=seconds: say("video", (d + f * s) / whole))
            done += seconds
            tracks = [("ac3", ch, a["lang"] if re.fullmatch("[a-z]{3}", a["lang"]) else "und") for (_, ch, _), a in
                      zip(media.audio_plan(use), audios or [{"lang": "und"}])]
            disc.add_title(str(clip), fps=media.FPS[info["fps"]], chapters=chapters, audio=tracks,
                           subtitles=[s["lang"] if re.fullmatch("[a-z]{3}", s["lang"]) else "und"
                                      for s in proj.subs] if not n else [],
                           end="menu:extra" if n and "extra" in ids else "menu:main")
        say("menus", 0)
        music, length = None, proj.music_seconds()
        if proj.music:
            music = work / "music.wav"
            proj.make_sound(run, music)
        moving = proj.bg["kind"] != "still" or proj.animation == "light"
        for n, page in enumerate(pages):
            seconds, back = None, work / f"page_{page.id}.png"
            page.image.save(back, compress_level=1)
            if page.moving:
                period, loops = proj.menu_seconds(length)
                seconds = period * loops
                flat = media.still(proj.bg, proj.film, menus.W, menus.H) if proj.bg["kind"] == "still" else None
                loop = work / "loop.mp4"
                if flat:
                    flat.save(work / "flat.png")
                    run.ffmpeg(["-loop", "1", "-framerate", "24000/1001", "-i", work / "flat.png", "-t", f"{period:.3f}", "-c:v",
                                "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", loop])
                else:
                    media.background(run, proj.bg, proj.film, loop, period, menus.W)
                say("menus", 0.35)
                if proj.animation != "none":
                    clip = entrance(run, page, proj.animation, loop, period, work)
                    disc.add_title(str(clip), fps=media.FPS["film"], chapters=[0.0], audio=[("ac3", 2, "und")], end="menu:main")
                    disc.first_play = f"title:{len(disc.titles)}"
                if moving:
                    back = turning(run, page, proj.animation == "light", loop, back, period, loops, work)
                else:
                    flat = flat.convert("RGBA")
                    flat.alpha_composite(page.image)
                    flat.convert("RGB").save(back)
            nav, buttons = menus.moves(page.buttons), []
            for k, b in enumerate(page.buttons):
                sel, act = work / f"b{n}_{k}s.png", work / f"b{n}_{k}a.png"
                b.selected.save(sel)
                b.pressed.save(act)
                buttons.append(MenuButton(b.id, b.x, b.y, str(sel), str(act), action=b.action, nav=nav[b.id],
                                          audio=b.audio, subtitle=b.sub))
            alone = page.moving and not moving and not music
            disc.add_menu(page.id, str(back), buttons, default=page.buttons[0].id,
                          seconds=None if alone else seconds, music=str(music) if music and page.moving else None)
        say("menus", 0.6)
        folder = work / "disc"
        disc.write(str(folder), move=True, play_all=False)
        say("image", 0)

        def written(fraction):
            run.check()
            say("image", fraction)
        bluray.write_image(str(folder), str(iso), label(proj.menu["title"]), on_progress=written)
        shutil.rmtree(folder)
        for f in work.glob("title*.m2ts"):
            f.unlink()
    finally:
        _run = None
    return Path(iso).stat().st_size
