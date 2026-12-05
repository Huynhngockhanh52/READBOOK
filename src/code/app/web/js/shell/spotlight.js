// Bring a region of the page into focus: scroll to it, ring it and dim the rest for a moment (.rb-spot).
// When it is scrolled out of view, `onLeave` runs (the ribbon goes back to showing the whole area). A page that is
// still loading (a book being fetched) may not have the region yet: wait for it up to WAIT_MS, then give up (onLeave).
// Only one spotlight lives at a time: a new one (or clearSpotlight) cancels the timers and the observer of the last.
const WAIT_MS = 2500;
const STEP_MS = 120;
let live = null;                                      // {timer, poll, obs} of the current spotlight

function stop() {
  if (!live) return;
  clearTimeout(live.timer);
  clearTimeout(live.poll);
  live.obs?.disconnect();
  live = null;
}

function unring() {
  document.querySelectorAll(".rb-focused").forEach((x) => x.classList.remove("rb-focused", "rb-spot"));
}

export function spotlight(selector, onLeave) {
  stop();
  unring();
  const me = { timer: 0, poll: 0, obs: null };
  live = me;
  const started = Date.now();
  const find = () => (typeof selector === "string" ? document.querySelector(selector) : selector);
  const ring = (el) => {
    el.scrollIntoView({ behavior: "smooth", block: "center" });
    el.classList.add("rb-focused");
    el.classList.remove("rb-spot"); void el.offsetWidth; el.classList.add("rb-spot");
    me.timer = setTimeout(() => {                    // after the scroll settles: leaving the region ends the focus
      if (live !== me) return;
      me.obs = new IntersectionObserver(([entry]) => {
        if (entry.isIntersecting || live !== me) return;
        el.classList.remove("rb-focused", "rb-spot");
        stop();
        onLeave?.();
      });
      me.obs.observe(el);
    }, 900);
  };
  const look = () => {
    if (live !== me) return;
    const el = find();
    if (el && el.offsetParent !== null) { ring(el); return; }
    if (Date.now() - started > WAIT_MS) { stop(); onLeave?.(); return; }
    me.poll = setTimeout(look, STEP_MS);
  };
  look();
  return true;
}

export function clearSpotlight() {
  stop();
  unring();
}
