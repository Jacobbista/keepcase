// The pages.
function notice() {
  const m = t(),
    j = S.job,
    shut = `<button class="btn" data-a="shut">${m.shut}</button>`;
  if (S.step == 3 && j.stage == "failed") return errBox(j, shut);
  if (S.error) return errBox(S.error, shut);
  if (S.step == 3 && j.stage == "cancelled")
    return `<div class="warn" role="status"><div>${m.cancelled}</div>${shut}</div>`;
  if (S.step || S.home) return "";
  if (S.undo)
    return `<div class="warn undo" role="status"><div>${m[S.undo.k]}</div><button class="btn" data-a="undo">${m.undo}</button></div>`;
  if (S.over8) return `<div class="warn" role="status"><div>${m.cap8}</div>${shut}</div>`;
  if (!S.film) return "";
  if (S.plan?.ok === false) return `<div class="warn bad" role="alert"><div>${m.long}</div></div>`;
  return combos() > MAX ? `<div class="warn" role="status"><div>${m.many}</div></div>` : "";
}
function filmPage() {
  const m = t(),
    f = S.film,
    L = loading();
  if (!f)
    return `<div class="start wrap drop0">${plate}<div><h1 tabindex="-1">${m.drop}</h1><p class="soft">${m.p1}</p><div class="act"><button class="btn go ${L ? "wait" : ""}" data-a="load" ${L ? "disabled" : ""}>${ring}${lab(L ? loadText() : S.load == "ask" ? m.reopen : m.fromPc, m.fromPc, m.reopen, m.reading, m.finding, m.copying(100))}</button><button class="btn" data-a="nocopy" ${S.xhr ? "" : 'style="visibility:hidden"'}>${m.stop}</button></div><p class="soft st" aria-live="polite">${S.load == "ask" ? m.waiting : ""}</p></div></div>`;
  return `<div class="cols wrap"><section><div class="film"><div class="thumb"><img alt="" src="${u(`/frame/${f.id}?t=${f.scenes[0] || 1}`)}"></div><div><h1 tabindex="-1">${esc(S.title || f.name)}</h1><p class="soft">${dur(f.info.seconds)}</p><ul class="found ${S.fresh == "film" ? "new" : ""}"><li>${m.vid(f.info.width, f.info.height, f.info.hdr)}</li><li>${f.info.chapters.length > 1 ? m.chN(f.info.chapters.length) : m.chE(S.plan?.chapters ?? 8)}</li></ul><button class="x" style="margin-left:-10px" data-a="unload">${m.change}</button></div></div>
 <div class="tracks"><div><h2>${m.au}</h2>${f.info.audios.map((x, i) => track("a", x, i, S.audios.includes(i))).join("") || `<p class="soft">${m.noAu}</p>`}</div><div><h2>${m.su}</h2>${f.subs.map((x, i) => track("s", x, i, S.subs.includes(i), !usable(x))).join("") || `<p class="soft">${m.noSu}</p>`}</div></div>
 <h2>${m.extras}</h2>${S.extras.map((x, i) => `<div class="extra ${S.fresh == "x" + i ? "new" : ""}" data-key="${x.id}"><div class="thumb"><img alt="" src="${u(`/frame/${x.id}?t=${x.info.seconds * 0.2}`)}"></div><input type="text" class="nm" maxlength="60" autocomplete="off" name="extra${i}" data-x="${i}" aria-label="${m.xname}" value="${esc(x.name)}"><span class="soft">${dur(x.info.seconds)}</span><button class="x" data-a="rm${i}" aria-label="${m.remove} ${esc(x.name)}">${m.remove}</button></div>`).join("")}<button class="drop ${L ? "wait" : ""}" data-a="addx" ${L || S.extras.length > 7 ? "disabled" : ""}>${ring}${lab(S.extras.length > 7 && !L ? m.full8 : loadText() || m.dropx, m.dropx, m.waiting)}</button><button class="x" data-a="nocopy" ${S.xhr ? "" : 'style="visibility:hidden"'}>${m.stop}</button></section>
 <aside class="side">${plate}${legend()}</aside></div>`;
}
// Playing the menu, the same on the two pages that show it.
const tool = (a, i, l, on) =>
    `<button class="round" data-a="${a}" aria-label="${l}" title="${l}" ${on ? "" : "disabled"}>${icon(i)}</button>`,
  tools = (more = "") => {
    const m = t();
    return `<div class="tools">${tool("pause", S.paused ? "play" : "pause", m.pause[+S.paused], moving() && !S.hold)}${tool("mute", S.mute ? "silent" : "sound", m.mute[+S.mute], music())}${more}</div>`;
  };
