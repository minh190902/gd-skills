# gd-skills — Game Design Skills for Claude Code

[![CI](https://github.com/minh190902/gd-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/minh190902/gd-skills/actions/workflows/ci.yml) ![version](https://img.shields.io/badge/version-0.12.1-blue) ![license](https://img.shields.io/badge/license-MIT-green)

A set of 20 skills that make Claude Code (and other agents that read Agent Skills) work like a **small game studio with a process** — a producer, a designer and a marketing lead:
- **walks you through the whole pipeline**, from idea to launch, one step at a time, with written gates between stages (works for first-time developers);
- **challenges ideas** with evidence instead of nodding along by default;
- **stops a new feature from breaking the logic of another**, using a map of who writes/reads state;
- **untangles things** when you feel overwhelmed;
- **always knows where the project stands;**
- **pushes back on the genre's stock answer** (the mentor who betrays, the slime as first enemy, the parchment menu) and remembers the game's own escapes so they do not become the next habit.

It also includes workflows for prototyping (one question, keep/kill criteria), writing specs, auditing systems, narrative design, economy balancing, pacing, UX, playtests and analyzing reference games.

The method is based on [Game Design Guide](https://gamedesign.guide) (CC BY 4.0, see [NOTICE.md](NOTICE.md)). The bundled tools read **Godot 4 / GDScript**, **TypeScript / JavaScript** (web engines such as Phaser, PixiJS, three.js) and **Nathan Hoad Dialogue Manager** files, and story flags kept in any code; the workflows work with any engine.

## Skills

**Auto** skills load when the request matches their description. **Manual** skills (written `/gd-x`) are milestone work: their description stays out of the agent's context, so they never start on a loose match. Type the command (`/gd-skills:gd-x` from the plugin, `$gd-x` in Codex), or ask for that work plainly: the rules block tells the agent to open the skill and follow it, and to only name the command when the skill is a possible next step.

**Orchestration and status**

| Skill | Loads | Use when |
|---|---|---|
| `gd-core` | auto | General design questions; setting up a design dir for a new game; routing to other skills |
| `gd-pipeline` | auto | "What do I do next?", "guide me", are we doing it right: stage, gates, one step at a time (ROADMAP.md) |
| `gd-status` | auto | Start/end of a session: "where are we, what's next" (STATE.md) |
| `gd-unstuck` | auto | When confused: splits the problem, finds the blocking decision, picks the next step |

**Design and creative**

| Skill | Loads | Use when |
|---|---|---|
| `gd-design-review` | auto | **Every time an idea comes up**: checks impact and conflicts, raises objections with severity |
| `gd-prototype` | auto | "Is it fun?": one-question prototype, keep/kill criteria written first, targeted self-tests, bots for balance |
| `gd-feature-spec` | auto | Writing a spec before coding |
| `gd-originality` | auto | A creative choice left open (twist, names, setting detail, art, game text), "too generic": name the default, keep conventions, log the moves (ORIGINALITY.md) |
| `gd-narrative-design` | auto | Choice and consequence, flag payoffs, character arcs |
| `gd-economy-balance` | auto | Sources/sinks, value curves, economy simulation |
| `gd-pacing-progression` | auto | Pacing, unlock schedule, FTUE |
| `/gd-game-analysis` | manual | Deconstructing reference games and extracting action items |

**Technical and audits**

| Skill | Loads | Use when |
|---|---|---|
| `gd-shaders` | auto | One asset, many variants: recolors, unit states, time of day, effects by shader while keeping the pixel grid and palette; audit shaders and screenshots |
| `gd-pixel-art` | auto | Make and review pixel art with an AI agent drawing: route per asset family (code, 3D, AI, hybrid), what to lock before drawing, eye rules, pixel-grid checker, lettered comparison sheets, owner sign-off with a stop rule, asset library (names, catalog, loose pieces, safe bulk renames), AI licence and disclosure records |
| `gd-pose-ref` | auto | A pose for a new motion or weapon, or a 3D pose that looks wrong: collect references as links (Pinterest via a signed-in browser, no screenshots), fetch them to a folder after the user agrees, triage and read them on numbered contact sheets within a budget of about six image reads, min/median/max ranges for the pose config and checker; references stay eye-only |
| `gd-ux-audit` | auto | Screen audits, S1–S4 severity |
| `/gd-feature-audit` | manual | Keep, merge or cut features; overlap matrix |
| `/gd-playtest` | manual | Test plans, result triage, decision log |

**Production and launch**

| Skill | Loads | Use when |
|---|---|---|
| `/gd-production-plan` | manual | Scope, time estimates, milestones, cut list, risks, budget |
| `/gd-go-to-market` | manual | Positioning, Steam page, wishlists, demo/festival, launch, publisher, business setup |

## Installation

Requirements: Claude Code (or another agent that reads Agent Skills), Python 3.10+ (standard library only).

### Option 1: Plugin marketplace (Claude Code)
```
/plugin marketplace add minh190902/gd-skills
/plugin install gd-skills@gd-skills
```
Skills will be named like `gd-skills:gd-core`. Then open your game and ask Claude to "set up the design dir for this game" (per Section 1 of `gd-core`).

### Option 2: Copy into the game repo (recommended for teams)
This keeps the skills in the game repo's git, so the whole team uses the same version.
```bash
git clone https://github.com/minh190902/gd-skills
python gd-skills/tools/install.py --target <game_repo> --init <game_dir>
```
- `--target`: the repo receiving the skills, copied to `<repo>/.claude/skills/gd-*`.
- `--init`: creates `<game_dir>/docs/design/` from the templates (without overwriting existing files) and inserts the rules block into the repo's `CLAUDE.md`.
- `--global`: installs into `~/.claude/skills/` for use in every project.
- `--profile full|coding|design|launch`: installs one group of skills (default `full`). Fewer skills means fewer descriptions in the agent's context at every session start. `gd-*` folders outside the profile are removed, and the rules block keeps only the lines whose skills are installed; rerun with another profile to switch.

  | Profile | Skills |
  |---|---|
  | `full` | all 20 |
  | `coding` | core, status, design-review, unstuck, prototype, feature-spec, originality, shaders, pixel-art, pose-ref |
  | `design` | `coding` + pipeline, narrative-design, economy-balance, pacing-progression, ux-audit |
  | `launch` | core, status, `/gd-feature-audit`, ux-audit, `/gd-playtest`, `/gd-production-plan`, `/gd-go-to-market` |
- `--agents`: also copies the skills to `<repo>/.agents/skills/` (see [Other agents](#other-agents)).
- `--dry-run`: only prints what would be done (copies, removals, files created).

`--init` also creates `<repo>/.claude/settings.json` when there is none, denying reads of engine caches and build output (`.godot/`, `*.import`, `*.uid`, Unity `Library/`, `Temp/`, `Builds/`). Images and audio stay readable for art, VFX and audio work. An existing `settings.json` is never changed; the installer prints the rules to add by hand.

**Updating:** `git pull`, then rerun the same command. The `gd-*` folders are fully replaced; your design docs are kept intact.

## Each game has a design dir

```
<game_root>/docs/design/
├── PROJECT.md      # identity, fantasy, pillars, success criteria, decision rights, core loop, risks
├── STATE.md        # where we are, next, open questions, parking lot (≤ 1 page)
├── ROADMAP.md      # pipeline stage, gate checklists, commercial/business tracks, stage debt
├── DECISIONS.md    # settled decisions and their rationale
├── SYSTEMS.md      # purpose of each system + auto-generated dependency map
├── ORIGINALITY.md  # genre/setting defaults to avoid + off-default moves already used (created on first use)
└── gd.config.json  # configuration for the tools
```
**Who decides what:** the agent settles technical details alone, logs small open choices as *Provisional* for you to confirm, and asks first about anything that changes the player's experience, is hard to undo, costs money or leaves the project. Defaults: `skills/gd-core/references/decision-rights.md`; your exceptions: `PROJECT.md`.

The skills are shared; the data lives in each game. In a monorepo with several games, each game has its own design dir.

`gd.config.json` (all keys are optional):
```json
{
  "state_owners":    {"GameState": "scripts/game_state.gd"},
  "instance_owners": {"HeroData": "scripts/data/hero_data.gd"},
  "save_systems":    ["SaveLoadManager"],
  "flag_set_fns":    ["set_flag"],
  "flag_read_fns":   ["check_flag", "get_flag"]
}
```
For a TypeScript game: `"state_owners": {"GameState": "src/core/types.ts"}` (an interface, type or class). Story flags kept in code: `flag_sources`, `flag_set_patterns`, `flag_read_patterns`. Docs limits and translated STATE headings: `"docs": {...}`. Originality log file, translated headings and "banned:" prefix, match threshold and window: `"originality": {...}`. Each script's docstring lists its keys.

## Tools

```bash
# Who writes/reads which state variable (direct vs via calls); blast radius; before/after diff. Zero config for Godot autoloads
python -I skills/gd-design-review/scripts/system_map.py <game_root> [--impact gold] [--snapshot f | --diff f]
# Flags set but never read, flags read but never set, broken jumps, orphan titles, choice & consequence table
python -I skills/gd-narrative-design/scripts/dialogue_audit.py <game_root> [--stage ch1] [--json]
# Per-stage economy simulation; ×1.2 curve check; exponential cost curve
python -I skills/gd-economy-balance/scripts/economy_sim.py sim model.json | curve 100 120 150 | growth --base 10 --rate 1.15
# STATE one page, decision index, STATE/ROADMAP stage agreement, decisions waiting for the owner (--fix regenerates the index)
python -I skills/gd-core/scripts/docs_check.py <game_root> [--fix] [--strict]
# Is this idea a listed genre default or a move the game already used? Log the accepted move
python -I skills/gd-originality/scripts/moves_log.py <game_root> check --move "text #tag" | add --kind twist --move "text #tag"
# Shaders and texture settings (Godot, Unity .meta, WebGL/canvas) vs the art style; screenshots vs the palette
python -I skills/gd-shaders/scripts/shader_audit.py <game_root> [--images shots/] [--strict]
# Pixel art on one whole-pixel grid, no semi-transparent pixels, colour caps per family, orphan pixels
python -I skills/gd-pixel-art/scripts/pixel_check.py <art_or_captures>... [--scale 3] [--max-colors 26] [--frame-width N] [--ignore-box X0,Y0,X1,Y1] [--match-as art/units/] [--strict]
# Lettered comparison sheet of art options at whole-number zooms (writes a PNG); assets x states grid, frame strips
python -I skills/gd-pixel-art/scripts/compare_sheet.py sheet.png now.png a.png b.png [--zoom 1,2,3] [--diff] [--keep-rows N] [--cols N | --strip W] [--ref IMG] [--append IMG] [--caption A=TEXT --font F.ttf] [--row-caption R=TEXT] [--crop X0,Y0,X1,Y1]
# Pose references: queue pins from collect_pins.js (browser), fetch a capped, paced batch (one summary line),
# numbered triage/detail contact sheets (20 per sheet, max side 1600), pose notes to min/median/max ranges
python -I skills/gd-pose-ref/scripts/fetch_refs.py <refs>/pose/spear-guard/queue.json --add batch.json   # or --add - (stdin)
python -I skills/gd-pose-ref/scripts/fetch_refs.py <refs>/pose/spear-guard/queue.json [--dry-run] [--max 30] [--delay 2]
python -I skills/gd-pose-ref/scripts/contact_sheet.py triage.png <refs>/pose/spear-guard/raw/ [--drop-small] [--near-dup 5] [--only 3,7] [--grid 8] [--mirror 3,7] [--cols 5] [--cell 240x320] [--per-sheet 20]
python -I skills/gd-pose-ref/scripts/pose_ranges.py <refs>/pose/spear-guard/pose_notes.json [--view side,three_quarter] [--json]
```
State changed through a signal, an event bus or a shared resource is invisible to `system_map.py`. Mark it in the file that does the change, one comment per line: `# @gd-writes: GameState.gold, reputation` (GDScript) or `// @gd-reads: GameState.day` (TypeScript / JavaScript). The file's system then counts as a writer or reader; a misspelt name is reported with its path and line. Details: `skills/gd-design-review/references/system-map.md`.

The skills read scripts and indexes before whole files: `docs_check.py` before STATE and ROADMAP, the DECISIONS index before its entries, `system_map.py --impact` before SYSTEMS.md, `moves_log.py list --kind` before ORIGINALITY.md.

Every script takes `--json` and exits 0 (ok), 1 (problems found; some only with `--strict`), 2 (target missing or wrong kind), so they can run in pre-commit hooks and CI.
The scripts are regex-based, not full parsers: treat their output as evidence to check, not as ground truth. Limitations are documented in each script's docstring.

## Usage examples

- *"I want to add a troop morale system that lowers loyalty after a defeat."* → `gd-design-review` lists every system writing/reading `loyalty`, flags conflicts with other systems that also touch loyalty, raises 🔴/🟠/🟡 objections and concludes Go / Park / Reject.
- *"I'm so confused, I don't know whether to do combat or story first."* → `gd-unstuck`.
- *"I've never made a game. What do I do next?"* → `gd-pipeline` finds the stage from ROADMAP.md and answers with one step: why, how, done when.
- *"How long will this take me alone?"* → type `/gd-production-plan` (a manual skill; the agent names it).
- *"When should I open the Steam page?"* → type `/gd-go-to-market`.
- *"Let's continue."* → `gd-status` reads STATE.md, compares it with git, and suggests the next task.
- *"Do the player's choices actually matter?"* → `gd-narrative-design`, workflow B.
- *"The houses look like they float and the new trees look pasted on."* → `gd-pixel-art` checks ground contact and the approved siblings' shading, runs `pixel_check.py`, and shows the owner a lettered sheet.
- *"Our dungeon feels like every other roguelike."* → `gd-originality` fills the genre defaults once, then names the default for each choice and moves away for a reason from this game.

## Other agents

The skills are plain `SKILL.md` folders (the Agent Skills format), so other agents load them too. `install.py --agents` also copies them to `<repo>/.agents/skills/`, the shared folder read by Codex, Gemini CLI, Antigravity, GitHub Copilot and Cursor. Other per-agent folders: Cursor `.cursor/skills/`, Windsurf `.windsurf/skills/`, Cline `.cline/skills/`, Kiro `.kiro/skills/`, Copilot `.github/skills/`; Claude Code `.claude/skills/`. Keep one rules file (`AGENTS.md`, imported by `CLAUDE.md`) so every agent follows the same workflow.

Manual skills by agent:
- **Claude Code** and **Antigravity** read `disable-model-invocation: true` in `SKILL.md`: the description is not loaded and the user starts the skill with `/gd-x`.
- **Codex** reads `agents/openai.yaml` in each manual skill (`policy: allow_implicit_invocation: false`): the user starts it with `$gd-x`.
- **Gemini CLI** and the others load every skill they find; to keep milestone skills out of the context, install a smaller `--profile`.

## Engine skills (complementary)

gd-skills owns the **design process**: stages, decisions, reviews, balance, playtests. For engine APIs and implementation (Godot nodes, Phaser scenes, save systems, shaders, Steam/itch uploads), pair it with an engine skill set such as [awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills). Install only the engine and the few discipline skills you use: skills with overlapping triggers (UI/UX, level design, dialogue) compete with `gd-ux-audit`, `gd-pacing-progression` and `gd-narrative-design`.

## Repo structure

```
gd-skills/
├── .claude-plugin/          # plugin.json + marketplace.json (Claude Code plugin)
├── .github/workflows/ci.yml # validate + tests (one cheap Linux job)
├── skills/                  # 20 gd-* skills (SKILL.md + references/ templates/ scripts/)
│   └── gd-core/templates/project/   # design dir skeleton for each game
├── tools/
│   ├── install.py           # install into a repo / globally, initialize the design dir
│   └── validate.py          # frontmatter, boundaries, links, orphan files, routing coverage, LF, JSON, version
├── tests/
│   ├── fixtures/mini_game/  # small Godot game with planted bugs
│   ├── fixtures/mini_web/   # small TypeScript game with planted bugs
│   ├── fixtures/originality/ # originality log in two languages
│   ├── fixtures/container_game/ # Godot game whose state lives in classes held by an autoload
│   ├── fixtures/shaders/    # planted shader problems: Godot pixel game, Unity imports, web canvas
│   └── test_tools.py
├── CHANGELOG.md · CLAUDE.md (contributor conventions) · LICENSE · NOTICE.md
```

## Development

```bash
python tools/validate.py                  # frontmatter, boundaries, links, orphans, routing coverage, LF, JSON, version
python -m unittest discover -s tests -v   # regression tests against small Godot and TypeScript fixtures
claude plugin validate .                  # Claude Code manifest check
```
Contributor conventions: see [CLAUDE.md](CLAUDE.md). Change history: [CHANGELOG.md](CHANGELOG.md).

## License

Code and skill content: [MIT](LICENSE). The method paraphrased from gamedesign.guide is under CC BY 4.0, credited in [NOTICE.md](NOTICE.md).
