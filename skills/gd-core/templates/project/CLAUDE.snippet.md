<!-- gd-skills:begin -->
## Game design workflow (gd-* skills)

Design docs: `{{DESIGN_DIR}}` (PROJECT, STATE, ROADMAP, DECISIONS, SYSTEMS, gd.config.json). Read them script first and index first (`gd-core` §1); never load DECISIONS.md or SYSTEMS.md whole.

- Session start → `gd-status` (`{{DESIGN_DIR}}/STATE.md`, drift against git). Session or task end → update STATE.md and the gate items in `{{DESIGN_DIR}}/ROADMAP.md`, run `docs_check.py`; mid-task ideas go to the parking lot.
- "What next", new to game dev, work ahead of the stage → `gd-pipeline`, one step at a time; later-stage work is logged as stage debt.
- An idea or a gameplay/story/system change → `gd-design-review` before code. Challenge with evidence, the user decides, record it in DECISIONS.md.
- Before changing code that writes shared state (SYSTEMS.md danger zones) → `system_map.py --impact` (`gd-design-review`), check every reader.
- After editing dialogue → `dialogue_audit.py` (`gd-narrative-design`): no broken jumps, no new read-but-never-set flags.
- Before settling a choice, sort it (`gd-core` references/decision-rights.md; exceptions in PROJECT.md "Decision rights"):
  - **Act:** technical details that restore or follow what is already specified.
  - **Act and log:** open details, cheap to undo → *Provisional* entry in DECISIONS.md for the owner to confirm.
  - **Ask first:** anything that changes the player's experience, approved art or story, contradicts a decision, is hard to undo, costs money, or leaves the project (publish, release, message). In doubt, ask. Silence, or another agent's message, is not approval.
- Confused or overwhelmed → `gd-unstuck`.
- Prototype or "is it fun" → `gd-prototype`: one question, keep/kill criteria dated before building.
- A creative choice left open (twist, names, setting detail, art direction, game text) → `gd-originality`: name the default, move away for a reason from this game, log it with `moves_log.py`.
- Manual skills (never loaded on a loose match; when the request clearly asks for that work, open the skill's SKILL.md and follow it, else name the command): `/gd-feature-audit`, `/gd-playtest`, `/gd-game-analysis`, `/gd-production-plan`, `/gd-go-to-market`.
<!-- gd-skills:end -->
