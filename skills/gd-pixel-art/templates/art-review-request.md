# Art review request (template)

Copy into the message to the owner. Plain language only: no internal codes, file names or rule numbers without saying what they look like. Attach the sheet and the captures; the owner should be able to answer from the pictures alone.

---

**What this is about:** <one line: which asset or family, and why it changed ("the village houses: you said they float")>

**Sheet:** <path or attached image> — letters under each column, zoom (or asset) at the left of each row. Captions are here, not on the sheet.
- **<A or "Now">** the current version.
- **<B>** <what is different, as seen: "contact shadow under every wall, grass strip along the base">.
- **<C>** <what is different>.
- **<D>** <optional>.

**What changed:** <per option: changed share and region from `compare_sheet.py --diff`; everything else is the same as the current version>.

**In the game:** <captures at each target resolution, e.g. 1920x1080 and 1280x800> · <clip or frame strip if it moves> · conditions: <season, time of day, lights, zoom>.

**Numbers (guards, not verdicts):** <checker result: problems and notes> · <one or two measured values that matter, and how they were measured>.

**Question:** <one plain question>. **I recommend <letter>** because <reason the owner can check in the picture>.

<up to 3 more questions, one topic each, recommendation first>

**Still weak (not solved by any option):**
- <worst first>

**Not on this sheet:** <what was left out and why>

**After your pick I will:** <freeze the recipe, record the decision, rebake check, next asset>.

---

Checklist before sending:
- [ ] The current version is a column, if one exists.
- [ ] 2-4 options; each differs visibly at 1x (`compare_sheet.py` exit 0); the diff row shows only the intended changes.
- [ ] Every weak point named has a location and was checked on a zoomed crop.
- [ ] Derived states: the foot line and base rows match the approved state (`--keep-rows`), and the game shows each state.
- [ ] The sheet sits in a git-ignored scratch folder; the project's full test suite passed with the new art in place.
- [ ] Captures at every target resolution; a clip for anything that moves.
- [ ] The asset shown alone and in composite.
- [ ] No internal codes without a description.
- [ ] Nothing called "good" or "done" by the agent; weak points listed.
