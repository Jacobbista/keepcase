"""ffmpeg and ffprobe: what a film holds, its frames, the menu background, the clips of the disc."""
import json
import math
import os
import re
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

from bdmvkit import encode, pgs
from bdmvkit.formats import AUDIO_PID, PG_PID, PMT_PID, VIDEO_PID

HERE = Path(__file__).resolve().parent
if sys.platform == "win32":
    # no console window for ffmpeg, ffprobe and PowerShell, ours or bdmvkit's
    _init = subprocess.Popen.__init__

    def _quiet(self, *a, **k):
        k["creationflags"] = k.get("creationflags", 0) | subprocess.CREATE_NO_WINDOW
        _init(self, *a, **k)
    subprocess.Popen.__init__ = _quiet

FPS = {"film": (24000, 1001), "pal": (25, 1), "ntsc": (30000, 1001)}
TEXT_SUBS = {"subrip", "ass", "ssa", "mov_text", "webvtt", "text"}
HDR = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
       "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,")
LANG2 = {"it": "ita", "en": "eng", "fr": "fre", "de": "ger", "es": "spa", "ja": "jpn", "pt": "por",
         "ru": "rus", "zh": "chi", "ko": "kor", "nl": "dut", "pl": "pol"}


class MediaError(Exception):
    """A problem to show to the person: `code` is a key of the interface's texts."""

    def __init__(self, code, detail=""):
        super().__init__(detail or code)
        self.code, self.detail = code, detail


class Cancelled(Exception):
    pass


