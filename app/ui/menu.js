// The menu on the screen, and the colour dropper.
// The menu, drawn by the program with the same code that draws the disc's.
let turn = 0,
  seeing = "",
  hearing = "";
async function refresh() {
  if (!S.film) return;
  const mine = ++turn,
    p = project();
  const bk = JSON.stringify(p.bg),
    mk = JSON.stringify([p.music, p.music.kind == "scene" ? p.bg : 0, p.audios[0]]);
  if (bk != seeing) {
    seeing = bk;
    S.back = null;
    S.backErr = null;
    bgv.removeAttribute("src");
    bgv.load?.();
    if (p.bg.kind != "still")
      ask("back", p)
        .then((r) => {
          if (seeing == bk && r.video) {
            S.back = r.video;
            bgv.src = u(S.back);
            layers();
            mount();
          }
        })
        .catch((e) => {
          if (seeing == bk) {
            S.backErr = e;
            layers();
          }
        });
  }
  if (mk != hearing) {
    hearing = mk;
    S.snd = null;
    S.quiet = false;
    if (p.music.kind && (p.music.kind != "own" || p.music.file))
      ask("sound", p)
        .then((r) => {
          if (hearing == mk && !r.old) {
            S.snd = r.sound || null;
            S.quiet = !!r.quiet;
            draw();
          }
        })
        .catch((e) => {
          if (hearing == mk && S.mus == "own") {
            S.err.M = e;
            draw();
          }
        });
    sound();
  }
  try {
    const m = await ask("menu", p);
    if (mine != turn) return;
    S.menu = m;
    S.error = null;
    layers();
  } catch (e) {
    if (mine == turn) {
      oops(e);
      draw();
    }
  }
}
const bgv = document.createElement("video");
bgv.muted = bgv.loop = true;
bgv.playsInline = true;
bgv.className = "bgv";
bgv.setAttribute("aria-hidden", "true");
const moving = () => S.bg != "still" && !(S.bg == "file" && !S.file.B);
function mount() {
  const e = $("[data-bgv]");
  if (e && S.back && bgv.parentNode != e) e.append(bgv);
  if (e && S.back) {
    if (S.paused || S.hold) bgv.pause();
    else bgv.play().catch(() => {});
  } else bgv.pause();
}
const pc = (b, n) => `left:${b.x / 19.2}%;top:${b.y / 10.8}%;width:${b.w / 19.2}%;height:${b.h / 10.8}%`;
const light = (m) => (S.anim == 4 ? `<div class="ray" style="${headAt(m)};--m:url(${m.over[1]})"></div>` : ""),
  headAt = (m) =>
    `left:${m.head[0] / 19.2}%;top:${m.head[1] / 10.8}%;width:${m.head[2] / 19.2}%;height:${m.head[3] / 10.8}%`;
const face = (m, cls = "") =>
  `<div class="face ${cls}"><img class="pn" alt="" src="${m.over[0]}"><img class="hd" alt="" src="${m.over[1]}" style="${headAt(m)}">${light(m)}<img class="tx" alt="" src="${m.over[2]}"></div>`;
