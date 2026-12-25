# Modular Char
Source: https://github.com/godot-x/modular-char, commit `cf39d24f18aebd775b70956dbd42831728e11dd4` (2026-06-05). Licence: MIT, see `LICENSE`.

`scenes/` and `scripts/` are byte-for-byte the upstream files; the editor plugin and its icon are left out because nothing here needs them.
The folder has to be `res://addons/modular_char/`, the path its scene refers to. The adapter that dresses it in our layers is
`addons/sprite_rigs/modular.gd`; `tests/run.gd` runs it.
