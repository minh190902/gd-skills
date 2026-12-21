# Finding pose references

How to get 10-30 useful images for one pose topic onto disk, and what to keep. The output of the whole
skill is numbers and notes; the images are a means and stay outside the game repo. Finding and fetching
put no image into the agent's context: links travel as text, files go straight to a folder, and the eye
first meets them on a contact sheet (SKILL.md section 1, budget of about six image reads a session).

## Contents
- [Where to look](#where-to-look)
- [Route 1: a signed-in browser tool](#route-1-a-signed-in-browser-tool)
- [The queue and the fetch](#the-queue-and-the-fetch)
- [Route 2: the user saves the images](#route-2-the-user-saves-the-images)
- [Search terms by pose type](#search-terms-by-pose-type)
- [Which images are usable](#which-images-are-usable)
- [Saving with sources](#saving-with-sources)

## Where to look
| Source | Good for | Watch out |
|---|---|---|
| Pinterest (search, then boards that collect one topic) | volume: photo shoots, martial arts stills, anatomy sheets, all in one feed | many re-pins lose the original source; heavy stylised art; the site forbids scraping |
| Pose reference sites built for artists (timed-drawing sites, pose libraries with model photos) | clean full-body photos, often several angles of one pose | read each site's terms; free tiers limit downloads |
| Historical martial arts (HEMA) and traditional weapon schools: manuals, club photos, instructional video frames | real grips and stances for spear, staff, sword and shield, bow | video: pause on the key pose; the frame is a reference like any image |
| Sports and stage combat: javelin, archery, fencing, rowing, stunt reels | real weight shift, follow-through, hit reactions | sport technique differs from battle technique; note it |
| Anatomy and figure-drawing books, motion-study plates | proportions, run and walk cycles from the side | old plates are often public domain, still study only |

Start with Pinterest when the user has an account there (it finds a whole family of poses fast), then
fill gaps (a missing side view, a missing phase of the motion) from the others.

## Route 1: a signed-in browser tool
Use it when the session has a browser that acts with the user's own sign-ins, for example Claude in
Chrome (tools named `mcp__claude-in-chrome__*`) or the browser pane of the Claude desktop app (tools
named `mcp__Claude_Browser__*`). **Before the first browser step, read that tool's own skill**
(`chrome-browser` or `built-in-browser`): it covers loading the tools, tabs, site permissions and
when to stop. Load the JavaScript tool together with the navigation tools.

1. Open a new tab on the Pinterest search for one term from the table below:
   `https://www.pinterest.com/search/pins/?q=<term, URL-encoded>`.
2. Run `scripts/collect_pins.js` (the whole file) through the tool's JavaScript call (Claude in Chrome:
   `javascript_tool`). It scrolls four times, 1.5 s apart, and returns one JSON batch of up to 40 pins:
   `{"query", "page", "collected", "pins": [{"pin", "img", "alt"}], "wall"}`. `img` is the 736 px wide
   copy of the image the page already shows. If the tool hands back an empty object or a pending
   promise, run a second call: `JSON.stringify(window.__gdPoseRefBatch)`.
3. Save the batch without retyping it into a file by hand: pass it on stdin, for example
   `python -I <skill_dir>/scripts/fetch_refs.py <refs>/pose/<topic>/queue.json --add - <<'EOF'` followed
   by the batch and `EOF`. Pins already queued are left out; the reply is one line.
4. Next term: 3-5 terms per topic is usually enough for 30-60 candidates. Use the `alt` text only to
   spot obvious misses (a cosplay shop, a cartoon); the real choice happens on the triage sheet.

Rules for this route:
- **No screenshots to browse.** At most one screenshot in the collect phase, and only to understand an
  odd result (zero pins without a wall, an unexpected page). Do not open pins one by one, do not zoom.
- **Small numbers, human pace.** A few scrolls per query, a handful of queries per topic, no walking
  through boards or related-pin chains, no repeated runs over the same page. Pinterest's terms restrict
  automated collection: this route reads only what the user's own session already displays, for private
  study, in small batches the user agrees to; if the user or the site objects, use route 2.
- **Never sign in for the user** and never type a password, code or payment detail. `"wall": true`, a
  captcha or an "unusual activity" page: stop and ask the user to deal with it, then continue.
- Do not follow, save to boards, like or comment: the account is the user's. The snippet only reads the
  page and scrolls.
- If no browser tool is available, tell the user it can be installed (Claude in Chrome, or the desktop
  app's browser) and switch to route 2 now; do not wait for it.

## The queue and the fetch
`<refs>/pose/<topic>/queue.json` holds every batch (one per query). Downloading is a separate step:

1. `fetch_refs.py <topic>/queue.json --dry-run` prints one line: how many new images would come, how
   many stay queued for a later run, from which hosts, about how many MB.
2. **Ask the user** (a question they answer, not a sentence buried in text) with that line. Each run
   needs its own yes; a yes for 30 images is not a yes for the next 30.
3. `fetch_refs.py <topic>/queue.json` downloads up to 30 (`--max`, at most 100) into `<topic>/raw/`, at
   least 1 s apart (`--delay`, default 2), named `<topic>_001.jpg` and on, and writes
   `raw/sources.json`: the pin page as `url`, the image URL, the query, the alt text, the date, the size
   and a hash. Pins and identical files already fetched are skipped without a request. One summary
   line; `--json` gives the details.
4. `rate-limited` (HTTP 429, or three failures in a row): the run stopped. Do not retry the same day;
   read what is already on disk, or ask the user to save the missing images (route 2).
5. The script refuses a folder inside a git repo. References never go into the game repo, its art
   folders or any model's input.

## Route 2: the user saves the images
The user saves images into the reference folder: outside git, for example a sibling folder of the repo
or a raw-art store the project already uses. When the user pastes image or pin URLs instead, put them in
a batch (`{"query": "user", "pins": [{"pin": "<page>", "img": "<image URL>"}]}`) and use the queue and
the fetch as above. One folder per topic:

```
<refs>/pose/
  spear-two-hand-guard/
    queue.json          # batches from collect_pins.js (fetch_refs.py --add)
    raw/
      sources.json      # one entry per image: file, url (pin page), image_url, query, fetched, size
      spear-two-hand-guard_001.jpg
      spear-two-hand-guard_002.jpg
    triage_01.png       # contact_sheet.py output, rebuilt any time
    detail.png          # the kept numbers, big
    pose_notes.json     # triage decisions and the numbers read from the detail sheets
  bow-draw/
    ...
```

Give the user the search terms for the topic and the usability rules below, and ask for 10-30 images
saved into `raw/` plus the page URL of each in `raw/sources.json` (copying the address bar of each pin
is enough). Do not ask for screenshots of a board: one board screenshot is many small figures and is
read like a triage sheet, not measured.

## Search terms by pose type
English terms find the most. Add "reference", "side view", "photo" or "pose" to narrow; add the era or
culture only after the plain term, because period-costume searches bring mostly stylised art.

| Pose type | Search terms |
|---|---|
| Spear or polearm, two-hand grip | `spear two hand grip side view`, `polearm guard stance reference`, `spear fighting stance photo`, `qiang spear basic stance`, `HEMA spear guard` |
| Thrust and lunge | `spear thrust lunge side view`, `lunge pose reference side`, `fencing lunge side view`, `bayonet thrust stance` |
| Staff sweep, overhead strike | `bo staff sweep pose`, `staff overhead strike reference`, `quarterstaff guard stance` |
| Bow draw and release | `archer full draw side view`, `traditional archery draw anchor`, `horseback archery draw` (mounted), `archery release follow through` |
| Crossbow aim and reload | `crossbow aiming pose reference`, `crossbow spanning stirrup`, `kneeling crossbow aim` |
| Sword and shield | `sword and shield guard stance`, `shield wall stance reference`, `sword shield block pose side view` |
| One-hand sword or sabre, two-hand blade | `sabre cut pose reference`, `dao broadsword stance`, `longsword guard side view`, `overhead sword strike pose` |
| Run and walk cycles | `run cycle side view reference`, `soldier running side view photo`, `walk cycle reference photo`, `muybridge running man` |
| Carrying weapons while moving | `running with spear reference`, `marching with spear on shoulder`, `soldier carrying shield running` |
| Hit reactions and falls | `hit reaction pose reference`, `stumble backwards pose`, `falling pose reference side view`, `stunt fall photo` |
| Idle and rest | `standing with spear grounded`, `leaning on spear pose`, `soldier at ease with shield` |
| Mounted | `horse rider lance couched`, `mounted archer pose`, `cavalry charge side view photo` |

When a term returns mostly stylised illustrations, switch to "photo", a sport, or a martial art name
(the people who practise a weapon post the best real grips).

## Which images are usable
These rules are applied on the triage sheet, by number (`pose_notes.json` → `triage`). Keep an image
when it is, in order of weight:
1. **The game's view or next to it.** Side and three-quarter views beat front views for anything held
   in two hands: hand spacing along a shaft cannot be read head-on. Match the game's camera (a high
   oblique camera still reads poses mostly from the side).
2. **Whole figure and whole weapon.** Both hands visible, both feet in frame, the weapon's two ends
   visible or easy to infer. Cropped feet hide the stance; a hidden hand hides the grip.
3. **A real body.** Photos and anatomical studies of real people first; then careful drawings from life;
   heavily stylised art (impossible proportions, flipped grips for drama, weightless poses) last, and
   never as the only source for a number.
4. **One clear phase.** The key pose of the motion (full draw, end of thrust), not a blurred middle.
5. **Readable size.** Shorter side about 300 px or more (`contact_sheet.py --drop-small` leaves the
   others off; the fetched 736 px copies usually pass).

Drop an image when the weapon is a prop held wrongly (a common thing in costume shoots), the pose
exists only for the camera, or it duplicates one already kept (same shoot, same angle;
`--near-dup 5` catches the same photo pinned twice). Aim for spread:
several people, builds and sources, so the range is not one person's habit.

## Saving with sources
Every image gets an entry in its folder's `sources.json` (template: `templates/sources.json`; written by
`fetch_refs.py`, by hand for route 2): page URL (the pin, not the image CDN address), who posted it
when shown, the date, a short note. The contact sheet prints these next to each number and notes images
without one. Why: a number in the pose config must be traceable to the images it came from, and a later
reader must be able to see that nothing from them went into the game.