function menuPage() {
  const m = t(),
    f = S.film,
    film = S.bg == "scene" || S.bg == "zoom" || S.bg == "still",
    vid = ownVid(),
    end = vid ? vid.seconds : f.info.seconds,
    at = vid ? S.tb : S.t,
    shape = !S.menu && !S.error;
  const slider = `<label class="mm">${m.min} <b id="mv">${hms(at)}</b><input type="range" id="mi" name="moment" aria-valuetext="${hms(at)}" min="0" max="${Math.max(1, Math.floor(end - 1))}" step="1" value="${at}"></label>`,
    thumbs = (L, k) =>
      `<div class="mini">${L.map(([src, name, on], i) => `<button data-a="${k}${i}" aria-pressed="${on}"><div class="thumb"><img alt="" src="${u(src)}"></div>${name}</button>`).join("")}</div>`;
  const hint =
      S.mus == "own"
        ? m.musN
        : S.mus == "scene"
          ? !heard()
            ? m.noScene
            : S.quiet
              ? m.quiet
              : m.musS
          : S.mus
            ? m.cred[MUS.indexOf(S.mus)]
            : "",
    box = (k, l, no, on) =>
      `<label class="chk"><input type="checkbox" name="${k}" ${k == "fade" ? 'id="fa"' : `data-c="${k}"`} ${on && !no ? "checked" : ""} ${no ? "disabled" : ""}>${l}</label>`;
  const panels = [
    () =>
      `${seg("logo", m.tk, +S.logo, m.title)}${S.logo ? pick("T", m.pickT) : `<input type="text" id="ti" style="margin-top:8px" name="title" autocomplete="off" maxlength="80" aria-label="${m.title}" value="${esc(S.title)}">`}<h2>${m.font}</h2><div class="fonts" role="group" aria-label="${m.font}">${m.fonts.map((x, i) => `<button data-a="fo${i}" aria-pressed="${S.font == FO[i]}" ${S.logo ? "disabled" : ""} style="${FF[i] ? `font-family:'t-${FF[i]}'${i == 3 ? ";font-weight:800" : ""}` : ""}">${x}</button>`).join("")}</div>`,
    () =>
      `${seg("bg", m.bk, BG.indexOf(S.bg), m.bg, "opts")}${
        film
          ? thumbs(
              f.scenes.map((x) => [`/frame/${f.id}?t=${x}`, hms(x), S.t == x && !(S.bg == "zoom" && S.file.K)]),
              "sc",
            ) +
            slider +
            (S.bg == "zoom" ? pick("K", m.pickK) : "")
          : S.bg == "atm"
            ? thumbs(
                m.atm.map((x, i) => [`/atm/${i}.jpg`, x, S.atm == i]),
                "at",
              )
            : pick("B", m.pickB) + (vid ? slider : "")
      }`,
    () =>
      `${seg("mus", m.mk, MUS.indexOf(music()), m.mus, "opts", 2, heard() ? -1 : 1)}<p class="hint three ${S.quiet && music() == "scene" ? "err" : ""}" id="mq" role="status">${hint}</p>${S.mus == "own" ? pick("M", m.pickM) : ""}<h2>${m.fx}</h2>${seg("fx", m.fk, S.fx, m.fx, "opts")}<div style="height:10px"></div>${box("fade", m.fade, !music(), S.fade)}`,
    () =>
      `<h2>${m.color}</h2><div id="pal">${swatches()}</div><div class="slot"><button class="btn" data-a="pip" aria-pressed="${S.hold == "pip"}" ${S.menu ? "" : "disabled"}>${lab(m.pip[+(S.hold == "pip")], ...m.pip)}</button></div><h2>${m.pages}</h2>${["chapters", "setup", "extra"].map((k) => box(k, m[k], (k == "extra" && !S.extras.length) || (k == "setup" && S.audios.length < 2 && !S.subs.length), S.on[k])).join("")}<h2>${m.anim}</h2>${seg("an", m.ak, S.anim, m.anim, "opts", 3)}<p class="hint">${S.anim ? m.animN + (S.anim == 4 ? " " + m.animL : "") : ""}</p>`,
  ];
  return `<div class="bench wrap"><section><div class="hd2"><h1 tabindex="-1">${m.h2}</h1><p class="soft">${m.p2}</p>${tools(tool("replay", "again", m.replay, S.anim && !calm))}</div><div id="big" class="${S.hold}">${big()}<span class="held ${S.hold ? "on" : ""}" role="status">${S.hold ? m.held[S.hold] : ""}</span></div><div class="tpls">${m.tpl.map((x, i) => `<button class="tpl" data-a="tpl${i}" aria-pressed="${i == S.tpl}"><img alt="" src="${S.small[i] || BLANK}"><b>${x}</b></button>`).join("")}</div></section>
 <aside class="insp"><div class="tabs">${[m.title, m.bg, m.mus, m.looks].map((x, i) => `<button data-a="tab${i}" aria-pressed="${i == S.tab}">${x}</button>`).join("")}<i style="--at:${S.tab}"></i></div><div class="panel" data-key="panel${S.tab}" data-drop="${"TBM"[S.tab] || ""}">${panels[S.tab]()}</div></aside></div>`;
}
function burnPage() {
  const j = S.job,
    m = t(),
    box = (x, key) =>
      `<div class="burnbox wrap"><div class="plt ${busy() ? "work" : ""}">${plate}<p class="soft cap">${lab(busy() ? m.capT : m.capS, m.capT)}</p>${legend()}</div><section class="desk" data-key="${key || (busy() ? "work" : j.stage == "done" ? "done" : "plan")}">${x}</section></div>`;
  if (busy()) {
    const o = order(j),
      n = o.indexOf(j.stage),
      w = j.stage == "burn" || j.stage == "check",
      pct = Math.floor((j.at || 0) * 100);
    return box(
      `<h1 tabindex="-1" id="stg" aria-live="polite">${lab(m.stage[j.stage])}</h1><p class="soft">${lab(w ? m.keep : m.wait)}</p><ol class="stages">${o.map((k, i) => `<li class="${i < n ? "was" : i == n ? "on" : ""}" data-key="${k}"><i style="--c:${COL[k]}"></i><span>${m.stage[k]}</span><span class="num" ${i == n ? 'id="pct"' : ""}>${i == n ? pct + "%" : ""}</span></li>`).join("")}</ol><p class="soft" id="left">${j.left != null ? m.left(j.left) : ""}</p><div class="sr" id="bar" role="progressbar" aria-label="${m.burn}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}"></div><div style="margin-top:16px"><button class="btn ${S.stopping ? "wait" : ""}" data-a="stop" id="stop" ${w || S.stopping ? "disabled" : ""}>${ring}${lab(S.stopping ? m.stopping : m.stop, m.stop, m.stopping)}</button></div>`,
    );
  }
  if (j.stage == "done") {
    const un = j.mode == "burn" && j.good == null;
    return box(
      `<h1 tabindex="-1" style="font-size:42px">${j.mode == "iso" ? m.saved : un ? m.unread : S.test ? m.tested : m.done}</h1><p class="soft" style="overflow-wrap:anywhere">${j.mode == "iso" ? `${m.savedP}</p><p class="path">${esc(j.path)}` : un ? m.unreadp : S.test ? m.testedp : m.donep}</p><div class="acts" style="margin-top:28px">${j.mode == "iso" ? `<button class="btn" data-a="folder">${m.folder}</button>` : ""}${un ? `<button class="btn go" data-a="verify">${m.verify}</button>` : ""}${S.test && !un ? `<button class="btn go" data-a="whole">${m.entire}</button>` : ""}${S.test || un ? "" : `<button class="btn go" data-a="home">${m.home}</button>`}<button class="btn" data-a="reburn">${j.mode == "iso" ? m.again : S.test ? m.retest : m.copy}</button>${S.image ? "" : `<button class="btn" data-s="1">${m.fix}</button>`}</div>`,
    );
  }
  const up = (s) => Math.ceil(s / 60) * 60,
    mins = (s) => (s == null ? m.calc : s == 0 ? m.ready0 : dur(up(s))),
    whole = (d) => (S.pace == null ? m.calc : dur(up(S.pace) + up(writing(d)))),
    d = inside(),
    fine = d && d.ok && (d.media == 19 || (d.media == 18 && d.blank)),
    cap = room(d) / 1e9,
    small = fine && (used() > cap || S.plan?.ok === false),
    good = fine && !small,
    win = S.win !== false,
    going = S.load == "job";
  if (S.sure) {
    const q = m.sure,
      k = d.media == 19 ? "re" : S.test ? "t" : "r",
      held = k == "re" && d.held > 1e6;
    return box(
      `<h1 tabindex="-1">${q[k]}</h1><p class="ask ${k}">${held ? q.reH(esc(d.label || ""), num(d.held / 1e9)) : k == "r" && S.image ? q.rI : q[k + "P"]}</p><dl class="sum"><dt>${q.what}</dt><dd>${S.test ? q.first(esc(S.title)) : subject()}</dd><dt>${m.disc}</dt><dd>${m.kinds[d.media]}, ${esc(d.name)} (${esc(d.letter)}:)</dd><dt>${q.all}</dt><dd>${lab(whole(d))}</dd></dl><p class="soft" style="margin:16px 0 0">${q.pc}</p>${k == "t" ? `<label class="chk"><input type="checkbox" id="su" name="sure" ${S.sure.yes ? "checked" : ""}><span>${q.tC}</span></label>` : ""}<div class="acts" style="margin-top:22px"><button class="btn burn ${going ? "wait" : ""}" data-a="yes" ${going || (k == "t" && !S.sure.yes) ? "disabled" : ""}>${ring}${lab(going ? m.starting : q[k + "B"], q[k + "B"], m.starting)}</button><button class="btn" data-a="no" ${going ? "disabled" : ""}>${q.no}</button></div>`,
      "sure",
    );
  }
  return box(`<h1 tabindex="-1">${m.h4}</h1><dl class="sum"><dt>${S.image ? m.imageL : m.film}</dt><dd style="overflow-wrap:anywhere">${subject()}</dd><dt>${m.size}</dt><dd>${lab(m.used(num(used()), cap ? Number(cap.toFixed(1)).toLocaleString(S.lang) : ""))}</dd><dt class="sel2">${m.burner}</dt><dd class="sel2">${S.drives == null ? m.looking : !S.win ? m.noWin : !S.drives.length ? m.none : `<select id="dr" name="drive" aria-label="${m.burner}">${S.drives.map((x) => `<option value="${esc(x.letter)}" ${x.letter == S.drive ? "selected" : ""}>${esc(x.name)} (${esc(x.letter)}:)</option>`).join("")}</select>`}</dd>
 <dt>${m.disc}</dt><dd class="two">${lab(d ? `${m.kinds[d.media] || m.other}${d.media == 18 ? `, ${d.blank ? m.blank : m.full}` : ""}${small ? `<br><span class="err">${m.small}</span>` : good ? (d.media == 19 ? `<br><span class="soft">${m.erase}</span>` : "") : `<br><span class="soft">${m.insert}</span>`}` : `<span class="soft">${win ? m.live : "–"}</span>`)}</dd>${discRow()}<dt>${m.time}</dt><dd class="two">${win ? `<b>${lab(m.tt(whole(d)))}</b><br><span class="soft">${S.image ? "" : lab(`${m.tc(mins(S.pace))}, ${m.tw(mins(writing(d)))}`)}</span>` : lab(m.tc(mins(S.pace)))}</dd></dl>
 ${S.image ? `<div class="acts" style="margin-top:22px">` : `<label class="chk"><input type="checkbox" id="te" class="switch" role="switch" name="test" ${S.test ? "checked" : ""}><span>${m.test}<br>${lab(good && d.media == 18 && S.test ? `<span class="err">${m.testR}</span>` : `<span class="soft">${m.testN}</span>`, m.testN, m.testR)}</span></label><div class="acts">`}<button class="btn burn ${going ? "wait" : ""}" data-a="burn" ${good && !going ? "" : "disabled"}>${ring}${lab(going ? m.starting : m.burn, m.burn, m.starting)}</button>${S.image ? "" : `<button class="btn" data-a="iso" ${going ? "disabled" : ""}>${m.iso}</button>`}</div>${S.image ? "" : `<p class="soft fn why">${m.isoN}</p>`}`);
}
// The image saved from this project: what it is good for now, and where it went if it was moved.
function discRow() {
  const m = t(),
    d = S.image ? null : S.disc;
  if (!d) return "";
  const [k, c] = !d.here ? [2, "err"] : d.same ? [0, "fine"] : [d.test && !S.test ? 3 : 1, "soft"],
    x = m.isoS[k];
  return `<dt>${m.isoL}</dt><dd class="two iso"><span title="${esc(d.folder)}">${esc(d.name)}</span><button class="x" data-a="${d.here ? "folder" : "refind"}">${d.here ? m.folder : m.isoF}</button><small class="${c}">${typeof x == "function" ? x(esc(d.folder)) : x}</small></dd>`;
}
const subject = () => (S.image ? esc(S.image.name) : `${esc(S.title)}, ${dur(S.film.info.seconds)}`);
const view = () =>
  S.home
    ? { lang: langPage, about: aboutPage, licences: licencesPage, true: homePage }[S.home]()
    : [filmPage, menuPage, tryPage, burnPage][S.step]();
