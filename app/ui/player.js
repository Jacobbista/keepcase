// The disc tried on the screen, and the sound.
// "Try it": the disc's own pages, buttons and links.
const now = () => S.pages?.pages.find((p) => p.id == S.page);
let PICTURES = [];
async function loadPages() {
  S.pages = null;
  try {
    const r = await ask("pages", project());
    // the pages and their lit buttons are read now, so that no press shows an empty frame
    PICTURES = r.pages.flatMap((p) =>
      [`/page/${r.stamp}-${p.id}`, ...p.buttons.map((b) => `/sel/${r.stamp}-${p.id}/${b.id}`)].map((x) =>
        Object.assign(new Image(), { src: u(x) }),
      ),
    );
    await Promise.all(PICTURES.map((x) => x.decode().catch(() => {})));
    S.pages = r;
    S.page = "main";
    S.foc = now().buttons[0].id;
    S.pick = [1, 0];
    S.watch = null;
  } catch (e) {
    oops(e);
  }
  if (S.step == 2) {
    draw();
    replay();
    $("#screen")?.focus({ preventScroll: true });
  }
}
const layer = () => {
  if (S.watch)
    return `<img class="lay" alt="" src="${u(`/frame/${S.watch.id}?big=1&t=${S.watch.t}`)}"><div class="osd">${esc(S.watch.name)}</div>`;
  const p = now();
  if (!p) return `${KASE}<div id="nt"><span class="busy wait">${ring}${t().making}</span></div>`;
  const at = S.pages.stamp + "-" + p.id,
    b = p.buttons.find((b) => b.id == S.foc);
  return `${p.moving ? `<img alt="" src="${S.menu?.still || ""}"><div data-bgv></div>` : ""}${p.moving && S.menu ? face(S.menu) : `<img class="lay" alt="" src="${u("/page/" + at)}">`}${p.buttons.map((x) => `<img class="sel ${x == b ? "" : "off"}" data-key="lit-${x.id}" alt="" src="${u(`/sel/${at}/${x.id}`)}" style="${pc(x)}">`).join("")}${p.buttons.map((b) => `<button class="hot" type="button" tabindex="-1" data-b="${b.id}" aria-label="${esc(b.label)}" style="${pc(b)}"></button>`).join("")}`;
};
let lastPage = "";
function screen() {
  const e = $("#screen");
  if (!e) return;
  const k = S.watch ? "w" + S.watch.t : S.page,
    fade = k != lastPage && !(/^setup/.test(k) && /^setup/.test(lastPage));
  lastPage = k;
  e.innerHTML = `<div class="tv ${fade ? "fade" : ""}">${layer()}</div>`;
  mount();
  sound();
  const s = $("#say");
  if (s) s.textContent = S.watch ? S.watch.name : now()?.buttons.find((b) => b.id == S.foc)?.label || "";
}
function open(id, b) {
  S.page = id == "setup_1_0" && !b ? `setup_${S.pick[0]}_${S.pick[1]}` : id;
  S.watch = null;
  const p = now();
  S.foc = p.buttons.some((x) => x.id == b) ? b : p.buttons[0].id;
  screen();
}
function press() {
  const p = now(),
    b = p?.buttons.find((b) => b.id == S.foc);
  if (!b || S.watch) return;
  if (b.audio) S.pick = [b.audio, b.sub];
  const [k, a, c] = b.action.split(":");
  if (k == "menu") return open(a, c);
  const n = k == "chapter" ? +c : 1;
  S.watch =
    a == "1"
      ? { id: S.film.id, t: S.pages.chapters[n - 1] + 3, name: `${S.title}, ${t().chap} ${n}` }
      : { id: S.extras[a - 2].id, t: 3, name: S.extras[a - 2].name };
  screen();
}
function key(k) {
  if (!S.pages) return;
  if (k == "menu") return open("main");
  if (S.watch) return;
  if (k == "ok") return press();
  const to = now().buttons.find((b) => b.id == S.foc)?.nav[k];
  if (to) {
    S.foc = to;
    // (every button's lit picture is already there: only which one is seen changes)
    $$("#screen .sel").forEach((e) => e.classList.toggle("off", e.dataset.key != "lit-" + to));
    $("#say").textContent = now().buttons.find((b) => b.id == to).label;
  }
}
// Music
const au = new Audio();
au.loop = true;
// Heard and seen at the same moment, as on the disc: the sound is some turns of the picture's loop.
// The picture follows, because a jump in the sound would be heard.
let stepped = 0;
function inStep() {
  const d = bgv.duration,
    now = performance.now();
  if (music() != "scene" || !S.back || !S.snd || bgv.paused || au.paused || bgv.seeking || !d || now - stepped < 900)
    return;
  const at = au.currentTime % d,
    off = Math.abs(at - bgv.currentTime);
  if (Math.min(off, d - off) > 0.12) {
    stepped = now;
    bgv.currentTime = (at + 0.06) % d;
  }
}
for (const e of ["playing", "timeupdate"]) au.addEventListener(e, inStep);
let fd;
function sound() {
  const src =
    S.mute || !S.snd || S.step < 1 || S.step > 2 || (S.step == 2 && (S.watch || S.page != "main")) ? "" : u(S.snd);
  clearInterval(fd);
  const to = src ? 0.7 : 0;
  if (src && au.dataset.src != src) {
    au.dataset.src = src;
    au.src = src;
    au.volume = 0;
  }
  if (src && au.paused) {
    au.play().catch(() => {});
  }
  fd = setInterval(() => {
    const d = to - au.volume;
    if (Math.abs(d) < 0.04) {
      au.volume = to;
      clearInterval(fd);
      if (!to) au.pause();
    } else au.volume += Math.sign(d) * 0.035;
  }, 25);
}
const BLANK = "data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==";
const tryPage = () => {
  const m = t();
  return `<div class="sofa wrap"><div><div class="hd2"><h1 tabindex="-1">${m.h3}</h1>${tools()}</div><div class="screen" id="screen" role="group" tabindex="0" aria-label="${m.h3}"><div class="tv">${layer()}</div></div><div class="sr" id="say" aria-live="polite"></div><p class="soft fn how">${m.p3}</p></div><div class="remote"><i></i><button data-k="up" aria-label="${m.dirs[0]}">▲</button><i></i><button data-k="left" aria-label="${m.dirs[1]}">◀</button><button class="ok" data-k="ok">OK</button><button data-k="right" aria-label="${m.dirs[2]}">▶</button><i></i><button data-k="down" aria-label="${m.dirs[3]}">▼</button><i></i><button class="wide" data-k="menu">${m.mkey}</button></div></div>`;
};
