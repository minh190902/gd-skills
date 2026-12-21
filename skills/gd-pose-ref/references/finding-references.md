# Finding pose references

How to get 10-30 useful images for one pose topic, and what to keep. The output of the whole skill is
numbers and notes; the images are a means and stay outside the game repo.

## Contents
- [Where to look](#where-to-look)
- [Route 1: a signed-in browser tool](#route-1-a-signed-in-browser-tool)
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
when to stop.

1. Open a new tab on the Pinterest search for one term from the table below.
2. Screenshot the result grid; pick candidates by the usability rules below, not by beauty.
3. Open each candidate pin to reach the large image; record the pin URL, the uploader shown and the
   date. Save the large image, or a screenshot of the pin when saving is not possible, into the topic
   folder (route 2 layout).
4. Scroll a few screens per term, then change the term. Stop at 10-30 kept images per topic.

Rules for this route:
- **Human pace, small numbers.** Pinterest's terms forbid scraping and bulk download: open pins one by
  one, no scripts that walk the feed, no batch download of every image on a page.
- **Never sign in for the user** and never type a password, code or payment detail. If a sign-in wall,
  captcha or "unusual activity" page appears, stop and ask the user to deal with it, then continue.
- Do not follow, save to boards, like or comment: the account is the user's.
- If no browser tool is available, tell the user it can be installed (Claude in Chrome, or the desktop
  app's browser) and switch to route 2 now; do not wait for it.

## Route 2: the user saves the images
The user (or the agent with a plain download of single image URLs the user gave) saves images into the
reference folder: outside git, for example a sibling folder of the repo or a raw-art store the project
already uses. One folder per topic:

```
<refs>/pose/
  spear-two-hand-guard/
    sources.json        # one entry per image: url, by, taken, note
    spear_01.jpg
    spear_02.png
    sheet.png           # contact_sheet.py output, rebuilt any time
    pose_notes.json     # the numbers read from the sheet
  bow-draw/
    ...
```

Give the user the search terms for the topic and the usability rules below, and ask for 10-30 images
plus the page URL of each (copying the address bar of each pin is enough). Screenshots of a board are
fine when saving single images is awkward.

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
Keep an image when it is, in order of weight:
1. **The game's view or next to it.** Side and three-quarter views beat front views for anything held
   in two hands: hand spacing along a shaft cannot be read head-on. Match the game's camera (a high
   oblique camera still reads poses mostly from the side).
2. **Whole figure and whole weapon.** Both hands visible, both feet in frame, the weapon's two ends
   visible or easy to infer. Cropped feet hide the stance; a hidden hand hides the grip.
3. **A real body.** Photos and anatomical studies of real people first; then careful drawings from life;
   heavily stylised art (impossible proportions, flipped grips for drama, weightless poses) last, and
   never as the only source for a number.
4. **One clear phase.** The key pose of the motion (full draw, end of thrust), not a blurred middle.
5. **Readable size.** Shorter side about 300 px or more; open the pin for the large image.

Drop an image when the weapon is a prop held wrongly (a common thing in costume shoots), the pose
exists only for the camera, or it duplicates one already kept (same shoot, same angle). Aim for spread:
several people, builds and sources, so the range is not one person's habit.

## Saving with sources
Every image gets an entry in the folder's `sources.json` (template: `templates/sources.json`): page
URL (the pin, not the image CDN address), who posted it when shown, the date taken, a short note. The
contact sheet prints these next to each number and notes images without one. Why: a number in the
pose config must be traceable to the images it came from, and a later reader must be able to see that
nothing from them went into the game.
