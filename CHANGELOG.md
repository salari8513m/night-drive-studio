# Changelog

## v0.7.0 — 2026-12-02

**Smarter AI editing: self-review, music sections, energy-paced cuts, best moments, beat hits**
- **Self-review pass** (AI tab → “AI reviews its edit”, default on for vision models, 1 or 2 rounds): after Apply, 8 frames of the applied edit are rendered with `NDS.frameAt` (216 px wide, JPEG 0.7) at the hook (0.2 s, 0.9 s), just after the first drop and other drops, the middle of ramped clips, the title and after cuts, each labelled with time, clip, media, source time, ramp, music section and text. They go to the model with the instruction, the applied plan, the base timeline, the result (pieces, texts, hits) and the music analysis in REVIEW MODE (checklist: hook, strongest shot on the first drop, no static / empty pieces, pace follows the music, transitions only at section changes, title, grade, duration). The reply `{ok, critique, changes[], actions[]}` replaces the applied edit with the corrected plan (invalid actions skipped; if it fails, the previous version is re-applied). The result box shows “AI reviewed its edit … and changed:” with the list, or “no changes needed”. Still one undo step. Skipped for text-only models and when vision is off.
- **Music understanding:** `music` in the AI request gains an energy curve (0.5 s steps, 0–1, computed over the whole file so trimming doesn't change it), `sections` (intro / build / drop / high / break / outro with energy and a suggested cut range; drop sections snapped to detected drops) and `firstDrop` (first drop section after calmer music, ≥ 2 s in).
- **`autoBeatEdit`:** `pace: "music"` (maxCut = cut length on drops; intro ×2, build ×1.4, high ×1.25, break ×1.8, outro ×2), `onDrop: clipId` (held whole, starts exactly on the first drop; pieces before it end there, later cuts re-snapped to beats), `peaks` (default on with AI clip notes: in-points at analysed best moments / measured motion peaks, static stretches avoided, no overlapping moments of one media). Pieces are now split evenly on the nearest beats instead of max length + leftover; returns `drop` and `trimmed`.
- **Beat hits:** new actions `addHits` (`flash`, `zoom`, `shake`, `rgb`, `glitch` at `at` times, `drops` or `firstDrop`, snapped to cuts, max 16) and `clearHits`; stored as `hits` in the project / timeline JSON and drawn after the tracks in preview, `frameAt` and export.
- **`setTransition`** `sections: true`: the cuts within 1 s of a music section change.
- **Prompt:** music sections / energy in the input description, new rules (pace follows energy, strongest action shot on the first drop with `onDrop`, best-moment trimming, leave static clips out, transitions only on section changes, hits sparingly), updated example, rewritten Car / phonk preset.
- **Text auto-fit:** a text line wider than 92 % of the frame is scaled down to fit (long titles in 9:16 no longer run off the edges).
- **`arrangeClips` cover-fits** clips whose orientation differs from the project (16:9 footage in a 9:16 reel fills the frame instead of showing black bars); `fit: "keep"` opts out.
- Plans that pass a **media id where a clip id is expected** (`clipId`, `clipIds`, `hold`, `onDrop`, `arrangeClips` order) are mapped to that media's clip (a repeated media in `arrangeClips` becomes another moment) instead of failing.
- 429/5xx retried up to three times (2, 5, 9 s), but not when the provider says a daily quota is used up. `NDS.ai.assistant`: `review()`, `reviewTimes(n)`, `music()`, `sections()`; event `ai-review`. `NDS.version` is `"0.7.0"`.
- Real-API run (`tools/ai_v7_test.py`, 9 Pexels clips, Brazilian phonk): `gemini-3-flash-preview` returned 503 “high demand” and then its free-tier daily limit (20 requests/day), so the end-to-end run used `gemini-3.5-flash-lite` (analysis 27 frames → edit → 1 review round with 8 frames; the review re-targeted two speed ramps the first plan had put on the wrong pieces and lengthened the drop cuts).
- `tools/test10.py` (31 checks, mocked provider, no network); `tools/test9.py` now waits for the async apply and turns the review off.

## v0.6.0 — 2026-12-02

**The AI assistant can see the clips**
- **“Let AI see the clips”** (AI tab, on by default for Gemini and vision models such as GPT-4o, Llama 4, Claude, Pixtral; off for text-only models like `gpt-oss`): the editor samples 5 frames per clip, evenly spaced, as 384 px JPEGs (≈10–20 KB each, at most 30 images per request: fewer frames per clip, minimum 2, when there are many clips) and sends them with the clip duration and a measured picture-change score between consecutive frames.
- **Analysis pass + cache** (“Analyze once, reuse notes”, default on): the first request asks the model for per-clip notes — shot, camera move, subject motion, action, tags (e.g. `drift` only when the car itself slides), energy 1–5, the best moments with source timestamps, hook — and stores them on the media item (saved with the project, kept through undo). Later instructions send only these notes (no images), so they are cheap. **What the AI saw** lists the notes, with **Re-analyze** and **Clear notes**. With the option off, the frames go with the edit request instead.
- **Native Gemini API:** the Gemini preset now calls `generateContent` (`https://generativelanguage.googleapis.com/v1beta`, `x-goog-api-key` header, frames as `inline_data`, `responseMimeType: application/json`, thought parts ignored). The old `…/v1beta/openai` URL still works as an OpenAI-compatible endpoint. OpenAI-compatible providers get `image_url` data URLs with `detail: "low"`.
- **Graceful fallback:** if a provider rejects images (400/404/413/415/422), the analysis is skipped or the request is resent without frames, the model is marked text-only for the session (“text-only model” badge) and the result says “This model can’t see images: sent the timeline only”.
- **Professional system prompt:** short-form editing rules (hook in the first 0.5–1 s with the strongest shot, in-points at the analyzed best moments, ramp clips started ~1 s before the peak, beat cuts that get faster near drops, held ramp shots, transitions only on drops / section changes, one consistent grade, 1–3 word titles inside the 9:16 safe area, exact requested duration, no identical shot back-to-back), the full action list with argument schemas, two compact examples and “return only JSON”.
- **Style presets** (AI tab → Style): Car / phonk (default), Cinematic, Vlog, Sport, or none; each adds style guidance (cut lengths, ramps, transitions, grade, titles).
- **New action `arrangeClips`** `{order:[{clipId | mediaId, in?, dur?}], trackId?, keepOthers?}`: lays clips back-to-back from 0 in that order (first = hook) and sets source in-points; `mediaId` reuses that media's clip or adds another moment of it. **`autoBeatEdit`** gains `hold` (clip ids that are never split, for held ramp shots) and `mix` (with `maxCut`: pieces of different clips alternate on the beats instead of jump cuts of one shot).
- The result box shows what the model saw (“Looked at 25 frames of 5 clips”, “Used cached clip notes”…); the Ask button shows the stage (looking at clips → planning the edit).
- `NDS.ai.assistant`: `styles()`, `visionOn()`, `notes()`, `analyze({force})`, `clearNotes()`, `systemPrompt()`, `frames(mediaId, n)`, `limits`. `NDS.version` is `"0.6.0"`.
- Tested against the real APIs with the 5 GT86 clips renamed `clip1…clip5`: `gemini-3-flash-preview` (analysis pass with 25 frames, then a text-only edit) and Groq `openai/gpt-oss-120b` with the toggle forced on (400 on images → text-only edit). `tools/test9.py` (32 checks, mocked providers, no network).

## v0.5.1 — 2026-12-02

**AI assistant with free keys (Google Gemini, Groq)**
- **Provider presets** in AI tab → Provider settings: Google Gemini (`https://generativelanguage.googleapis.com/v1beta/openai`, `gemini-3-flash-preview`), Groq (`https://api.groq.com/openai/v1`, `openai/gpt-oss-120b`), OpenAI, OpenRouter, Ollama and LM Studio; Gemini and Groq link to their free key pages. Free AI Studio and Groq keys work.
- Tested end to end against the real APIs with a 5-clip GT86 project and a phonk track: `gemini-3-flash-preview`, `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b` and `gemini-3.5-flash-lite` all return applicable plans.
- **Request:** the user message now includes `music` (main music clip, beat times and the strongest drops in timeline seconds). The system prompt has a reel recipe (aspect → one `autoBeatEdit` with `dur`/`maxCut` → ramps on the original ids → transitions on drops → grade → title) and the `all: true` rule.
- **Robust replies:** JSON in markdown fences, after `<think>` blocks or prose, trailing commas, nested `plan`/`edits` arrays, OpenAI tool-call shape; action-name aliases and case/format-insensitive matching (shown as “from …”); flattened, string or snake_case args; `clipId: "all"` → `all: true`; `clipIds`/array `clipId` on single-clip actions expands to one action per clip. JSON-mode rejection (`json_validate_failed`, `response_format` unsupported) retries without it (and uses Groq's `failed_generation` when present); 429/502/503 retried twice (honours `Retry-After` ≤ 20 s); a reply without usable JSON gets one repair round.
- **Partial apply:** if action *N* fails, nothing changes, that action is unchecked and shows the error; Apply again applies the rest.
- **Actions:** `autoBeatEdit` gains `dur` (lay clips back-to-back at about dur/N each, trim music and other clips to the length, music fade-out) and `maxCut` (split long clips on beats, spreading the parts over the source as jump cuts) and returns `clipIds`. `setTransition` gains `at` (time or times → nearest cuts) and `drops: true` (cuts nearest the music drops). `setGrade` accepts display names (“Night city”) and a filter name passed as a grade. `addText`: an explicit `dur` now wins over the template's.
- `tools/test8.py` (24 checks, mocked provider). `NDS.version` is `"0.5.1"`.

## v0.5.0 — 2026-12-02

**On-device AI (free, no API key)** — a new section at the top of the AI tab, above the OpenAI-compatible provider settings.
- **Runtime:** [Transformers.js](https://github.com/huggingface/transformers.js) 3.8.1 (Apache-2.0), loaded on first use from jsDelivr (pinned) by dynamic import inside a blob **Web Worker**, so the editor stays responsive (main-thread fallback if workers are unavailable). **WebGPU** when `navigator.gpu` has an adapter, **WASM** otherwise; a failed WebGPU run retries on WASM. Models download once from huggingface.co and are kept in the browser cache (`transformers-cache`). Progress bar for download and processing, **Cancel** (terminates the worker immediately), Device (Auto / WebGPU / WASM) and worker settings.
- **Auto captions (Whisper):** selected clip or whole timeline (video sound + Voice clips, optionally music), decoded with WebAudio and resampled to 16 kHz mono; long audio is split into ≤ 28 s pieces at the quietest moment. Models: `Xenova/whisper-tiny`, `-base` (default), `-small`; language Auto / English / Persian. Word timestamps (`return_timestamps: 'word'`) with a fallback to segment timestamps. Words are grouped into captions (*words per caption*, also breaking at sentence ends, pauses > 0.7 s and 3.2 s), never overlap, follow clip speed, and use the current caption style. The AI tab shows a **preview** (count, time range, every line, live regrouping) before **Add N captions**; adding is one undo step and replaces captions in that range (optional). Persian text renders right-to-left; caption text areas use `dir="auto"`.
- **AI background removal:** `Xenova/modnet` (people, ~26 MB) or `onnx-community/ormbg-ONNX` (any subject incl. cars, ~44 MB q8 on WASM). Frames are sampled at 5–30 fps and 256–512 px, masks cached per source frame and media (shared by split clips), drawn in the clip's own transform with edge feather. Modes **remove** (transparent), **blur** and **colour**. Used in the preview, `NDS.frameAt` (headless renderer) and the export; export computes missing masks first. Clip panel → *Mask & chroma key* has the controls too (Enable, Result, Colour, Edge feather, Background blur, Process frames); timeline badge **AI BG**. Chroma key and shape masks are unchanged.
- **New actions:** `autoCaptions`, `addCaptions`, `transcribe` (no edit), `exportSRT`, `removeBackground`; the assistant can use `autoCaptions`, `addCaptions` and `removeBackground`. New clip field `bgr {on, mode, color, feather, blur, model, fps, res}` (settable with `setProps`). `NDS.ai` exposes `status()`, `device()`, `cancel()`, `mock()` (tests), `models`, `clearMasks()`. `NDS.version` is `"0.5.0"`.
- BiRefNet lite was evaluated for general background removal but does not load in ONNX Runtime Web's WASM backend (fails at session creation in Chromium), so ORMBG is used instead.

**Tests and tools**
- `tools/test7.py` (41 checks, mocked models, no network) and `tools/test7_real.py` (real Whisper tiny/base English + Persian, cancel, MODNet and ORMBG in headless Chromium). `tools/make_test_assets.sh` also makes English / Persian speech (espeak-ng), a talking clip and a portrait clip. `tools/build.sh` rebuilds `index.html` exactly like CI. `test6.py` accepts any version ≥ 0.4 and an `NDS_ED` editor path.

## v0.4.0 — 2026-12-01

**Editing features**
- **Detect scenes:** splits a long video at shot changes (luma + histogram difference on sampled frames, refined to the exact frame). Button in the clip's Smart tools, the Smart menu, and an optional "split long videos into scenes on import" setting (Templates tab).
- **Remove silence:** cuts quiet parts (below −40 dBFS for 0.4 s+, keeping 80 ms around speech) out of a video or audio clip and closes the gaps.
- **Auto reframe 16:9 → 9:16:** cover-fits clips and keyframes the crop centre to follow motion and brightness (non-AI baseline). The keys are normal keyframes; a keyframable **Crop centre** slider lets you move it by hand.
- **Motion blur** toggle/amount per clip: blur along keyframed moves over a 1/30 s shutter, plus frame blending on fast speed (> 1.6×) and ramps.
- **Keyframe ease presets** (Linear, In, Out, In-out, Hold, Smooth, Snappy, Whip, Slow start, Overshoot, Anticipate) with a curve preview.
- **Text:** 5 new animations (Blur in, Wipe reveal, Glitch in, Drop & bounce, Rise) and 6 templates (Glitch title, Blur reveal, Wipe title, Drop & bounce, Rise lower third, Car spec card).
- **Audio:** music **ducking** (project setting: music level, attack, release) under video clips with sound and audio clips with the Voice role; clip **Role** (Auto / Music / Voice / SFX); **Beat pulse** effect that zooms on every beat marker.
- **Project templates** with beat-timed **slots**: *Car reel 9:16 · phonk* (12 slots on the music's beats or 140 BPM, whip / flash / cross-zoom / glitch cuts, glitch title, beat pulse, motion blur, Night city grade, ducking) and *Cinematic 16:9*. Drop media on a slot or press **Fill slots**; empty slots show a placeholder in the preview and render black in exports.
- New **Templates** and **AI** tabs, **Smart** toolbar menu and **AI** button in the top bar.

**AI-ready architecture**
- **`NDS.api` command layer:** 30 documented JSON actions (addClip, splitAt, trim, setSpeed, setRamp, addEffect, setTransition, addText, setGrade, setProps, setKeyframe, autoBeatEdit, detectScenes, removeSilence, autoReframe, applyTemplate, export…). Each action is one undo step and rolls back on error; `applyPlan` runs a batch (with `$N.clipId` references) as one undo step, all-or-nothing. Toolbar buttons, shortcuts, panel tiles and discrete property controls now go through it.
- **Timeline JSON** (`getTimeline()` compact or full; `applyPlan(timeline)` restores it losslessly). Schema in `docs/API.md`.
- **AI tab:** provider settings for any OpenAI-compatible `/chat/completions` endpoint (URL, model, key, JSON mode). Sends the timeline JSON + instruction, shows the proposed actions with checkboxes (unknown / disallowed actions flagged), applies them on confirm, undo in one click. Without a key it shows a "Connect an AI provider" hint. The key is kept only in browser storage, never in projects, exports, the timeline JSON, undo history or logs.
- **Plugins:** `NDS.registerPlugin({id, name, description, icon, panel, actions})` adds a panel to the AI tab and namespaced, undoable actions that the assistant can use. `NDS.on('action' | 'change' | 'plugins', fn)` events.
- Docs: `docs/API.md` (actions, timeline schema, AI protocol, plugins) and `docs/ROADMAP.md` (planned AI tools: Whisper captions, smart reframe, background removal, upscaling, highlight finder…).

**Fixes**
- `NDS.frameAt` could draw a stale frame when the preview loop had started a seek on the same clip; it now forces the seek to the requested time and pauses the preview loop while rendering. `frameAt`, `mixWav`, `dims` and `duration` keep their signatures, and render plans are unchanged.
- `tools/render_reel.py` writes intermediates next to the output file instead of directly into `/tmp`.
- Left icon rail fits nine tabs at 900 px height.

**Tests**
- New `tools/test6.py` (42 checks: scenes, silence, ducking, reframe, motion blur, beat pulse, text intros, templates + slots, getTimeline/applyPlan round trip, batch undo and rollback, UI routing through the API, ease presets, AI tab without a key, mocked provider apply + undo, key never stored or logged, plugins) and `tools/make_test_assets.sh`.

## v0.3.0 — 2026-12-01

- **GL Transitions:** 59 curated MIT shaders from [GL Transitions](https://github.com/gl-transitions/gl-transitions) are bundled inline (`src/c.js`, generated by `tools/build_glt.py`). A small WebGL renderer (WebGL 2, WebGL 1 fallback) draws the outgoing and incoming frames as textures and runs the shader; without WebGL the cut falls back to a dissolve. Works in the preview, the export, the panel's live tiles and `window.NDS.frameAt` (so `tools/render_reel.py` plans can use `"xt": "gl:<Name>"`). Credits in the README, the help panel and `THIRD_PARTY_LICENSES`.
- **New look:** cleaner dark theme with rounded panels, one accent colour, icon rail for the left panels, icons + tooltips on toolbar buttons, colour-coded tracks, a clearer selected-clip highlight and a new playhead.
- **Easier layout:** main toolbar above the timeline (undo/redo, split, delete, duplicate, speed, freeze, copy/paste look, Auto beat edit, More, snap, zoom, fit); properties panel with collapsible Basic / Speed / Adjust / Effects / Transition / Animation / Mask / Audio sections that show only what applies to the selected clip; search plus Favorites and Recent rows in the Transitions, Effects and Filters panels; transition groups (Basic, Motion, Wipes, 3D, Glitch, Distort, GL); new welcome screen with Import media and a 3-step quick start.
- **Auto beat edit:** detects beats in the music and cuts the selected track's video clips to them in one undoable step.
- **Speed presets** (0.25×, 0.5×, 1×, 2×, 4×) and ramp presets in the toolbar and properties panel.
- **Apply transition to all cuts**, **copy / paste look** (`Alt+C` / `Alt+V`), **12 LUT-style colour grades** (SVG tone-curve filters, with amount), **export presets** (Reel / Short 1080×1920, YouTube 1080p, Square, Instagram feed) and a Frame option to export in another aspect ratio.
- Preview loads video decoders only for clips at or near the playhead, so long beat-cut timelines seek faster.
- Tests: new `tools/test5.py` (GL compile/preview/export/frameAt, panel search, favorites, groups, Auto beat edit, speed presets, copy/paste look, grades, export presets); `test2.py` now targets the current build.

## v0.2.0 — 2026-12-01

- **Mobile & accessibility:** all UI text is at least 12px; under a 768px viewport, buttons and other tap targets are at least 44px, panels stack vertically with the preview first, and the top bar and timeline toolbar scroll sideways. Left panel tabs now sit in two rows so labels don't collide.
- **Duplicate with nothing selected** now shows a "Select a clip first" toast.
- **WebM export duration:** a small built-in EBML fixer writes the Duration into MediaRecorder WebM files, so players show the length and can seek. No external libraries.
- **Keyboard shortcuts:** Space, S, Ctrl+Z, Ctrl+Y / Ctrl+Shift+Z, Delete, Ctrl+D, M, Ctrl+S and Esc are all listed in the help panel (and covered by `tools/test4.py`).
- Fixed a startup error when the window resized before the project loaded.
- Repo: README screenshot, live demo note, this changelog, GitHub Actions syntax check.

## v0.1.0 — 2026-12-01

- Initial release: multi-track browser video editor (timeline, filters, effects, transitions, text, captions, beat detection, speed ramps, MP4/WebM export) and the headless `tools/render_reel.py` renderer.
