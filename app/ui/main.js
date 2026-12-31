// What the person does, and the start.
let hover;
document.addEventListener("dragover", (e) => {
  e.preventDefault();
  const no = S.step > 1 || (S.home && S.home !== true) || (S.load && S.load != "ask");
  e.dataTransfer.dropEffect = no ? "none" : "copy";
  if (!no) document.body.classList.add("over");
  clearTimeout(hover);
  hover = setTimeout(() => document.body.classList.remove("over"), 200);
});
document.addEventListener("drop", async (e) => {
  e.preventDefault();
  document.body.classList.remove("over");
  if (S.step > 1 || (S.home && S.home !== true) || (S.load && S.load != "ask")) return;
  const L = [...e.dataTransfer.files],
    bad = () => {
      S.error = { code: "wrong", detail: "" };
      draw();
    };
  if (!L.length) return;
  if (S.step == 0) {
    const v = L.filter((f) => is(f, "video"));
    if (!S.film) v.sort((a, b) => b.size - a.size);
    const image = S.home && !v.length && L.find((f) => ext(f) == "iso");
    // (an image is as large as a disc: it is used where it is, never copied)
    if (image)
      return openImage(async () => {
        asked++;
        phase("read");
        const r = await ask("find", { name: image.name, size: image.size, changed: image.lastModified });
        if (r.none) throw new Oops("far");
        return ask("image", { chosen: r.chosen });
      });
    if (!v.length) return bad();
    S.home = false;
    if (!S.film)
      return film(() =>
        dropped(
          "film",
          v[0],
          L.filter((f) => is(f, "subs")),
        ),
      );
    return extra(v.map((f) => () => dropped("extra", f)));
  }
  const f = L[0],
    to = e.target.closest("[data-drop]")?.dataset.drop,
    k = is(f, "music") ? "M" : is(f, "image") ? (to == "T" ? "T" : "B") : is(f, "video") ? "B" : "";
  if (!k) return bad();
  S.error = null;
  own(k, () => dropped({ T: "image", B: "back", M: "music" }[k], f));
});
function visit(s, dir = 1) {
  S.hold = "";
  S.sure = null;
  $(".loupe")?.remove();
  if (S.step == 3) S.plan = null;
  S.step = s;
  S.error = null;
  S.undo = null;
  if (!busy() && !(s == 3 ? written() : S.job.stage == "done")) S.job = { stage: "idle" };
  go(dir, () => {
    $("main h1")?.focus({ preventScroll: true });
  });
  start0(s);
}
function start0(s) {
  if (s < 3 && !S.plan) plan().then(draw);
  if (s == 1) refresh().then(replay);
  if (s == 2) {
    S.pages = null;
    S.page = "main";
    S.watch = null;
    lastPage = "main";
    refresh().then(loadPages);
  }
  if (s == 3) {
    const over = S.job.stage == "done";
    if (!over) S.drives = null;
    plan();
    if (!S.menu) refresh();
    if (!busy() && !over) pace();
    drives();
  }
}
document.addEventListener("click", async (e) => {
  if (e.target.id == "cc") return hold("own");
  if (S.hold == "pip" && shot && e.target.closest("#big")) {
    const at = under(e);
    if (at) {
      S.cust = hexAt(at);
      hold("");
      refresh();
      $("[data-a=pip]")?.focus();
    }
    return;
  }
  const d = e.target.closest("[data-a],[data-s],[data-k],[data-b]");
  if (!d || d.disabled) return;
  const { a, s, k, b } = d.dataset;
  if (k) return key(k);
  if (b) {
    S.foc = b;
    return press();
  }
  if (s != null) {
    const dir = +s < S.step ? -1 : 1;
    if (+s == S.step) return;
    return visit(+s, dir);
  }
  if (a == "pip") return hold(S.hold == "pip" ? "" : "pip");
  if (S.hold == "pip") hold("");
  const foc = () => $(`[data-a="${a}"]`)?.focus(),
    snap = (k) =>
      (S.undo = {
        k,
        film: S.film,
        extras: S.extras,
        title: S.title,
        audios: S.audios,
        subs: S.subs,
        plan: S.plan,
        names: S.names,
      });
  if (a == "undo") {
    const { k, ...x } = S.undo;
    Object.assign(S, x, { undo: null });
    draw();
    plan();
    return $("main h1").focus();
  }
  S.undo = null;
  if (a.startsWith("speak-")) {
    S.lang = a.slice(6);
    ask("prefs", { lang: S.lang }).catch(() => {});
    S.home = true;
    return go(1, () => $("main h1")?.focus());
  }
  if (a == "home") return goHome();
  if (a == "about") {
    S.home = "about";
    return go(1, () => $("main h1")?.focus());
  }
  if (a == "licences") return licences();
  if (a == "web") return ask("visit", { url: d.dataset.url }).catch(oops);
  if (a == "news") return news(true);
  if (a == "renew") return renew();
  if (a == "later") {
    newsOpen(false);
    return $(".dot")?.focus();
  }
  if (a.startsWith("to-")) return ask("visit", { to: a.slice(3) }).catch(oops);
  if (a == "new") {
    S.home = false;
    return go(1, () => $("main h1")?.focus({ preventScroll: true }));
  }
  if (a == "sample")
    return film(async () => {
      S.from = "sample";
      phase("read");
      return { ...(await ask("sample")), stem: t().sampleT };
    });
  if (a == "news-open") return newsOpen(!S.news.open);
  if (a == "folder") return lookDisc({ show: true });
  if (a == "refind") {
    const r = await ask("pick", { kind: "iso", title: t().pickI }).catch(oops);
    return r?.all && lookDisc({ chosen: r.all[0] });
  }
  if (a == "image") return openImage(() => choose("iso"));
  if (a.startsWith("open-")) return openProject(a.slice(5));
  if (a.startsWith("forget-")) {
    const id = a.slice(7);
    const [, title, text, yes, no] = t().forget,
      p = S.projects.find((x) => x.id == id);
    if (!(await sure({ title: title(esc(p?.title || "Film")), text, yes, no }))) return;
    await ask("forget", { id }).catch(oops);
    return projects();
  }
  if (a == "shut") {
    if (!busy()) ask("settle").catch(() => {});
    S.error = null;
    S.over8 = false;
    if (!busy() && S.job.stage != "done") S.job = { stage: "idle" };
    draw();
    return $("main h1")?.focus();
  }
  if (/^tab\d/.test(a)) {
    S.tab = +a[3];
    return draw();
  }
  if (a == "load") return film(() => choose("film"));
  if (a == "nocopy") return S.xhr?.abort();
  if (a == "unload") {
    snap("changed");
    Object.assign(S, { film: null, extras: [], shown: 0, plan: null });
    draw();
    return $("[data-a=undo]").focus();
  }
  if (a == "addx") return extras();
  if (/^rm\d/.test(a)) {
    snap("removed");
    S.over8 = false;
    S.extras = S.extras.filter((_, i) => i != a.slice(2));
    draw();
    plan();
    return $("[data-a=undo]")?.focus();
  }
  if (/^pick/.test(a)) return own(a[4], () => choose({ T: "image", K: "image", B: "back", M: "music" }[a[4]]));
  if (a == "pause") {
    S.paused = !S.paused;
    draw();
    return foc();
  }
  if (a == "mute") {
    S.mute = !S.mute;
    draw();
    return foc();
  }
  if (/^mus/.test(a)) {
    S.mus = MUS[a[3]];
    S.mute = false;
    draw();
    foc();
    return refresh();
  }
  if (/^fx/.test(a)) {
    S.fx = +a[2];
    draw();
    foc();
    return refresh();
  }
  if (/^fo\d/.test(a)) {
    S.font = FO[+a.slice(2)];
    draw();
    foc();
    return refresh();
  }
  if (/^an\d/.test(a)) {
    S.anim = +a[2];
    draw();
    replay();
    return;
  }
  if (a == "replay") return replay();
  if (/^col/.test(a)) {
    S.col = +a[3];
    S.cust = null;
    draw();
    foc();
    return refresh();
  }
  if (/^tpl/.test(a)) S.tpl = +a[3];
  if (/^logo/.test(a)) S.logo = a == "logo1";
  if (/^bg\d/.test(a)) S.bg = BG[a[2]];
  if (/^sc\d/.test(a)) {
    S.t = S.film.scenes[a[2]];
    S.file.K = null;
  }
  if (/^at\d/.test(a)) S.atm = +a[2];
  if (/^(tpl|logo|bg\d|sc\d|at\d)/.test(a)) {
    draw();
    foc();
    return refresh();
  }
  if (a == "burn") {
    S.error = null;
    S.job = { stage: "idle" };
    ask("settle").catch(() => {});
    S.sure = { disc: inside(), yes: false };
    draw();
    return $("main h1").focus();
  }
  if (a == "no") {
    S.sure = null;
    draw();
    return $("[data-a=burn]").focus();
  }
  if (a == "yes") return start("burn");
  if (a == "iso") return start(a);
  if (a == "stop") {
    const [title, text, yes, no] = t().stopQ;
    if (!(await sure({ title, text, yes, no })) || !busy() || writingNow()) return;
    S.stopping = true;
    draw();
    return ask("cancel").catch(oops);
  }
  if (a == "reburn" || a == "whole") {
    if (a == "whole") {
      S.test = false;
      S.pace = null;
      plan();
    }
    ask("settle").catch(() => {});
    S.job = { stage: "idle" };
    draw();
    pace();
    return drives();
  }
  if (a == "verify") {
    try {
      await ask("again", { drive: S.drive });
      S.job = { stage: "check", at: 0, mode: "burn", share: { check: 1 } };
    } catch (e) {
      oops(e);
    }
    draw();
  }
});
document.addEventListener("input", (e) => {
  const x = e.target,
    d = x.dataset;
  if (x.id == "ti") {
    S.title = x.value;
    soon();
  }
  if (d.x != null) {
    S.extras[d.x].name = x.value;
    keep();
  }
  if (d.n) {
    S.names[d.n] = x.value.trim() || undefined;
    keep();
  }
  if (x.id == "mi") {
    if (music() == "scene" && S.snd) {
      S.snd = null;
      hearing = "";
      sound();
    }
    if (ownVid()) S.tb = +x.value;
    else {
      S.t = +x.value;
      if (S.bg == "zoom") S.file.K = null;
    }
    $("#mv").textContent = hms(x.value);
    x.setAttribute("aria-valuetext", hms(x.value));
    $$("[data-a^=sc]").forEach((b) => b.setAttribute("aria-pressed", false));
    soon(150);
  }
  if (x.id == "cc") {
    S.cust = x.value;
    soon();
  }
});
document.addEventListener("change", (e) => {
  const x = e.target,
    d = x.dataset;
  if (x.id == "cc") hold("");
  if (x.id == "la") {
    S.lang = x.value;
    ask("prefs", { lang: S.lang }).catch(() => {});
    draw();
    if (S.step == 1) refresh();
    if (S.step == 2) loadPages();
    return;
  }
  if (d.c) {
    S.on[d.c] = x.checked;
    refresh();
  }
  if (x.id == "fa") {
    S.fade = x.checked;
    refresh();
  }
  if (d.n && !x.value.trim()) x.value = nameOf(d.n);
  if (x.id == "dr") {
    S.drive = x.value;
    draw();
    $("#dr").focus();
  }
  if (x.id == "su") {
    S.sure.yes = x.checked;
    draw();
  }
  if (x.id == "te") {
    S.test = x.checked;
    pace();
    plan().then(() => $("#te")?.focus());
  }
  if (d.t) {
    const l = d.t[0] == "a" ? "audios" : "subs",
      n = +d.t.slice(1);
    S[l] = x.checked ? [...S[l], n].sort((a, b) => a - b) : S[l].filter((v) => v != n);
    draw();
    $(`[data-t="${d.t}"]`).focus();
    plan();
  }
});
document.addEventListener("keydown", (e) => {
  if (e.key == "Escape" && S.sure && S.load != "job") return $("[data-a=no]")?.click();
  if (S.step != 2) return;
  const k =
    { ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right", Escape: "menu" }[e.key] ||
    (e.key == "Enter" && (e.target == document.body || e.target.id == "screen" || e.target.tagName == "H1") ? "ok" : 0);
  if (k) {
    e.preventDefault();
    key(k);
  }
});
addEventListener("beforeunload", (e) => {
  if (busy()) e.preventDefault();
});
document.addEventListener("pointerdown", (e) => {
  if (S.news?.open && !e.target.closest("#upd")) newsOpen(false);
});
document.addEventListener("keydown", (e) => {
  if (e.key == "Escape" && S.news?.open) newsOpen(false);
});
addEventListener("pagehide", () => navigator.sendBeacon(u("/api/bye")));
// What is being made is kept by the program: a page loaded again, or the program opened another day, goes on from there.
const KEEP =
  "pid burned step tab audios subs names title logo tpl col cust bg t tb atm mus fx fade font anim on test drive mark room".split(
    " ",
  );
let kept = "",
  keeping;
function keep() {
  clearTimeout(keeping);
  if (S.film) keeping = setTimeout(keepNow, 400);
}
async function keepNow() {
  clearTimeout(keeping);
  if (!S.film) return;
  const s = {
    film: S.film.id,
    extras: S.extras.map((x) => ({ id: x.id, name: x.name })),
    file: Object.fromEntries(
      Object.entries(S.file)
        .filter((x) => x[1])
        .map(([k, x]) => [k, x.id]),
    ),
  };
  for (const k of KEEP) s[k] = S[k];
  const j = JSON.stringify(s);
  if (j == kept) return;
  return ask("keep", { id: S.pid, state: s }).then(
    () => (kept = j),
    () => {},
  );
}
function restore(r) {
  const s = r.state;
  for (const k of KEEP) if (s[k] !== undefined) S[k] = s[k];
  S.film = r.files[s.film];
  S.extras = s.extras.filter((x) => r.files[x.id]).map((x) => ({ ...x, info: r.files[x.id].info }));
  S.file = {};
  for (const k in s.file) if (r.files[s.file[k]]) S.file[k] = r.files[s.file[k]];
  if (S.logo && !S.file.T) S.logo = false;
  if (S.mus == "own" && !S.file.M) S.mus = "piano";
  if (S.bg == "file" && !S.file.B) S.bg = "scene";
  S.pid = r.id;
  S.step = 0;
  S.load = "";
  count();
}
(async () => {
  await Promise.race([document.fonts.load("16px Archivo"), new Promise((r) => setTimeout(r, 1500))]).catch(() => {});
  try {
    const p = await ask("prefs"),
      j = await ask("state"),
      r = await ask("kept");
    S.version = p.version;
    if (p.lang) S.lang = p.lang;
    else {
      S.home = "lang";
      S.lang = LANGS.find((l) => l == navigator.language.slice(0, 2)) || "en";
    }
    if (j.image && j.stage != "idle") {
      Object.assign(S, { image: j.image, home: false, step: 3, job: j });
      start0(3);
    } else if (r.state) {
      restore(r);
      S.home = false;
      S.job = j;
      if (j.stage == "done" && !written()) S.job = { stage: "idle" };
      S.plan = await ask("plan", project());
      S.step = ["idle", "done"].includes(j.stage) ? r.state.step : 3;
      start0(S.step);
    } else {
      opening();
      projects();
      news();
      if (p.lang) openImage(() => ask("image"));
    }
  } catch (e) {
    console.error(e);
  }
  draw();
  watch();
})();
