// What the person chose, and what follows from it.
const calm = matchMedia("(prefers-reduced-motion:reduce)").matches,
  GB = 25.025,
  MAX = 36,
  BG = ["still", "scene", "zoom", "atm", "file"],
  MUS = ["", "scene", "piano", "orch", "arch", "own"],
  FX = ["none", "hall", "vinyl", "far"],
  AN = ["none", "fade", "slide", "zoom", "light"],
  FO = [
    "",
    "gelasio",
    "inter",
    "bold",
    "cinzel",
    "bebas",
    "playfair",
    "limelight",
    "elite",
    "creepster",
    "orbitron",
    "rye",
    "pacifico",
    "monoton",
    "vt323",
  ],
  FF = [
    "",
    "Gelasio",
    "Inter",
    "Inter",
    "Cinzel",
    "BebasNeue",
    "PlayfairDisplay",
    "Limelight",
    "SpecialElite",
    "Creepster",
    "Orbitron",
    "Rye",
    "Pacifico",
    "Monoton",
    "VT323",
  ];
const S = {
  tab: 0,
  // "lang" and "about" are pages too; true is the first page, false a project or a disc image
  home: true,
  small: [],
  disc: null, // the image saved from this project
  stopping: false,
  from: "", // the button of the first page that is loading
  projects: null,
  image: null,
  pid: "",
  burned: null,
  version: "",
  lang: "en",
  step: 0,
  film: null,
  audios: [],
  subs: [],
  extras: [],
  title: "",
  logo: false,
  tpl: 0,
  col: 0,
  cust: null,
  bg: calm ? "still" : "scene",
  t: 0,
  tb: 0,
  atm: 0,
  mus: "scene",
  fx: 0,
  fade: true,
  font: "",
  anim: 1,
  names: {},
  snd: null,
  quiet: false,
  pace: null,
  mute: false,
  on: { chapters: true, setup: true, extra: true },
  file: {},
  err: {},
  plan: null,
  menu: null,
  back: null,
  paused: calm,
  pages: null,
  page: "main",
  foc: "",
  pick: [1, 0],
  watch: null,
  drives: null,
  drive: "",
  test: false,
  hold: "",
  news: null,
  looking: false,
  job: { stage: "idle" },
  undo: null,
  fresh: "",
  load: "",
  error: null,
};
const LANGS = Object.keys(T);
const t = () => T[S.lang],
  $ = (q, e = document) => e.querySelector(q),
  $$ = (q, e = document) => [...e.querySelectorAll(q)],
  esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const num = (n) => new Intl.NumberFormat(S.lang, { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(n),
  u = (p) => p + (p.includes("?") ? "&" : "?") + "k=" + KEY;
const hms = (s) =>
    `${Math.floor(s / 3600)}:${String(Math.floor(s / 60) % 60).padStart(2, "0")}:${String(Math.floor(s % 60)).padStart(2, "0")}`,
  dur = (s) =>
    s < 3600
      ? `${Math.max(1, Math.round(s / 60))} min`
      : `${Math.floor(s / 3600)} h ${Math.round((s % 3600) / 60)} min`;
class Oops extends Error {
  constructor(c, d) {
    super(c);
    this.code = c;
    this.detail = d;
  }
}
async function ask(name, q = {}) {
  let r;
  try {
    r = await fetch("/api/" + name, { method: "POST", headers: { "X-Key": KEY }, body: JSON.stringify(q) });
  } catch {
    throw new Oops("gone");
  }
  const o = await r.json();
  if (!r.ok) throw new Oops(o.error, o.detail);
  return o;
}
const oops = (e) => {
  console.error(e);
  S.error = { code: e.code || "other", detail: e.detail || e.message };
};
const errText = (e) =>
    (t().err[e.code] || t().err.other) +
    (e.code == "space" || e.code == "no_lines" || e.code == "moved" ? ` ${esc(e.detail)}.` : ""),
  errBox = (e, end = "") =>
    e
      ? `<div class="warn bad" role="alert"><div>${errText(e)}${e.detail && e.code != "space" && e.code != "no_lines" && e.code != "gone" ? `<details><summary>${t().details}</summary><pre>${esc(e.detail)}</pre></details>` : ""}</div>${end}</div>`
      : "";
const combos = () => Math.max(1, S.audios.length) * (S.subs.length + 1),
  ready = () =>
    S.film &&
    combos() <= MAX &&
    (!S.film.info.audios.length || S.audios.length) &&
    (S.step == 3 || S.plan?.ok !== false);
// The scene's sound belongs to the clip that is seen: with another background there is none.
const heard = () =>
    S.bg == "atm" || (S.bg == "zoom" && S.file.K)
      ? false
      : S.bg == "file" && S.file.B
        ? !!S.file.B.info?.audios?.length
        : !!S.film.info.audios.length,
  music = () => (S.mus == "scene" && !heard() ? "" : S.mus);
const ownVid = () => S.bg == "file" && S.file.B?.info;
function project() {
  const f = S.file;
  return {
    film: S.film.id,
    audios: S.audios,
    subs: S.subs,
    names: S.names,
    extras: S.extras.map((x) => ({ id: x.id, name: x.name })),
    room: S.step == 3 ? room(inside()) : 0,
    lang: S.lang,
    tpl: S.tpl,
    font: S.font,
    animation: AN[S.anim],
    title: S.title,
    logo: S.logo && f.T ? f.T.id : null,
    col: S.col,
    color: S.cust,
    pages: S.on,
    test: S.test,
    bg:
      S.bg == "atm"
        ? { kind: "atm", atm: S.atm }
        : S.bg == "file" && f.B
          ? { kind: "file", file: f.B.id, t: S.tb }
          : S.bg == "zoom" && f.K
            ? { kind: "zoom", file: f.K.id }
            : { kind: S.bg == "file" ? "still" : S.bg, t: S.t },
    music: { kind: music(), file: f.M?.id, effect: FX[S.fx], fade: S.fade },
  };
}
// What was made last, to know whether it is still what is on the disc.
const sig = () => JSON.stringify({ ...project(), room: 0 }),
  written = () => S.job.stage == "done" && S.film && sig() == S.mark;
let later;
const soon = (ms = 40) => {
  clearTimeout(later);
  later = setTimeout(() => refresh(true), ms);
};
let planned = 0;
async function plan() {
  if (!S.film) return;
  const mine = ++planned;
  try {
    const p = await ask("plan", project());
    if (mine != planned) return;
    S.plan = p;
  } catch {
    return;
  }
  if (S.step == 0 || S.step == 3) draw();
}
// The disc in the chosen burner, and the bytes that can be written on it (0 when it tells nothing).
const inside = () => S.drives?.find((x) => x.letter == S.drive),
  room = (d) =>
    d?.ok && (d.media == 19 || (d.media == 18 && d.blank)) ? (d.media == 19 ? d.total : d.free || 0) * 2048 : 0,
  capacity = () =>
    (S.step == 3 && (room(inside()) || (S.job.stage == "done" && (S.room || S.image?.room))) / 1e9) || GB;
const used = () => (S.image ? S.image.size / 1e9 : S.film && S.plan ? S.plan.bytes / 1e9 : 0);
// A new project starts from these.
const FRESH = structuredClone(S);