class Runner:
    """Runs ffmpeg with progress; cancel() stops what is running."""

    def __init__(self):
        self.stopped, self.proc, self.lock = False, None, threading.Lock()

    def cancel(self):
        with self.lock:
            self.stopped = True
            if self.proc:
                self.proc.kill()

    def check(self):
        if self.stopped:
            raise Cancelled()

    def ffmpeg(self, args, seconds=0, progress=None):
        with self.lock:
            self.check()
            self.proc = subprocess.Popen(
                ["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-y", "-progress", "pipe:1", *map(str, args)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
        errors = []
        reader = threading.Thread(target=lambda: errors.extend(self.proc.stderr), daemon=True)
        reader.start()
        for line in self.proc.stdout:
            if progress and seconds and line.startswith("out_time_us="):
                value = line.split("=")[1].strip()
                if value.lstrip("-").isdigit():
                    progress(max(0.0, min(1.0, int(value) / 1e6 / seconds)))
        code = self.proc.wait()
        reader.join(5)
        self.proc.stdout.close()
        self.proc.stderr.close()
        self.check()
        if code:
            raise MediaError("ffmpeg", "".join(errors)[-1500:])


    def lines(self, args):
        """What a program writes, line by line."""
        with self.lock:
            self.check()
            self.proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                         text=True, encoding="utf-8", errors="replace")
        yield from self.proc.stdout
        self.proc.stdout.close()
        self.proc.wait()
        self.check()


def probe(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-show_chapters",
                        "-of", "json", path], stdin=subprocess.DEVNULL, timeout=120, capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        d = json.loads(p.stdout)
        video = next(s for s in d["streams"] if s["codec_type"] == "video"
                     and not s.get("disposition", {}).get("attached_pic"))
        seconds = float(d["format"].get("duration") or video["duration"])
    except (ValueError, KeyError, StopIteration):
        raise MediaError("not_video", p.stderr[-500:])
    num, _, den = (video.get("avg_frame_rate") or "0/1").partition("/")
    rate = float(num) / float(den or 1) if float(den or 1) else 0
    if rate <= 0:
        num, _, den = video.get("r_frame_rate", "24/1").partition("/")
        rate = float(num) / float(den or 1)
    kind = "film" if rate < 24.5 else "pal" if rate < 25.5 or 49 < rate < 50.5 else "ntsc"
    audios, subs = [], []
    for s in d["streams"]:
        tags = {k.lower(): v for k, v in s.get("tags", {}).items()}
        lang = tags.get("language", "und").lower()
        if s["codec_type"] == "audio":
            audios.append({"n": len(audios), "stream": s["index"], "lang": lang, "codec": s.get("codec_name"),
                           "ch": int(s.get("channels") or 2), "rate": int(s.get("sample_rate") or 48000),
                           "name": tags.get("title", ""), **dict(zip(("use", "said"), about(tags, s.get("disposition", {}))))})
        elif s["codec_type"] == "subtitle":
            codec = s.get("codec_name", "")
            how = "text" if codec in TEXT_SUBS else "pgs" if codec == "hdmv_pgs_subtitle" else None
            subs.append({"stream": s["index"], "n": len([x for x in d["streams"][:d["streams"].index(s)]
                                   if x["codec_type"] == "subtitle"]),
                         "lang": lang, "how": how, "name": tags.get("title", ""), "codec": codec,
                         "lines": lines_of(tags, codec), "end": end_of(tags),
                         **dict(zip(("use", "said"), about(tags, s.get("disposition", {}))))})
    mark_forced(subs)
    judge(subs, seconds)
    chapters = sorted({round(float(c["start_time"]), 3) for c in d.get("chapters", [])})
    return {"path": path, "seconds": seconds, "width": video["width"], "height": video["height"], "fps": kind,
            "index": video["index"], "hdr": video.get("color_transfer") in ("smpte2084", "arib-std-b67"),
            "bps": int(float(d["format"].get("bit_rate") or 0)),
            "interlaced": video.get("field_order", "progressive") not in ("progressive", "unknown"),
            "audios": audios, "subs": subs, "chapters": [c for c in chapters if c < seconds - 5]}


def lines_of(tags, codec):
    """How many lines a subtitle track has, when the file says it."""
    n = next((v for k, v in tags.items() if k.startswith("number_of_frames")), "0")
    return (int(n) // (2 if codec == "hdmv_pgs_subtitle" else 1)) if n.isdigit() else 0


def end_of(tags):
    """When a subtitle track ends, when the file says it."""
    m = next((re.match(r"(\d+):(\d+):(\d+)", v) for k, v in tags.items() if k.startswith("duration")), None)
    return int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) if m else 0


# Writings the font of the subtitles does not have
NO_LETTERS = {"chi", "zho", "jpn", "kor", "ara", "heb", "tha", "hin", "per", "fas", "tam", "tel", "ben", "urd", "geo", "kat", "arm", "hye"}


def judge(subs, seconds):
    """What is wrong with each subtitle track, if anything: `state` is None while its lines are still to be counted."""
    for s in subs:
        if s["how"] == "text" and s["lang"] in NO_LETTERS:
            s["state"] = "letters"
        elif not s["how"]:
            s["state"] = "ok"                       # (shown as a kind that cannot be used)
        elif not s["lines"]:
            s["state"] = "empty" if s.get("counted") else None
        elif s["end"] > seconds + 90:
            s["state"] = "longer"
        elif s["end"] and s["end"] < seconds * 0.6 and s["use"] != "forced":
            s["state"] = "short"
        else:
            s["state"] = "ok"


def count_lines(run, info, subs):
    """Counts the lines of the film's own tracks that do not say it: the whole film is read once."""
    inside = [s for s in subs if s["how"] and not s.get("file") and s["state"] is None]
    if inside:
        streams = {}
        for row in run.lines(["ffprobe", "-v", "error", "-select_streams", "s", "-show_entries", "packet=stream_index,pts_time,size",
                              "-of", "csv=p=0", info["path"]]):
            at = row.strip().split(",")
            if len(at) >= 3 and at[0].isdigit() and at[2].isdigit():
                # (a PGS picture is taken away by a packet of a few dozen bytes; an empty text has one or two)
                streams.setdefault(int(at[0]), []).append((float(at[1]) if at[1] != "N/A" else 0.0, int(at[2])))
        for s in inside:
            least = 100 if s["how"] == "pgs" else 2
            seen = [t for t, size in streams.get(s["stream"], []) if size > least]
            s.update(lines=len(seen), end=max(seen, default=0), counted=True)
        mark_forced(subs)
        judge(subs, info["seconds"])


def about(tags, flags):
    """(what a track is for, what its author wrote about it that is worth showing)."""
    said = re.sub(r"\s+", " ", tags.get("title", "")).strip()
    low = said.lower()
    use = "forced" if flags.get("forced") or re.search(r"\bforced\b|\bforzat", low) else \
        "sdh" if flags.get("hearing_impaired") or re.search(r"\bsdh\b|\bcc\b|hearing|non udenti", low) else \
        "comment" if flags.get("comment") or re.search(r"comment", low) else \
        "described" if flags.get("visual_impaired") or re.search(r"descript|descrizione", low) else None
    # names of formats, sites and languages say nothing to who watches
    words = re.sub(r"(?i)\b(srt|subrip|pgs|sup|ass|ssa|ac-?3|e-?ac-?3|dts(-hd)?( ma)?|aac|truehd|atmos|flac|opus|dolby|digital|"
                   r"plus|surround|stereo|mono|[257]\.[01]|\d+ ?(kbps|kb/s|khz)|ita(lian[oa]?)?|eng(lish)?|inglese|full|complet[ie])\b"
                   r"|https?\S+|www\.\S+|\S+\.(com|net|org|it)\b|[\[\]()|@/_-]", " ", said)
    words = re.sub(r"\s+", " ", words).strip(" .,:;")
    return use, (words[:28] if len(words) > 2 else "")


def mark_forced(subs):
    """A track with far fewer lines than another of its language is the one for the foreign parts."""
    for s in subs:
        most = max((x["lines"] for x in subs if x["lang"] == s["lang"] and x["codec"] == s["codec"]), default=0)
        if s["lines"] and not s["use"] and s["lines"] < most * 0.25:
            s["use"] = "forced"


def decoded(path):
    raw = Path(path).read_bytes()
    for enc in ("utf-8-sig", "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("latin-1")


def read_beside(path):
    """(lines, end) of a subtitle file."""
    try:
        text = decoded(path)
        if Path(path).suffix.lower() != ".srt":
            p = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-f", "srt", "-"], stdin=subprocess.DEVNULL,
                               timeout=60, capture_output=True)
            text = p.stdout.decode("utf-8", "replace")
        cues = [c for c in read_srt(text, None) if c.text.strip()]
        return len(cues), max((c.end for c in cues), default=0)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        print("subtitles not read:", path, e)
        return 0, 0


def side_subtitles(path, seconds):
    """Text subtitles beside the film: film.srt, film.it.srt ..."""
    film, out = Path(path), []
    for f in sorted(film.parent.glob("*")):
        if f.suffix.lower() in (".srt", ".ass", ".ssa", ".vtt") and f.name.lower().startswith(film.stem.lower()):
            rest = f.stem[len(film.stem):].strip(" ._-")
            code = rest.lower()[:3]
            use, said = about({"title": re.sub(r"[._]", " ", rest)}, {})
            count, end = read_beside(f)
            out.append({"file": str(f), "end": end, "counted": True, "how": "text", "lang": LANG2.get(code[:2], "und") if code else "und",
                        "name": f.name, "codec": f.suffix[1:].lower(), "use": use, "lines": count,
                        "said": said if len(said) > 3 else ""})
    judge(out, seconds)
    return out


def smaller(info, w, h):
    """Fitted to w x h and made ordinary, resized first: far quicker with a 4K film."""
    return ("yadif," if info.get("interlaced") else "") + COVER.format(w=w, h=h) + "," + (HDR if info.get("hdr") else "")


def pre(info):
    """Filters that make the picture ordinary: progressive, not HDR."""
    return ("yadif," if info.get("interlaced") else "") + (HDR if info.get("hdr") else "")


COVER = "scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1"


def frame(path, at, w, h, info=None):
    info = info or {}
    p = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{at:.3f}", "-i", path, "-map",
                        f"0:{info.get('index', 'v:0')}", "-frames:v", "1", "-vf",
                        smaller(info, w, h) + "format=rgb24", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdin=subprocess.DEVNULL, timeout=120, capture_output=True)
    if len(p.stdout) != w * h * 3:
        raise MediaError("frame", p.stderr.decode(errors="replace")[-500:])
    return Image.frombytes("RGB", (w, h), p.stdout)


