// The mark, the opening, and the drawing of the disc.
// The mark: a case open like a book, its disc made of slices. `shut` 1 is closed; the cover turns on the hinge.
const LIGHT = {
  case: "#fff",
  cover: "#c4d0ff",
  front: "#fff",
  line: "#1a3cc4",
  disc: "#ffc766",
  off: "#1a3cc424",
  edge: "#9fb0f7",
};
const slices = (c, cx, cy, r0, r1, lit, turn = 0, n = 6) => {
  const p = (r, a) => (cx + r * Math.cos(a)).toFixed(2) + " " + (cy + r * Math.sin(a)).toFixed(2),
    one = (a, b, r) => `M${p(r0, a)}L${p(r, a)}A${r} ${r} 0 0 1 ${p(r, b)}L${p(r0, b)}A${r0} ${r0} 0 0 0 ${p(r0, a)}Z`;
  let s = "";
  for (let i = 0; i < n; i++) {
    const a = (i / n + turn - 0.25) * 2 * Math.PI + 0.055,
      b = a + (2 * Math.PI) / n - 0.11,
      k = lit ? lit(i) : 1;
    s += `<path d="${one(a, b, r1)}" fill="${c.off}"/>`;
    if (k > 0) s += `<path class="sl" style="--i:${i}" d="${one(a, b, r0 + (r1 - r0) * k)}" fill="${c.disc}"/>`;
  }
  return `<g class="sp" style="transform-origin:${cx}px ${cy}px;--o:${cx}px ${cy}px">${s}</g>`;
};
function mark({ shut = 0, lit, turn = 0, small = false } = {}) {
  const c = LIGHT,
    X = 60,
    W = 55,
    Y = 21,
    H = 78,
    a = (1 - shut) * Math.PI,
    cos = Math.cos(a),
    sin = Math.sin(a),
    mid = Y + H / 2,
    at = (u, v) => {
      const k = 1 / (1 - (sin * u * W) / 260);
      return (X + u * W * cos * k).toFixed(2) + " " + (mid + (v - 0.5) * H * k).toFixed(2);
    };
  const quad = (u0, v0, u1, v1, fill, o = 1) =>
      `<path d="M${at(u0, v0)}L${at(u1, v0)}L${at(u1, v1)}L${at(u0, v1)}Z" fill="${fill}" stroke="${fill}" stroke-width="${u1 == 1 ? 3 : 0}" stroke-linejoin="round" opacity="${o}"/>`,
    out = cos > 0;
  return `<g transform="translate(${((-shut * W) / 2).toFixed(2)} 0)"><rect x="59" y="19.5" width="57.5" height="81" rx="3" fill="${c.case}"/>${slices(c, 88, mid, small ? 8 : 7.5, small ? 25 : 23, lit, turn, small ? 4 : 6)}<rect x="58.4" y="19.5" width="3.2" height="81" fill="${c.edge}"/>${quad(0, 0, 1, 1, out ? c.front : c.cover)}${out ? quad(0, 0, 0.1, 1, c.edge) + quad(0.24, 0.13, 0.84, 0.22, c.line) + quad(0.24, 0.28, 0.62, 0.35, c.line, 0.55) : small ? "" : quad(0.2, 0.13, 0.8, 0.22, c.line) + quad(0.4, 0.3, 0.8, 0.38, c.line, 0.55) + quad(0.3, 0.46, 0.8, 0.54, c.line, 0.55)}</g>`;
}
const svg = (x, cls) => `<svg class="${cls}" viewBox="2 2 116 116" aria-hidden="true">${x}</svg>`,
  LOGO = svg(mark({ small: true }), "logo"),
  KASE = svg(mark(), "kase ld");
