# Project state
Desktop MVP source committed; CI results not yet verified. No model weights, APK, installer or Android companion yet. Next: workflow result retrieval, background removal, frame alignment, identity reference workflows, visual review and packaging.

## Medieval paper-craft pack
Built from the owner's draft pack into `assets/medieval-paper-craft` by `tools/medieval_paper_craft` (cutout, knight, animate, build). `test_paper_craft.py` checks the result against the original atlas without using the builder and runs in the desktop workflow; `godot_check.sh` loads it in Godot 4.5.1. Used by Tiny Kingdom's `godot-rebuild` branch. Open: owner approval of the style, the name of the image generator for the license record, and a check on an Android phone (an Android 15 emulator run has passed).
