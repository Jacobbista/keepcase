"""The disc's menus: every page drawn once, used both by the preview and by the disc."""
import colorsys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import media

HERE = Path(__file__).resolve().parent
W, H, U = 1920, 1080, 19.2
SIZE = 8                                            # chapters on a page
TEXT = {
    "it": {"play": "Guarda il film", "chapters": "Capitoli", "setup": "Audio e sottotitoli", "extra": "Extra",
           "audio": "Audio", "subs": "Sottotitoli", "off": "Nessuno", "back": "Torna al menu", "chapter": "Capitolo",
           "next": "Avanti", "prev": "Indietro", "track": "Traccia"},
    "en": {"play": "Play film", "chapters": "Chapters", "setup": "Audio and subtitles", "extra": "Extras",
           "audio": "Audio", "subs": "Subtitles", "off": "Off", "back": "Back to menu", "chapter": "Chapter",
           "next": "Next", "prev": "Previous", "track": "Track"},
    "es": {"play": "Ver la película", "chapters": "Capítulos", "setup": "Audio y subtítulos", "extra": "Extras",
           "audio": "Audio", "subs": "Subtítulos", "off": "Ninguno", "back": "Volver al menú", "chapter": "Capítulo",
           "next": "Siguiente", "prev": "Anterior", "track": "Pista"},
    "fr": {"play": "Lire le film", "chapters": "Chapitres", "setup": "Audio et sous-titres", "extra": "Bonus",
           "audio": "Audio", "subs": "Sous-titres", "off": "Aucun", "back": "Retour au menu", "chapter": "Chapitre",
           "next": "Suivant", "prev": "Précédent", "track": "Piste"},
    "de": {"play": "Film starten", "chapters": "Kapitel", "setup": "Ton und Untertitel", "extra": "Extras",
           "audio": "Ton", "subs": "Untertitel", "off": "Aus", "back": "Zurück zum Menü", "chapter": "Kapitel",
           "next": "Weiter", "prev": "Zurück", "track": "Spur"},
    "pt": {"play": "Ver o filme", "chapters": "Capítulos", "setup": "Áudio e legendas", "extra": "Extras",
           "audio": "Áudio", "subs": "Legendas", "off": "Nenhuma", "back": "Voltar ao menu", "chapter": "Capítulo",
           "next": "Próximo", "prev": "Anterior", "track": "Faixa"}}
# the names of the tracks' languages, in the order of TEXT
NAMES = {"ita": ("Italiano", "Italian", "Italiano", "Italien", "Italienisch", "Italiano"),
         "eng": ("Inglese", "English", "Inglés", "Anglais", "Englisch", "Inglês"),
         "fre": ("Francese", "French", "Francés", "Français", "Französisch", "Francês"),
         "ger": ("Tedesco", "German", "Alemán", "Allemand", "Deutsch", "Alemão"),
         "spa": ("Spagnolo", "Spanish", "Español", "Espagnol", "Spanisch", "Espanhol"),
         "jpn": ("Giapponese", "Japanese", "Japonés", "Japonais", "Japanisch", "Japonês"),
         "por": ("Portoghese", "Portuguese", "Portugués", "Portugais", "Portugiesisch", "Português"),
         "rus": ("Russo", "Russian", "Ruso", "Russe", "Russisch", "Russo"),
         "chi": ("Cinese", "Chinese", "Chino", "Chinois", "Chinesisch", "Chinês"),
         "kor": ("Coreano", "Korean", "Coreano", "Coréen", "Koreanisch", "Coreano"),
         "dut": ("Olandese", "Dutch", "Neerlandés", "Néerlandais", "Niederländisch", "Holandês"),
         "pol": ("Polacco", "Polish", "Polaco", "Polonais", "Polnisch", "Polonês"),
         "swe": ("Svedese", "Swedish", "Sueco", "Suédois", "Schwedisch", "Sueco"),
         "dan": ("Danese", "Danish", "Danés", "Danois", "Dänisch", "Dinamarquês")}
