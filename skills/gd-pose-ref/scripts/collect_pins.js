// collect_pins.js - COLLECT phase of gd-pose-ref: list the pins a Pinterest search page shows, as compact
// JSON, without any screenshot. Paste the whole file into the browser tool's JavaScript call (Claude in
// Chrome: javascript_tool) on a search results page, e.g. https://www.pinterest.com/search/pins/?q=...
// Edit the three settings on the first line only. It scrolls the page a few times (the grid drops pins
// that leave the screen, so it collects after every scroll), never clicks, saves, follows or signs in.
//
// Returns one batch: {"query", "page", "collected", "pins": [{"pin", "img", "alt"}], "wall"}.
// "img" is the largest common size (736x) of the image the page already shows. Save the batch into the
// topic's queue with: python -I fetch_refs.py <topic>/queue.json --add -  (batch on stdin).
// "wall": true means a sign-in wall or captcha and no pins: stop and ask the user, never sign in.
// If the tool does not await promises, run a second call: JSON.stringify(window.__gdPoseRefBatch)
(async () => {
  const SCROLLS = 4, WAIT_MS = 1500, MAX_PINS = 40;           // keep small: human pace, one query
  const pins = new Map();
  const grab = () => {
    for (const img of document.querySelectorAll('a[href*="/pin/"] img[src*="pinimg.com"]')) {
      const a = img.closest('a[href*="/pin/"]');
      const id = (a.getAttribute("href").match(/\/pin\/([\w-]+)/) || [])[1];
      const src = img.currentSrc || img.src;
      if (!id || pins.has(id) || pins.size >= MAX_PINS) continue;
      if (!/\/(\d+x\d*|originals)\//.test(src) || img.naturalWidth && img.naturalWidth < 100) continue;
      const alt = (img.alt || a.getAttribute("aria-label") || "").replace(/\s+/g, " ").trim().slice(0, 100);
      pins.set(id, {pin: `https://www.pinterest.com/pin/${id}/`,
                    img: src.replace(/\/(\d+x\d*|originals)\//, "/736x/"), alt});
    }
  };
  grab();
  for (let i = 0; i < SCROLLS && pins.size < MAX_PINS; i++) {
    window.scrollBy(0, Math.round(window.innerHeight * 0.9));
    await new Promise(r => setTimeout(r, WAIT_MS));
    grab();
  }
  const wall = pins.size === 0 &&
    !!document.querySelector('input[type="password"], iframe[src*="captcha"], [data-test-id*="login"]');
  const batch = {query: new URL(location.href).searchParams.get("q") || "", page: location.href,
                 collected: new Date().toISOString().slice(0, 10), pins: [...pins.values()], wall};
  window.__gdPoseRefBatch = batch;
  return JSON.stringify(batch);
})()
