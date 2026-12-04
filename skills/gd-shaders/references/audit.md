# shader_audit.py — findings and configuration

Loaded from gd-shaders when reading an audit report or setting up the `shaders` config. `<skill_dir>` is the gd-shaders directory; the script's docstring is the full reference.

- Problems (exit 1): a lookup texture not filtered nearest (`lut-filter`), linear filtering in a pixel game (`linear-filter`; for Unity texture imports `unity-filter`), colors compared with `==` (`color-equality`), a literal output color outside the palette (`off-palette`), a pixel game whose project default filter is linear and nothing sets nearest (`filter-default`), image pixels outside the palette (`off-palette-pixels`).
- Notes (exit 1 only with `--strict`): key colors in `distance()` outside the palette, `mix`/`smoothstep`/modulate on the output (`blend`), samplers with no filter hint, nearest set only in code, semi-transparent pixels in pixel art, Unity mipmaps or compression on pixel or palette textures (`mipmaps`, `compression`), a web canvas with smoothing left on (`canvas-smoothing`).
- Configuration lives in the `shaders` object of `docs/design/gd.config.json` (`style`, `palette`, `lookup_names`, `paths`, `exclude`, `tolerance`, `image_tolerance`); the script's docstring lists them. The palette can be a PNG (every color in it, so a LUT texture works), `.hex`, `.gpl` or `.json`. Setting a palette declares the game palette-locked.