def scenes(info, count=3):
    """Moments worth a menu: neither black nor flat, away from the titles at both ends."""
    n = 14
    times = [info["seconds"] * (0.08 + 0.74 * i / (n - 1)) for i in range(n)]

    def score(t):
        try:
            im = frame(info["path"], t, 64, 36, info)
        except MediaError:
            return (-1, t)
        px = list(im.get_flattened_data())
        lum = [0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in px]
        mean = sum(lum) / len(lum)
        spread = math.sqrt(sum((v - mean) ** 2 for v in lum) / len(lum))
        colour = sum(max(p) - min(p) for p in px) / len(px)
        return (spread + colour * 0.6 - (abs(mean - 105) * 0.5), t)
    with ThreadPoolExecutor(3) as pool:
        ranked = sorted(pool.map(score, times), reverse=True)
    chosen = []
    for _, t in ranked:
        if all(abs(t - c) > info["seconds"] * 0.1 for c in chosen):
            chosen.append(t)
        if len(chosen) == count:
            break
    return sorted(chosen)


FADE = 1.5                                          # seconds in which a scene's end becomes its start


def span(whole, start, seconds):
    """Where a loop of `seconds` starts in a video, and whether the video is long enough for it."""
    if whole < seconds + FADE + 0.5:
        return 0, False
    return max(0, min(start, whole - seconds - FADE - 0.5)), True