NAMES |= {other: NAMES[code] for other, code in (("fra", "fre"), ("deu", "ger"), ("zho", "chi"), ("nld", "dut"))}


def font(name, size, weight=400):
    f = ImageFont.truetype(str(HERE / "assets" / "fonts" / f"{name}.ttf"), max(8, round(size)))
    try:
        axes = f.get_variation_axes()
        f.set_variation_by_axes([weight if b"eight" in (a["name"] if isinstance(a["name"], bytes)
                                                        else a["name"].encode()) else a["default"] for a in axes])
    except OSError:
        pass
    return f


# ---- colours: taken from the picture, corrected until they can be read ------------------------------

WHITE, DARK = (255, 255, 255), (12, 18, 28)


def lum(c):
    v = [x / 255 for x in c]
    v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contrast(a, b):
    x, y = lum(a), lum(b)
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


def ink(c):
    return WHITE if contrast(c, WHITE) >= 4.5 else DARK


def mix(a, b, p):
    return tuple(x * (1 - p) + y * p for x, y in zip(a, b))


def hls(c):
    return colorsys.rgb_to_hls(*(x / 255 for x in c))


def rgb(h, l, s):
    return tuple(255 * v for v in colorsys.hls_to_rgb(h % 1, l, s))


def hexed(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in c)


def unhex(s):
    return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))


def under(tpl, look):
    return [mix(look["low"], (6, 16, 30), 0.9), (247, 244, 238), mix(look["all"], (10, 18, 32), 0.69), look["low"],
            mix(look["all"], (8, 6, 20), 0.7), mix(look["low"], (5, 6, 9), 0.94), (14, 14, 16),
            mix(look["all"], (6, 9, 26), 0.72), (12, 24, 42)][tpl]              # (the last: the other pages)


def fit(c, tpl, look):
    """The same hue at the nearest lightness that stands out from the picture (3:1) with a readable label."""
    h, l, s = hls(c)
    u = under(tpl, look)
    for i in range(0, 100):
        for v in (l + i / 100, l - i / 100):
            if 0.04 <= v <= 0.97:
                x = tuple(round(k) for k in (rgb(h, v, s) if i else c))
                if contrast(x, u) >= 3 and contrast(x, ink(x)) >= 4.5:
                    return x
    return ink(u)


def palette(images):
    px = [p for im in images for p in im.resize((64, 36)).get_flattened_data()]
    low = [p for i, p in enumerate(px) if i % 2304 >= 1408]
    mean = tuple(sum(p[k] for p in px) / len(px) for k in range(3))
    lowm = tuple(sum(p[k] for p in low) / len(low) for k in range(3))
    bins = {}
    for p in px:
        ch = (max(p) - min(p)) / 255
        h, l, _ = hls(p)
        if l > 0.06 and ch > 0.07:
            b = bins.setdefault(int(h * 24) % 24, [0, 0, 0, 0])
            w = ch ** 1.6
            b[0] += w
            for k in range(3):
                b[k + 1] += p[k] * w
    out = []
    for b in sorted(bins.values(), reverse=True):
        if b[0] <= len(px) * 0.0004:
            break
        h, l, s = hls(tuple(v / b[0] for v in b[1:]))
        if all(min(abs(o[0] - h), 1 - abs(o[0] - h)) > 0.078 for o in out):
            out.append((h, min(0.62, max(0.34, l)), max(s, 0.42)))
        if len(out) == 3:
            break
    if not out:
        out.append((hls(mean)[0], 0.5, 0.12))
    out.append((out[0][0] + 0.5, 0.48, 0.55))
    colours = sorted((rgb(*o) for o in out), key=lambda c: -hls(c)[2] * min(contrast(c, mean), 4))
    return {"pal": [hexed(c) for c in colours], "low": lowm, "all": mean}


# ---- pages ------------------------------------------------------------------------------------------

