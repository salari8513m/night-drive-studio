# Night Drive Studio — Command API (`NDS.api`)

Since v0.4.0 every edit in Night Drive Studio can be expressed as a small JSON **action**. The toolbar, keyboard shortcuts, panel tiles, property controls, the AI assistant, plugins and your own scripts all use the same command layer, so anything one of them can do, the others can do too, and everything is undoable.

```js
await NDS.api.run('splitAt', { time: 2.5 });              // generic form
await NDS.api.splitAt({ time: 2.5 });                      // same thing, method form
await NDS.api.applyPlan({ actions: [ /* … */ ] });         // many actions = one undo step
const tl = NDS.api.getTimeline();                          // JSON snapshot of the edit
NDS.api.undo(); NDS.api.redo();
```

Open the browser console on the editor page to try it: `NDS.api.listActions()` prints every action with its arguments.

## Basics

- **Arguments are plain JSON** (objects, strings, numbers, booleans, arrays). They are deep-copied before use, so anything you pass must survive `JSON.stringify`.
- **Every action returns a Promise** that resolves to a result object (for example `{clipId}` from `addClip`) or rejects with an `Error` whose message says what was wrong (`No clip with id …`, `Unknown effect "…"`).
- **One action = one undo step.** If an action fails, nothing changes (the timeline is rolled back).
- **Times** are seconds on the timeline unless the argument says otherwise (`setKeyframe.time` is seconds from the clip start; `addClip.in` is seconds in the source media).
- **Targets:** actions that change clips take `clipId`, or `clipIds: [...]`, or `all: true` where the table says so.
- Analysis actions (`detectScenes`, `autoReframe`) read video frames first and then apply their result in one synchronous step, so the edit stays a single undo step.
- What does **not** go through the API: dragging a clip on the timeline, dragging on the preview and live slider drags. They edit directly while you drag and commit one undo step when you let go. Discrete controls (buttons, tiles, selects, checkboxes, number fields) all call `NDS.api`.

## Methods

| Method | Returns | Notes |
|---|---|---|
| `run(name, args)` | `Promise<result>` | Run one action. Also available as `NDS.api[name](args)`. |
| `applyPlan(plan)` | `Promise<{applied, results}>` | `plan` is `{actions:[{action, args}, …]}`, a bare array of actions, **or** a timeline JSON (see below). The whole plan is one undo step; if any action fails, the whole plan is rolled back and the error says which action (`Action 2 (setSpeed) failed: …`). Max 200 actions. `export` is not allowed inside a plan. |
| `getTimeline({full})` | timeline JSON | Compact by default: each clip lists only the fields that differ from the defaults. `{full:true}` returns complete clip objects. |
| `listActions({ai})` | `[{name, description, args, undoable, plugin}]` | `{ai:true}` lists only actions the AI may use. |
| `getState()` | `{playhead, selected, aspect, duration, canUndo, canRedo, busy}` | |
| `history()` | last 50 `{action, args, t}` | Useful as context for an assistant. |
| `undo()` / `redo()` | | Same as Ctrl+Z / Ctrl+Shift+Z. |

Other globals on `window.NDS`: `version` (`"0.5.1"`), `ai` (on-device AI, see below), `registerPlugin()`, `unregisterPlugin()`, `plugins()`, `on(event, fn)` (events: `action`, `change`, `plugins`; returns an unsubscribe function), and the headless-render helpers `frameAt(t, W, H, quality)`, `mixWav(duration)`, `dims(short)`, `duration()` used by `tools/render_reel.py`.

### Referring to results of earlier actions

Inside `applyPlan`, a string argument of the form `"$N.key"` or `"$N.key[i]"` is replaced by the result of action number N (1-based) in the same plan. This lets a plan (or an AI) use clips it has just created:

```json
{ "actions": [
  { "action": "addText", "args": { "text": "NIGHT DRIVE", "template": "glitchTitle", "start": 0 } },
  { "action": "setProps", "args": { "clipId": "$1.clipId", "props": { "color": "#fde047" } } },
  { "action": "splitAt", "args": { "clipId": "v1", "time": 2 } },
  { "action": "setTransition", "args": { "clipId": "$3.clipIds[1]", "type": "gl:WhipPan", "dur": 0.4 } }
] }
```

