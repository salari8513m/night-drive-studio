# Night Drive Studio

![Night Drive Studio editor](docs/screenshot.png)

A CapCut-style video editor that runs entirely in the browser — no install, no server, no upload. Open `index.html` and edit.

Built for short-form vertical content (Reels, Shorts, TikTok), with a focus on music-synced car edits: beat detection, cut-on-beat, speed ramps, impact effects and cinematic grades.

## Live demo

No install needed: download or clone the repo and open `index.html` in Chrome or Edge. To host it, enable **GitHub Pages** (Settings → Pages → Deploy from branch → `main` / root) and the editor will be live at `https://salari8513m.github.io/night-drive-studio/`.

## Features

**Media & timeline**
- Import video, images and audio (file picker or drag & drop)
- Multi-track timeline: move, trim, split, duplicate, delete, ripple delete, close gaps
- Zoom, snapping, markers (`M`), undo / redo

**Video tools**
- Crop, transform (position, scale, rotation), flip, Fit with blurred background
- Speed (0.1×–10×), reverse, freeze frame, **speed ramps** (hero, bullet, flash-in, montage…)
- Adjustments (brightness, contrast, saturation, exposure…), masks, chroma key, blend modes
- Keyframes with easing

**Look**
- 27 filters (Night drive, Teal & orange, Cyberpunk, Noir…)
- 23 effects (flash, shake, RGB split, zoom blur, zoom pulse, echo, grain, vignette, letterbox…)
- 30 cut transitions with real overlap (dissolve, whip pan, glitch, zoom, wipes, iris…)
- In / out animations, stickers

**Text & audio**
- Text with fonts, outline, shadow and animations; captions and SRT import
- Volume, fades, waveforms, sound effects
- **Beat detection**: mark beats, cut on beats, align cuts to beats

**Preview & export**
- Live preview, fullscreen, aspect ratios (9:16, 16:9, 1:1, 4:5…)
- Export MP4 / WebM, 480p–4K, 24 / 30 / 60 fps (Canvas + Web Audio + MediaRecorder)

**Projects**
- Autosave, open, rename, duplicate, delete; project file import/export

## Quick start

```bash
git clone https://github.com/salari8513m/night-drive-studio.git
cd night-drive-studio
python3 -m http.server 8000   # then open http://localhost:8000
```

Or just open `index.html` in Chrome / Edge.

## Headless reel rendering

`tools/render_reel.py` drives the same editor engine in headless Chromium to render a reel from a JSON plan, frame by frame, then muxes the mixed audio with ffmpeg. Useful for automated daily content.

```bash
pip install playwright && python3 -m playwright install chromium
python3 tools/render_reel.py examples/plan.json
```

A plan gives the music, the clips, and either automatic beat cuts or explicit `segments` (start, end, source in-point, speed, ramp, effects, transition). See `examples/plan.json` — a 20 s beat-synced car reel with a slow-motion intro, a flash on the drop, speed ramps on heavy hits and a fast montage.

## Project layout

```
index.html          built single-file editor
src/head.html       HTML + CSS
src/a.js            utilities, state, storage, media
src/b.js            timeline operations, keyframes, video pool
src/c.js            render engine + audio engine
src/d.js            preview, playback, timeline UI
src/e.js            panels, properties, captions, SFX
src/f.js            export, projects, help, init
tools/              headless renderer and Playwright smoke tests
docs/               screenshot
examples/           example render plan
```

Build `index.html` from source:

```bash
cd src
cat a.js b.js c.js d.js e.js f.js > all.js && node --check all.js
(cat head.html all.js; echo '</script></body></html>') > ../index.html
```

## Keyboard shortcuts

| Key | Action |
|---|---|
| Space | Play / pause |
| S | Split at playhead |
| Ctrl+Z | Undo |
| Ctrl+Y / Ctrl+Shift+Z | Redo |
| Delete / Backspace | Delete selected clip (Shift: ripple delete) |
| Ctrl+D | Duplicate selected clip |
| M | Add marker |
| ← / → | Previous / next frame (Shift: 1 s) |

Press the **?** button in the editor for the full list.

## Known limits

- Export records in real time with MediaRecorder; MP4 only where the browser's recorder supports H.264, otherwise WebM.
- WebM exports get their duration patched in after recording; MediaRecorder writes no cue index, so seeking in very long WebM files can be slower.
- In sandboxed iframes, IndexedDB and downloads may be blocked; the app falls back to session storage and project files.

## Roadmap

- True cross-dissolve between overlapping clips on one track
- Waveforms on video clips
- FFmpeg.wasm export where SharedArrayBuffer is available

## License

MIT © Thomas Akoto