class Button:
    def __init__(self, ident, x, y, selected, pressed, action, audio=None, sub=None, label=""):
        self.id, self.x, self.y, self.selected, self.pressed = ident, round(x), round(y), selected, pressed
        self.action, self.audio, self.sub, self.label = action, audio, sub, label


class Page:
    def __init__(self, ident, image, buttons, moving=False, layers=None):
        self.id, self.image, self.buttons, self.moving, self.layers = ident, image, buttons, moving, layers


_measure = ImageDraw.Draw(Image.new("RGBA", (4, 4)))


def width(text, f):
    return _measure.textlength(text, font=f)


def shorten(text, f, room):
    if width(text, f) <= room:
        return text
    while text and width(text + "…", f) > room:
        text = text[:-1]
    return text.rstrip() + "…"


def box(text, f, w, h, fill, colour, pad, align="l"):
    im = Image.new("RGBA", (round(w), round(h)), (*map(round, fill), 255))
    d = ImageDraw.Draw(im)
    if align == "l":
        d.text((pad, h / 2), text, font=f, fill=tuple(map(round, colour)), anchor="lm")
    else:
        d.text((w / 2, h / 2), text, font=f, fill=tuple(map(round, colour)), anchor="mm")
    return im


def label_button(d, ident, text, x, y, f, colour, on, action, pad=1.4 * U, w=None, h=None, room=None, **k):
    """Text on the page (`colour`), and the box that shows it selected (`on`: fill, ink)."""
    text = shorten(text, f, room) if room else text
    w, h = w or width(text, f) + 2 * pad, h or f.size * 1.5 + 0.7 * U
    d.text((x + pad, y + h / 2), text, font=f, fill=colour, anchor="lm")
    return Button(ident, x, y, box(text, f, w, h, on[0], on[1], pad), box(text, f, w, h, on[1], on[0], pad),
                  action, label=text, **k), w, h


def wrap_title(text, name, weight, size, room, lines=2):
    """The title in at most `lines` lines, smaller until it fits."""
    while True:
        f, out, cur = font(name, size, weight), [], ""
        for word in text.split() or [" "]:
            if cur and width(cur + " " + word, f) > room:
                out.append(cur)
                cur = word
            else:
                cur = (cur + " " + word).strip()
        out.append(cur)
        if (len(out) <= lines and all(width(x, f) <= room for x in out)) or size < 34:
            return f, [shorten(x, f, room) for x in out[:lines]]
        size *= 0.93


def heading(p, room, high, name, weight, size, colour):
    """The title, or its picture, as an image."""
    if p.get("logo"):
        try:
            im = Image.open(p["logo"]).convert("RGBA")
        except OSError as e:
            raise media.MediaError("not_image", str(e))
        im = im.crop(im.getbbox() or (0, 0, *im.size))
        k = min(room / im.width, high / im.height)
        return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    f, lines = wrap_title(p["title"], name, weight, size, room)
    step = f.size * 1.12
    im = Image.new("RGBA", (round(max(width(x, f) for x in lines)) + 12, round(step * len(lines) + f.size * 0.2)))
    d = ImageDraw.Draw(im)
    for i, x in enumerate(lines):
        d.text((2, step * i), x, font=f, fill=colour)
    return im


# the title's letters: file, weight, size compared with the others
FONTS = {"gelasio": ("Gelasio", 400, 1), "inter": ("Inter", 300, 1), "bold": ("Inter", 800, 0.95), "cinzel": ("Cinzel", 600, 0.95),
         "bebas": ("BebasNeue", 400, 1.35), "playfair": ("PlayfairDisplay", 600, 1), "limelight": ("Limelight", 400, 1),
         "elite": ("SpecialElite", 400, 0.95), "creepster": ("Creepster", 400, 1.25), "orbitron": ("Orbitron", 700, 0.85),
         "rye": ("Rye", 400, 0.95), "pacifico": ("Pacifico", 400, 1), "monoton": ("Monoton", 400, 0.95), "vt323": ("VT323", 400, 1.35)}
OWN = ["gelasio", "gelasio", "inter", "bold", "monoton", "bebas", "elite", "vt323"]      # each style's own
STYLES = len(OWN)