## Actions

`clipId*` means the action also accepts `clipIds: [...]` or `all: true`.

### Timeline editing

| Action | Arguments | Result |
|---|---|---|
| `addClip` | `mediaId` (or `mediaName`), `start` (default playhead), `trackId?`, `in?` (source in-point), `dur?` | `{clipId}` |
| `removeClip` | `clipId`, `ripple?` (close the gap) | |
| `duplicateClip` | `clipId` | `{clipId}` |
| `moveClip` | `clipId`, `start`, `trackId?` | `{trackId}` |
| `splitAt` | `time`, `clipId?` (without it, every clip under `time` is split) | `{clipIds:[left,right]}` or `{newClipIds}` |
| `trim` | `clipId`, `start?`, `end?` (new timeline edges; trims or extends within the media) | `{start, dur}` |
| `setSpeed` | `clipId`, `speed` (0.05–16) | `{dur}` |
| `setRamp` | `clipId`, `ramp`: `none, montage, hero, bullet, flashIn, flashOut, jump` | |
| `addEffect` / `removeEffect` | `clipId*`, `effect`, `amount?` (0–1) | `{count}` |
| `setTransition` | `clipId` or `all:true` (+`trackId?`), or `at` (time or [times]: the cuts nearest them), or `drops:true` (the cuts nearest the music drops), or `sections:true` (v0.7: the cuts within 1 s of a music section change); `type`, `dur?`, `kind`: `cut` (default, from the previous clip), `in`, `out` | `{count}` (`clipIds` with `at`/`drops`/`sections`) |
| `addText` | `text?`, `start?`, `dur?`, `template?`, `props?` (any text property) | `{clipId}` |
| `setGrade` | `clipId*`, `filter?`, `filterAmount?`, `grade?`, `amount?`, `bright?`, `contrast?`, `sat?`, `exposure?` (names match case-insensitively, display names like `Night city` work) | `{count}` |
| `setProps` | `clipId`, `props`: `{path: value}` e.g. `{"scale":1.2,"mask.type":"ellipse","volume":0.5}` | `{notes}` |
| `setKeyframe` | `clipId`, `prop` (`x, y, scale, rot, opacity`), `time` (clip-local s), `value`, `ease?` | |
| `clearKeyframes` | `clipId`, `prop?` | |
| `addMarker` | `time`, `beat?` | |
| `setProject` | `name?`, `aspect?` (`16:9, 9:16, 1:1, 4:5, 4:3, 21:9`), `bg?` (`#rrggbb`) | |
| `addHits` (v0.7) | `effect`: `flash`, `zoom`, `shake`, `rgb`, `glitch`; `at` (time or [times]) or `drops:true` (every music drop) or `firstDrop:true`; `amount?` (0–1, default 0.6), `dur?` (0.1–1.5 s, default 0.35) | Whole-frame hit effects with a fast decay at exact moments, each snapped to the nearest cut within 0.15 s. Stored in the project (`hits` in the timeline JSON), drawn after the tracks in the preview, `frameAt` and the export. Max 16 per project (meant for drops and big hits). `{count, times}` |
| `clearHits` (v0.7) | `effect?` | Removes all hits, or one effect type. `{removed}` |
| `arrangeClips` (v0.6) | `order`: `[{clipId` or `mediaId, in?, dur?}]` (or `[clipId…]`) in play order, `trackId?`, `keepOthers?` (default false: unlisted clips on that track are removed) | Lays the clips back-to-back from 0 (first = the hook) and sets each source in-point (`in`, seconds into the media; `dur` defaults to the rest of the media). `mediaId` reuses that media's clip if it isn't listed yet, otherwise adds another clip of it (another moment). A clip can't be listed twice. Run it before `autoBeatEdit`. `{clipIds, dur}` |

`setProps` checks every path against the clip defaults: unknown paths, wrong value types and invalid enum values (filter, grade, ramp, blend, fit, font, anim, role, `mask.type`, `tIn.type`…) are rejected. It cannot change identity or timing fields (`id, type, trackId, mediaId, start, dur, in, speed, kf, fx`); use the dedicated actions. Setting `x, y, scale, rot` or `opacity` clears that property's keyframes.

