# Handing art work to another agent

Use this when art work goes to a subagent, a parallel session or an agent CLI running without a person at the keyboard. The delegating agent stays responsible: it writes the brief, reviews the result itself, and shows the owner files, not only a summary (review-loop.md, "Delegated work"). Each rule below cost a lost run or a silent wrong result.

## Contents
- [The brief](#the-brief)
- [Non-interactive runs](#non-interactive-runs)
- [Shell and file hygiene](#shell-and-file-hygiene)
- [Reviewing what comes back](#reviewing-what-comes-back)

## The brief
- **Goal and done.** One asset or family, the route, what done looks like (checker clean, sheet built, captures at every resolution) and the questions it may not decide for the owner.
- **Decisions in force.** The art rules, the approved siblings, and the recent decisions for this family and its neighbours, rejections included and decisions from parallel sessions too. Why: an agent reused an object the owner had rejected that day.
- **Where it may write.** Its own scratch folder; a scratch scene or test folder when it must place art in a scene. Name the files it must not edit, and list the files that place assets in scenes (placement often lives in code), marking which are off-limits. When a needed change sits in an off-limits file, it reports the exact change (file, line, value) instead of working around it.
- **Report first.** The report path, and the rule to write the report as soon as the main work is done, before anything optional: a run that stops early still leaves its findings.
- **A friction log.** Where the skill or the brief was missing, wrong or slow ([templates/friction-log.md](../templates/friction-log.md)).

## Non-interactive runs
Agent CLIs in print or headless mode behave differently from an interactive session. Check the tool's documentation; these held for at least one widely used tool.
- **One blocked command can end the whole run.** A command that does not match the allow list may stop the run without running anything else and without a clear message. In the brief, list the exact commands allowed (the interpreter, listing, reading, searching, read-only version-control commands), forbid chaining, pipes and redirection, and forbid anything else. Use the tool's structured output mode (a JSON event stream) to see which command was blocked.
- **No background tasks.** Print mode can exit when the turn ends, killing a background command before the report is written. Forbid background commands in the brief.
- **File-write permissions do not cover scripts.** An agent allowed to run the interpreter can write anywhere through a script, even where its file-write tool is denied. Forbid writing outside the allowed folders in the brief, and give it a scratch scene folder so it has no reason to touch real ones.
- **Build permission files by code.** Windows paths typed by hand into JSON break (`\t` in `C:\tools` becomes a tab, `\U` is an error); write the file with a JSON library from real paths, then load it back to check. Paths must match the workspace exactly as the tool sees it (drive letter case, slashes, the worktree rather than the main checkout).
- **Allow reading what the brief points to.** The worktree itself and the folder the skills are installed in; a run blocked from reading a skill file stops there.
- **Engine and tool binaries by their exact name.** An engine's console binary or a version-control command with a directory flag is a different command to the allow list than the plain one: list the exact form the agent will call.

## Shell and file hygiene
- **Keep line endings.** Reading a file in text mode and writing it back, or `sed -i` in some shells, turns CRLF files into LF (or the reverse) and the diff shows every line. Read and write bytes, or open with `newline=""`, and check the diff before handing over.
- **Count characters, not bytes.** `awk length` and `wc -c` count bytes in many locales, so lines with accented letters look too long. Count with a language that decodes the text (Python `len` on the decoded string).

## Reviewing what comes back
- Run `pixel_check.py` and the project's checkers on every returned file (`--match-as` for scratch variants) and diff returned versions against the baseline with `compare_sheet.py --diff`: "unchanged" means 0 changed pixels, not "looks the same on the sheet".
- Check placements in a capture: objects on top of canopies or water, assets the owner rejected, a look that replaced an approved one (continuous smoke where clustered puffs were approved).
- Read its friction log and carry the lessons into the next brief or the skill.
