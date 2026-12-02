# Night Drive Studio

![Night Drive Studio editor](docs/screenshot.png)

A CapCut-style video editor that runs entirely in the browser — no install, no server, no upload. Open `index.html` and edit.

Built for short-form vertical content (Reels, Shorts, TikTok), with a focus on music-synced car edits: beat detection, cut-on-beat, speed ramps, impact effects and cinematic grades.

## Live demo

No install needed: download or clone the repo and open `index.html` in Chrome or Edge. To host it, enable **GitHub Pages** (Settings → Pages → Deploy from branch → `main` / root) and the editor will be live at `https://salari8513m.github.io/night-drive-studio/`.

## What's new in v0.7.0 — a smarter AI editor

- **The AI reviews its own edit.** After you apply an AI edit, the editor renders 8 small frames of the result (first second, each drop, cuts, ramps, title) with the export engine and shows them to the model together with its plan. It critiques what it sees and returns a corrected plan, which replaces the first one — **“AI reviewed its edit”** lists the changes. 1 or 2 rounds, on by default for vision models, one checkbox to turn it off; the whole AI edit stays a single undo step.
- **It understands the music.** The model now gets an energy curve (every 0.5 s) and sections — intro / build / drop / high / break / outro — with a suggested cut length for each, plus the **first real drop** (not the song's first hit).
- **Cuts follow the energy.** `autoBeatEdit` `pace: "music"`: slower cuts in the intro and build, the fastest on drops. `onDrop`: the strongest action shot starts **exactly on the first drop**.
- **Every piece shows its peak.** Best-moment trimming (`peaks`, on when the AI has analysed the clips) moves each piece's in-point to the analysed best moment / measured motion peak and skips static stretches; pieces of one clip never repeat the same moment.
- **Beat hits.** New `addHits`: white flash, zoom punch, camera shake, RGB split or slice glitch at exact moments (the first drop, big hits), used sparingly; they render in the preview and the export. GL transitions can target **section changes** (`setTransition` `sections: true`).
- The Car / phonk preset and the system prompt use all of this (hook ≠ drop shot, hero on the drop, pace by section, transitions only on section changes, hits sparingly, leave static shots out).

Tested against the real Gemini API (native `generateContent`) with 9 Pexels clips — night drifts with smoke, a rolling shot, a night POV drive, a GT86 wheel close-up — and a Brazilian phonk track (`tools/ai_v7_test.py`): in that run the review pass caught speed ramps that had landed on the wrong pieces and moved them onto the drift shots. Also new: 16:9 footage in a 9:16 reel is cover-fitted by `arrangeClips` (no black bars), and plans that use media ids where clip ids belong are mapped instead of failing. Offline tests: `tools/test10.py`.

## v0.6.0 — the AI can see your clips

Until now the assistant only saw the timeline JSON, clip names and the music's beats. Now, with **Let AI see the clips** (AI tab; on by default for Gemini and other vision models), it looks at the footage:

- The editor samples **5 small frames per clip** (384 px JPEG, evenly spaced, max 30 per request) and the model writes **notes per clip** once — shot, camera move, subject motion, action, tags like `drift`, energy 1–5, the **best moments with timestamps**, whether it's a good hook. The notes are cached on the media item, so later prompts send no images and are cheap. See them under **What the AI saw** (Re-analyze / Clear notes).
- A **professional editing prompt** for short-form reels: open on the strongest shot, start clips at their best moments (`arrangeClips` in-points), cut on the beats and faster near drops, hold and speed-ramp the action shots, transitions only on drops, one grade, short titles inside the 9:16 safe area, exact length, never the same shot twice in a row.
- **Style presets:** Car / phonk, Cinematic, Vlog, Sport.
- **Gemini uses its native API** (`generateContent`, frames as `inline_data`); OpenAI-compatible providers get `image_url` data URLs. Text-only models (e.g. Groq `gpt-oss`) fall back gracefully to the timeline-only request.
- New `arrangeClips` action and `autoBeatEdit` `hold` / `mix` options ([docs/API.md](docs/API.md)).

## v0.5.1 — free AI keys (Gemini, Groq)

The AI assistant now works well with **free** keys. Under **AI tab → Provider settings → Provider** pick a preset and the base URL and model are filled in:

| Preset | Base URL | Default model | Free key |
|---|---|---|---|
| Google Gemini (native API since v0.6) | `https://generativelanguage.googleapis.com/v1beta` | `gemini-3-flash-preview` | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) |
| Groq | `https://api.groq.com/openai/v1` | `openai/gpt-oss-120b` | [console.groq.com/keys](https://console.groq.com/keys) |
| OpenAI, OpenRouter, Ollama, LM Studio | prefilled | prefilled | — |

**Free Gemini (Google AI Studio) and Groq keys work**: tested end to end with a real reel prompt (“make a 15 second 9:16 car reel, cut on the beats, speed ramp the drift shots, GL transitions on the drops, Night city grade, glitch title GT86”) on `gemini-3-flash-preview`, `openai/gpt-oss-120b`, `openai/gpt-oss-20b` and `qwen/qwen3.8-27b`.

- The assistant also gets the music's **beat times and drops**; `autoBeatEdit` takes a target length (`dur`) and `maxCut` (fast beat cuts, jump-cutting through each clip), and `setTransition` can target the cuts nearest the drops (`drops: true`) or given times (`at`).
- Tolerant of smaller models: JSON inside markdown fences or `<think>` blocks, near-miss action names (`addTransition`, `set_aspect_ratio`…), flattened or snake_case args, `clipId: "all"`, grade names like “Night city”. If JSON mode is rejected (e.g. Groq `json_validate_failed`) it retries without it; rate limits and “high demand” (429/503) are retried; a reply with no usable JSON gets one repair round.
- If one proposed action fails, nothing changes, that action is unchecked with its error, and **Apply** again applies the rest.

## v0.5.0 — free on-device AI

The **AI tab** now opens with **On-device AI (free, no key)**: models run in your browser with [Transformers.js](https://github.com/huggingface/transformers.js) (WebGPU when available, WASM otherwise, inside a Web Worker). Each model downloads once from Hugging Face and is cached by the browser; your media never leaves your computer.

- **Auto captions (Whisper):** transcribe the selected clip or the whole timeline with Whisper tiny / base / small, in **Auto, English or Persian (فارسی, RTL)**. Word-level timestamps become caption clips in your current caption style, *N* words per caption. You see the captions first (**Transcribe → preview → Add N captions**), and adding them is one undo step. **Export .srt** included.
- **AI background removal:** per-clip mask from **MODNet** (people, fast) or **ORMBG** (any subject — cars, objects). **Remove** (transparent), **blur** or **replace with a colour**, with edge feather. Masks are computed at the frame rate and size you pick, cached per frame, and used in the preview, `NDS.frameAt` and the export (missing masks are computed before exporting). The chroma key still works as before.
- Progress bar for model download and processing, **Cancel** (stops the worker at once), device choice (Auto / WebGPU / WASM).
- Both are `NDS.api` actions — `autoCaptions`, `addCaptions`, `transcribe`, `exportSRT`, `removeBackground` — so the AI assistant, plugins and scripts can call them ([docs/API.md](docs/API.md)).

![On-device AI: Persian auto captions previewed before they are added](docs/ondevice-ai.png)

## v0.4.0

- **Smart tools** (signal-based, no AI needed): **Detect scenes** splits a long video at shot changes, **Remove silence** cuts dead air out of talking clips, **Auto reframe 16:9 → 9:16** cover-fits and keyframes the crop centre to follow the action (with a keyframable **Crop centre** slider), **music ducking** lowers the music while a clip has sound, **Beat pulse** zooms on every beat, and **motion blur** for fast moves and speed ramps.
- **Templates**: a **Car reel 9:16 · phonk** starter (12 beat-cut slots with whip / flash / cross-zoom cuts, glitch title, beat pulse, grade, ducking) and a Cinematic 16:9 one — drop clips on the slots or press **Fill slots**. Six new **animated title intros** (Glitch title, Blur reveal, Wipe title, Drop & bounce, Rise lower third, Car spec card).
- **Keyframe ease presets** (Smooth, Snappy, Whip, Slow start, Overshoot, Anticipate) with a curve preview.
- **AI-ready**: every edit now runs through one JSON command layer, [`NDS.api`](docs/API.md) — the toolbar, panels, shortcuts, plugins and the new **AI tab** all use it, with undo. The AI tab works with any OpenAI-compatible model: it sends the timeline JSON and your instruction, shows the proposed actions for you to confirm, applies them as one undo step. Your API key stays in your browser. Plugins can add panels and actions with `NDS.registerPlugin()`; see the [roadmap](docs/ROADMAP.md) for the AI tools planned next (Whisper captions, background removal, upscaling…).

v0.3.0 added 59 GL Transitions, the new layout, Auto beat edit, LUT grades and export presets — see [CHANGELOG.md](CHANGELOG.md).

![GL Cross Zoom transition rendered by the headless renderer](docs/gl-crosszoom.jpg)

## Features

**Media & timeline**
- Import video, images and audio (file picker or drag & drop)
- Multi-track timeline: move, trim, split, duplicate, delete, ripple delete, close gaps
- Main toolbar with the most used actions, zoom, fit-to-window, snapping, markers (`M`), undo / redo
- Colour-coded tracks (video, text, audio), clear selected-clip highlight and playhead

**Video tools**
- Crop, transform (position, scale, rotation), flip, Fit with blurred background
- Speed presets (0.25×, 0.5×, 1×, 2×, 4×) and custom speed, reverse, freeze frame, **speed ramps** (montage, hero, bullet, flash-in, flash-out, jump cut)
- Adjustments (brightness, contrast, saturation, exposure, blur), masks, chroma key, blend modes
- Keyframes with easing presets and a curve preview, motion blur
- **Detect scenes** (split at shot changes), **Remove silence** (dead-air remover), **Auto reframe** to 9:16 with a keyframable crop centre
- Copy / paste a clip's look (filter, grade, adjustments, effects) — `Alt+C` / `Alt+V`

**Look**
- 27 filters (Night drive, Teal & orange, Cyberpunk, Noir…) and 12 LUT-style color grades (Film print, Night city, Bleach, Cross process, Silver noir…)
- 24 effects (flash, shake, RGB split, zoom blur, zoom pulse, **beat pulse**, echo, grain, vignette, letterbox…)
- **90 cut transitions** with real overlap: 31 built-in (dissolve, whip pan, glitch, zoom, wipes, iris…) plus 59 WebGL shaders from GL Transitions, with live preview tiles, search, groups, favorites and recent
- Apply a transition to every cut in one click
- In / out animations, stickers

**Text & audio**
- Text with fonts, outline, shadow and animations (incl. glitch, blur, wipe, drop and rise intros) and 17 text templates; captions and SRT import/export
- Volume, fades, waveforms, sound effects, clip roles (music / voice / SFX) and **music ducking**
- **Beat detection**: Auto beat edit, mark beats, cut on beats, align cuts to beats

**Preview & export**
- Live preview, fullscreen, aspect ratios (9:16, 16:9, 1:1, 4:5…)
- Export presets (Reel / Short, YouTube 1080p, Square, Instagram feed), MP4 / WebM, 480p–4K, 24 / 30 / 60 fps (Canvas + Web Audio + MediaRecorder)

**Projects & templates**
- Autosave, open, rename, duplicate, delete; project file import/export
- Project templates with beat-timed slots (Car reel 9:16 · phonk, Cinematic 16:9), Fill slots

**AI & automation**
- `NDS.api`: JSON actions for every edit, `getTimeline()` / `applyPlan()`, one undo step per action or plan ([docs/API.md](docs/API.md))
- **On-device AI (free, no key):** Whisper auto captions (English / Persian / auto, word timings, SRT) and AI background removal (remove / blur / colour) with Transformers.js — WebGPU or WASM, in a Web Worker, models cached by the browser
- AI tab for any OpenAI-compatible provider or native Gemini (presets for Google Gemini and Groq — free keys work — plus OpenAI, OpenRouter, Ollama, LM Studio): prompt → proposed actions → confirm → apply → undo; with a vision model it looks at sampled frames of your clips and caches per-clip notes (best moments, energy, drift / action shots); style presets Car / phonk, Cinematic, Vlog, Sport
- Plugin hook `NDS.registerPlugin({id, name, panel, actions})` ([docs/ROADMAP.md](docs/ROADMAP.md))

**Mobile**
- Under 768px wide the panels stack, text stays at least 12px and every tap target is at least 44px.

<img src="docs/mobile.png" alt="Night Drive Studio on a phone" width="260">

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

Intermediate files are written next to the output file, not into `/tmp`. A plan gives the music, the clips, and either automatic beat cuts or explicit `segments` (start, end, source in-point, speed, ramp, effects, transition). See `examples/plan.json` — a 20 s beat-synced car reel with a slow-motion intro, a flash on the drop, speed ramps on heavy hits and a fast montage.

## Project layout

```
index.html          built single-file editor
src/head.html       HTML + CSS
src/a.js            utilities, state, storage, media
src/b.js            timeline operations, keyframes, video pool
src/c.js            render engine + audio engine
src/d.js            preview, playback, timeline UI
src/e.js            panels, properties, captions, SFX
src/f.js            export, projects, help, init, headless render helpers (NDS.frameAt / mixWav)
src/g.js            smart tools (scenes, silence, reframe), templates, Smart menu
src/h.js            NDS.api command layer, timeline JSON, AI assistant, plugins, on-device AI (Transformers.js worker, Whisper captions, background removal)
tools/              headless renderers (render_reel.py from a plan, render_timeline.py from timeline JSON), build.sh, Playwright tests (test.py … test9.py, test7_real.py), make_test_assets.sh, build_glt.py
docs/               API.md, ROADMAP.md, screenshots
examples/           example render plan
```

Build `index.html` from source (`tools/build.sh` does exactly this):

```bash
cd src
cat a.js b.js c.js d.js e.js f.js g.js h.js > all.js && node --check all.js
(cat head.html all.js; echo '</script></body></html>') > ../index.html
```

The GL Transitions shaders live in `src/c.js` between the `/* GLT-BEGIN */` and `/* GLT-END */` markers. To change the curated set, edit the list in `tools/build_glt.py` and regenerate from the npm package:

```bash
npm pack gl-transitions && tar xzf gl-transitions-*.tgz
python3 tools/build_glt.py package src/c.js
```

In a render plan, use a GL transition with `"xt": "gl:CrossZoom"` (any name from the list), e.g. `{"file": "footage/c2.mp4", "start": 1, "end": 2, "xt": "gl:WhipPan", "xtDur": 0.5}`.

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
| Alt+C / Alt+V | Copy / paste a clip's look |
| ← / → | Previous / next frame (Shift: 1 s) |

Press the **?** button in the editor for the full list.

## Known limits

- Export records in real time with MediaRecorder; MP4 only where the browser's recorder supports H.264, otherwise WebM.
- WebM exports get their duration patched in after recording; MediaRecorder writes no cue index, so seeking in very long WebM files can be slower.
- In sandboxed iframes, IndexedDB and downloads may be blocked; the app falls back to session storage and project files.
- GL transitions need WebGL (WebGL 2, or WebGL 1 as a fallback); without it they render as a dissolve.
- On-device AI needs a network connection the first time each model is used (Transformers.js from jsDelivr, models from huggingface.co); after that they load from the browser cache. Sizes on WASM: Whisper tiny ~64 MB, base ~77 MB, small ~249 MB; MODNet ~26 MB, ORMBG ~44 MB (larger fp32 files on WebGPU). Without WebGPU, Whisper base runs at roughly real time or faster on a laptop CPU, small is several times slower, and ORMBG takes a few seconds per frame (MODNet well under a second).
- Background masks live in memory for the session (not in project files); reopening a project recomputes them on export, or press Process frames.
- Whisper quality depends on the audio: music under speech, heavy accents or very short clips reduce accuracy. Word timings for Persian can split a word across two captions; edit them in the Captions tab.

## Roadmap

- True cross-dissolve between overlapping clips on one track
- Waveforms on video clips
- FFmpeg.wasm export where SharedArrayBuffer is available

## Credits

- **[Transformers.js](https://github.com/huggingface/transformers.js)** 3.8.1 (Apache-2.0, loaded from jsDelivr at runtime, with ONNX Runtime Web, MIT) and the models it downloads from Hugging Face: Whisper ([Xenova/whisper-tiny](https://huggingface.co/Xenova/whisper-tiny), [-base](https://huggingface.co/Xenova/whisper-base), [-small](https://huggingface.co/Xenova/whisper-small); Apache-2.0 conversions of OpenAI Whisper, MIT), [Xenova/modnet](https://huggingface.co/Xenova/modnet) (Apache-2.0) and [onnx-community/ormbg-ONNX](https://huggingface.co/onnx-community/ormbg-ONNX) (Apache-2.0). Nothing is bundled; see [THIRD_PARTY_LICENSES](THIRD_PARTY_LICENSES).
- **[GL Transitions](https://github.com/gl-transitions/gl-transitions)** ([gl-transitions.com](https://gl-transitions.com)) — 59 transition shaders are bundled from the `gl-transitions` npm package (3.5.0, GLSL ES 3.00 sources). MIT License, © 2017-present gl-transitions contributors; each shader keeps its author in the source data. Only MIT-licensed transitions that need no extra textures are included. Full text in [THIRD_PARTY_LICENSES](THIRD_PARTY_LICENSES).

## License

MIT © Thomas Akoto (the editor). Third-party code keeps its own license; see [THIRD_PARTY_LICENSES](THIRD_PARTY_LICENSES).

## Scripting and AI

Every edit is a JSON action:

```js
await NDS.api.applyPlan({ actions: [
  { action: 'applyTemplate', args: { id: 'car-reel-phonk' } },
  { action: 'fillSlots', args: {} },
  { action: 'setTransition', args: { all: true, type: 'gl:WhipPan', dur: 0.35 } }
] });                       // one undo step
NDS.api.getTimeline();      // JSON snapshot; applyPlan(timeline) restores it
```

The full action list, the timeline JSON schema, the AI assistant protocol and the plugin API are in [docs/API.md](docs/API.md).

## Tests

The Playwright tests in `tools/` expect the editor and test media in `/workspace/work/editor/` (set `NDS_ED` to test another build with `test6.py` / `test7.py`). `tools/make_test_assets.sh` generates the synthetic clips with ffmpeg and espeak-ng (shot changes, speech with pauses, a moving subject, a music tone, English and Persian speech, a portrait clip).

- `test9.py` — AI vision with mocked providers (no network): frame sampling and size, native Gemini `inline_data` + `x-goog-api-key`, analysis pass and cache (reuse, undo, Re-analyze / Clear), direct frames mode, OpenAI-compatible `image_url`, text-only fallback, vision defaults per model, style presets, `arrangeClips`, `autoBeatEdit` hold / mix.
- `ai_vision_test.py <model> <gemini|groq> [tag] [vision 1|0]` — the real-provider vision test (needs network and a key; clips named `clip1…clip5` so the model has to look). It forwards the browser's request from Python via `page.route`.
- `test8.py` — AI assistant robustness with a mocked provider (no network): tolerant parsing, aliases, JSON-mode fallback, 429 retry, partial apply, Gemini / Groq presets, `autoBeatEdit` dur / maxCut, transitions on drops.
- `test7.py` — on-device AI with mocked models (no network): AI tab section, actions, captions preview / confirm / undo, Persian, SRT, cancel, background removal in preview and export.
- `test7_real.py asr | fa | tiny | cancel | seg | ormbg` — runs the real Whisper / MODNet / ORMBG models in headless Chromium (needs network; uses a persistent profile so models are cached between runs).

