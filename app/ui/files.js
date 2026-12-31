// Files chosen or dropped.
const clean = (s) => {
  let x = s.replace(/[._]+/g, " ");
  const c = x.search(
    /[\s([]+((19|20)\d\d|2160p|1080p|720p|480p|bluray|blu-ray|bdrip|web|dvdrip|x26[45]|h26[45]|hevc|remux|ita|eng|multi)\b/i,
  );
  if (c > 1) x = x.slice(0, c);
  return x.replace(/\s+/g, " ").trim();
};
const loadText = () => {
  const m = t();
  return { ask: m.reopen, find: m.finding, copy: m.copying(S.done || 0), read: m.reading }[S.load] || "";
};
const phase = (p) => {
  S.load = p;
  if (S.step < 2) draw();
};
// A file: chosen in the system's window, or dropped (then used where it is, or copied if it cannot be found).
let asked = 0;
async function choose(kind) {
  const m = t(),
    names = { film: m.pickF, extra: m.addx, image: m.pickT, iso: m.pickI, back: m.pickB, music: m.pickM },
    mine = ++asked;
  phase("ask");
  const r = await ask("pick", { kind, title: names[kind] });
  if (mine != asked) return { old: true };
  if (r.none) return r;
  phase("read");
  if (kind == "iso") return ask("image", { chosen: r.all[0] });
  return kind == "extra" ? { all: r.all } : ask("add", { chosen: r.all[0], kind });
}
function copy(f, group) {
  return new Promise((ok, no) => {
    const x = new XMLHttpRequest();
    x.open("POST", u(`/api/copy?group=${group}&name=${encodeURIComponent(f.name)}`));
    x.setRequestHeader("X-Key", KEY);
    let was = -1;
    x.upload.onprogress = (e) => {
      const p = Math.floor((e.loaded / e.total) * 100);
      if (p != was) {
        was = S.done = p;
        if (S.load == "copy") draw();
      }
    };
    x.onload = () => {
      S.xhr = null;
      let o = {};
      try {
        o = JSON.parse(x.responseText);
      } catch {}
      x.status == 200 ? ok(o) : no(new Oops(o.error || "other", o.detail));
    };
    x.onerror = () => {
      S.xhr = null;
      no(new Oops("gone"));
    };
    x.onabort = () => {
      S.xhr = null;
      ok({ none: true });
    };
    S.xhr = x;
    S.done = 0;
    x.send(f);
    phase("copy");
  });
}
const ext = (f) => (f.name.match(/\.([^.]+)$/)?.[1] || "").toLowerCase(),
  IS = {
    video: "mkv mp4 m4v mov avi ts m2ts mts mpg mpeg vob wmv webm",
    image: "png jpg jpeg webp bmp",
    music: "mp3 m4a flac wav ogg aac wma",
    subs: "srt ass ssa vtt",
  },
  is = (f, k) => IS[k].split(" ").includes(ext(f));
async function dropped(kind, f, beside = []) {
  asked++;
  let r = { none: true };
  if (kind == "film" || kind == "extra") {
    phase("find");
    r = await ask("find", { name: f.name, size: f.size, changed: f.lastModified }).catch(() => r);
  }
  if (r.none) {
    const g = Math.random().toString(36).slice(2);
    for (const s of beside) await copy(s, g);
    r = await copy(f, g);
    if (r.none) return r;
  }
  phase("read");
  return ask("add", { chosen: r.chosen, kind });
}
// (the subtitles kept first when there are too many: English and the person's own)
const wanted = (x) =>
  x.lang == "eng" ||
  { it: ["ita"], es: ["spa"], fr: ["fre", "fra"], de: ["ger", "deu"], pt: ["por"] }[S.lang]?.includes(x.lang) ||
  false;
async function film(get) {
  S.error = null;
  S.undo = null;
  try {
    const f = await get();
    if (f.old) return;
    if (!f.none) {
      const A = f.info.audios.map((_, i) => i).slice(0, 8);
      let U = f.subs.map((x, i) => (usable(x) ? i : -1)).filter((i) => i >= 0);
      const cap = Math.floor(MAX / Math.max(1, A.length)) - 1;
      if (U.length > cap)
        U = [...U]
          .sort((a, b) => wanted(f.subs[b]) - wanted(f.subs[a]) || a - b)
          .slice(0, cap)
          .sort((a, b) => a - b);
      Object.assign(S, {
        film: f,
        home: false,
        pid: Array.from(crypto.getRandomValues(new Uint8Array(6)), (x) => x.toString(16).padStart(2, "0")).join(""),
        burned: null,
        audios: A,
        subs: U,
        extras: [],
        names: {},
        pace: null,
        mus: f.info.audios.length ? "scene" : "piano",
        title: clean(f.stem),
        t: f.scenes[1] ?? f.scenes[0] ?? 0,
        plan: null,
        fresh: "film",
        menu: null,
        small: [],
        disc: null,
        col: 0,
        cust: null,
      });
      seeing = hearing = "";
    }
  } catch (e) {
    oops(e);
  }
  S.load = "";
  draw();
  if (S.film) {
    $("main h1").focus();
    plan();
    count();
  } else $("[data-a=load]")?.focus();
}
// The lines of the tracks that do not say how many they have are counted meanwhile (the whole film is read).
async function count() {
  const f = S.film;
  if (!f || !f.subs.some((x) => x.how && x.state == null)) return;
  try {
    const r = await ask("subs", { film: f.id });
    if (r.old || S.film !== f) return;
    Object.assign(f, r);
    const gone = S.subs.filter((i) => !usable(f.subs[i]));
    S.subs = S.subs.filter((i) => usable(f.subs[i]));
    draw();
    if (gone.length) {
      plan();
      if (S.step == 1) refresh();
    }
  } catch (e) {
    console.error(e);
  }
}
async function extra(list) {
  S.error = null;
  S.over8 = false;
  for (const get of list) {
    if (S.extras.length > 7) {
      S.over8 = true;
      break;
    }
    try {
      const x = await get();
      if (!x.none && x.info) {
        S.extras = [...S.extras, { id: x.id, info: x.info, name: clean(x.stem) }];
        S.fresh = "x" + (S.extras.length - 1);
        draw();
      }
    } catch (e) {
      oops(e);
    }
  }
  S.load = "";
  draw();
  plan();
  $("[data-a=addx]")?.focus();
}
async function extras() {
  let r;
  try {
    r = await choose("extra");
  } catch (e) {
    oops(e);
    r = { none: true };
  }
  if (!r.old)
    extra(
      (r.all || []).map((c) => () => {
        phase("read");
        return ask("add", { chosen: c, kind: "extra" });
      }),
    );
}
async function own(f, get) {
  try {
    const x = await get();
    if (x.old) return;
    if (!x.none) {
      S.file[f] = x;
      S.tab = { T: 0, K: 1, B: 1, M: 2 }[f];
      if (f == "T") S.logo = true;
      if (f == "K") S.bg = "zoom";
      if (f == "B") S.bg = "file";
      if (f == "M") {
        S.mus = "own";
        S.mute = false;
      }
      if (f == "B") S.tb = 0;
    }
    S.err[f] = null;
  } catch (e) {
    S.err[f] = e;
  }
  S.load = "";
  draw();
  $(`[data-a=pick${f}]`)?.focus();
  refresh();
}
