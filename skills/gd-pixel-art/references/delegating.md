# Handing art work to another agent

Use this when art work goes to a subagent, a parallel session or an agent CLI running without a person at the keyboard. The delegating agent stays responsible: it writes the brief, reviews the result itself, and shows the owner files, not only a summary (review-loop.md, "Delegated work"). Each rule below cost a lost run or a silent wrong result.

## Contents
- [The brief](#the-brief)
- [Non-interactive runs](#non-interactive-runs)
- [Calling an agent CLI from a script](#calling-an-agent-cli-from-a-script)
- [Shell and file hygiene](#shell-and-file-hygiene)
- [Reviewing what comes back](#reviewing-what-comes-back)

## The brief
- **Goal and done.** One asset or family, the route, what done looks like (checker clean, sheet built, captures at every resolution) and the questions it may not decide for the owner.
- **Decisions in force.** The art rules, the approved siblings, and the recent decisions for this family and its neighbours, rejections included and decisions from parallel sessions too. Why: an agent reused an object the owner had rejected that day.
- **Base and expected data.** Cut the agent's branch or worktree from the latest main (or the branch that ships), and write in the brief the base commit and the sizes the work expects (board size, canvas size, frame count). The agent checks the data it finds against the brief before drawing, and on a mismatch it stops and reports. Why: three agents got worktrees cut from an older art branch with a smaller board; one noticed and stopped, two built on the wrong base.
- **Absolute paths, one checkout.** Write every path as an absolute path inside the agent's worktree, and forbid the main checkout by its path. Why: a brief that named one file in the main checkout led the agent to read every relative path against the main checkout; it read the wrong files and ran into permission blocks.
- **Tool paths from the project.** Copy the path of a 3D tool or engine binary from the project's own constant or script docstring and check that it exists before writing it in the brief: a brief with a wrong path sent the agent searching.
- **Where it may write.** Its own scratch folder; a scratch scene or test folder when it must place art in a scene. Name the files it must not edit, and list the files that place assets in scenes (placement often lives in code), marking which are off-limits. When a needed change sits in an off-limits file, it reports the exact change (file, line, value) instead of working around it.
- **Shared registry files.** Name the registry files (JSON lists of props, anchors, layers) that other agents edit in parallel. New keys go at the end of their object and existing keys are never reordered or reformatted; or each family gets its own registry file. A bake script merges its own entries into the registry and never rewrites the whole file from what it knows; when a rewrite cannot be avoided, the report says so. Why: two parallel branches added keys to one shared registry and the merge conflicted, to be untangled by hand; a bake script that wrote back only its own entries deleted another task's.
- **Report first.** The report path, and the rule to write the report as soon as the main work is done, before anything optional: a run that stops early still leaves its findings. The report lists only the files of its task: an engine import or a bake run in a worktree also writes files for other work (import sidecars for another session's images), which show up as untracked and get reported as its own.
- **A friction log.** Where the skill or the brief was missing, wrong or slow ([templates/friction-log.md](../templates/friction-log.md)).

## Non-interactive runs
Agent CLIs in print or headless mode behave differently from an interactive session. Check the tool's documentation; these held for at least one widely used tool.
- **One blocked command can end the whole run.** A command that does not match the allow list may stop the run without running anything else and without a clear message. In the brief, list the exact commands allowed (the interpreter, listing, reading, searching, read-only version-control commands), forbid chaining, pipes and redirection, and forbid anything else. Inline code is the usual victim (an interpreter's `-c` with nested quotes): the brief says to write each script to a file in the scratch folder and run the file, one command at a time. Use the tool's structured output mode (a JSON event stream) to see which command was blocked.
- **No background tasks.** Print mode can exit when the turn ends, killing a background command before the report is written. Forbid background commands in the brief.
- **File-write permissions do not cover scripts.** An agent allowed to run the interpreter can write anywhere through a script, even where its file-write tool is denied. Forbid writing outside the allowed folders in the brief, and give it a scratch scene folder so it has no reason to touch real ones.
- **Build permission files by code.** Windows paths typed by hand into JSON break (`\t` in `C:\tools` becomes a tab, `\U` is an error); write the file with a JSON library from real paths, then load it back to check. Paths must match the workspace exactly as the tool sees it (drive letter case, slashes, the worktree rather than the main checkout).
- **Allow reading what the brief points to.** The worktree itself and the folder the skills are installed in; a run blocked from reading a skill file stops there.
- **Engine and tool binaries by their exact name.** An engine's console binary or a version-control command with a directory flag is a different command to the allow list than the plain one: list the exact form the agent will call.

## Calling an agent CLI from a script
A batch of image edits run by a script through an agent CLI (one call per image) was stable once the calls had this form.
- **One image per call, its path in the prompt.** Write the input and output paths in the prompt itself, add the image folder to the tool's workspace (its add-directory flag), and say "one task at a time, no chained commands". When the first call does not return the output path, a short follow-up in the same conversation (the tool's continue flag) asks for it. Measured: 16 edits, 47-102 s each, two in parallel, no failed call.
- **Success is the expected file, not the exit code.** The runner checks that each output file exists and is newer than the call, reads the tool's output for quota and rate-limit messages, and when it falls back from one model to another, reports by name which models are out of quota ("all models out of quota" when none is left). Why: a runner returned exit code 0 with no image while both models had run out of quota in the middle of a batch.
- **Quota by its error code.** Detect an exhausted quota by the tool's exact error status (for example a `RESOURCE_EXHAUSTED` code), not by searching the whole output for "quota" or "429": the agent's own text and file contents match those words. Expect more than one limit (a short window of a few hours and a weekly cap) and say which one ran out.
- **Resume with a continuation brief.** Work cut off by a quota resumes in a new call whose brief says what is done, what is left and which files hold the state, and tells the agent not to re-read the documents it already used.

## Shell and file hygiene
- **Keep line endings.** Reading a file in text mode and writing it back, or `sed -i` in some shells (Git Bash on Windows), turns CRLF files into LF (or the reverse) and the diff shows every line. Read and write bytes, or open with `newline=""`, and check the diff before handing over. Line-ending checks fail silently too: a `grep` for `\r` in Git Bash found nothing in a CRLF file (count `\r` bytes in Python instead), and a shell heredoc turned the characters `\r\n` inside Python code into a real line break (write the script to a file). JSON or strings with many quotes written through a heredoc break without an error too: write them with the file tool. Which files keep CRLF can change with the repo: after a merge brought a `.gitattributes` forcing LF on JSON and Markdown, an old "keep CRLF" rule held for one script only. Read `.gitattributes` after each merge, make writing tools keep the ending the file has, and count `\r\n` against `\n` after every edit.
- **Cast before adding colours.** Adding or scaling 8-bit colour arrays wraps past 255 (a bright pixel turns dark): cast to a wider type first, then clamp.
- **Long renders run in the background.** A sheet that renders many jobs can pass one command's time limit: run it as a background job or split it into batches, and check that every expected file came out. Where a long `sleep` is blocked, wait with a loop that checks for the last expected file.
- **Count characters, not bytes.** `awk length` and `wc -c` count bytes in many locales, so lines with accented letters look too long. Count with a language that decodes the text (Python `len` on the decoded string).

## Reviewing what comes back
- Run `pixel_check.py` and the project's checkers on every returned file (`--match-as` for scratch variants) and diff returned versions against the baseline with `compare_sheet.py --diff`: "unchanged" means 0 changed pixels, not "looks the same on the sheet".
- Check placements in a capture: objects on top of canopies or water, assets the owner rejected, a look that replaced an approved one (continuous smoke where clustered puffs were approved).
- Stage only the task's folders when merging (`git add <task folders>`, never everything untracked): files another session's art caused in the worktree are not part of the task.
- Read its friction log and carry the lessons into the next brief or the skill.