const busy = () => !["idle", "done", "failed", "cancelled"].includes(S.job.stage);
// The steps, as clips that fill with what has been made, and the head that runs over them
function line() {
  const m = t(),
    f = S.film,
    b = busy(),
    p = b ? overall(S.job) : written() ? 1 : 0,
    im = (L, k) => L.map((x, i) => `<img data-key="${k}${i}" style="--i:${i}" alt="" src="${x}">`).join("");
  const small = S.small[S.tpl],
    pages = (S.pages?.pages || [])
      .filter((x) => !x.moving)
      .slice(0, 3)
      .map((x) => u(`/page/${S.pages.stamp}-${x.id}`));
  const reels = [
    f
      ? im(
          f.scenes.slice(0, 4).map((x) => u(`/frame/${f.id}?t=${x}`)),
          "f" + f.id,
        )
      : "",
    f && small ? im([small, small, small], "m") : "",
    f && S.pages ? im(pages.length ? pages : [small], "p") : "",
    Array.from({ length: 32 }, (_, i) => `<i class="${i < p * 32 ? "on" : ""}"></i>`).join(""),
  ];
  const at = b ? 3 + p : !f ? 0.02 : S.step == 3 && S.job.stage == "done" ? 3.995 : S.step + 0.5;
  if (S.home || S.image) return "<i></i>";
  return `<nav class="line" aria-label="${m.stepsL}">${m.steps.map((s, i) => `<button class="clip ${(i == 0 && loading() && !f) || (i == 1 && S.step == 1 && f && !S.menu) ? "load" : ""}" data-s="${i}" ${i == S.step ? 'aria-current="step"' : ""} ${(i && !ready()) || b ? "disabled" : ""}><span class="reel ${i == 3 ? "bars" : ""}">${reels[i]}</span><b>${s}</b></button>`).join("")}<span class="head"><i style="--at:${at / 4}"></i></span></nav>`;
}
function draw() {
  const m = t();
  document.documentElement.lang = S.lang;
  const b = busy();
  const x = document.createElement("template");
  // on the left of the foot: the page before, or home where there is none
  const over = S.step == 3 && S.job.stage == "done",
    first = !S.step || over || S.image,
    // (that page has its own button for it)
    twice = over && !S.test && (S.job.mode == "iso" || S.job.good),
    left =
      S.home == "lang"
        ? "<i></i>"
        : S.home === true
          ? `<button class="btn" data-a="about">${m.about}</button>`
          : S.home == "licences"
            ? `<button class="btn" data-key="back" data-a="about">${m.back}</button>`
            : `<button class="btn" data-key="back" ${first ? 'data-a="home"' : `data-s="${S.step - 1}"`} ${b || loading() ? "disabled" : ""} ${twice ? 'style="visibility:hidden"' : ""}>${over ? m.home : m.back}</button>`,
    next = S.step < 3 && !S.home,
    id = "main" + (S.home ? "h" + S.home : S.step + (!S.step && S.film ? "f" : ""));
  x.innerHTML = `<a class="skip" href="#${id}">${m.skip}</a><header class="top"><button class="name" data-a="home" aria-label="${NAME}, ${m.home}" ${b || S.home === true || S.home == "lang" || loading() ? "disabled" : ""}>${LOGO}${esc(NAME)}</button>${line()}<div class="right">${pill()}<select class="lang" id="la" name="lang" aria-label="${m.langL}" ${b ? "disabled" : ""} ${S.home == "lang" ? 'style="visibility:hidden"' : ""}>${LANGS.map((l) => `<option value="${l}" lang="${l}" ${l == S.lang ? "selected" : ""}>${T[l].name}</option>`).join("")}</select></div></header><main id="${id}" tabindex="-1">${view()}</main><footer class="foot">${left}<div class="pop" data-key="pop">${notice()}</div><button class="btn go" data-key="next" data-s="${S.step + 1}" ${ready() && next ? "" : "disabled"} ${next ? "" : 'style="visibility:hidden"'}>${m.next}</button></footer>`;
  kids($("#app"), x.content);
  S.fresh = "";
  keep();
  mount();
  sound();
  platter();
}
const go = (dir = 1, then) => {
  document.documentElement.style.setProperty("--dir", dir);
  // the disc travels by itself only between two pages that both have it; otherwise it belongs to its page
  document.documentElement.classList.toggle("same-disc", !!$("#plate") && !S.home && (S.step == 0 || S.step == 3));
  if (!document.startViewTransition || calm) {
    draw();
    return then?.();
  }
  const v = document.startViewTransition(() => {
    draw();
    then?.();
  });
  v.ready.catch(() => {});
  v.finished.catch(() => {});
};
const meter = () => draw();
