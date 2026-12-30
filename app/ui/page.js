// Changing the page in place.
// The page is updated in place: what is already there stays, so nothing jumps and every change can be seen happening.
const idOf = (e) =>
  e.nodeType == 1
    ? e.id ||
      e.dataset.key ||
      e.dataset.a ||
      e.dataset.t ||
      e.dataset.n ||
      e.dataset.k ||
      e.dataset.b ||
      (e.dataset.s != null ? "s" + e.dataset.s : "")
    : "";
function roll(a, b) {
  const w = a.firstElementChild,
    n = b.firstElementChild;
  if (!w || w.innerHTML == n.innerHTML) return;
  a.replaceChildren(n);
  if (calm) return;
  w.setAttribute("aria-hidden", "true");
  a.append(w);
  w.animate([{ opacity: 1 }, { opacity: 0, transform: "translateY(-.6em)" }], {
    duration: 130,
    easing: "ease-in",
    fill: "forwards",
  }).finished.then(
    () => w.remove(),
    () => w.remove(),
  );
  n.animate(
    [
      { opacity: 0, transform: "translateY(.6em)" },
      { opacity: 0, transform: "translateY(.6em)", offset: 0.36 },
      { opacity: 1, transform: "none" },
    ],
    { duration: 360, easing: "cubic-bezier(.2,.8,.2,1)" },
  );
}
function morph(a, b) {
  if (a.nodeType != 1) {
    if (a.data != b.data) a.data = b.data;
    return;
  }
  if (a.dataset.bgv != null) return;
  const film = a.classList.contains("tv");
  for (const { name, value } of [...b.attributes])
    if (a.getAttribute(name) != value && !(film && name == "class")) a.setAttribute(name, value);
  for (const { name } of [...a.attributes]) if (!b.hasAttribute(name) && name != "open") a.removeAttribute(name);
  if (a.tagName == "INPUT") {
    if (a.type == "checkbox") a.checked = b.hasAttribute("checked");
    else if (a !== document.activeElement && a.value != b.value) a.value = b.value;
    return;
  }
  if (a.dataset.roll != null) return roll(a, b);
  kids(a, b);
  if (a.tagName == "SELECT") {
    const o = b.querySelector("[selected]");
    if (o) a.value = o.value;
  }
}
function kids(a, b) {
  let x = a.firstChild;
  for (const n of [...b.childNodes]) {
    const k = idOf(n);
    let m = null;
    if (k) {
      for (let y = x; y; y = y.nextSibling)
        if (y.nodeName == n.nodeName && idOf(y) == k) {
          m = y;
          break;
        }
    } else if (x && x.nodeName == n.nodeName && !idOf(x)) m = x;
    if (!m) a.insertBefore(n, x);
    else {
      if (m == x) x = x.nextSibling;
      else a.insertBefore(m, x);
      morph(m, n);
    }
  }
  while (x) {
    const y = x.nextSibling;
    x.remove();
    x = y;
  }
}
// A text that can change where it is. `all`: every text it can show, so that its place is always wide enough.
const lab = (x, ...all) =>
    `<span class="lab" data-roll data-w="${esc(all.reduce((a, b) => (b.length > a.length ? b : a), ""))}"><span>${x}</span></span>`,
  ring = `<svg class="ring" viewBox="0 0 120 120" aria-hidden="true">${slices({ off: "color-mix(in srgb,currentColor 28%,transparent)", disc: "currentColor" }, 60, 60, 18, 56)}</svg>`;
const seg = (k, o, v, l, c = "seg", n = 2, no = -1) =>
  `<div class="${c}" role="group" aria-label="${l}" style="--n:${n}">${o.map((x, i) => `<button data-a="${k}${i}" aria-pressed="${i == v}" ${i == no ? "disabled" : ""}>${x}</button>`).join("")}</div>`;
const pick = (k, l) =>
  `<div class="slot" data-key="slot${k}"><button class="btn" data-a="pick${k}">${l}</button>${S.err[k] ? `<p class="fn err" role="alert">${errText(S.err[k])}</p>` : `<p class="fn soft">${S.file[k] ? esc(S.file[k].name) : ""}</p>`}</div>`;
const num0 = (n) => new Intl.NumberFormat(S.lang).format(n),
  usable = (x) => x.how && x.state != "empty" && x.state != "letters";
const nameOf = (k) => S.names[k] ?? S.film.names[S.lang][k],
  track = (k, x, n, on, no) =>
    `<div class="chk" data-key="t${k}${n}"><input type="checkbox" name="${k}${n}" id="${k}${n}" data-t="${k}${n}" aria-label="${esc(nameOf(k + n))}" ${on ? "checked" : ""} ${no ? "disabled" : ""}><span><input type="text" class="nm" data-n="${k}${n}" name="name-${k}${n}" maxlength="60" autocomplete="off" aria-label="${t().rename}" value="${esc(nameOf(k + n))}" ${no ? "disabled" : ""}><small>${esc([k == "a" ? { 1: t().mono, 2: "stereo", 6: "5.1", 8: "7.1" }[x.ch] || x.ch : x.lines ? t().lines(num0(x.lines)) : "", k == "s" && x.how && x.state == null ? t().counting : "", k == "s" && !x.how ? t().cant : "", x.name].filter(Boolean).join(", "))}</small>${k == "s" && t().subs[x.state] ? `<small class="${no ? "err" : "odd"}">${t().subs[x.state](hms(x.end || 0))}</small>` : ""}</span></div>`;
const loading = () => !!S.load && S.load != "ask" && S.load != "job";