def readable(name, text):
    """Whether the letters have every character of the title."""
    f = font(name, 60)
    none = bytes(f.getmask("\uffff"))
    return all(c.isspace() or bytes(f.getmask(c)) != none for c in set(text))


def glow(im, colour, size):
    """`im` on its own light."""
    pad = round(size * 3)
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (*map(round, colour), 0))
    shape = Image.new("L", out.size)
    shape.paste(im.getchannel("A"), (pad, pad))
    near, far = shape.filter(ImageFilter.GaussianBlur(size * 0.35)), shape.filter(ImageFilter.GaussianBlur(size))
    out.putalpha(ImageChops.add(near.point(lambda v: v * 0.75), far.point(lambda v: min(255, v * 1.3))))
    out.alpha_composite(im, (pad, pad))
    return out, pad


def chosen(p, look, tpl):
    return fit(unhex(p["color"]) if p.get("color") else unhex(look["pal"][min(p.get("col", 0), len(look["pal"]) - 1)]),
               tpl, look)


def main_page(p, look, links, t):
    """The main page in three layers (what is behind, the title, the items), so that they can come in one by one."""
    tpl = p["tpl"]
    mc = chosen(p, look, tpl)
    mi, pad = ink(mc), 1.4 * U
    key = p.get("font") if p.get("font") in FONTS else OWN[tpl]
    if not readable(FONTS[key][0], p["title"]):
        key = "gelasio"
    name, weight, k = FONTS[key]
    plain = not p.get("logo")
    under_, items = (Image.new("RGBA", (W, H), (0, 0, 0, 0)) for _ in range(2))
    d = ImageDraw.Draw(under_)
    face, size = ("VT323", 3.5 * U) if tpl == 7 else ("Inter", (2 if tpl == 5 else 2.5) * U)
    colour, on, f, vertical = (255, 255, 255, 255), (mc, mi), font(face, size), tpl in (1, 6, 7)
    room = [W - 10 * U, 0.38 * W - 6 * U, W - 12 * U, 0.5 * W, W - 12 * U, W - 12 * U, 0.3 * W - 6.8 * U, 0.42 * W][tpl]

    def row_width():
        return sum(width(x[1], f) + 2 * pad for x in links) + 0.6 * U * (len(links) - 1)

    def title(wide, high, big, ink_="white"):
        return heading({**p, "title": p["title"].upper() if tpl == 5 else p["title"]}, wide, high, name, weight, big * k, ink_)
    if not vertical:
        while row_width() > room and f.size > 26:
            f = font(face, f.size - 2)
    while vertical and max(width(x[1], f) for x in links) > room - 2 * pad and f.size > 26:
        f = font(face, f.size - 2)
    h = f.size * 1.5 + 0.7 * U

    def shade(start, full, top, tint):
        ramp = Image.new("L", (1, H))
        ramp.putdata([round(top * max(0, min(1, (v - start) / (full - start)))) for v in range(H)])
        under_.paste(Image.new("RGBA", (W, H), (*tint, 255)), (0, 0), ramp.resize((W, H)))
    if tpl == 0:
        head = title(W - 14 * U, 17 * U, 6.6 * U)
        y = H - 4.5 * U - h
        top = y - 2 * U - head.height
        shade(top - 9 * U, max(top + 0.35 * head.height, 1), 232, (6, 16, 30))
        at, x = (5 * U + (pad if plain else 0), max(0, top)), 5 * U
    elif tpl == 1:
        d.rectangle((0, 0, 0.38 * W, H), fill=(247, 244, 238, 255))
        head = title(room - pad, 22 * U, 5.2 * U, (29, 35, 44))
        y0 = (H - head.height - 4 * U - len(links) * (h + 0.6 * U)) / 2
        at, x, y, colour = (3 * U + pad, y0), 3 * U, y0 + head.height + 4 * U, (29, 35, 44, 255)
    elif tpl in (2, 4):
        under_.paste((10, 18, 32, 176) if tpl == 2 else (8, 6, 20, 178), (0, 0, W, H))
        head = title(W - 16 * U, 26 * U, 8 * U)
        y = (H + head.height + 4 * U - h) / 2
        at, x = ((W - head.width) / 2, y - 4 * U - head.height), (W - row_width()) / 2
        if tpl == 4:
            line = Image.new("RGBA", (round(max(head.width, row_width()) * 0.9), 5), (255, 255, 255, 255))
            line, m = glow(line, mc, 14)
            under_.alpha_composite(line, ((W - line.width) // 2, round(y - 2 * U - m)))
            if plain:
                head, m = glow(head, mc, 26)
                at = (at[0] - m, at[1] - m)
    elif tpl == 3:
        head = title(W * 0.9 - 6 * U - row_width() - 3 * U, 8 * U, 3.8 * U, mi)
        tall, y1 = max(head.height, h) + 4.8 * U, H * 0.93
        d.rectangle((0.05 * W, y1 - tall, 0.95 * W, y1), fill=(*map(round, mc), 255))
        at = (0.05 * W + 3 * U, y1 - tall / 2 - head.height / 2)
        x, y, colour, on = 0.95 * W - 3 * U - row_width(), y1 - tall / 2 - h / 2, (*map(round, mi), 255), (mi, mc)
    elif tpl == 5:                                  # a film poster: a very large title, a thin line, the items as credits
        head = title(W - 12 * U, 24 * U, 11 * U)
        y = H - 4 * U - h
        top = y - 2.4 * U - head.height
        shade(top - 14 * U, max(top + 0.2 * head.height, 1), 240, (5, 6, 9))
        d.rectangle(((W - row_width()) / 2, y - 1.2 * U, (W + row_width()) / 2, y - 1.2 * U + 2), fill=(*map(round, mc), 255))
        at, x = ((W - head.width) / 2, max(0, top)), (W - row_width()) / 2
    elif tpl == 6:                                  # a strip of film, each item in a frame
        x0, x1 = 0.66 * W, 0.96 * W
        d.rectangle((x0, 0, x1, H), fill=(14, 14, 16, 255))
        for n in range(15):
            for side in (x0 + 14, x1 - 14 - 34):
                d.rounded_rectangle((side, n * 76 - 14, side + 34, n * 76 + 34), 7, fill=(0, 0, 0, 0))
        head = title(0.58 * W - 5 * U, 26 * U, 6.6 * U)
        shade_, m = glow(head, (0, 0, 0), 22)
        head, at = shade_, (4 * U - m, H - 6 * U - head.height - m)
        step, room = min(12 * U, (H - 6 * U) / len(links)), x1 - x0 - 2 * 3.4 * U
        x, y = x0 + 3.4 * U, (H - step * len(links)) / 2 + (step - h) / 2
        for n in range(len(links) + 1):
            ly = (H - step * len(links)) / 2 + n * step
            d.rectangle((x0 + 3.2 * U, ly - 2, x1 - 3.2 * U, ly + 1), fill=(120, 120, 124, 255))
    else:                                           # a video cassette
        under_.paste((8, 12, 34, 168), (0, 0, W, H))
        for ly in range(0, H, 5):
            d.rectangle((0, ly, W, ly + 1), fill=(0, 0, 0, 205))
        big = font("VT323", 3.6 * U)
        d.text((W - 5 * U, 5 * U), "PLAY", font=big, fill="white", anchor="rm")
        a = W - 5 * U - width("PLAY", big) - 1.2 * U
        d.polygon(((a - 32, 5 * U - 20), (a, 5 * U), (a - 32, 5 * U + 20)), fill="white")
        d.text((W - 5 * U, H - 5 * U), "SP  0:00:00", font=big, fill="white", anchor="rm")
        head = title(W - 24 * U, 22 * U, 7 * U)
        at, x, y = (5 * U + (pad if plain else 0), 5 * U), 5 * U, H - 4 * U - len(links) * (h + 0.4 * U)
    d = ImageDraw.Draw(items)
    buttons = []
    gap = (step - h) if tpl == 6 else 0.6 * U
    for ident, text, link in links:
        b, w, _ = label_button(d, ident, text, x, y, f, colour, on, pad=pad, room=room - 2 * pad if vertical else None,
                               w=room if vertical else None, h=h, **link)
        buttons.append(b)
        if vertical:
            y += h + gap
        else:
            x += w + gap
    at = (round(max(-head.width + 1, at[0])), round(at[1]))
    whole = under_.copy()
    paste(whole, head, at)
    whole.alpha_composite(items)
    return Page("main", whole, buttons, True, (under_, head, at, items))


def paste(to, im, at):
    """alpha_composite that lets the picture go over the edges."""
    x, y = at
    im = im.crop((max(0, -x), max(0, -y), min(im.width, W - x), min(im.height, H - y)))
    if im.width > 0 and im.height > 0:
        to.alpha_composite(im, (max(0, x), max(0, y)))


# ---- the menu coming in: the background from black, then the title, then the items ------------------

ENTRY = 2.4                                         # seconds
ANIMATIONS = ("none", "fade", "slide", "zoom", "light")


def step_of(t, start, end):
    v = max(0, min(1, (t - start) / (end - start)))
    return 1 - (1 - v) ** 3


def faded(im, k):
    if k >= 1:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: round(v * k)))
    return im