EFFECTS = {"none": "anull",
           "hall": "aecho=0.85:0.8:70|140|260:0.32|0.24|0.16",
           "vinyl": "highpass=f=170,lowpass=f=5000",
           "far": "lowpass=f=700,volume=1.5"}


def sound(run, music, seconds, loops, out):
    """The menu's music as it is on the disc: `seconds` long, `loops` times for the sound of a scene."""
    scene, effect = music["kind"] == "scene", EFFECTS.get(music["effect"], "anull")
    total = seconds * loops
    base = "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"
    source, pick = music["path"], f"0:{music['stream']}" if scene else "0:a:0"
    if scene:                                       # one turn that ends where it starts, like the picture's
        start, whole = span(music["whole"], music["t"], seconds)
        turn = Path(out).with_name(Path(out).stem + "-turn.wav")
        cut = ["-ss", f"{start:.3f}", "-t", f"{seconds + FADE + 0.5:.3f}"] if whole else ["-stream_loop", "-1"]
        graph = f"[{pick}]{base},asplit[a][b];[a]atrim={FADE}:{seconds + FADE},asetpts=PTS-STARTPTS[a1];" \
            f"[b]atrim=0:{FADE},asetpts=PTS-STARTPTS,afade=t=in:d={FADE}:curve=qsin,adelay={round((seconds - FADE) * 1000)}:all=1[b1];" \
            f"[a1]afade=t=out:st={seconds - FADE}:d={FADE}:curve=qsin[a2];[a2][b1]amix=inputs=2:duration=first:normalize=0[o]" if whole else \
            f"[{pick}]{base}[o]"
        run.ffmpeg([*cut, "-i", source, "-filter_complex", graph, "-map", "[o]", "-t", f"{seconds:.3f}", turn])
        source, pick = turn, "0:a:0"
        level = loudness(turn)
        base += f",volume={max(-12, min(14, -21 - level[0], -2 - level[1])):.1f}dB" if level[0] > -60 else ""
    graph = f"[{pick}]{base},{effect},apad"
    if music["fade"]:
        graph += f",afade=t=in:d=1.5,afade=t=out:st={max(0, total - 2.5):.2f}:d=2.5"
    crackle = music["effect"] == "vinyl"
    if crackle:
        graph += "[m];aevalsrc='0.010*(random(0)-0.5)+if(gt(random(1),0.99985),0.35*(random(2)-0.5),0)':s=48000:c=stereo," \
            "lowpass=f=6500[c];[m][c]amix=inputs=2:duration=first:normalize=0"
    run.ffmpeg([*(["-stream_loop", loops - 1] if scene else []), "-i", source, "-filter_complex",
                graph + ",alimiter=limit=0.9:level=false[o]", "-map", "[o]", "-t", f"{total:.3f}", "-ar", "48000", out])
    return level if scene else None


