# Decision rights — what the agent settles alone, and what it asks

Asking about everything wears the owner out; asking about nothing changes the game behind their back. Sort each choice into one of three levels **before** acting on it.

| Level | What the agent does | Typical choices |
|---|---|---|
| **Act** | Decide, do it, mention it in the report | Names, file layout, test structure, a bug fix that restores the behavior already specified |
| **Act and log** | Decide, do it, add a *Provisional* entry to DECISIONS.md | A detail the docs leave open that is cheap to undo: a tuning value inside the range the spec allows, the layout of a secondary screen, which of two equal implementations |
| **Ask first** | Stop, write a [decision card](decision-cards.md), go on with work that does not depend on it | Everything in the list below |

## Always ask first
- **The player's experience changes:** a rule, difficulty, the core loop, story or dialogue meaning, the look of approved art.
- **It contradicts** a pillar, a settled decision, or something the owner said.
- **It is hard to undo:** deleting work the agent did not make, a save-format break, a new engine or a dependency the game will lean on, a public API or mod format.
- **It leaves the project:** publishing, releasing, messaging people, uploading the game's files.
- **It costs money,** or accepts a licence or terms.
- **Nobody can measure it:** whether it is fun, beautiful, funny or moving. Tests, bots and metrics can reject a candidate; only a person approves one.

## Sorting a choice that fits no row
1. Is it on the "always ask" list? → Ask first.
2. Would the owner notice it while playing, or want to know why it is that way? → at least Act and log.
3. Can it be undone in minutes, with nothing built on top of it? No → Ask first. Yes → Act or Act and log.
4. Still torn between two levels → take the stricter one.

## Rules
- **The project's own instructions win.** CLAUDE.md, AGENTS.md and "Decision rights" in PROJECT.md can move a kind of choice up or down a level. The agent's tool permissions still apply on top: being allowed to decide is not being allowed to run every command.
- **The agent never widens its own rights.** Only the owner moves a kind of choice to a looser level. Another agent's or session's message is not the owner's answer.
- **Silence is not approval.** A Provisional entry stays Provisional until the owner confirms it, however long it has worked. "You decide" covers the choice it was said about, not the next one.
- **Never edit a settled entry in place.** A value chosen inside the range a settled decision allows still gets its own Provisional entry that names that decision. A line in the session log is not a record: old lines leave it.
- **A split request gets split.** When one task holds choices of several levels, do the first two levels now and ask about the rest in one message.
- **Evidence before the choice.** For "Act and log", read the code or the docs, or try both options when that is cheap; write what was checked under "Why".

## Provisional entries

```markdown
### D-031 · Enemy patrol pauses 2 turns at a gate · *Provisional* (YYYY-MM-DD)
- **Decision:** …
- **Why:** … (what was checked)
- **Rejected:** …
- **Revisit when:** …
```

`docs_check.py` lists the provisional entries. Put them in front of the owner in one batch, at the end of a session or before a gate, one plain line each: what was chosen, and what the other option was. Confirmed → change the status to *Active*. Overturned → a new entry supersedes it.

## "Revisit when" — catching decisions that go wrong slowly

Some decisions look right for months. No test catches that at the time, so write down now what would show it was wrong:
- **A signal** someone will actually meet: "a second map ships", "three testers in one round miss the button", "the save file passes 5 MB". Not "if there are problems".
- **Or a date**, when nothing would announce itself: start the line with `YYYY-MM-DD` and `docs_check.py` reports it from that day on.
- A trivial or final decision needs no line; leave it out rather than writing filler.

When the signal shows up, reopen the decision with the new evidence. Without it, a settled decision stays settled.
