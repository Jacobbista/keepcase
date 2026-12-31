// The first page: what to make, and the projects made so far. Before it, once, the language; behind it, who made this.
const day = (seconds) =>
  new Date(seconds * 1000).toLocaleDateString(S.lang, { day: "numeric", month: "long", year: "numeric" });
const CASE = svg(mark(), "case");
// Every language is a film in its case, titled with its greeting. The computer's own comes first.
function langPage() {
  const m = t(),
    disc = `<svg viewBox="0 0 60 60" aria-hidden="true">${slices(LIGHT, 30, 30, 8, 27)}</svg>`,
    one = (l) =>
      `<button class="box" data-a="speak-${l}" lang="${l}"><i class="in">${disc}</i><i class="lid ${l}"><b>${T[l].hello}</b></i><span>${T[l].name}</span></button>`;
  return `<div class="hall wrap"><h1 tabindex="-1">${m.langH}</h1><p class="soft">${m.langP}</p><div class="boxes">${[S.lang, ...LANGS.filter((l) => l != S.lang)].map(one).join("")}</div></div>`;
}
const waits = (a) => (loading() && S.from == a ? "wait" : "");
function homePage() {
  const m = t(),
    L = S.projects,
    series = '<i class="spines"><i></i><i></i><i></i></i>';
  return `<div class="hall wrap"><h1 tabindex="-1">${m.make}</h1><div class="kinds">${m.kindsH.map(([name, line], i) => `<button class="kind" data-a="${i ? "series" : "new"}" ${i || S.load ? "disabled" : ""}>${i ? series : CASE}<b>${name}</b><span>${line}</span></button>`).join("")}</div><div class="acts"><button class="btn ${waits("sample")}" data-a="sample" ${S.load ? "disabled" : ""}>${ring}${m.sample}</button><button class="btn ${waits("image")}" data-a="image" ${loading() ? "disabled" : ""}>${ring}${lab(S.load == "ask" ? m.reopen : m.image, m.image, m.reopen)}</button></div>
 <h2>${m.saved_}</h2>${L?.length ? `<ul class="shelf">${L.map(project1).join("")}</ul>` : `<p class="soft">${L ? m.none_ : ""}</p>`}</div>`;
}
function project1(p) {
  const m = t(),
    b = p.burned,
    when = b ? m.burned[b.kind](day(b.at)) : m.opened(day(p.changed)),
    name = esc(p.title || "Film");
  return `<li data-key="${p.id}"><button class="cover ${waits("open-" + p.id)}" data-a="open-${p.id}" ${loading() ? "disabled" : ""} aria-label="${m.openP(name)}">${p.picture ? `<img alt="" src="${u("/project/" + p.id)}">` : CASE}${ring}</button><div class="tag"><b>${name}</b><small>${when}</small><button class="bin" data-a="forget-${p.id}" aria-label="${m.forget[0]}: ${name}" title="${m.forget[0]}">${icon("bin")}</button></div></li>`;
}
const ICON = {
    author:
      '<circle cx="8" cy="8" r="6.75"/><path d="M1.25 8h13.5M8 1.25c4.2 4 4.2 9.5 0 13.5M8 1.25c-4.2 4-4.2 9.5 0 13.5"/>',
    look: '<path d="M13.8 6.2A6.2 6.2 0 0 0 2.6 5M2.2 9.8A6.2 6.2 0 0 0 13.4 11"/><path d="M2.4 1.6V5h3.4M13.6 14.4V11h-3.4"/>',
    bin: '<path d="M2.4 4.2h11.2M6.2 4V2.2h3.6V4M3.8 4.4l.7 9.4h7l.7-9.4M6.7 7v4.2M9.3 7v4.2"/>',
    get: '<path d="M8 1.8v8.4M4.4 6.8 8 10.4l3.6-3.6M2.2 14h11.6"/>',
    pause: '<path d="M5.4 3v10M10.6 3v10"/>',
    play: '<path fill="currentColor" d="M5 3.2v9.6L12.6 8z"/>',
    sound: '<path d="M2 6.2v3.6h2.4L7.6 12.6V3.4L4.4 6.2zM10.2 5.8a3.2 3.2 0 0 1 0 4.4M12.2 3.8a6 6 0 0 1 0 8.4"/>',
    silent: '<path d="M2 6.2v3.6h2.4L7.6 12.6V3.4L4.4 6.2zM10.6 6.2l3.6 3.6M14.2 6.2l-3.6 3.6"/>',
    again: '<path d="M3.2 5.2A6 6 0 1 1 2 8.6"/><path d="M2.8 1.8v3.6h3.6"/>',
    good: '<path d="m2.8 8.6 3.4 3.4 7-7.6"/>',
    text: '<path d="M3.2 1.6h6.2l3.4 3.4v9.4H3.2zM9.2 1.8v3.4h3.4M5.6 8.4h4.8M5.6 11.2h4.8"/>',
    github:
      '<path fill="currentColor" stroke="none" d="M8 0c4.42 0 8 3.58 8 8a8.013 8.013 0 0 1-5.45 7.59c-.4.08-.55-.17-.55-.38 0-.27.01-1.13.01-2.2 0-.75-.25-1.23-.54-1.48 1.78-.2 3.65-.88 3.65-3.95 0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 0 0-.67-.22-2.2.82-.64-.18-1.32-.27-2-.27-.68 0-1.36.09-2 .27-1.53-1.03-2.2-.82-2.2-.82-.44 1.1-.16 1.92-.08 2.12-.51.56-.82 1.28-.82 2.15 0 3.06 1.86 3.75 3.64 3.95-.23.2-.44.55-.51 1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82-.67.01-.27.38.01.53.34.19.73.9.82 1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38A7.995 7.995 0 0 1 0 8c0-4.42 3.58-8 8-8Z"/>',
  },
  icon = (k) => `<svg class="ico" viewBox="0 0 16 16" aria-hidden="true">${ICON[k]}</svg>`,
  TINY = svg(mark({ small: true }), "tiny ld"),
  PRISM =
    '<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M2 40 25 31" stroke="#a4afcb" stroke-width="2.5"/><g stroke-width="3.6"><path d="M36 29L62 25" stroke="#e5484d"/><path d="M37 31L62 29.5" stroke="#f0902f"/><path d="M38 33L62 34" stroke="#e8c51d"/><path d="M39 35L62 38.5" stroke="#2fa866"/><path d="M40 37L62 43" stroke="#2f55f0"/><path d="M41 39L62 47.5" stroke="#7431ff"/></g><path d="M31 11 52 49H10Z" fill="#eef1f9" stroke="#111a38" stroke-width="2.5" stroke-linejoin="round"/></svg>';