def loudness(path):
    """(mean, peak) in dB."""
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
    found = [re.search(rf"{k}_volume: (-?[\d.]+|-inf)", p.stderr) for k in ("mean", "max")]
    return tuple(float(x[1]) if x else -91.0 for x in found)


def background(run, bg, info, out, seconds, width, quick=False):
    """The menu's moving background: `seconds` long, its end meeting its start."""
    h, fps = width * 9 // 16, "24000/1001"
    frames = round(seconds * 24000 / 1001)
    tail = ["-an", "-c:v", "libx264", "-preset", "ultrafast" if quick else "fast", "-crf", "26" if quick else "17",
            "-pix_fmt", "yuv420p", "-frames:v", frames, "-movflags", "+faststart", out]
    fit = COVER.format(w=width, h=h)
    kind = bg["kind"]
    video = kind == "scene" or (kind == "file" and bg.get("video"))
    if kind == "atm":
        src = HERE / "assets" / "atm" / f"{int(bg['atm'])}.mp4"
        return run.ffmpeg(["-i", src, "-vf", f"setpts=PTS*{seconds / 24:.6f},{fit},fps={fps}", *tail])
    if video:
        src = info if kind == "scene" else bg["info"]
        start, whole = span(src["seconds"], bg["t"], seconds)
        near = smaller(src, width, h) + f"fps={fps}"
        if whole:
            graph = (f"[0:{src['index']}]{near},split[a][b];"
                     f"[a]trim=start={FADE}:end={seconds + FADE},setpts=PTS-STARTPTS[a1];"
                     f"[b]trim=start=0:end={FADE},setpts=PTS-STARTPTS[b1];"
                     f"[a1][b1]xfade=duration={FADE}:offset={seconds - FADE},format=yuv420p[v]")
            return run.ffmpeg(["-ss", f"{start:.3f}", "-t", f"{seconds + FADE + 0.5:.3f}", "-i", src["path"],
                               "-filter_complex", graph, "-map", "[v]", *tail])
        return run.ffmpeg(["-stream_loop", "-1", "-i", src["path"], "-map", f"0:{src['index']}", "-vf",
                           f"{near},setpts=N/({fps})/TB", *tail])
    # a picture, slowly in and out (drawn larger first, so that the zoom does not shake)
    im = still(bg, info, 1920, 1080)
    tmp = Path(out).with_suffix(".png")
    im.save(tmp)
    big = width * 2
    run.ffmpeg(["-i", tmp, "-vf",
                f"scale={big}:-2,zoompan=z='1.1-0.08*cos(2*PI*on/{frames})':x='(iw-iw/zoom)*0.58':"
                f"y='(ih-ih/zoom)*0.42':d={frames}:s={width}x{h}:fps={fps}", *tail])
    tmp.unlink()


