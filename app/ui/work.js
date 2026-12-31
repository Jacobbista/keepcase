// Burning: the drives and the long work.
// The long work. Once the disc is being written it is too late to stop.
const writingNow = () => ["burn", "check"].includes(S.job.stage);
let wake;
async function watch() {
  let was = busy();
  while (1) {
    let j;
    try {
      j = await ask("state");
    } catch (e) {
      if (busy()) {
        S.job = { stage: "failed", code: "gone" };
        draw();
      }
      await new Promise((r) => setTimeout(r, 5000));
      continue;
    }
    if (j.stage == "done" && busy() && S.film)
      S.burned = { at: Date.now() / 1000, kind: j.mode == "iso" ? "iso" : S.test ? "test" : "burn" };
    const live = !["idle", "done", "failed", "cancelled"].includes(j.stage);
    was = was || busy();
    if (live || busy()) S.job = j;
    if (j.stage == "done" && j.mode == "iso" && was) lookDisc();
    const b = busy();
    if (S.stopping && (!b || writingNow())) S.stopping = false;
    if (!b || writingNow()) $("dialog.sure")?.close("");
    if (b != was) {
      was = b;
      if (S.step == 3) {
        draw();
        $("main h1")?.focus();
      }
      if (!b) {
        drives();
        if (S.step == 3 && j.stage != "done") pace();
      }
    } else if (b) meter();
    await new Promise((r) => {
      wake = r;
      setTimeout(r, b ? 500 : S.step == 3 ? 1000 : 15000);
    });
  }
}
// Written, then read again, at the speeds the program measured or expects for this drive.
const writing = (d) => {
  const n = used() * 1e9;
  return n / (d?.write || 9e6) + 60 + n / (d?.read || 18e6);
};
// What was confirmed holds for that very disc: another one in the burner has to be confirmed anew.
const isDisc = (a, b) => a && b && ["letter", "media", "blank", "label", "held", "total"].every((k) => a[k] === b[k]);
let looking = 0,
  again;
async function drives() {
  clearTimeout(again);
  if (looking || S.step != 3 || busy() || S.job.stage == "done") return;
  looking = 1;
  let was = JSON.stringify([S.drives, S.drive]);
  const had = room(inside());
  try {
    const r = await ask("drives");
    S.drives = r.drives;
    S.win = r.windows;
    if (!S.drives.some((d) => d.letter == S.drive))
      S.drive =
        (S.drives.find((d) => d.ok && d.media >= 18) || S.drives.find((d) => d.bluray) || S.drives[0])?.letter || "";
    if (S.error?.from == "drives") {
      S.error = null;
      was = "";
    }
  } catch (e) {
    const old = S.error?.from == "drives";
    S.drives = S.drives || [];
    oops(e);
    S.error.from = "drives";
    if (!old) was = "";
  }
  looking = 0;
  if (S.sure && S.load != "job" && !isDisc(S.sure.disc, inside())) {
    S.sure = null;
    S.error = { code: "changed", detail: "" };
    was = "";
  }
  if (S.step == 3 && !busy() && had != room(inside())) plan();
  if (S.step == 3 && !busy() && S.load != "job" && was != JSON.stringify([S.drives, S.drive])) redraw();
  if (S.step == 3 && !busy() && S.win !== false) again = setTimeout(drives, 3000);
}
const redraw = () => {
  const a = document.activeElement,
    k = a?.id
      ? "#" + CSS.escape(a.id)
      : a?.dataset?.a
        ? `[data-a="${a.dataset.a}"]`
        : a?.tagName == "H1"
          ? "main h1"
          : "";
  draw();
  if (k) $(k)?.focus({ preventScroll: true });
};
async function pace() {
  lookDisc();
  if (S.image) {
    S.pace = 0;
    return redraw();
  }
  const k = S.test;
  S.pace = null;
  try {
    const r = await ask("pace", { id: S.pid, project: project() });
    if (r.old || k != S.test) return;
    S.pace = r.seconds;
  } catch {
    return;
  }
  if (S.step == 3 && !busy()) redraw();
}
async function start(mode) {
  S.load = "job";
  if (S.image) S.image.room = room(inside());
  S.error = null;
  S.job = { stage: "idle" };
  draw();
  try {
    const r = await ask("start", {
      id: S.pid,
      project: S.film && project(),
      image: S.image,
      mode,
      drive: S.drive,
      sure: S.sure?.disc,
      title: t().iso,
    });
    S.load = "";
    if (!r.none) {
      S.job = r.job;
      S.mark = S.film && sig();
      S.room = mode == "burn" ? room(inside()) : 0;
      wake?.();
    }
  } catch (e) {
    S.load = "";
    oops(e);
  }
  S.sure = null;
  draw();
  if (busy()) $("main h1")?.focus();
  else drives();
}