### Smart tools and one-click edits

| Action | Arguments | What it does |
|---|---|---|
| `autoBeatEdit` | `trackId?`, `sens?`, `minCut?`, `dur?`, `maxCut?`, `hold?`, `mix?`, `pace?`, `onDrop?`, `peaks?` | Finds beats in the music; one clip is split on the beats, several clips get their cuts snapped to beats. Also re-times template slots. `dur`: make the edit that long (clips back-to-back at about dur/N each, music and other clips trimmed to the end, music fade-out). `maxCut`: split clips longer than this on beats, spreading the parts over the source (jump cuts). `hold` (v0.6): clip ids never split (held hero / ramp shots). `mix` (v0.6, with `maxCut`): re-order the pieces round-robin across their source media so the same shot doesn't play twice in a row (the beat-timed slots and held clips stay in place). `pace: "music"` (v0.7): `maxCut` is the cut length on drops and the split length follows the music section at each point (intro ×2, build ×1.4, high ×1.25, break ×1.8, outro ×2; pieces are split evenly on the nearest beats; `minCut` defaults to 0.75 × maxCut when maxCut < 0.55). `onDrop` (v0.7): a clip id that is held whole and placed so it starts exactly on the first drop (the pieces before it are stretched or shortened to end there, later cuts are re-snapped to beats). `peaks` (v0.7, default on when the clips have AI notes): after the cuts, every non-held piece gets a new in-point where its media peaks — the analyzed best moments (strongest first), the in-points you gave with `arrangeClips`, and a measured motion curve (≈26 small samples per clip, cached) — with static stretches avoided and pieces of one media never overlapping in the source. Returns `{beats, cuts, clipIds, dur, drop?, trimmed?}`. |
| `detectScenes` | `clipId`, `threshold?` (0–1, default 0.3), `minLen?` (default 0.6 s), `split?` (default true) | Splits a video at shot changes (luma + histogram difference, refined to the frame). Returns `{cuts, clipIds}`. |
| `removeSilence` | `clipId`, `threshold?` (dBFS, default −40), `minSilence?` (0.4 s), `pad?` (0.08 s) | Cuts quiet parts out of a clip with speech and closes the gaps (later clips on the track move up). Returns `{removed, clipIds}`. |
| `autoReframe` | `clipId*`, `aspect?` (default `9:16`), `mode?` (`track` / `center`), `smooth?`, `setAspect?` | Cover-fits clips and keyframes the crop centre (`x`) to follow motion and brightness. The keys are normal keyframes you can edit; the clip panel also has a keyframable **Crop centre** slider. |
| `beatPulse` | `clipId*`, `amount?` | Zoom pulse on every beat marker (marks beats from the music first if there are none). |
| `setMotionBlur` | `clipId*`, `amount` (0 = off) | Blur along keyframed motion over a 1/30 s shutter, plus frame blending on fast speed (>1.6×) and ramps. |
| `setDucking` | `on`, `amount?` (music level while ducked, default 0.3), `attack?`, `release?` | Lowers music while video clips (or audio clips with role `voice`) have sound. Music = audio clips whose `role` isn't `voice` or `sfx`. |
| `applyTemplate` | `id` (`car-reel-phonk`, `cinematic-16x9`), `bpm?`, `slots?`, `title?` | Builds beat-timed empty slots with transitions, a title intro, beat markers and a look. Uses your music's beats when music is on the timeline. |
| `fillSlots` | `slotIds?`, `mediaIds?` | Fills empty slots with media (default: all project videos and images, cycling, each use starting later in the clip). |

### On-device AI (v0.5)