def still(bg, info, w, h, part=0.3, seconds=20):
    """One picture of the background."""
    kind = bg["kind"]
    if kind == "atm":
        return frame(str(HERE / "assets" / "atm" / f"{int(bg['atm'])}.mp4"), 24 * part, w, h)
    if kind in ("zoom", "file") and bg.get("path") and not bg.get("video"):
        try:
            im = Image.open(bg["path"]).convert("RGB")
        except OSError as e:
            raise MediaError("not_image", str(e))
        k = max(w / im.width, h / im.height)
        im = im.resize((max(w, round(im.width * k)), max(h, round(im.height * k))), Image.LANCZOS)
        x, y = (im.width - w) // 2, (im.height - h) // 2
        return im.crop((x, y, x + w, y + h))
    if kind == "file":
        return frame(bg["path"], min(bg["t"] + seconds * part, bg["info"]["seconds"] * (0.5 + part / 3)), w, h, bg["info"])
    at = bg["t"] + (seconds * part if kind == "scene" else 0)
    return frame(info["path"], min(at, info["seconds"] - 1), w, h, info)


# ---- subtitles --------------------------------------------------------------------------------------

class Cue:
    def __init__(self, start, end, text, top):
        self.start, self.end, self.text, self.top = start, end, text, top


_TIME = re.compile(r"(?:(\d+):)?(\d+):(\d+)[,.](\d+)\s*-->\s*(?:(\d+):)?(\d+):(\d+)[,.](\d+)")


def read_srt(text, limit=None):
    cues = []
    for block in re.split(r"\n\s*\n", text.replace("\r", "")):
        m = _TIME.search(block)
        if not m:
            continue
        g = m.groups()

        def sec(h, mi, s, ms):
            return int(h or 0) * 3600 + int(mi) * 60 + int(s) + float("0." + ms)
        body = block[m.end():].split("\n", 1)[-1] if "\n" in block[m.end():] else ""
        top = bool(re.search(r"\{\\an[789]\}", body))
        body = re.sub(r"<[^>]+>|\{[^}]*\}", "", body).replace("\\N", "\n").strip()
        start, end = sec(*g[:4]), sec(*g[4:])
        if body and end > start and (limit is None or start < limit - 0.5):
            cues.append(Cue(start, min(end, limit) if limit else end, body, top))
    cues.sort(key=lambda c: c.start)
    return cues


def extract_texts(run, info, subs, work, limit=None, progress=None):
    """Every text track as an .srt in `work`; the film is read once for all of its own."""
    out, inside = [], []
    for k, sub in enumerate(subs):
        srt = Path(work) / f"text{k}.srt"
        if sub["how"] != "text":
            srt = None
        elif not sub.get("file"):
            inside += ["-map", f"0:s:{sub['n']}", *(["-t", limit] if limit else []), "-c:s", "srt", srt]
        else:
            clean = srt.with_suffix("." + sub["codec"]) if sub["codec"] != "srt" else srt
            clean.write_text(decoded(sub["file"]), encoding="utf-8")
            if clean != srt:
                run.ffmpeg(["-i", clean, srt])
        out.append(srt)
    if inside:
        run.ffmpeg(["-i", info["path"], *inside], limit or info["seconds"], progress)
    return out