// Once, when the program starts: the case opens, its disc lights up, and it goes to its place in the corner.
function opening() {
  if (calm) return;
  const e = document.createElement("div");
  e.className = "hello";
  e.innerHTML = svg("", "") + `<b>${esc(NAME)}</b>`;
  document.body.append(e);
  const g = e.firstChild,
    clamp = (x) => Math.max(0, Math.min(1, x)),
    part = (t, a, b) => clamp((t - a) / (b - a)),
    soft = (x) => x * x * (3 - 2 * x),
    out = (x) => 1 - (1 - x) ** 3;
  let t0,
    over = false;
  const end = () => {
    if (over) return;
    over = true;
    const a = g.getBoundingClientRect(),
      b = $(".logo")?.getBoundingClientRect(),
      o = { duration: 520, easing: "cubic-bezier(.6,0,.2,1)", fill: "forwards" };
    if (b)
      g.animate(
        [
          { transform: "none" },
          {
            transform: `translate(${b.x + b.width / 2 - a.x - a.width / 2}px,${b.y + b.height / 2 - a.y - a.height / 2}px) scale(${b.width / a.width})`,
          },
        ],
        o,
      );
    e.lastChild.animate([{ opacity: 1 }, { opacity: 0 }], { ...o, duration: 180 });
    e.animate([{ backgroundColor: "#1a3cc4" }, { backgroundColor: "#1a3cc400" }], o).finished.then(
      () => e.remove(),
      () => e.remove(),
    );
    e.style.pointerEvents = "none";
  };
  for (const k of ["pointerdown", "keydown", "dragover"]) addEventListener(k, end, { once: true });
  requestAnimationFrame(function f(now) {
    t0 ??= now;
    const t = (now - t0) / 1000;
    g.innerHTML = mark({
      shut: 1 - soft(part(t, 0.2, 1.05)),
      lit: (i) => out(part(t, 0.8 + i * 0.08, 1.15 + i * 0.08)),
      turn: (1 - out(part(t, 0.8, 2))) * -0.5,
    });
    e.lastChild.style.opacity = out(part(t, 0.55, 1.1));
    if (t > 2.05) end();
    if (!over || t < 2.1) requestAnimationFrame(f);
  });
}
// The disc: one drawing for the whole program. Its partitions are what goes on it, or the steps of the work,
// each made of cells that fill from the centre outwards and close into one piece when it is complete.
const COL = {
  film: "#2f55f0",
  extra: "#c3924a",
  menu: "#7431ff",
  prepare: "#8ea4f5",
  video: "#2f55f0",
  menus: "#c3924a",
  image: "#5f78c9",
  burn: "#7431ff",
  check: "#14785a",
};
// (each step is as large as the time the program expects it to take)
const order = (j) => Object.keys(j.share);
function overall(j) {
  let sum = 0;
  const o = order(j),
    w = j.share,
    n = o.indexOf(j.stage);
  o.forEach((k, i) => (sum += i < n ? w[k] : i == n ? w[k] * (j.at || 0) : 0));
  return sum;
}
const MENU = 0.1;
function contents() {
  if (S.image) return [{ k: "film", size: used() }];
  const f = S.film.info.seconds,
    all = S.extras.reduce((a, x) => a + x.info.seconds, f),
    g = Math.max(0, used() - MENU);
  return [
    { k: "film", size: (g * f) / all },
    ...S.extras.map((x) => ({ k: "extra", id: x.id, size: (g * x.info.seconds) / all })),
    { k: "menu", size: used() ? MENU : 0 },
  ];
}
function parts() {
  const j = S.job;
  if (S.step == 0 && !S.film)
    return [
      {
        id: "load",
        share: 1,
        at: S.load == "copy" ? (S.done || 0) / 100 : 0,
        wave: ["find", "read"].includes(S.load),
        c: COL.film,
      },
    ];
  if (S.step == 3 && busy()) {
    const o = order(j),
      n = o.indexOf(j.stage),
      w = j.share;
    return o.map((k, i) => ({
      id: "s" + k,
      share: w[k],
      at: i < n ? 1 : i == n ? j.at || 0 : 0,
      now: i == n,
      c: COL[k],
    }));
  }
  const L = contents().map((x) => ({
      id: "c" + (x.id || x.k),
      share: Math.min(1, Math.max(0.012, x.size / capacity())),
      at: S.plan || S.image ? 1 : 0,
      c: COL[x.k],
    })),
    sum = L.reduce((a, x) => a + x.share, 0);
  return [...L, ...(sum < 1 ? [{ id: "free", share: 1 - sum, at: 0, c: "#fff" }] : [])];
}
let P = [],
  spin = 0,
  seenAt = 0,
  drawn;
