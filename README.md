# Sprite Studio
Local-first sprite production toolkit. Initial desktop MVP: import a sprite sheet, split frames, preview and export PNG frames and JSON. Optional local ComfyUI workflow submission. Python 3.11+, Pillow, Tkinter.

Install: `python -m pip install -r requirements.txt`
Run: `python studio.py`
Tests: `python -m unittest discover -v`

For AI generation, install ComfyUI separately, load a compatible model and export an API-format workflow. Submit that workflow using the desktop interface. Model weights and character assets are not bundled. Retrieve generated images from ComfyUI and import them into Studio. Only use assets you have permission to distribute.

Android companion, automatic identity locking, pose generation and signed releases are future milestones, not implemented in this MVP.
