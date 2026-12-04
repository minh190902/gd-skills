# moves_log.py — log file and settings

Loaded from gd-originality when creating the log, writing it in another language, or tuning the check. `<skill_dir>` is the gd-originality directory; the script's docstring is the full reference.

- `init`, `add` and `default` create the log from [templates/ORIGINALITY.md](templates/ORIGINALITY.md) when it is missing (in `docs/design/` if the game has one). The script refuses to write into a file that has neither section heading, so it never edits PROJECT.md by mistake. Headings and bullets inside comments or code fences are ignored.
- Settings (headings and the "banned:" prefix in another language, threshold, window, extra stopwords) live in the `originality` object of `docs/design/gd.config.json`, next to the log (a `gd.config.json` at the game root is read when the design dir has none); the script's docstring lists them. Set the headings before `init`; to translate the headings of an existing log, rename them in the file by hand and in the config together.