const TAU = Math.PI * 2,
  R0 = 62,
  R1 = 143,
  ROWS = 7,
  WEDGES = 84;
function platter() {
  const want = parts(),
    old = new Map(P.map((p) => [p.id, p]));
  let a = 0;
  P = want.map((w) => {
    const p = old.get(w.id) || { at: 0, shut: 0, shine: 1, a0: a, a1: a + (old.size ? 0 : w.share) };
    Object.assign(p, { id: w.id, c: w.c, now: w.now, wave: w.wave, to: w.at, b0: a, b1: a + w.share });
    a += w.share;
    return p;
  });
  // (a disc that has just appeared is drawn at once: an empty frame would be seen as a flash)
  const e = $("#plate");
  if (e && e != drawn) {
    cancelAnimationFrame(spin);
    drawn = e;
    seenAt = 0;
    turnDisc(performance.now());
  }
  if (!spin) {
    seenAt = 0;
    spin = requestAnimationFrame(turnDisc);
  }
}
function turnDisc(now) {
  const e = $("#plate");
  spin = 0;
  if (!e) return;
  const dt = seenAt ? Math.min(0.05, (now - seenAt) / 1000) : 0;
  seenAt = now;
  let more = false;
  const x = e.getContext("2d"),
    k = e.width / 300,
    ease = (v, to, s) => {
      if (calm || Math.abs(to - v) < 0.0012) return to;
      more = true;
      return v + (to - v) * Math.min(1, dt * s);
    };
  x.setTransform(k, 0, 0, k, 0, 0);
  x.clearRect(0, 0, 300, 300);
  const m = x.createConicGradient(0.6, 150, 150);
  ["#dfe5f4", "#f6f8fd", "#c5cfe9", "#eadfcf", "#eef1fa", "#cfc6ee", "#f4f6fc", "#c9d3ea", "#dfe5f4"].forEach(
    (c, i, l) => m.addColorStop(i / (l.length - 1), c),
  );
  x.fillStyle = m;
  x.beginPath();
  x.arc(150, 150, 148, 0, TAU);
  x.arc(150, 150, 20, 0, TAU, true);
  x.fill();
  x.strokeStyle = "#8f9cc466";
  x.lineWidth = 1;
  for (const r of [147.5, 56, 38, 20.5]) {
    x.beginPath();
    x.arc(150, 150, r, 0, TAU);
    x.stroke();
  }
  x.fillStyle = "#ffffff80";
  x.beginPath();
  x.arc(150, 150, 56, 0, TAU);
  x.arc(150, 150, 38, 0, TAU, true);
  x.fill();
  const ring = (r0, r1, a0, a1) => {
      x.beginPath();
      x.arc(150, 150, r1, a0, a1);
      x.arc(150, 150, r0, a1, a0, true);
      x.closePath();
    },
    H = (R1 - R0) / ROWS;
  for (const p of P) {
    p.a0 = ease(p.a0, p.b0, 6);
    p.a1 = ease(p.a1, p.b1, 6);
    p.at = ease(p.at, p.to, p.to > p.at ? 3.2 : 7);
    const full = p.at >= 1;
    p.shut = ease(p.shut, full ? 1 : 0, 7);
    if (!full) p.shine = 0;
    else if (p.shine < 1 && !calm) {
      p.shine = Math.min(1, p.shine + dt / 1.1);
      more = true;
    }
    const A = p.a0 * TAU - TAU / 4 + 0.012,
      B = p.a1 * TAU - TAU / 4 - 0.012;
    if (B - A < 0.004) continue;
    const n = Math.max(1, Math.round((p.a1 - p.a0) * WEDGES)),
      N = n * ROWS,
      lit = p.at * N,
      w = (B - A) / n,
      gap = 1.5 * (1 - p.shut);
    if (p.now || p.wave) more = !calm || more;
    x.fillStyle = p.c;
    if (p.shut > 0.995) {
      ring(R0, R1, A, B);
      x.globalAlpha = 0.94;
      x.fill();
    } else
      for (let i = 0; i < N; i++) {
        const row = (i / n) | 0,
          c = row % 2 ? n - 1 - (i % n) : i % n,
          r0 = R0 + row * H,
          r1 = r0 + H - gap,
          g = gap / (r0 + H / 2),
          a0 = A + c * w,
          f = Math.max(0, Math.min(1, lit - i));
        let al = f * 0.94;
        if (p.wave) {
          const v = (((c / n - now / 1500) % 1) + 1) % 1;
          al = calm ? 0.4 : v ** 4 * 0.85 * (0.55 + 0.45 * Math.sin(row * 0.9 + now / 300) ** 2);
        }
        ring(r0, r1, a0, a0 + w - g);
        if (al < 0.98) {
          x.fillStyle = "#27387a14";
          x.fill();
          x.fillStyle = p.c;
        }
        if (al > 0) {
          x.globalAlpha = al;
          x.fill();
          x.globalAlpha = 1;
        }
        const hot = p.now ? Math.max(0, 1 - Math.abs(i - lit) / 3) : 0;
        if (hot > 0) {
          x.globalAlpha = hot * (calm ? 0.7 : 0.55 + 0.45 * Math.sin(now / 130 + i));
          x.fillStyle = "#fff";
          x.fill();
          x.fillStyle = p.c;
        }
        x.globalAlpha = 1;
      }
    x.globalAlpha = 1;
    if (p.shine > 0 && p.shine < 1) {
      ring(R0, R1, A, B);
      x.save();
      x.clip();
      const r = R0 + (R1 - R0 + 40) * p.shine,
        q = x.createRadialGradient(150, 150, Math.max(0, r - 34), 150, 150, r);
      q.addColorStop(0, "#fff0");
      q.addColorStop(0.7, "#ffffffc0");
      q.addColorStop(1, "#fff0");
      x.fillStyle = q;
      x.fillRect(0, 0, 300, 300);
      x.restore();
    }
  }
  x.globalAlpha = 0.16;
  x.fillStyle = "#fff";
  for (const s of [-1.95, 1.2]) {
    ring(R0 - 6, 147, s, s + 0.42);
    x.fill();
  }
  x.globalAlpha = 1;
  if (more) spin = requestAnimationFrame(turnDisc);
}
const plate = `<div class="disc"><canvas id="plate" width="640" height="640" aria-hidden="true"></canvas></div>`;
const legend = () => {
  const m = t(),
    L = contents(),
    x = L.filter((p) => p.k == "extra").reduce((a, p) => a + p.size, 0);
  return `<ul class="pcs">${[
    ["film", S.image ? m.imageL : m.film, L[0].size],
    ["extra", m.extra, x],
    ["menu", t().mkey, L.at(-1).size],
  ]
    .filter((p) => p[0] == "film" || (!S.image && (S.step < 3 || p[0] != "extra" || S.extras.length)))
    .map(([k, n, v]) => `<li><i style="--c:${COL[k]}"></i><span>${n}</span>${num(v)} ${t().gb}</li>`)
    .join(
      "",
    )}<li><i style="--c:#cdd5e8"></i><span class="soft">${S.step == 3 ? m.emptyL : m.freeL}</span><span class="soft" style="flex:none">${num(Math.max(0, capacity() - used()))} ${t().gb}</span></li></ul>`;
};