function aboutPage() {
  const m = t(),
    to = (k, l) => `<button class="round" data-a="to-${k}" aria-label="${l}" title="${l}">${icon(k)}</button>`,
    way = (a, i, l) => `<button class="btn with" data-a="${a}">${icon(i)}${l}</button>`;
  return `<div class="hall wrap about"><div class="self">${svg(mark(), "case")}<div><h1 tabindex="-1">${NAME}</h1>${updates()}</div></div><p>${m.aboutP}</p>
 <div class="people"><div><img alt="" src="${u("/author.svg")}"><p><b>jacobbista</b><span class="soft">${m.roles[0]}</span></p>${to("author", m.site)}${to("github", "GitHub")}</div><div>${PRISM}<p><b class="prism">Prismo</b><span class="soft">${m.roles[1]}</span></p></div></div>
 <h2>${m.builtH}</h2><dl class="built">${m.built.map(([name, use]) => `<dt>${name}</dt><dd>${use}</dd>`).join("")}</dl><div class="acts">${way("to-code", "github", m.code)}${way("licences", "text", m.licences)}</div></div>`;
}
// The version in use, and what can be done about it: one line that changes in place.
function updates() {
  const m = t().news,
    n = S.news || {},
    now = `<span>${t().version(esc(S.version))}</span>`,
    b = (a, i, l) => `<button class="btn with" data-a="${a}">${icon(i)}${l}</button>`;
  // (what is found is told, and dealt with, in the top bar)
  const out = S.looking
    ? `${now}${TINY}<span class="soft">${m.looking}</span>`
    : n.version
      ? now
      : `${now}${n.asked ? `<span class="${n.offline ? "soft" : "fine"}">${n.offline ? "" : icon("good")}${n.offline ? m.offline : m.none}</span>` : ""}${b("news", "look", m.look)}`;
  return `<div class="updates" role="status">${out}</div>`;
}
const bar = (at = 0) => `<i class="bar" style="--at:${at}"></i>`;
// The notices of the parts made by others, read from the file that goes with the program.
let NOTICES = "";
async function licences() {
  try {
    NOTICES ||= await (await fetch(u("/notices"))).text();
  } catch {
    return oops(new Oops("gone"));
  }
  S.home = "licences";
  go(1, () => $("main h1")?.focus());
}
function licencesPage() {
  const m = t(),
    link = (s) =>
      esc(s).replace(
        /https:\/\/[^\s,)]+[^\s,).]/g,
        (x) => `<button class="link" data-a="web" data-url="${x}">${x.slice(8).replace(/\/$/, "")}</button>`,
      ),
    [body, ...texts] = NOTICES.replace(/\r/g, "").split(/\n-{20,}\n(?=.+\n-{20,}\n)/),
    list = (lines) => {
      const L = [];
      for (const x of lines) {
        const [, k, v] = x.match(/^ {2}(\S.*?) {2,}(\S.*)$/) || [];
        if (k) L.push([k, v]);
        else if (L.length) L.at(-1)[1] += (/^ *https:/.test(x) ? "\n" : " ") + x.trim();
        else L.push(["", x.trim()]);
      }
      return `<dl>${L.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${link(v.replace(/^\u200b\s*/, "")).replaceAll("\n", "<br>")}</dd>`).join("")}</dl>`;
    };
  const block = (b) => {
    const [head, ...rest] = b.split("\n");
    if (/^[A-Z][A-Z :-]+$/.test(head) && !rest.length)
      return `<h2>${esc(head[0] + head.slice(1).toLowerCase()).replace("ffmpeg", "FFmpeg")}</h2>`;
    if (head[0] == " ") return list([head, ...rest]);
    if (!rest.some((x) => x[0] == " ")) return `<p>${link([head, ...rest].join(" "))}</p>`;
    // (the typefaces: a name, then who made it and where)
    if (rest.some((x) => /^ {4}\S/.test(x)) && rest.every((x) => !/^ {2}\S.* {2,}\S/.test(x)))
      return `<h3>${esc(head)}</h3>${list(rest.map((x) => (/^ {2}\S/.test(x) ? x + "  \u200b" : x)))}`;
    if (!rest.some((x) => /^ {2}\S.*? {2,}\S/.test(x)))
      return `<p>${esc(head)}<br>${rest.map((x) => link(x.trim())).join("<br>")}</p>`;
    const by =
      rest
        .find((x) => /^ {2}(Licence|Status) /.test(x))
        ?.replace(/^ {2}\S+ +/, "")
        .replace(/ \(.*|, https.*/, "") || "";
    return `<details class="part"><summary><b>${esc(head)}</b><span class="soft">${esc(by)}</span></summary>${list(rest)}</details>`;
  };
  return `<div class="hall wrap notices"><h1 tabindex="-1">${m.licences}</h1>${body
    .split(/\n\s*\n/)
    .filter((x) => x.trim())
    .slice(1)
    .map((x) => block(x.replace(/^\n+|\s+$/g, "")))
    .join("")}${texts
    .map((x) => {
      const [head, ...rest] = x.split("\n");
      return `<details class="part"><summary><b>${esc(head)}</b></summary><pre>${esc(rest.slice(1).join("\n").trim())}</pre></details>`;
    })
    .join("")}</div>`;
}
// A newer version. Its button is in the top bar of every page, so what is happening is never left behind on one of them;
// what can be done opens under it, by itself the first time.
function pill() {
  const m = t().news,
    n = S.news || {},
    on = n.version && S.home != "lang",
    k = n.leaving || n.ready ? "good" : "get",
    pct = Math.floor((n.at || 0) * 100),
    b = (a, l, c = "") => `<button class="btn ${c}" data-a="${a}">${l}</button>`,
    text = n.leaving
      ? m.leaving
      : n.ready
        ? m.ready(n.version)
        : n.going
          ? m.going(pct) + bar(n.at)
          : m[n.whole ? "whole" : "there"](n.version),
    acts =
      n.leaving || n.going
        ? ""
        : n.ready
          ? b("renew", m.restart, "go")
          : n.whole
            ? b("to-download", m.page, "go")
            : b("renew", m.get, "go");
  return `<div id="upd" class="upd ${on ? "on" : ""}">${on ? `<button class="dot ${n.ready ? "ready" : ""} ${n.going ? "going" : ""}" data-a="news-open" aria-expanded="${!!n.open}" aria-label="${m.name}" title="${m.name}" style="--at:${n.at || 0}">${icon(k)}</button>` : ""}${on && n.open ? `<div class="sheet" role="status"><b>${m.name}</b><p>${text}</p><div class="acts">${acts}${n.leaving ? "" : b("later", n.going ? t().shut : m.later)}</div></div>` : ""}</div>`;
}
function repill() {
  const e = $("#upd"),
    x = document.createElement("template");
  if (!e) return;
  x.innerHTML = pill();
  morph(e, x.content.firstChild);
}
function newsOpen(on) {
  if (!S.news || !!S.news.open == on) return;
  S.news.open = on;
  repill();
}
async function news(asked1) {
  if (S.looking) return;
  S.looking = true;
  // (an answer that comes at once would only make the line blink; unasked, it waits until the person has looked around)
  const least = new Promise((r) => setTimeout(r, asked1 ? 900 : 4500));
  if (asked1) draw();
  let found = null;
  try {
    found = { ...(await ask("update")), asked: asked1 };
  } catch (e) {
    console.error(e);
  }
  await least;
  S.looking = false;
  if (found) S.news = found;
  if (S.home) draw();
  else repill();
  if (S.news?.version && (asked1 || S.home === true)) setTimeout(() => newsOpen(true), 350);
}
async function renew() {
  const n = S.news;
  if (n.ready) {
    if (busy()) return (oops(new Oops("busy")), draw());
    n.leaving = true;
    repill();
    await keepNow();
    return ask("update", { restart: true }).catch((e) => {
      n.leaving = false;
      oops(e);
      draw();
    });
  }
  n.going = true;
  n.at = 0;
  repill();
  const seen1 = setInterval(async () => {
    const r = await ask("update", { how: true }).catch(() => null);
    if (r && n.going) {
      n.at = r.at;
      repill();
    }
  }, 500);
  try {
    Object.assign(n, await ask("update", { get: true }));
  } catch (e) {
    oops(e);
    draw();
  }
  clearInterval(seen1);
  n.going = false;
  if (n.ready && !busy()) n.open = true;
  if (S.home) draw();
  else repill();
}
// A question that has to be answered before something is lost. The safe answer is the one already chosen.
function sure({ title, text, yes, no }) {
  return new Promise((ok) => {
    const e = document.createElement("dialog");
    e.className = "sure";
    e.setAttribute("aria-labelledby", "sureT");
    e.innerHTML = `<h2 id="sureT">${title}</h2><p>${text}</p><div class="acts"><button class="btn" value="" autofocus>${no}</button><button class="btn danger" value="yes">${yes}</button></div>`;
    document.body.append(e);
    e.addEventListener("click", (x) => {
      const b = x.target.closest("button");
      if (b || x.target == e) e.close(b?.value || "");
    });
    e.addEventListener("close", () => {
      e.remove();
      ok(e.returnValue == "yes");
    });
    e.showModal();
  });
}
// What became of the image saved from this project.
async function lookDisc(more) {
  if (!S.film) return;
  const id = S.pid;
  try {
    const r = await ask("disc", { id, project: project(), ...more });
    if (id != S.pid) return;
    S.disc = r.none ? null : r;
  } catch (e) {
    if (more) oops(e);
  }
  if (S.step == 3 && !busy()) redraw();
}
async function projects() {
  try {
    S.projects = (await ask("projects")).projects;
  } catch (e) {
    oops(e);
  }
  if (S.home === true) draw();
}
// Closes what is open and goes back to the first page. What was being made is saved first.
async function goHome() {
  if (busy() || loading()) return;
  await keepNow();
  await ask("leave").catch(() => {});
  asked++;
  turn++;
  planned++;
  seeing = hearing = kept = "";
  bgv.removeAttribute("src");
  Object.assign(S, structuredClone(FRESH), {
    lang: S.lang,
    drive: S.drive,
    version: S.version,
    news: S.news,
    projects: S.projects,
  });
  go(-1, () => $("main h1")?.focus({ preventScroll: true }));
  projects();
}
async function openProject(id) {
  S.from = "open-" + id;
  S.load = "read";
  S.error = null;
  draw();
  try {
    const r = await ask("kept", { open: id });
    restore(r);
    S.load = "read"; // (the page changes once, when everything is known)
    S.step = -1;
    await plan();
    S.load = "";
    S.home = false;
    visit(r.state.step);
  } catch (e) {
    S.load = "";
    oops(e);
    draw();
  }
}
// A disc image has only the last step.
async function openImage(get) {
  S.from = "image";
  S.error = null;
  try {
    const r = await get();
    if (r.old) return;
    if (!r.none) {
      Object.assign(S, { image: r, home: false, load: "", test: false });
      return visit(3);
    }
  } catch (e) {
    oops(e);
  }
  S.load = "";
  draw();
}