def text_to_pgs(run, srt, out, limit, font, name=""):
    """A text track drawn as the pictures a Blu-ray player shows."""
    cues = read_srt(Path(srt).read_text(encoding="utf-8", errors="replace"), limit)
    if not cues and not limit:
        raise MediaError("no_lines", name)
    if not cues:
        cues = [Cue(0.5, 0.6, ".", False)]          # a track with nothing in the part of the film on the disc
    colours, pictures = pgs.palette("#ffffff", "#000000"), []
    measure, step = ImageDraw.Draw(Image.new("L", (4, 4))), 66
    for cue, span in zip(cues, pgs.timeline(cues)):
        run.check()
        if span is None:
            continue
        lines = []
        for line in cue.text.split("\n"):
            cur = ""
            for w in line.split():
                if cur and measure.textlength(cur + " " + w, font=font) > 1560:
                    lines.append(cur)
                    cur = w
                else:
                    cur = (cur + " " + w).strip()
            lines.append(cur)
        lines = [x for x in lines if x][:5]
        if not lines:
            continue
        w = min(1900, 2 * round((max(measure.textlength(x, font=font) for x in lines) + 24) / 2))
        h = step * len(lines) + 30
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for i, line in enumerate(lines):
            d.text((w / 2, 10 + step * i + step // 2), line, font=font, fill="white", anchor="mm",
                   stroke_width=4, stroke_fill="black")
        pic = pgs.indexed(im.tobytes(), w, h)
        if pic:
            idx, pw, ph, x, y = pic
            pictures.append((*span, (idx, pw, ph, x + (1920 - w) // 2, y + (70 if cue.top else 1080 - 70 - h)), colours))
    pgs.write_sup(str(out), pictures, (1920, 1080))


# ---- the clips of the disc --------------------------------------------------------------------------

def audio_plan(info):
    """How each sound track goes on the disc: (codec, channels, bits a second)."""
    out = []
    for a in info["audios"]:
        if a["codec"] == "ac3" and a["rate"] == 48000 and a["ch"] <= 6:
            out.append(("copy", a["ch"], 640000))
        elif a["ch"] > 2:
            out.append(("ac3", 6, 640000))
        else:
            out.append(("ac3", 2, 256000))
    return out or [("silence", 2, 192000)]


def encode_title(run, info, out, chapters, bitrate, sups, limit=None, quick=False, progress=None):
    """One film as a Blu-ray clip. `sups`: for each subtitle track, a .sup file or the number of the
    film's own PGS track."""
    fps, seconds = FPS[info["fps"]], min(info["seconds"], limit or info["seconds"])
    cmd = ["-i", info["path"]]
    plan, graph, sound, codecs = audio_plan(info), [], [], []
    graph.append(f"[0:{info['index']}]{pre(info)}{encode.fit_filter(fps)}[v]")
    if plan[0][0] == "silence":
        cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]
        sound, codecs = ["-map", "1:a:0"], encode.audio_args("ac3", 2, 0)
    else:
        for k, (codec, ch, rate) in enumerate(plan):
            n = info["audios"][k]["n"]
            if codec == "copy":
                sound += ["-map", f"0:a:{n}"]
            else:
                graph.append(f"[0:a:{n}]aresample=48000:async=1,apad[a{k}]")
                sound += ["-map", f"[a{k}]"]
            codecs += encode.audio_args(codec, ch, k, rate)
    subs = []
    for s in sups:
        if isinstance(s, int):
            subs += ["-map", f"0:s:{s}"]
        else:
            subs += ["-map", f"{cmd.count('-i')}:s:0"]
            cmd += ["-i", s]
    video = encode.video_args(fps, keys=[c for c in chapters if c > 0], bitrate=int(bitrate))
    video[video.index("medium")] = "veryfast" if quick else "fast"
    cmd += ["-filter_complex", ";".join(graph), "-map", "[v]", *sound, *subs, *video, *codecs]
    if subs:
        cmd += ["-c:s", "copy"]
    cmd += ["-streamid", f"0:{VIDEO_PID}"]
    for k in range(len(plan)):
        cmd += ["-streamid", f"{1 + k}:{AUDIO_PID + k}"]
    for k in range(len(sups)):
        cmd += ["-streamid", f"{1 + len(plan) + k}:{PG_PID + k}"]
    cmd += ["-t", f"{seconds:.3f}", "-max_muxing_queue_size", "4096", "-f", "mpegts", "-mpegts_m2ts_mode", "1",
            "-mpegts_pmt_start_pid", PMT_PID, out]
    run.ffmpeg(cmd, seconds, progress)
