// The first page: what to make, and the projects made so far. Before it, once, the language; behind it, who made this.
const day = (seconds) =>
  new Date(seconds * 1000).toLocaleDateString(S.lang, { day: "numeric", month: "long", year: "numeric" });
const CASE = svg(mark(), "case");
function langPage() {
  const one = (code, name, line) =>
    `<button class="kind" data-a="speak-${code}" lang="${code}"><b>${name}</b><span>${line}</span></button>`;
  return `<div class="hall wrap"><h1 tabindex="-1">Choose your language</h1><p class="soft" lang="it">Scegli la lingua</p><div class="kinds">${one("en", "English", "You can change it at any time.")}${one("it", "Italiano", "Puoi cambiarla quando vuoi.")}</div></div>`;
}
function homePage() {
  const m = t(),
    L = S.projects,
    series = '<i class="spines"><i></i><i></i><i></i></i>';
  return `<div class="hall wrap"><h1 tabindex="-1">${m.make}</h1><div class="kinds">${m.kindsH.map(([name, line], i) => `<button class="kind" data-a="${i ? "series" : "new"}" ${i || S.load ? "disabled" : ""}>${i ? series : CASE}<b>${name}</b><span>${line}</span></button>`).join("")}</div><button class="btn ${S.load == "read" ? "wait" : ""}" data-a="image" ${loading() ? "disabled" : ""}>${ring}${lab(S.load == "ask" ? m.reopen : m.image, m.image, m.reopen)}</button>
 <h2>${m.saved_}</h2>${L?.length ? `<ul class="shelf">${L.map(project1).join("")}</ul>` : `<p class="soft">${L ? m.none_ : ""}</p>`}</div>`;
}
function project1(p) {
  const m = t(),
    b = p.burned,
    when = b ? m.burned[b.kind](day(b.at)) : m.opened(day(p.changed)),
    name = esc(p.title || "Film");
  return `<li data-key="${p.id}"><button class="cover" data-a="open-${p.id}" ${loading() ? "disabled" : ""} aria-label="${m.openP(name)}">${p.picture ? `<img alt="" src="${u("/project/" + p.id)}">` : CASE}</button><b>${name}</b><small>${when}</small><button class="x" data-a="forget-${p.id}">${m.forget[+(S.leaving == p.id)]}</button></li>`;
}
function aboutPage() {
  const m = t(),
    to = (k, l) => `<button class="btn" data-a="to-${k}">${l}</button>`;
  return `<div class="hall wrap about"><h1 tabindex="-1">${NAME}</h1><p class="soft">${m.version(esc(S.version))}${S.news?.asked ? `. ${S.news.offline ? m.news.offline : S.news.version ? m.news.there(S.news.version) : m.news.none}` : ""}</p><p>${m.aboutP}</p><div class="maker"><img alt="" src="${u("/author.svg")}"><div><span class="soft">${m.by}</span><b>jacobbista</b></div></div><div class="acts">${to("author", m.site)}${to("github", "GitHub")}${to("code", m.code)}<button class="btn" data-a="news">${m.news.look}</button></div><p class="soft">${m.thanks}</p><h2>${m.builtH}</h2><dl class="built">${m.built.map(([name, use]) => `<dt>${name}</dt><dd>${use}</dd>`).join("")}</dl>${to("licences", m.licences)}</div>`;
}
// A newer version: told once, downloaded when asked, in place after a restart.
function newsBox() {
  const m = t().news,
    n = S.news,
    b = (a, l) => `<button class="btn" data-a="${a}">${l}</button>`;
  if (n.ready)
    return `<div class="warn" role="status"><div>${n.leaving ? m.leaving : m.ready(n.version)}</div>${n.leaving ? "" : b("renew", m.restart)}</div>`;
  if (n.at != null && n.going)
    return `<div class="warn" role="status"><div>${m.going(Math.floor(n.at * 100))}</div></div>`;
  return `<div class="warn" role="status"><div>${n.whole ? m.whole(n.version) : m.there(n.version)}</div>${n.whole ? b("to-download", m.page) : b("renew", m.get)}${b("later", m.later)}</div>`;
}
async function news(asked1) {
  try {
    S.news = { ...(await ask("update")), asked: asked1 };
  } catch (e) {
    console.error(e);
  }
  if (S.home) draw();
}
async function renew() {
  const n = S.news;
  if (n.ready) {
    n.leaving = true;
    draw();
    return ask("update", { restart: true }).catch(oops);
  }
  n.going = true;
  n.at = 0;
  draw();
  const seen1 = setInterval(async () => {
    const r = await ask("update", { how: true }).catch(() => null);
    if (r && n.going) {
      n.at = r.at;
      if (S.home) draw();
    }
  }, 500);
  try {
    Object.assign(n, await ask("update", { get: true }));
  } catch (e) {
    oops(e);
  }
  clearInterval(seen1);
  n.going = false;
  if (S.home) draw();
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
  S.load = "read";
  S.error = null;
  draw();
  try {
    const r = await ask("kept", { open: id });
    restore(r);
    S.home = false;
    await plan();
    visit(r.state.step);
  } catch (e) {
    S.load = "";
    oops(e);
    draw();
  }
}
// A disc image has only the last step.
async function openImage(get) {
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
