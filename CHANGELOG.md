# Changelog

## v0.2.0 — 2026-12-01

- **Mobile & accessibility:** all UI text is at least 12px; under a 768px viewport, buttons and other tap targets are at least 44px, panels stack vertically with the preview first, and the top bar and timeline toolbar scroll sideways. Left panel tabs now sit in two rows so labels don't collide.
- **Duplicate with nothing selected** now shows a "Select a clip first" toast.
- **WebM export duration:** a small built-in EBML fixer writes the Duration into MediaRecorder WebM files, so players show the length and can seek. No external libraries.
- **Keyboard shortcuts:** Space, S, Ctrl+Z, Ctrl+Y / Ctrl+Shift+Z, Delete, Ctrl+D, M, Ctrl+S and Esc are all listed in the help panel (and covered by `tools/test4.py`).
- Fixed a startup error when the window resized before the project loaded.
- Repo: README screenshot, live demo note, this changelog, GitHub Actions syntax check.

## v0.1.0 — 2026-12-01

- Initial release: multi-track browser video editor (timeline, filters, effects, transitions, text, captions, beat detection, speed ramps, MP4/WebM export) and the headless `tools/render_reel.py` renderer.
