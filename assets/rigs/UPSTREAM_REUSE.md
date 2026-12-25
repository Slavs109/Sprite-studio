# External rig reuse register
Status: Modular Char is imported and tested. The others are candidates that were not needed.
- https://github.com/godot-x/modular-char — MIT. Imported in rig-preview/addons/modular_char at cf39d24f18aebd775b70956dbd42831728e11dd4 with corrected resource paths (see UPSTREAM.md there); sprite_rigs/modular.gd puts our layers and clips on it. Checked by the group "modular" of tools/check.sh.
- https://github.com/itsybit-agent/godot-paper-doll — accessible; license unconfirmed, do not copy until verified.
- https://github.com/haingt-dev/godot-pixel-cutout-rig — MIT; Godot 4.7 compatibility gate.
- https://github.com/kestrelm/Creature_Godot — Apache-2.0; evaluate engine compatibility.
- https://github.com/blurymind/godot_dragonbones — MIT; legacy Godot, lower priority.
- https://github.com/fl-wxiao/godot-rigkit — API returned 404; excluded pending verification.

## Integration gates
Pin upstream commit; retain license and notices; review code and asset licenses separately; verify target Godot version; map existing citizen and animal bones and sockets; preserve original artwork; run isolated scene and animation tests; verify Android performance before adoption. Do not claim imported features until verified.
