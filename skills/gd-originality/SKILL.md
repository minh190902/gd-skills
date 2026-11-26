---
name: gd-originality
description: Stops the first, most average pick in creative game work and keeps the game's own off-default moves from turning into habits. Names the genre or setting default before choosing, separates player-facing conventions (keep) from identity defaults (move away), and keeps a per-game log (ORIGINALITY.md) of known defaults and past moves, checked by moves_log.py. Use when a creative choice is left open to the agent — hook, mechanic twist, story beat, quest, obstacle or enemy, character, names, setting detail, item, art direction, asset subject, UI look, game text — when filling a genre's list of defaults, or when the user says "generic", "boring", "seen it before", "cliche", "too safe", "feels like every other X game", "how do we stand out" (in any language). Not for code identifiers, bug fixes, choices already recorded in DECISIONS.md, or the conventions players need to read the game.
---

# GD Originality — move away from the default, for a reason from this game

The first idea that comes to mind is the average of the games already made. It feels right because it is familiar, and that is the problem: players have seen it many times, and so has every other team asking the same model. This skill makes the default visible, moves away from it with a reason taken from this game, and records the move so the escape does not become the next habit.

Originality is not the goal by itself. A strange choice with no reason is as empty as a safe one. The goal is a choice that **could only belong to this game**.

## Sources of truth (read first)
- The game's design dir (convention in `gd-core`): `PROJECT.md` (pillars, fantasy, setting, audience), `DECISIONS.md` (settled choices), the art bible or style rules if the project has them.
- `ORIGINALITY.md` in the design dir: the genre and setting **defaults** to avoid and the **moves** already used.
- **The project's standing rules and pillars win** (CLAUDE.md, AGENTS.md, style guides, DECISIONS.md, PROJECT.md pillars). They are not defaults to escape, even when they look familiar: if a rule fixes the palette, the tone, the format or the content, follow it and use this skill only for what is still open. A thing a rule *forbids* is not a default either; it stays forbidden (see Workflow B).

## Tool: the originality log
`<skill_dir>` is the directory containing this skill. TARGET is the game root, the design dir, or the log file (an existing log, or a new `.md` path for `init`).
```bash
python -I <skill_dir>/scripts/moves_log.py <target> init                         # create the log from the template
python -I <skill_dir>/scripts/moves_log.py <target> list [--only tags] [--kind K] # defaults, recent moves, tag vocabulary
python -I <skill_dir>/scripts/moves_log.py <target> check --move "text #tag" --kind twist
python -I <skill_dir>/scripts/moves_log.py <target> add --kind twist --move "text #tag" --where "act 2"
python -I <skill_dir>/scripts/moves_log.py <target> default --kind mechanic --move "text #tag"
python -I <skill_dir>/scripts/moves_log.py <target> remove --line 12 --match "words"  # strike one entry (line from list)
```
- `init`, `add` and `default` create the log from [templates/ORIGINALITY.md](templates/ORIGINALITY.md) when it is missing (in `docs/design/` if the game has one). The script refuses to write into a file that has neither section heading, so it never edits PROJECT.md by mistake. Headings and bullets inside comments or code fences are ignored.
- `check` exits 1 when the candidate looks like a listed default or one of the last `window` moves (default 8). Older look-alikes, a run of moves on one layer, a theme every recent move leans on, and tags new to the log are notes; `--strict` makes notes fail too. `add` refuses a move that matches a banned default (exit 1, nothing written). Line numbers shift after every write, so pass `--match` to `remove`. Every command takes `--json`; exit 2 means a missing log or bad input, never a match.
- Settings (headings and the "banned:" prefix in another language, threshold, window, extra stopwords) live in the `originality` object of `docs/design/gd.config.json`, next to the log (a `gd.config.json` at the game root is read when the design dir has none); the script's docstring lists them. Set the headings before `init`; to translate the headings of an existing log, rename them in the file by hand and in the config together.

