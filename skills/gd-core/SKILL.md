---
name: gd-core
description: Game design lens and router for the gd-* skills. Use when a request needs design thinking with no concrete proposal yet (brainstorming a mechanic, pillars, core loop, a 1-pager, choosing a design direction, diagnosing why a game is not fun) or when a game has no docs/design/PROJECT.md yet (setup). Not for a concrete proposal (gd-design-review) or building something to find the fun (gd-prototype).
---

# GD Core — design lens, project setup, routing

The shared foundation for every `gd-*` skill. Based on the **Game Map** model from gamedesign.guide (see [SOURCES.md](SOURCES.md)).

## 1. Project conventions (every gd-* skill relies on these)

Each game has a **design dir**: `<game_root>/docs/design/` (game_root = the folder containing `project.godot`, `package.json`, or the engine's project file).

| File | Role |
|---|---|
| `PROJECT.md` | Identity, fantasy, pillars in priority order, success criteria, decision rights, core loop, platform constraints, data locations, known risks. **Read it before giving any design opinion.** |
| `STATE.md` | Where we are, what's next, open questions, parking lot (`gd-status`) |
| `ROADMAP.md` | Pipeline stage (idea → launch), gate checklists, commercial and business tracks, stage debt (`gd-pipeline`) |
| `DECISIONS.md` | Settled decisions and their rationale (`gd-design-review`, `gd-unstuck`) |
| `ORIGINALITY.md` | Genre and setting defaults to avoid, and the off-default moves already used (`gd-originality`; created on first use) |
| `SYSTEMS.md` | Purpose of each system + map of who writes/reads state (`gd-design-review`) |
| `gd.config.json` | Configuration for the scripts (state owners, flag functions…) |

Skill output docs live next to the design dir: `<game_root>/docs/{specs,prototypes,audits,narrative,balance,ux,playtest,analysis,production,marketing}/`.

**Finding the design dir:** search for `**/docs/design/PROJECT.md`. With several games (monorepo), pick the game matching the file/folder under discussion; if unclear, ask.

**No design dir yet → set it up** from [templates/project/](templates/project/), following [references/setup.md](references/setup.md) (8 steps; never overwrite existing files, never invent missing facts).

**Reading the design docs (they grow; read the least that answers the question):**
- **Script first.** When a script answers the question, run it instead of reading the file: `docs_check.py` (STATE/ROADMAP/decision-index drift), `system_map.py --impact <var or system>` (who writes and reads), `moves_log.py list --kind K` (defaults and moves), `dialogue_audit.py --stage <chapter>`.
- **Index first.** `DECISIONS.md`: read the generated index table, then open only the `### D-xxx` entries whose title or system matches. `SYSTEMS.md`: read Purpose and Danger zones; the generated map is for `--impact`, not for reading. `ROADMAP.md`: the current stage's block and "Pending decisions" only.
- Read a whole file only when it is short (STATE, PROJECT) or the user asks. For big data or map files (`.tmj`, `.tmx`, `.ldtk`, scenes), search them; do not load them whole.

## Tools across the skill set
`<skill_dir>` is the directory of the skill that owns the script; its SKILL.md has the flags. All scripts use the Python standard library only, take `--json`, and exit 0 (ok), 1 (problems found), 2 (target missing or wrong kind).

| Script | Skill | What it answers |
|---|---|---|
| `scripts/docs_check.py <game_root> [--fix] [--strict]` | gd-core | Is STATE one page, is the decision index current, do STATE and ROADMAP agree, which decisions wait for the owner or are due for a second look? |
| `system_map.py <game_root> [--impact X]` | gd-design-review | Who writes / reads each state variable (GDScript, TypeScript/JavaScript) |
| `dialogue_audit.py <game_root>` | gd-narrative-design | Flags never read / never set, broken jumps, cosmetic choices |
| `economy_sim.py sim/curve/growth` | gd-economy-balance | Deficit and tension per stage, tier growth, cost curves |
| `moves_log.py <target> list/check/add/default/remove` | gd-originality | Does this idea match a genre default or a move the game already used? |
| `shader_audit.py <game_root> [--images PATH]` | gd-shaders | Do shaders, texture filtering and captures keep the style and palette? |
| `pixel_check.py <art>...` | gd-pixel-art | Is the art on one whole-pixel grid, without semi-transparent pixels, within its colour cap? |
| `compare_sheet.py OUT.png IMG...` | gd-pixel-art | A lettered side-by-side sheet (or a diff, a state grid, a strip) for the owner to pick from |

**Who decides:** sort each choice into act, act and log, or ask first with [references/decision-rights.md](references/decision-rights.md). Decisions the user must make are presented as decision cards: [references/decision-cards.md](references/decision-cards.md).

## 2. Routing

**When not to use this skill:** once the request clearly matches a specialist skill below, work from that skill; come back here only for design questions that fit none of them.

**Manual skills** (written `/gd-…`) are milestone tools whose descriptions are kept out of the agent's context, so they never start on a loose match. When the user's request clearly asks for that work (a playtest plan, a store-page timeline), open the skill's SKILL.md and follow it; when it is only a possible next step, name the command for the user to type. A skill that is not installed (the repo used an install profile) is named with the profile that has it.

| The user wants to… | Use |
|---|---|
| "What should I do next", "guide me", new to game dev, "are we doing it the right way", closing a stage | `gd-pipeline` |
| Start/end a session, "where are we", "where were we" | `gd-status` |
| Propose an idea, change gameplay / story / a system | `gd-design-review` (**always run before building**) |
| Untangle confusion, too many questions, doesn't know where to start | `gd-unstuck` |
| Prototype a mechanic or the core loop, "is it fun", keep or kill a prototype | `gd-prototype` |
| Write the spec of a reviewed feature before coding | `gd-feature-spec` |
| Story, choice & consequence, dialogue, quests | `gd-narrative-design` |
| Currency, prices, rewards, stats, difficulty in numbers | `gd-economy-balance` |
| Pacing, unlock order, tutorial/FTUE, difficulty curve | `gd-pacing-progression` |
| A confusing or cluttered screen/flow, missing feedback | `gd-ux-audit` |
| A creative choice left open (twist, names, setting detail, art direction, asset subject, game text), "too generic", "how do we stand out" | `gd-originality` |
| Many variants of an asset (recolors, faction colors, unit states, time of day, effects), "what is a shader", blur from texture filtering, colors drifting off the palette at runtime | `gd-shaders` |
| Draw, generate, pixelize or review pixel art (units, tiles, props, portraits, effects, scenes), source art that looks blurry, floating, noisy or mismatched, choosing between art variants, AI images for game art | `gd-pixel-art` |
| A pose for a new motion or weapon (two-hand spear, bow draw, sword and shield, run cycle), a 3D pose that looks wrong for no clear reason, reference images to read into pose numbers | `gd-pose-ref` (then `gd-pixel-art`) |
| Evaluate an existing feature: keep, merge or cut | `/gd-feature-audit` (manual) |
| Plan a test, process feedback | `/gd-playtest` (manual) |
| Analyze a reference game / competitor | `/gd-game-analysis` (manual) |
| Scope, time estimate, milestones, cuts, budget | `/gd-production-plan` (manual) |
| Positioning, store page, wishlists, demo/festival, price, launch, publisher, business setup | `/gd-go-to-market` (manual) |
| An open design question that fits no category yet | Continue with this skill (Sections 3–5) |

Examples:

| The user says | Skills, in order |
|---|---|
| "I want to add a reputation system" | `gd-design-review` → (Go) `gd-feature-spec` → `gd-economy-balance` if it has numbers |
| "Is the core loop fun yet?" | `gd-prototype` (brief, criteria) → `/gd-playtest` when strangers play |
| "Players skip the tutorial" | `/gd-playtest` (process feedback) → `gd-pacing-progression` (FTUE) → `gd-ux-audit` |
| "Do my choices matter?" | `gd-narrative-design` Workflow B |
| "What should I do next?" | `gd-status` (where we are) → `gd-pipeline` Workflow A (one step) |
| "Too many systems, simplify" | `/gd-feature-audit` → `/gd-production-plan` (cut list) |
| "Our story feels like every other fantasy game" | `gd-originality` Workflow B (fill the defaults) → Workflow A per beat → `gd-narrative-design` |

Typical chain: design-review → feature-spec → prototype → economy-balance → playtest → status. Over the whole project, `gd-pipeline` decides which of these the current stage needs.

**Beginners:** when the user is new to making games or asks what to do, start with `gd-pipeline` Workflow A (one step at a time, jargon explained) rather than answering with a full plan.

## 3. Game Map — 5 layers for thinking about any problem

| Layer | Question | Components |
|---|---|---|
| **Player** | Why does the player act? | Context → Need → Conflict/Gap → Motivation → Intention → Behavior; cognitive load, flow, frustration |
| **Structure** | What is possible? | Rules, game objects, mechanics (Input→State→Action logic→Output), goals/challenges/rewards |
| **Cognition** | Can the player understand and act? | UX, UI, clarity mapping, affordance, tutorial |
| **Dynamics** | How does the system behave over time? | Core / meta / emergent loop; regulators: progression, complexity curve, pacing, balance |
| **Perception** | How is the system *felt*? | Setting, theme, narrative, game feel, emotion arc, player fantasy, feedback |

Layer details, motivation models (SDT, Quantic Foundry, Flow, B=MAP) and gap types: [references/game-map.md](references/game-map.md).

**Diagnosis:** go from Player to Perception, find the *first* layer that breaks and fix it at that layer. Don't fix a Cognition problem by adding a new system (Structure layer).

## 4. Five questions for every proposal

1. Which player need/motivation is tied to which specific mechanic?
2. Do the rules, goals and rewards fit together?
3. Does the UX/UI keep cognitive load low, within the platform constraints in PROJECT.md?
4. Can the loops and regulators tune challenge rhythm and depth?
5. Does the presentation amplify emotion and the player fantasy?

Two scope filters: **a feature that serves no pillar is scope creep**, and **a system that serves neither autonomy, competence nor relatedness is suspect**.

## 5. Designing backward from the experience

1. Write the desired experience in 1 sentence.
2. List the *verbs* that let the player feel it.
3. Define rules, inputs, goals and rewards so those verbs matter.
4. Build loops with escalating and releasing tension.
5. Set system outputs and consequence triggers.
6. Attach the expression: visuals, audio, text, symbols.
7. Design feedback that reinforces the emotional flow.

## 6. Pillars, 1-pager, concept doc

Use when creating a new game or redefining pillars: [references/pillars-and-concept.md](references/pillars-and-concept.md).

## 7. Working principles

- **A doc must help someone implement, test or challenge it.** Write each system in 3 layers: Intention → Functionality → Parameters.
- **Prototype the risky part first.** A minimal spec of about 1 page, build a rough version, observe, then write the full spec.
- **Analysis must lead to action:** end with concrete changes that can be written as sprint tickets.
- **Recommend one option**; don't ramble through a list.
- **A tool's output is where reading starts, not where it ends.** The bundled scripts find what a regex can see. Before concluding, open the code paths the request actually touches (who sets the value, who overrides it, what runs every frame) and look for the game-specific trap the checklist cannot know. In tests, answers that only followed the checklist missed the most important bug that a plain code read found.
- Write design docs in the language the user works in, keeping standard English game-design terms.
