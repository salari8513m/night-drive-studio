# Roadmap

Night Drive Studio stays a single-file editor that runs in the browser. v0.4.0 laid the groundwork for AI features: one JSON command layer (`NDS.api`, see [API.md](API.md)), a timeline JSON format, an AI tab that talks to any OpenAI-compatible model, and a plugin hook. The next stage plugs real AI tools into that structure.

## Principles

- **Every AI tool is an action.** It reads the timeline JSON, does its analysis in `prep()`, and applies its result through `NDS.api`, so it is undoable, scriptable, usable from the AI assistant and testable headlessly.
- **You stay in control.** The assistant proposes, you confirm. Tools that change a lot (captions, cuts) show what they will do first.
- **Local first, bring your own key.** Prefer models that run in the browser (WebGPU / WASM). Where a hosted model is better, use the provider the user configured; keys stay in the browser and media is only sent when a tool really needs it and says so.
- **Baselines stay.** The signal-based tools from v0.4 (scene detection, silence removal, reframe tracking) remain the offline fallback when no model is available.

## Done in v0.4.0

- `NDS.api` command layer with undo, batch plans, `$N` references, validation and rollback.
- Timeline JSON schema (`getTimeline` / `applyPlan`), lossless round trip.
- AI tab: OpenAI-compatible provider settings, prompt → proposed actions → confirm → apply → undo.
- `NDS.registerPlugin({id, name, panel, actions})`.
- Non-AI baselines: scene detection, silence / dead-air remover, auto reframe with motion tracking, ducking, beat pulse, motion blur, templates.

## Next: AI tools (planned)

| Tool | Plan | Fallback today |
|---|---|---|
| **Auto captions** | Whisper (whisper.cpp / transformers.js in the browser, or a hosted `/audio/transcriptions` endpoint) → word timings → caption clips with the caption style; burn-in or SRT export; Persian and English | SRT import / manual captions |
| **Smart reframe** | Object / person / car detection (e.g. a small YOLO or MediaPipe model in WebGPU) to keep the subject in frame, with shot-aware smoothing | Motion + brightness centroid tracking |
| **Background removal** | Person / car segmentation per frame (MediaPipe Selfie Segmentation, RVM, SAM-style models) as a clip mask, cached per frame | Chroma key, shape masks |
| **Upscaling / enhance** | Real-ESRGAN-style upscaling and denoise for low-res or night footage, rendered to a new media item | — |
| **Highlight finder** | Rank shots by motion, audio energy and faces / cars to pick the best moments for a 15–30 s reel and fill template slots | Scene detection + manual pick |
| **Smarter beat edit** | Downbeat / drop detection and phrase-aware cuts (speed ramps on drops, slow-mo on breakdowns) | Onset-based Auto beat edit |
| **Voice-over + ducking** | Text-to-speech voice-over clips with the `voice` role so ducking works automatically | Import a voice file, set role Voice |
| **Music suggestions** | Match music tempo / mood to the footage; trim music to the edit length | Manual |
| **Assistant memory** | Remember the user's style (favourite transitions, grades, title fonts) and use it in proposals | Favorites and Recent in the panels |
| **Multi-step agent** | The assistant can call analysis actions (scenes, beats, highlights), look at their results and plan in several rounds instead of one | Single-round proposal |

## Also planned

- Undo history panel with named steps (uses `NDS.api.history()`).
- Plugin loading from a URL or file (with a permission prompt) and a small example plugin repo.
- Proxy media for long 4K clips, and WebCodecs-based export (faster than real time).
- Keyframe graph editor with draggable bezier handles.