### Tags carry the matching
Word matching only catches near-paraphrases. Tags are what make the check work, so they follow one rule: **a tag names the trope or mechanism, the reusable category a player would recognize** (`#betrayal`, `#inheritance`, `#gift-meter`, `#countdown`, `#tourist-landmark`). Not the content (`#grandpas-farm`), not a theme every entry shares (`#moon`), not the format (`#note`), not the layer (`#ui`: that is the kind field).
1. Before tagging a candidate, run `list --only tags` and pick the existing tags that describe it. Classifying the candidate against the vocabulary *is* the check: if `#inheritance` fits, the idea is the inheritance default, whatever its new wording.
2. Make a new tag only when no existing one fits; `check` lists new tags as a note so you look twice.
3. Describe a move by what it does, not by the default it replaces ("the boss shows its next attack in its idle pose", not "replace the attack warning icon with…"); naming the default makes the move match it.
4. The match is a heuristic: it cannot see negation ("no gift-giving" shares words with gift-giving) or synonyms. A hit means "look at this pair"; a pass only means the log does not list it. Ask whether the idea is a genre default the log is missing, and if so add it as a default.
5. Tags work in any language. Keep one language and one spelling for the whole log, and write a tag as a bare word: no Korean particle, no Japanese ending (the script strips common Korean particles, but not verb endings).

In practice the tags do most of the catching: the check is only as good as your reading of which trope an idea belongs to.

## When not to use
- Whether the idea belongs in the game at all (blast radius, pillars, scope) → `gd-design-review`; this skill only shapes the idea once it is in.
- Choice and consequence structure, flag payoffs → `gd-narrative-design`; use this skill for the content of each beat.
- Studying what competitors do → `gd-game-analysis`; then copy their signature moves into the Defaults section here.
- The store page hook and capsule → `gd-go-to-market` ("genre first, then the twist"); use this skill only for the twist line.
- A screen that is hard to use → `gd-ux-audit`. Usability beats novelty.
- Numbers (costs, damage, curves) → `gd-economy-balance`.

## 1. Convention or default? (decide this first)

Games have two kinds of familiar choices, and they need opposite treatment:

| | Convention | Default |
|---|---|---|
| What it does | Lets the player read and control the game without learning anything | Gives the game its identity: what it is about and how it feels |
| Examples | WASD or the stick to move, red for damage, pause on Escape, a cursor that changes over a button, a visible turn order, a save icon while saving | The mentor is the villain, a tavern as the first scene, fire/ice/lightning damage, a rock-paper-scissors unit triangle, parchment-colored menus, slimes as the first enemy, a "chosen one" hero |
| Treatment | **Keep.** Breaking it costs learning time and reads as a bug | **Name it, then move away** unless this game has a reason to keep it |