def entrance(page, kind, t):
    """What is over the background `t` seconds after the menu opens (the interface does the same in its styles)."""
    under_, head, at, items = page.layers
    out = Image.new("RGBA", (W, H), (0, 0, 0, round(255 * (1 - step_of(t, 0, 0.8)))))
    out.alpha_composite(faded(under_, step_of(t, 0.2, 0.9)))
    k, x, y = step_of(t, 0.5, 1.6), *at
    if kind == "slide":
        y += round(90 * (1 - k))
    if kind == "zoom" and k < 1:
        z = 1.22 - 0.22 * k
        big = head.resize((round(head.width * z), round(head.height * z)), Image.BILINEAR)
        x, y, head = x - (big.width - head.width) // 2, y - (big.height - head.height) // 2, big
    paste(out, faded(head, k), (x, y))
    out.alpha_composite(faded(items, step_of(t, 1.4, 2.2)))
    return out


SWEEP = 1.6                                         # seconds a ray of light takes to cross the title


def ray(page, k):
    """The light on the title, `k` from 0 to 1 of its way (a picture as large as the title)."""
    head = page.layers[1]
    band, x = head.height * 0.5 + 60, -0.3 * head.width + k * 1.6 * head.width
    line = Image.new("L", (head.width, 1))
    line.putdata([round(235 * max(0, 1 - abs(v - x) / band)) for v in range(head.width)])
    lit = line.resize(head.size).transform(head.size, Image.AFFINE, (1, 0.35, 0, 0, 1, 0), Image.BILINEAR)
    solid = head.getchannel("A").point(lambda v: 255 if v > 200 else round(v * 0.25))
    dark = lum(head.resize((1, 1), Image.BOX, reducing_gap=None).convert("RGB").getpixel((0, 0))) < 0.05
    out = Image.new("RGBA", head.size, (150, 170, 205, 0) if dark else (255, 236, 190, 0))
    out.putalpha(ImageChops.multiply(lit, solid))
    return out