These run models in the browser with Transformers.js (see [On-device AI](#on-device-ai) below). The first call downloads the model; later calls load it from the browser cache. Only one on-device job runs at a time; a second call while one runs is rejected with `On-device AI is busy …`.

| Action | Arguments | What it does |
|---|---|---|
| `autoCaptions` | `clipId` (default: selected clip) or `all: true` (whole timeline), `model?` (`tiny`, `base` default, `small`), `language?` (`auto` default, `en`, `fa`), `wordsPerCaption?` (1–20, default 4), `maxDur?` (s per caption, default 3.2), `replace?` (default true) | Transcribes with Whisper and adds caption clips (Captions track, current caption style) in one undo step. Returns `{count, clipIds, text, language, timestamps: 'word' \| 'chunk'}`. |
| `transcribe` | `clipId` or `all`, `model?`, `language?`, `music?` (with `all`: include music clips, default false) | No edit, not undoable. Returns `{words: [{w, t0, t1}], text, source, start, end, model, language, timestamps, device}` — times are timeline seconds. |
| `addCaptions` | `captions: [{start, end, text}]`, `replace?` (default true: remove caption clips overlapping the new range) | Adds caption clips with the current caption style (the selected caption, else the first existing one, else the default). |
| `exportSRT` | `download?` (default true) | Returns `{count, srt}` and downloads `<project>.srt`. Not undoable, not offered to the AI. |
| `removeBackground` | `clipId*`, `mode?` (`remove`, `blur`, `color`), `color?` (#rrggbb), `feather?` (0–1), `blur?` (0–1), `model?` (`modnet` people, `ormbg` any subject), `fps?` (1–30, default 10), `res?` (128–1024 px long side, default 384), `on?` (false = turn off) | Computes the missing mask frames for the clip's source range, then turns the mask on (one undo step). Returns `{count, frames}`. |

Whisper turns the audio into 16 kHz mono first: for one clip, its source range (speed is mapped back to timeline time; speed ramps and reversed clips are refused); for `all`, the timeline mix of video sound and Voice clips (music too with `music: true`). Audio longer than 28 s is split at the quietest moment, and silent pieces are skipped.

Background masks are cached in memory per media item, model, fps and size (split clips share them). Drawing uses the nearest cached frame within one second; without one, the frame is drawn unmasked. `export` computes any missing masks before recording. Settings live in the clip field `bgr` and can be changed with `setProps`, e.g. `{"bgr.mode":"blur","bgr.feather":0.4}`.

### Navigation and output (not undoable)

| Action | Arguments |
|---|---|
| `select` | `clipId` or `null` |
| `seek` | `time` |
| `export` | `preset?` (`reel, yt, sq, feed`), `format?` (`mp4`/`webm`), `short?`, `fps?`, `quality?`, `name?` — renders in real time and downloads; not available to the AI. |

Run `NDS.api.listActions()` for the full value lists (all 90 cut transitions, 24 effects, every filter and grade, 17 text templates).

## Timeline JSON

`getTimeline()` returns, and `applyPlan(timeline)` accepts, this structure (`schema: "nds.timeline"`, `version: 1`):

```jsonc
{
  "schema": "nds.timeline", "version": 1,
  "name": "Night Drive demo", "aspect": "9:16", "bg": "#000000",
  "duration": 12.4,                       // read-only, seconds
  "duck": { "on": true, "amount": 0.3, "attack": 0.15, "release": 0.45 },
  "media": [                              // read-only: what can be referenced by mediaId
    { "id": "m1", "name": "c1.mp4", "type": "video", "dur": 8.01, "w": 1080, "h": 1920 }
  ],
  "tracks": [                             // top to bottom; video tracks higher up draw on top
    { "id": "t1", "type": "text",  "name": "Text 1",  "muted": false, "hidden": false },
    { "id": "t2", "type": "video", "name": "Video 1", "muted": false, "hidden": false },
    { "id": "t3", "type": "audio", "name": "Audio 1", "muted": false, "hidden": false }
  ],
  "markers": [ { "t": 0.43, "beat": true }, { "t": 3.1 } ],
  "clips": [
    { "id": "c1", "type": "video", "trackId": "t2", "mediaId": "m1", "start": 0, "dur": 2.1,
      "in": 1.5, "speed": 1, "fit": "cover", "grade": "nightcity", "fx": { "vignette": 0.5 } },
    { "id": "c2", "type": "video", "trackId": "t2", "mediaId": "m1", "start": 2.1, "dur": 1.4,
      "xt": { "type": "gl:WhipPan", "dur": 0.4 }, "ramp": "hero",
      "kf": { "scale": [ { "t": 0, "v": 1, "e": "inout" }, { "t": 1.4, "v": 1.3, "e": "bezier", "bz": [0.34,1.56,0.64,1] } ] } },
    { "id": "c3", "type": "text", "trackId": "t1", "mediaId": null, "start": 0, "dur": 2.4,
      "text": "NIGHT DRIVE", "font": "Bebas Neue", "size": 200, "anim": "glitchIn" },
    { "id": "c4", "type": "audio", "trackId": "t3", "mediaId": "m2", "start": 0, "dur": 12.4, "fadeOut": 0.6 }
  ],
  "hits": [ { "t": 9.37, "fx": "flash", "amount": 0.7, "dur": 0.35 } ]   // v0.7, only present when there are hits
}
```

### Clip fields

Every clip has `id`, `type` (`video | image | text | audio`), `trackId`, `mediaId` (null for text and empty slots), `start` and `dur` (seconds, timeline). All other fields are optional in the compact form and default to:

| Group | Fields (default) |
|---|---|
| Source | `in` (0) source in-point s · `speed` (1) · `reverse` (false) · `ramp` (`none`) |
| Transform | `x`, `y` (0; fraction of frame width/height from centre) · `scale` (1) · `rot` (0°) · `opacity` (1) · `flipH`, `flipV` · `fit` (`contain`/`cover`/`blurfill`/`stretch`) · `cropL/R/T/B` (0–0.45) · `blend` (`normal`) |
| Look | `filter` (`none`) · `filterAmt` (1) · `grade` (`none`) · `gradeAmt` (1) · `bright`, `contrast`, `sat`, `exposure`, `blur` (0) · `fx` {effect: amount 0–1, only non-zero listed} · `mblur` (0) |
| Motion | `kf` {prop: [{`t` clip-local s, `v`, `e` ease, `bz?` bezier]}} for `x, y, scale, rot, opacity` |
| Transitions | `xt` {`type`, `dur`} cut from the previous clip · `tIn` / `tOut` {`type`, `dur`} in/out animation |
| Audio | `volume` (1) · `fadeIn`, `fadeOut` (0) · `muted` · `role` (`''` auto, `music`, `voice`, `sfx`) |
| Mask / key | `mask` {`type`, `x`, `y`, `w`, `h`, `rot`, `feather`, `invert`} · `chroma` {`on`, `color`, `sim`, `smooth`, `spill`} · `bgr` {`on` (false), `mode` (`remove`/`blur`/`color`), `color`, `feather` (.25), `blur` (.6), `model` (`modnet`/`ormbg`), `fps` (10), `res` (384)} AI background removal |
| Text | `text`, `font`, `size` (px at 1080p), `color`, `bold`, `italic`, `align`, `spacing`, `lineH`, `stroke`, `strokeColor`, `shadow`, `shadowColor`, `shadowX`, `shadowY`, `glow`, `glowColor`, `bg`, `bgColor`, `bgOpacity`, `anim`, `animOut`, `animDur`, `sub` (caption) |
| Template | `slot` (true for an empty slot), `slotN`, `reframe` ({aspect, mode} after auto reframe) |

When a timeline is applied, missing fields get their defaults, ids are kept, tracks and media references are validated (`Clip c9 uses unknown media …`), and the whole replacement is one undo step. `getTimeline()` → `applyPlan(timeline)` is lossless.

## AI assistant

The **AI** tab (sparkle icon, or the **AI** button in the top bar) is a thin client for any OpenAI-compatible `/chat/completions` endpoint, or Google Gemini's native `generateContent` API (since v0.6, when the base URL is `https://generativelanguage.googleapis.com/v1beta`; the key goes in the `x-goog-api-key` header):

1. Under **Provider settings** pick a **Provider** preset or enter a base URL (default `https://api.openai.com/v1`), a model (default `gpt-4o-mini`) and an API key. Without a key the tab shows a "Connect an AI provider" hint and the Ask button is disabled.

   | Preset | Base URL | Model | Key |
   |---|---|---|---|
   | Google Gemini (native) | `https://generativelanguage.googleapis.com/v1beta` | `gemini-3-flash-preview` | free, [aistudio.google.com/apikey](https://aistudio.google.com/apikey) |
   | Groq | `https://api.groq.com/openai/v1` | `openai/gpt-oss-120b` | free, [console.groq.com/keys](https://console.groq.com/keys) |
   | OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` | paid |
   | OpenRouter | `https://openrouter.ai/api/v1` | `openai/gpt-4o-mini` | |
   | Ollama / LM Studio | `http://localhost:11434/v1` / `http://localhost:1234/v1` | local | none |

   The pre-v0.6 Gemini URL `…/v1beta/openai` still works as an OpenAI-compatible endpoint. Free Gemini (AI Studio) and Groq keys work. If a Gemini model answers "high demand" (503), the editor retries three times; try another flash model if it persists.
2. Pick a **Style** (Car / phonk — default, Cinematic, Vlog, Sport, or none) and type an instruction. The editor sends the system prompt (editing rules for short-form reels, the action list from `listActions({ai:true})` with argument schemas, the reel recipe, the style guidance and two compact examples; “return only JSON”), and a user message containing `{instruction, playhead, selectedClipId, timeline, music, clipNotes?}` where `timeline` is `getTimeline()`, `music` is `{clipId, start, end, beats:[…], drops:[…], firstDrop, sections:[{type, start, end, energy, cut:[min,max]}], energy:{step:0.5, from, values:[0-1…]}}` (timeline seconds, or null without music; see Music understanding below) and `clipNotes` are the cached vision notes (below). Media files are never sent; with vision on, small frames are (below).
3. The model should answer `{"summary": "…", "actions": [{"action": "…", "args": {…}}]}` (JSON mode is on by default; if the provider rejects `response_format` or fails JSON validation, the request is retried without it). Replies are parsed tolerantly: markdown fences, `<think>` blocks, prose around the JSON, trailing commas, nested `plan`/`edits` arrays, near-miss action names (`addTransition` → `setTransition`, shown as "from …"), flattened or snake_case args, `clipId: "all"`, and (v0.7) a media id given where a clip id is expected (mapped to that media's clip; a repeated media in `arrangeClips` becomes another moment). A reply with no usable JSON gets one repair request. 429/502/503 are retried up to three times (2, 5, 9 s, or `Retry-After` ≤ 20 s), except a 429 that says a daily quota is used up.
4. The proposed actions are listed with checkboxes. Unknown actions and `export` are flagged and can't be applied. Nothing changes until you press **Apply**.
5. Apply runs the checked actions with `applyPlan` (one undo step, all-or-nothing). If an action fails, nothing changes; that action is unchecked with its error and **Apply** again runs the rest. **Undo AI edit** (or Ctrl+Z) reverts it.
6. With **AI reviews its edit** on (v0.7, below), the AI then looks at frames of the applied edit and may replace it with a corrected plan; the whole AI edit stays one undo step.

### Music understanding (v0.7)

- **Energy curve:** RMS of the music's peak envelope every 0.5 s, normalised 0–1, computed over the whole music file (so it does not change when the clip is trimmed) and sent for the part on the timeline.
- **Sections:** the smoothed curve is split into calm / loud stretches (threshold halfway between the 15th and 90th percentile, stretches under 2 s merged) and labelled `intro` (calm, first), `build` (the rising end of a calm stretch before a loud one), `drop` (a loud stretch starting at a detected drop, or the first loud one; its start is snapped to the drop), `high` (other loud stretches), `break` and `outro`. Each has `energy` and a suggested `cut` range in seconds (drop 0.35–0.6 … intro 0.9–1.5).
- **firstDrop:** the start of the first `drop` section that follows calmer music (≥ 2 s in, snapped to a detected drop), else the first detected drop after 2 s — the song's first hit at 0.5 s is not counted as a drop.
- `NDS.ai.assistant.music()` returns the same object the model gets; `.sections()` the sections.

### Self-review: “AI reviews its edit” (v0.7)

- **When:** after **Apply**, if the option is on (default on; needs “Let AI see the clips” and a model that took images) — 1 round by default, 2 selectable. Off: nothing extra is sent.
- **Frames:** 8 frames rendered from the applied edit with the export engine (`NDS.frameAt`) at 216 px wide (216×384 for 9:16), JPEG 0.7: 0.2 s (hook), 0.9 s, just after the first drop and the other drops, the middle of ramped clips, the title, and right after cuts. Each frame is labelled `t=<s> (<why>) · clip <id> = media <id> "<name>" @ <source s> · ramp … · music <section> · text "…"`.
- **Request:** the same system prompt in REVIEW MODE (a checklist: hook, strongest shot on the first drop, no static / empty pieces, pace follows the music, transitions only at section changes, title, grade, duration and instruction) and a user message `{task:"review", instruction, plan, baseTimeline, result:{duration, pieces, texts, hits}, music, clipNotes}` followed by the frames. Reply: `{"ok": bool, "critique": "…", "changes": ["…"], "actions": [the complete corrected plan, ids from baseTimeline]}`.
- **Apply:** `ok: true` (or no actions) keeps the edit. Otherwise the applied AI edit is undone and the corrected plan applied (invalid actions are skipped); if the corrected plan fails, the previous version is re-applied and kept. With 2 rounds the second review looks at the corrected edit. If you edit the timeline while the review runs, the correction is skipped.
- **UI:** “AI reviewed its edit (8 frames, 1 round) and changed:” with the list of changes and the critique, or “no changes needed”; the action list shows the corrected plan. `NDS.ai.assistant.review()` → `{on, rounds, frames, last}`; `.reviewTimes(n)` → the frame times it would pick; event `ai-review`.

### Vision: “Let AI see the clips” (v0.6)

- **Default:** on for Gemini URLs and model names that look vision-capable (`gemini`, `gpt-4o`, `gpt-4.1`, `gpt-5`, `o3`/`o4`, `claude`, `llama-4`, `pixtral`, `…-vl`, `llava`…), off otherwise; the checkbox overrides it (saved with the provider settings).
- **Frames:** for each video / image used on the timeline (or all media when the timeline is empty): 5 frames at (i + 0.5)/5 of the duration (1 for photos), scaled to 384 px on the long side, JPEG quality 0.72, plus a measured picture-change score (0–100) between consecutive frames. At most 30 images per request (fewer frames per clip, minimum 2, then fewer clips). Each frame follows a text label `"<mediaId> @ <source seconds> s"`. Gemini: `{inline_data:{mime_type:"image/jpeg", data}}` parts; OpenAI-compatible: `{type:"image_url", image_url:{url:"data:image/jpeg;base64,…", detail:"low"}}` content parts.
- **Analysis pass** (“Analyze once, reuse notes”, default on): media without notes are sent once with an analysis prompt; the reply `{"clips":[{mediaId, shot, camera, subjectMotion, subject, action, tags[], energy 1-5, best:[{t, why}], hook}]}` is normalised (best `t` clamped to the clip, at most 3) and cached per media (`media.ai`, saved with the project and kept through undo). The edit request then carries only `clipNotes` — no images — so follow-up instructions are cheap. Off: the frames are attached to the edit request instead. If the analysis reply can't be parsed, the frames are sent with the edit request.
- **Fallback:** a 400/404/413/415/422 answer to a request with images marks the model as text-only for the session and the edit is sent without frames (“This model can’t see images: sent the timeline only”).
- **UI:** the result box says what was sent (“Looked at 25 frames of 5 clips”, “Used cached clip notes”…); **What the AI saw** lists the notes with **Re-analyze** and **Clear notes**.
- **Script access:** `NDS.ai.assistant.notes()`, `.analyze({force:true})`, `.clearNotes()`, `.visionOn()`, `.styles()`, `.systemPrompt()`, `.frames(mediaId, n)` (timestamps and sizes), `.limits` (`{frames, px, q, maxImages, reviewFrames, reviewPx}`).

**Key handling:** the key is stored only in this browser (`localStorage`, or `sessionStorage` when "Remember key on this device" is off), separately from the provider settings. It is never written to the project, the timeline JSON, project files, exports, the undo history or the console, and provider error messages are scrubbed of it. Remove key deletes it.

## On-device AI

The **AI** tab starts with **On-device AI (free, no key)**. It needs no account or key: [Transformers.js](https://github.com/huggingface/transformers.js) 3.8.1 is imported on first use from `https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.8.1/dist/transformers.min.js`, inside a Web Worker created from a blob (classic worker + dynamic `import()`, which also works when `index.html` is opened from disk). If workers are unavailable it runs on the main thread.

- **Device:** WebGPU when `navigator.gpu.requestAdapter()` returns an adapter, otherwise WASM (CPU). A WebGPU failure retries once on WASM. The Runtime panel can force WebGPU or WASM.
- **Cache:** Transformers.js stores the model files in the browser's Cache Storage (`transformers-cache`), so each model downloads once per browser.
- **Progress / cancel:** the section shows a progress bar (model loading, then parts or frames); **Cancel** (or `NDS.ai.cancel()`) rejects the running action with `Cancelled` and terminates the worker; the next call starts a new worker and reloads the model from the cache.

| Model key | Hugging Face id | Used for | Download (WASM / WebGPU) | Licence |
|---|---|---|---|---|
| `tiny` | `Xenova/whisper-tiny` (encoder fp32, decoder q8) | captions | ~64 MB / ~120 MB | Apache-2.0 (weights: OpenAI Whisper, MIT) |
| `base` | `Xenova/whisper-base` (q8) | captions (default) | ~77 MB / ~206 MB | Apache-2.0 (weights: OpenAI Whisper, MIT) |
| `small` | `Xenova/whisper-small` (q8) | captions | ~249 MB / ~586 MB | Apache-2.0 (weights: OpenAI Whisper, MIT) |
| `modnet` | `Xenova/modnet` (fp32) | background: people | ~26 MB | Apache-2.0 |
| `ormbg` | `onnx-community/ormbg-ONNX` (q8 / fp32) | background: any subject | ~44 MB / ~176 MB | Apache-2.0 |

`NDS.ai`:

| Member | |
|---|---|
| `status()` | `{busy, device, setting, worker, cache, last: {device, model, mode}, maskSets, maskFrames, progress: {label, p}}` |
| `device()` | Promise of `'webgpu'` or `'wasm'` |
| `cancel()` | Cancel the running job |
| `models` | `{asr, seg}` model table |
| `mock({asr, seg})` | Replace the models with functions (used by `tools/test7.py`): `asr({audio: Float32Array 16 kHz, opts: {words, language}})` → `{text, chunks: [{text, timestamp: [s, e]}], words}`; `seg({w, h, data})` → `Uint8Array(w*h)` alpha |
| `clearMasks()` | Drop all cached background masks |
| `groupWords(words, {wordsPerCaption, maxDur})` | The caption grouping used by `autoCaptions` |

## Plugins

```js
const off = NDS.registerPlugin({
  id: 'captions',                          // letters, digits, - or _
  name: 'Auto captions',
  description: 'Transcribe speech and add captions',
  icon: 'sub',                             // optional, an editor icon name
  panel(el, api) {                         // optional: UI inside the AI tab under “Tools & plugins”
    const b = document.createElement('button');
    b.textContent = 'Transcribe selected clip';
    b.onclick = () => api.run('captions.transcribe', { clipId: api.getState().selected });
    el.append(b);
  },
  actions: {
    transcribe: {
      description: 'Transcribe a clip and add captions',
      args: { clipId: 'string' },
      async prep(args) {                   // optional: slow / async work (network, models) before the edit
        return await myWhisper(args.clipId);   // -> [{start, end, text}]
      },
      run(args, segments, api) {           // must be synchronous: change the project here
        for (const s of segments) addCaption(s.start, s.end, s.text);
        return { message: segments.length + ' captions' };
      },
      undo: true,                          // default; false = not recorded as an undo step
      ai: true                             // default; false = hidden from the AI assistant
    }
  }
});
off(); // or NDS.unregisterPlugin('captions')
```

Plugin actions are namespaced (`captions.transcribe`), appear in `listActions()`, can be called as `NDS.api['captions.transcribe'](args)`, are offered to the AI assistant, and are undoable like built-in actions. See [ROADMAP.md](ROADMAP.md) for the AI tools planned on top of this hook. The built-in on-device tools (v0.5) are regular actions, not plugins, but follow the same `prep` / `run` pattern.