const note = () => {
  const on = !S.menu || (moving() && !S.back);
  return S.backErr
    ? `<span class="busy err wait">${errText(S.backErr)}</span>`
    : `<span class="busy ${on ? "wait" : ""}">${ring}${t().making}</span>`;
};
function big() {
  const m = S.menu;
  return `<div class="tv" aria-hidden="true"><img id="st" alt="" ${m ? `src="${m.still}"` : "hidden"}><div data-bgv></div><div id="fc">${m ? face(m) + `<img class="sel" alt="" src="${m.first}" style="${pc(m.buttons[0])}">` : ""}</div>${m || S.error ? "" : KASE}<div id="nt">${note()}</div></div>`;
}
let intro = 0;
function replay() {
  const f = $("#fc .face") || $("#screen .face");
  if (!f || calm) return;
  clearTimeout(intro);
  f.closest(".tv").classList.remove("in", "a1", "a2", "a3", "a4");
  void f.offsetWidth;
  if (S.anim) {
    f.closest(".tv").classList.add("in", "a" + S.anim);
    intro = setTimeout(() => f.closest(".tv")?.classList.remove("in"), 2500);
  }
}
// Taking a colour: the background stands still meanwhile, and says so, so that what is clicked is what is seen.
// "pip" is our dropper; "own" the system's colour window, whose dropper sees the screen as it was when it opened.
let shot;
const PIP = 11;
function hold(k) {
  if (S.hold == k) return;
  S.hold = k;
  $(".loupe")?.remove();
  shot = null;
  draw();
  if (k == "pip") shot = seen();
}
function seen() {
  const v = $("#big .tv"),
    r = v.getBoundingClientRect(),
    c = document.createElement("canvas");
  c.width = 1280;
  c.height = 720;
  const x = c.getContext("2d", { willReadFrequently: true }),
    k = 1280 / r.width,
    put = (e) => {
      const b = e.getBoundingClientRect();
      if (b.width && (e.naturalWidth || e.videoWidth))
        x.drawImage(e, (b.x - r.x) * k, (b.y - r.y) * k, b.width * k, b.height * k);
    };
  put(S.back && bgv.isConnected && bgv.readyState > 1 ? bgv : $("#st"));
  $$("#fc img").forEach(put);
  return c;
}
const under = (e) => {
    const r = $("#big .tv").getBoundingClientRect(),
      x = Math.floor(((e.clientX - r.x) / r.width) * 1280),
      y = Math.floor(((e.clientY - r.y) / r.height) * 720);
    return x < 0 || y < 0 || x > 1279 || y > 719 ? null : [x, y];
  },
  hexAt = ([x, y]) =>
    "#" +
    [...shot.getContext("2d").getImageData(x, y, 1, 1).data]
      .slice(0, 3)
      .map((v) => v.toString(16).padStart(2, "0"))
      .join("");
document.addEventListener("pointermove", (e) => {
  if (S.hold != "pip" || !shot) return;
  const at = $("#big") && under(e);
  let l = $(".loupe");
  if (!at) return l?.remove();
  if (!l) {
    l = document.createElement("canvas");
    l.className = "loupe";
    l.width = l.height = PIP * 10;
    document.body.append(l);
  }
  const x = l.getContext("2d"),
    h = PIP >> 1;
  x.imageSmoothingEnabled = false;
  x.fillStyle = "#000";
  x.fillRect(0, 0, PIP * 10, PIP * 10);
  x.drawImage(shot, at[0] - h, at[1] - h, PIP, PIP, 0, 0, PIP * 10, PIP * 10);
  x.strokeStyle = "#fff";
  x.lineWidth = 2;
  x.strokeRect(h * 10, h * 10, 10, 10);
  l.style.cssText = `left:${e.clientX}px;top:${e.clientY}px;border-color:${hexAt(at)}`;
});
document.addEventListener("pointerdown", (e) => {
  if (S.hold == "own" && e.target.id != "cc") hold("");
});
document.addEventListener("keydown", (e) => {
  if (S.hold && e.key == "Escape") {
    hold("");
    $("[data-a=pip]")?.focus();
  }
});
const layers = () => {
  if (S.step == 1) draw();
};
const swatches = () => {
  const m = t(),
    c = S.menu;
  if (!c) return "";
  return `<div class="pal" role="group" aria-label="${m.color}">${c.colours.map((x, i) => `<button data-a="col${i}" aria-label="${m.color} ${i + 1}" aria-pressed="${!S.cust && i == Math.min(S.col, c.colours.length - 1)}" style="background:${x}"></button>`).join("")}<label title="${m.colC}" class="${S.cust ? "set" : ""}" ${S.cust ? `style="background:${c.own || S.cust}"` : ""}>+<input type="color" id="cc" name="colour" aria-label="${m.colC}" value="${S.cust || c.colours[0]}"></label></div>${S.cust && c.own && c.own != S.cust ? `<p class="fn soft" role="status">${m.colN}</p>` : ""}`;
};