KIND = {"it": {"forced": "solo parti straniere", "sdh": "per non udenti", "comment": "commento", "described": "descrizione per non vedenti", "full": "completi"},
        "en": {"forced": "foreign parts only", "sdh": "for the hard of hearing", "comment": "commentary", "described": "audio description", "full": "full"},
        "es": {"forced": "solo partes extranjeras", "sdh": "para sordos", "comment": "comentario", "described": "audiodescripción", "full": "completos"},
        "fr": {"forced": "passages étrangers seulement", "sdh": "pour malentendants", "comment": "commentaire", "described": "audiodescription", "full": "complets"},
        "de": {"forced": "nur fremdsprachige Teile", "sdh": "für Hörgeschädigte", "comment": "Kommentar", "described": "Audiodeskription", "full": "vollständig"},
        "pt": {"forced": "só partes estrangeiras", "sdh": "para surdos", "comment": "comentário", "described": "audiodescrição", "full": "completas"}}
SOUND = {1: "mono", 2: "stereo", 6: "5.1", 7: "6.1", 8: "7.1"}


def track_names(tracks, lang):
    """What each track is called: its language, and what sets it apart from the others of that language."""
    t, at = TEXT[lang], list(TEXT).index(lang)
    base = [x["lang"] in NAMES and NAMES[x["lang"]][at] or f"{t['track']} {i}" for i, x in enumerate(tracks, 1)]
    out = []
    for i, x in enumerate(tracks):
        alike = [j for j, b in enumerate(base) if b == base[i]]
        extra = [KIND[lang][x["use"]]] if x.get("use") else []
        if len(alike) > 1:
            said = x.get("said", "")
            if said and not extra and [tracks[j].get("said", "") for j in alike].count(said) == 1:
                extra.append(said)
            if x.get("ch") and len({tracks[j].get("ch") for j in alike}) > 1:
                extra.append(SOUND.get(x["ch"], str(x["ch"])))
            if not extra and any(tracks[j].get("use") for j in alike) and x.get("how"):
                extra.append(KIND[lang]["full"])
        out.append(base[i] + (f" ({', '.join(extra)})" if extra else ""))
    return [f"{x}, {out[:i + 1].count(x)}" if out.count(x) > 1 else x for i, x in enumerate(out)]


