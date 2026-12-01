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

Other globals on `window.NDS`: `version` (`"0.4.0"`), `registerPlugin()`, `unregisterPlugin()`, `plugins()`, `on(event, fn)` (events: `action`, `change`, `plugins`; returns an unsubscribe function), and the headless-render helpers `frameAt(t, W, H, quality)`, `mixWav(duration)`, `dims(short)`, `duration()` used by `tools/render_reel.py`.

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
| `setTransition` | `clipId` or `all:true` (+`trackId?`), `type`, `dur?`, `kind`: `cut` (default, from the previous clip), `in`, `out` | `{count}` |
| `addText` | `text?`, `start?`, `dur?`, `template?`, `props?` (any text property) | `{clipId}` |
| `setGrade` | `clipId*`, `filter?`, `filterAmount?`, `grade?`, `amount?`, `bright?`, `contrast?`, `sat?`, `exposure?` | `{count}` |
| `setProps` | `clipId`, `props`: `{path: value}` e.g. `{"scale":1.2,"mask.type":"ellipse","volume":0.5}` | `{notes}` |
| `setKeyframe` | `clipId`, `prop` (`x, y, scale, rot, opacity`), `time` (clip-local s), `value`, `ease?` | |
| `clearKeyframes` | `clipId`, `prop?` | |
| `addMarker` | `time`, `beat?` | |
| `setProject` | `name?`, `aspect?` (`16:9, 9:16, 1:1, 4:5, 4:3, 21:9`), `bg?` (`#rrggbb`) | |

`setProps` checks every path against the clip defaults: unknown paths, wrong value types and invalid enum values (filter, grade, ramp, blend, fit, font, anim, role, `mask.type`, `tIn.type`…) are rejected. It cannot change identity or timing fields (`id, type, trackId, mediaId, start, dur, in, speed, kf, fx`); use the dedicated actions. Setting `x, y, scale, rot` or `opacity` clears that property's keyframes.

### Smart tools and one-click edits

| Action | Arguments | What it does |
|---|---|---|
| `autoBeatEdit` | `trackId?`, `sens?`, `minCut?` | Finds beats in the music; one clip is split on the beats, several clips get their cuts snapped to beats. Also re-times template slots. |
| `detectScenes` | `clipId`, `threshold?` (0–1, default 0.3), `minLen?` (default 0.6 s), `split?` (default true) | Splits a video at shot changes (luma + histogram difference, refined to the frame). Returns `{cuts, clipIds}`. |
| `removeSilence` | `clipId`, `threshold?` (dBFS, default −40), `minSilence?` (0.4 s), `pad?` (0.08 s) | Cuts quiet parts out of a clip with speech and closes the gaps (later clips on the track move up). Returns `{removed, clipIds}`. |
| `autoReframe` | `clipId*`, `aspect?` (default `9:16`), `mode?` (`track` / `center`), `smooth?`, `setAspect?` | Cover-fits clips and keyframes the crop centre (`x`) to follow motion and brightness. The keys are normal keyframes you can edit; the clip panel also has a keyframable **Crop centre** slider. |
| `beatPulse` | `clipId*`, `amount?` | Zoom pulse on every beat marker (marks beats from the music first if there are none). |
| `setMotionBlur` | `clipId*`, `amount` (0 = off) | Blur along keyframed motion over a 1/30 s shutter, plus frame blending on fast speed (>1.6×) and ramps. |
| `setDucking` | `on`, `amount?` (music level while ducked, default 0.3), `attack?`, `release?` | Lowers music while video clips (or audio clips with role `voice`) have sound. Music = audio clips whose `role` isn't `voice` or `sfx`. |
| `applyTemplate` | `id` (`car-reel-phonk`, `cinematic-16x9`), `bpm?`, `slots?`, `title?` | Builds beat-timed empty slots with transitions, a title intro, beat markers and a look. Uses your music's beats when music is on the timeline. |
| `fillSlots` | `slotIds?`, `mediaIds?` | Fills empty slots with media (default: all project videos and images, cycling, each use starting later in the clip). |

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
  ]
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
| Mask / key | `mask` {`type`, `x`, `y`, `w`, `h`, `rot`, `feather`, `invert`} · `chroma` {`on`, `color`, `sim`, `smooth`, `spill`} |
| Text | `text`, `font`, `size` (px at 1080p), `color`, `bold`, `italic`, `align`, `spacing`, `lineH`, `stroke`, `strokeColor`, `shadow`, `shadowColor`, `shadowX`, `shadowY`, `glow`, `glowColor`, `bg`, `bgColor`, `bgOpacity`, `anim`, `animOut`, `animDur`, `sub` (caption) |
| Template | `slot` (true for an empty slot), `slotN`, `reframe` ({aspect, mode} after auto reframe) |

When a timeline is applied, missing fields get their defaults, ids are kept, tracks and media references are validated (`Clip c9 uses unknown media …`), and the whole replacement is one undo step. `getTimeline()` → `applyPlan(timeline)` is lossless.

## AI assistant

The **AI** tab (sparkle icon, or the **AI** button in the top bar) is a thin client for any OpenAI-compatible `/chat/completions` endpoint:

1. Under **Provider settings** enter a base URL (default `https://api.openai.com/v1`), a model (default `gpt-4o-mini`) and an API key. Without a key the tab shows a "Connect an AI provider" hint and the Ask button is disabled.
2. Type an instruction. The editor sends the system prompt (the action list from `listActions({ai:true})` plus rules), and a user message containing `{instruction, playhead, selectedClipId, timeline}` where `timeline` is `getTimeline()`. Media files are never sent.
3. The model must answer `{"summary": "…", "actions": [{"action": "…", "args": {…}}]}` (JSON mode is on by default; turn it off for providers that reject `response_format`).
4. The proposed actions are listed with checkboxes. Unknown actions and `export` are flagged and can't be applied. Nothing changes until you press **Apply**.
5. Apply runs the checked actions with `applyPlan` (one undo step, all-or-nothing). **Undo AI edit** (or Ctrl+Z) reverts it.

**Key handling:** the key is stored only in this browser (`localStorage`, or `sessionStorage` when "Remember key on this device" is off), separately from the provider settings. It is never written to the project, the timeline JSON, project files, exports, the undo history or the console, and provider error messages are scrubbed of it. Remove key deletes it.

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

Plugin actions are namespaced (`captions.transcribe`), appear in `listActions()`, can be called as `NDS.api['captions.transcribe'](args)`, are offered to the AI assistant, and are undoable like built-in actions. See [ROADMAP.md](ROADMAP.md) for the AI tools planned on top of this hook.
