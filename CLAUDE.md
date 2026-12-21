# CLAUDE.md — gd-skills (source repo for the skill set)

This is the **source** repo for the `gd-*` skills. It is not a game. When editing:

- Skills live in `skills/<name>/SKILL.md`. Frontmatter: `name` matches the folder name; `description` in English, at most 1024 characters, no `<` or `>`, stating clearly **when to use** it (triggers). Content in English. Keep each SKILL.md under 500 lines; move long details into `references/` or `templates/`.
- **Never write anything specific to one game** into a skill. Game-specific information lives in that game's design dir (PROJECT.md, gd.config.json). Keep illustrative examples generic.
- Write script paths in SKILL.md as `<skill_dir>/scripts/...`. When another skill refers to one, name the skill (e.g. "system_map.py from gd-design-review"). Never hard-code `.claude/skills/...`, because the path differs when installed as a plugin.
- Scripts use only the Python standard library (Python 3.10+, the oldest version CI tests), run with `python -I`, and print UTF-8. Every new behavior needs a fixture and a test in `tests/`.
- Script contract (agents and hooks rely on it): `script.py TARGET [--json] [--strict] [--config PATH]`; exit 0 = no problems, 1 = problems found (some only with `--strict`), 2 = target missing or the wrong kind of project. Text output names `path:line` and how to fix; `--json` prints one object with a `tool` key. Configuration lives in the game's `gd.config.json`, documented in the script's docstring.
- Every SKILL.md has a "When not to use" section naming the sibling skills; every bundled file is linked from its SKILL.md; a new skill is added to the gd-core routing table and the README table (the validator checks all of this).
- Write files from Python with `write_bytes(text.encode("utf-8"))` or `newline="\n"`: `Path.write_text` writes CRLF on Windows.
- All files use LF (enforced by `.gitattributes`). On Windows, when writing files from Python, use `newline="\n"`.
- Before committing: `python tools/validate.py && python -m unittest discover -s tests && claude plugin validate .`
- Releasing a new version: bump the version in `.claude-plugin/plugin.json`, `marketplace.json` (both places) and the README badge, then add an entry to CHANGELOG.md. The validator checks that all of them agree.

## Workflow and releases

Several sessions may work on this repo at once (for example one on art skills, one on tooling). The steps below keep them from overwriting each other.

1. **One change, one worktree, from `origin/main`:** `git fetch && git worktree add -b feat/<topic> ../gd-skills-<topic> origin/main`. Compare against `origin/main`, never a local `main` or a checkout parked on an old branch.
2. **Check other sessions before releasing.** Look at the other worktrees and branches (`git worktree list`, `git branch -a`) for unpushed commits touching `plugin.json`, `marketplace.json`, `CHANGELOG.md` or `README.md`. If one will ship first, rebase on it and take the next version number.
3. **Before committing:** `python tools/validate.py && python -m unittest discover -s tests && claude plugin validate .`. A new behavior comes with a test that fails without it.
4. **Version:** minor (0.x.0) for a new skill or a change in how a skill works; patch (0.x.y) for fixes, new rules inside a skill, docs and tooling. The release commit bumps every version place and adds a dated CHANGELOG entry; its subject ends with `(x.y.z)`.
5. **Publish:** fast-forward `origin/main` (`git push origin HEAD:main`), never force. Tag the release commit `vX.Y.Z` and push the tag (`git push origin vX.Y.Z`). Check that CI is green.
6. **Clean up:** once the branch is in `origin/main`, delete it locally and on the remote and remove its worktree.
7. **Projects that copy skills** instead of installing the plugin or running `install.py`: copy the skill folders and name the gd-skills commit in the project's commit message. A project may keep local patches on a copied skill; when copying a newer version, re-apply them instead of overwriting the folder. A patch that would help any game comes back here through steps 1–6, written for any game.