Genre conventions count too: what every game of the genre shows the same way (an enemy's next action in a deckbuilder, the grid in a tactics game, the hotbar in a survival game) is a convention of that genre.

Test: if changing it makes the player slower or more confused, it is a convention. If changing it makes the game more itself, it was a default. Often one feature has both parts: the player must be able to see in the dark (convention), but a flashlight whose battery drains is the genre's default. Keep the first, question the second. When unsure, prototype both (`gd-prototype`) before deciding.

The genre itself is a convention at the scale of the whole game: the player picks a tactics game *because* it is a tactics game. Keep the genre's frame readable and put the difference in the layer the game is about.

## 2. Workflow A — any open creative choice

1. **Name the default in one line:** "The default here is X." Run `list` too: the default may be one of the game's own earlier escapes.
2. **Find the fact that only this game has.** Take it from the design dir, never from taste in general: a pillar, the setting's time and place, a system that already exists, the player fantasy, a constraint (budget, platform, team skills), an odd detail the user mentioned. Write it down.
3. **Make two or three options that differ in kind**, not variations of one idea. One may be the safe default; label it as such. Each option names its reason in one sentence that uses the fact from step 2.
4. **Do not flip the cliché.** "Dark instead of bright", "the villain is secretly good", "cozy instead of grim" is the second most common answer, not a fresh one.
5. **Tag and run `check`** on the option you lean toward (see "Tags carry the matching"). On a hit, either move away or keep it and say why.
6. **Recommend one**, with its reason. No long neutral list.
7. **After the user accepts it**, record the move with `add`. If the user keeps a listed default, record the reason in DECISIONS.md instead. If there is no user to accept (you are a subagent or running unattended), do not write to the log: return the ready `add` command lines for whoever reviews your work.

When the context is thin — no design dir, or a design dir that leaves open what this choice needs (the culture names come from, the period, the audience) — and the work is short (a few names, one line), make the work from a stated guess and end with one question that would make it fit better. If the work is long or costly (a system, a chapter, an art direction), ask that one question first.

## 3. Workflow B — fill the Defaults for a game

Do this once per game, at Concept or when the log is empty, then add to it as reference games are studied.
1. Write the genre, sub-genre and setting in one line each.
2. For each layer in [references/game-defaults.md](references/game-defaults.md), list what a player of *this* genre and setting has already seen many times. Start from that reference, then add what is specific: the setting's tourist list, the reference games' signature moves (`gd-game-analysis`), and the moves the team itself repeats.
3. Add each with `default`, tagged by trope, reusing tags across entries (the reference suggests tags). Aim for 15–40 entries; more is noise.
4. Ask the user to strike entries the game deliberately keeps (they are part of the pitch): record those in DECISIONS.md and `remove` them. With no user available, list your proposed strikes instead of removing.
5. Things the project's rules forbid can be listed too, so `check` catches them: start the text with "banned:" and name the rule ("banned: jump scares (rule: no jump scares)"). For a log in another language, set the prefix in `banned_prefixes` (e.g. `["금지:"]`). A hit on one is never kept "with a reason", and `add` refuses it.

## 4. Per layer

**Hook and concept.** The default is the genre's best-known premise plus one adjective. Find the difference in what the player *does* that other games in the genre do not let them do, then check it is still readable in one sentence (`gd-go-to-market`).

**Mechanics and systems.** Do not offer the most famous mechanic of the genre first; assume the user already thought of it. Prefer a rule that grows out of the setting or the fantasy over a borrowed system with new names. A new mechanic must still pass a prototype: novelty on paper is not fun in play.

**Obstacles and enemies.** In a combat game the default is the genre's stock bestiary. In a game without combat, the default obstacle is the genre's stock nuisance (weeds, a grumpy neighbor, a timer). Either way, take the obstacle from what actually pushes back in this setting, and give the player a way to read it before it bites.

**Story, twists, quests.** Name the default twist of the genre and the default *delivery* (a cutscene speech, a found diary). Prefer a twist the player sees happen in play (a character acting differently, a rule or a resource changing) to one they are told. When a twist costs the player something, plant a sign before it that a careful player could notice, so it feels fair rather than arbitrary. Check the log for the kind of twist used last.

**Characters and names.** A default name is made from the two most obvious words of the genre. Take names from how the people of the setting name things (trades, places, family order, nicknames), not from a list of objects found in the place. In a historical setting, use the naming system of that period, not the best-known one of the culture. Vary the stock: names that all come from one source (sea words, old trades, small towns) become a default of their own.

**Setting and world detail.** Use what someone who lived there would know from a normal week: what is sold at the market, what everyone complains about, what is broken and never fixed, how people greet each other. Leave out what an outsider lists first: the famous landmark, the national dish, the costume, the best-known event. For a real or historical setting, every object and custom needs checking for the place and period (a later-era object is a default *and* an error): look it up with the tools you have (search, the project's research docs, sources the user gave); whatever you cannot verify, mark "unverified" in the work and list it for the user. If you do not know enough real daily detail, use less of it rather than filling the gap with the famous parts.

**Items, props, asset subjects.** The default is the genre's stock list (potion, treasure chest, a gargoyle on every roof). Pick the object the setting's people would actually have, and give it a job in play (a clue, a cover, a cost).

**Art direction and assets.** The default is the look a tool produces with no instruction, plus the genre's stock look. Take the look from the subject: its material, place, time and mood. Let one strong decision lead. When a style guide or another skill owns how assets are drawn (pixel art rules, a shader, an art bible), use this skill only for subject, palette and composition. AI finish (smooth gradients, soft glow, even spacing, perfect geometry, the same polish everywhere) reads as generated whatever the subject; the method's own marks (pixel grid, print grain, brush edge) replace it, sparsely.

**UI and HUD.** Conventions rule here (Section 1): readable text, plain buttons, consistent placement. The default to move away from is the template shell: a top bar, stat cards, rounded panels, one accent color on gray. Start from the one question the player opens the screen to answer and draw the screen as the shape of that answer; let the world's own materials carry state (light and dark, full and empty, worn and new, wet and dry). If a state could be swapped for any color without losing meaning, the material is only paint.

**Game text** (dialogue, item descriptions, quest text, tutorials, store copy). Follow [references/text-marks.md](references/text-marks.md). Write what a real person in that moment would say: shorter, built on the facts of this case, with an end that just stops.

## 5. The escape becomes a default

An escape that worked once turns into the next safe pick. This applies to the agent's own choices, never to the project's pillars or rules. Watch for these in game work:
- A retro, pixel, hand-drawn or "lo-fi" look chosen because it reads as indie or "not AI", not because the subject asks for it.
- A parchment, cream or beige ground. Take the ground from the subject: its night, its wall, its water, its screen.
- Every character morally grey; every trope "subverted"; every narrator unreliable; every twist "it was you all along".
- Time loops, memory loss and "the world is a simulation" as the frame for being different.
- The same palette, texture or line quality from one asset to the next.
- One theme carrying every move (everything about the water, everything about the moon). A strong theme is a pillar; making *every* answer from it is a habit. `check` notes a theme that most recent moves share.
- Numbers in text only to look concrete. Numbers the player acts on (rations left, a price) are fine.
- A clever frame borrowed from another domain (a document, a device or a diagram from the world) laid over every screen.
- The same signature flourish everywhere: a corner label, a dry joke in the fine print, one recurring motif.

If a new answer shares its main move with a recent logged move, it is a default now: pick a different kind of move, or keep it and say why this case needs it.

## 6. Check before showing

1. Could this answer belong to a different game in the same genre? If yes, it is too general.
2. Is it what most teams would make first? If yes, move it.
3. Can I say why it fits here in one sentence, using a fact about this game? If not, it has no reason.
4. Did I break a convention the player needs, or a project rule? If yes, put it back.
5. Does it repeat a recent move (`check`)? If yes, change the kind of move or state the reason.
6. For a real or historical setting: is every name, title, custom, object and institution right for that place **and that period**? Naming systems change over time (whether people had surnames, courtesy names, numbered or birth-order names, patronymics), as do ranks, exams, money, food crops and tools. Check each one; fix what is wrong and mark "unverified" what you could not check. Plausible for the culture but from another century is still an error.

## Rules of conduct
- The user decides. If they ask for the plain, standard or expected version, give it: this skill is for choices left open, not for overriding requests.
- Do not invent facts to look concrete. Use real details from the user, the project or verified sources; for a real or historical setting, mark anything unverified. A made-up price, date or claim that could pass for real must be labeled.
- Keep the length and format the user set. Do not add options, notes or extras they did not ask for.
- Write in the language the user writes in, unless the project's rules name another language for that kind of text.
- Novelty is checked by play, not by argument: a fresh mechanic or twist goes to `gd-prototype` or `gd-playtest` before it is settled.
- Record moves, not content: the log is read by later sessions to avoid habits, and it should not leak spoilers or private details into places they do not belong.
