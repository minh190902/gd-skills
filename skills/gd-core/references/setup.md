# Setting up a game's design dir

Done once per game, when `<game_root>/docs/design/PROJECT.md` does not exist. `tools/install.py --init` does steps 1 and 8; the agent does the rest.

1. Create `<game_root>/docs/design/`, then copy the files in gd-core `templates/project/` into it (skip `CLAUDE.snippet.md` and `claude-settings.json`). Do not overwrite existing files.
2. Fill in `PROJECT.md` from the GDD/README/code. Where information is missing, write "TODO — ask the user"; do not invent. Ask the user for the pillar order and for the "Decision rights" exceptions; leave the exceptions empty when they have none (the defaults apply).
3. Adjust `gd.config.json` to the actual code: state owners (Godot autoloads holding state, or the TypeScript interface/class of the game state), instance owners (Resources or types such as HeroData), names of the set/check flag functions or the flag patterns for flags kept in code.
4. Run `system_map.py` (part of gd-design-review) to fill the auto-generated part of SYSTEMS.md. Write the "Purpose" section from the header comment of each file. State that changes through signals, an event bus or shared resources is invisible to the regex: mark it in code with `@gd-writes` / `@gd-reads` comments (gd-design-review).
5. Fill in STATE.md from recent `git log --oneline` and existing TODOs.
6. Fill in ROADMAP.md and the `Stage:` line of STATE.md per `gd-pipeline` Workflow D (find the current stage from evidence, list stage debt).
7. Run `docs_check.py` once to confirm the docs are consistent.
8. Offer to add `CLAUDE.snippet.md` to the repo's CLAUDE.md (replacing `{{DESIGN_DIR}}`) so the rules are always applied, and `claude-settings.json` as `.claude/settings.json` if the repo has none (it denies reads of engine caches and builds; images and audio stay readable because art and audio work need them). Claude Code does not read a `.claudeignore` file; read rules in settings are the mechanism.