def moves(buttons):
    """Where the arrow keys go from each button: the nearest one that way."""
    out = {}
    for a in buttons:
        aw, ah = a.selected.size
        ax, ay, out[a.id] = a.x + aw / 2, a.y + ah / 2, {}
        for name, vx, vy in (("up", 0, -1), ("down", 0, 1), ("left", -1, 0), ("right", 1, 0)):
            best = None
            for b in buttons:
                dx, dy = b.x + b.selected.width / 2 - ax, b.y + b.selected.height / 2 - ay
                along, off = dx * vx + dy * vy, abs(dx * vy) + abs(dy * vx)
                if b is not a and along > 8 and (not vx or off < ah):
                    best = min(best or (1e9, ""), (along + off * 0.6, b.id))
            if best:
                out[a.id][name] = best[1]
    return out


def build(p, audios, subs, chapters, extras, back, look, thumb, first=False):
    """All the pages, or only the main one (`first`). `back`: a picture of the background;
    `thumb(kind, n)`: a 420 x 236 picture."""
    t, lang = TEXT[p["lang"]], p["lang"]
    on = p["pages"]
    links = [("play", t["play"], {"action": "title:1"})]
    if on["chapters"] and len(chapters) > 1:
        links.append(("chapters", t["chapters"], {"action": "menu:chapters1"}))
    choice = len(audios) > 1 or subs
    if on["setup"] and choice:
        links.append(("setup", t["setup"], {"action": "menu:setup_1_0"}))
    if on["extra"] and extras:
        links.append(("extra", t["extra"], {"action": "menu:extra"}))
    pages = [main_page(p, look, links, t)]
    if first:
        return pages
    dark = Image.blend(back.filter(ImageFilter.GaussianBlur(14)), Image.new("RGB", (W, H), (8, 19, 34)), 0.85)
    mc = chosen(p, look, STYLES)
    look_on, big, f, small = (mc, ink(mc)), font("Inter", 4 * U, 600), font("Inter", 2.5 * U), font("Inter", 1.8 * U)

    def sheet(title):
        im = dark.convert("RGBA")
        d = ImageDraw.Draw(im)
        d.text((5 * U, 4 * U), title, font=big, fill="white")
        return im, d
    back_y = H - 4.5 * U - f.size * 1.5

    def grid(ident, title, cells, foot):
        im, d = sheet(title)
        buttons, cw, gap = [], 420, 27
        for i, (bid, text, picture, link) in enumerate(cells):
            x, y = 5 * U + (i % 4) * (cw + gap), 11.5 * U + (i // 4) * 320
            text = shorten(text, small, cw - 24)
            im.paste(picture, (round(x), round(y)))
            d.text((x + 10, y + 262), text, font=small, fill="white", anchor="lm")
            pics = []
            for fill, colour in (look_on, look_on[::-1]):
                b = Image.new("RGBA", (cw + 16, 304), (0, 0, 0, 0))
                bd = ImageDraw.Draw(b)
                bd.rectangle((0, 0, cw + 15, 303), outline=(*map(round, fill), 255), width=8)
                bd.rectangle((0, 244, cw + 15, 303), fill=(*map(round, fill), 255))
                bd.text((18, 270), text, font=small, fill=(*map(round, colour), 255), anchor="lm")
                pics.append(b)
            buttons.append(Button(bid, x - 8, y - 8, *pics, label=text, **link))
        x = 5 * U
        for bid, text, action in foot:
            b, w, _ = label_button(d, bid, text, x, back_y, f, "white", look_on, action)
            buttons.append(b)
            x += w + U
        return Page(ident, im, buttons)

    if len(chapters) > 1 and on["chapters"]:
        count = -(-len(chapters) // SIZE)
        for n in range(1, count + 1):
            part = range((n - 1) * SIZE, min(len(chapters), n * SIZE))
            foot = [("back", t["back"], "menu:main:chapters")]
            foot += [("prev", t["prev"], f"menu:chapters{n - 1}")] if n > 1 else []
            foot += [("next", t["next"], f"menu:chapters{n + 1}")] if n < count else []
            pages.append(grid(f"chapters{n}", t["chapters"] + (f"  {n}/{count}" if count > 1 else ""),
                              [(f"c{i + 1}", f"{t['chapter']} {i + 1}", thumb("chapter", i),
                                {"action": f"chapter:1:{i + 1}"}) for i in part], foot))
    if on["extra"] and extras:
        pages.append(grid("extra", t["extra"],
                          [(f"x{i}", e["name"], thumb("extra", i), {"action": f"title:{i + 2}"})
                           for i, e in enumerate(extras[:8])], [("back", t["back"], "menu:main:extra")]))
    if on["setup"] and choice:
        an, sn = p["audio_names"], [t["off"]] + p["sub_names"]
        for a in range(1, len(audios) + 1):
            for s in range(0, len(subs) + 1):
                im, d = sheet(t["setup"])
                buttons = []
                for col, (name, names, now) in enumerate(((t["audio"], an, a - 1), (t["subs"], sn, s))):
                    x = 5 * U + col * 44 * U
                    d.text((x + 1.4 * U, 11.5 * U), name, font=font("Inter", 2.2 * U), fill=(178, 190, 206), anchor="lm")
                    step = min(5 * U, (back_y - 15 * U) / max(1, len(names)))
                    for i, text in enumerate(names):
                        aa, ss = (i + 1, s) if col == 0 else (a, i)
                        y = 13.5 * U + i * step
                        if i == now:
                            cx, cy = x + 38 * U, y + 2.2 * U
                            d.line((cx, cy, cx + 12, cy + 13, cx + 36, cy - 16), fill="white", width=6, joint="curve")
                        b, _, _ = label_button(d, f"{'as'[col]}{i}", text, x, y, f, "white", look_on,
                                               f"menu:setup_{aa}_{ss}:{'as'[col]}{i}", w=36 * U, room=33 * U,
                                               audio=aa, sub=ss, h=min(4.4 * U, step - 4))
                        buttons.append(b)
                b, _, _ = label_button(d, "back", t["back"], 5 * U, back_y, f, "white", look_on, "menu:main:setup")
                buttons.append(b)
                pages.append(Page(f"setup_{a}_{s}", im, buttons))
    return pages
