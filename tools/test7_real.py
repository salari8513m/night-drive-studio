"""v0.5.0 REAL on-device AI tests: downloads Transformers.js from jsDelivr and models from huggingface.co and runs them in
headless Chromium (WASM backend; WebGPU when the browser has an adapter).  Parts (run separately, each fits in ~2 min):
  python3 tools/test7_real.py asr      Whisper base, English speech -> word-timed captions (worker, progress, cache)
  python3 tools/test7_real.py fa       Whisper base, Persian speech, language fa -> Persian (Arabic-script) captions
  python3 tools/test7_real.py tiny     Whisper tiny, English, auto language
  python3 tools/test7_real.py cancel   cancel a real transcription mid-run, then run again
  python3 tools/test7_real.py seg      MODNet background removal on a portrait video (colour mode) in frameAt
  python3 tools/test7_real.py ormbg ORMBG (any subject) on the portrait photo (44 MB q8 on WASM)
Uses a persistent browser profile (/tmp/nds_pw_profile) so models are cached between parts, and the sandbox HTTPS proxy
from $HTTPS_PROXY if set.  Media: tools/make_test_assets.sh.  Editor path: env NDS_ED."""
import asyncio, base64, io, os, sys, time, urllib.parse
from playwright.async_api import async_playwright
from PIL import Image
ED = os.environ.get('NDS_ED', 'file:///workspace/work/editor/editor.html')
HERE = '/workspace/work/editor'
PROFILE = os.environ.get('NDS_PROFILE', '/tmp/nds_pw_profile')
def img_of(d): return Image.open(io.BytesIO(base64.b64decode(d.split(',')[1]))).convert('RGB')
def launch_kw():
    kw = {'args': ['--no-sandbox', '--autoplay-policy=no-user-gesture-required'], 'ignore_https_errors': True, 'viewport': {'width': 1440, 'height': 900}}
    v = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
    if v:
        u = urllib.parse.urlparse(v if '://' in v else 'http://' + v)
        pr = {'server': f'{u.scheme}://{u.hostname}:{u.port}'}
        if u.username: pr['username'] = urllib.parse.unquote(u.username)
        if u.password: pr['password'] = urllib.parse.unquote(u.password)
        kw['proxy'] = pr
    return kw

async def main(part):
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + name, extra)
    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(PROFILE, **launch_kw())
        pg = ctx.pages[0] if ctx.pages else await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(ED); await pg.wait_for_timeout(1200)
        await pg.evaluate("()=>{P.clips=P.clips.filter(c=>false);undoStack.length=0;changed()}")  # the persistent profile restores the autosaved project
        async def poll_labels(coro_js, limit=110):
            await pg.evaluate(f"()=>{{window.__r=null;window.__e=null;({coro_js}).then(r=>window.__r=r,e=>window.__e=e.message)}}")
            labels, t0 = set(), time.time()
            while time.time() - t0 < limit:
                await pg.wait_for_timeout(250)
                st = await pg.evaluate("()=>({p:NDS.ai.status().progress,r:window.__r,e:window.__e})")
                if st['p']: labels.add(st['p']['label'].split(' (')[0])
                if st['r'] is not None or st['e'] is not None: return st['r'], st['e'], labels, time.time() - t0
            return None, 'timeout', labels, time.time() - t0
        if part in ('asr', 'fa', 'tiny', 'cancel'):
            f = 'speech_fa.wav' if part == 'fa' else 'talk.webm'
            await pg.set_input_files('#fileIn', [f'{HERE}/{f}']); await pg.wait_for_timeout(2500)
            cid = await pg.evaluate(f"()=>P.clips.find(c=>c.mediaId&&media(c.mediaId).name==='{f}').id")
        if part in ('asr', 'fa', 'tiny'):
            model, lang = {'asr': ('base', 'en'), 'fa': ('base', 'fa'), 'tiny': ('tiny', 'auto')}[part]
            r, e, labels, dt = await poll_labels(f"NDS.api.autoCaptions({{clipId:'{cid}',model:'{model}',language:'{lang}',wordsPerCaption:4}})")
            st = await pg.evaluate("()=>NDS.ai.status()")
            caps = await pg.evaluate("()=>P.clips.filter(c=>c.sub).sort((a,b)=>a.start-b.start).map(c=>[+c.start.toFixed(2),+(c.start+c.dur).toFixed(2),c.text])")
            print('  result:', e or {k: r[k] for k in ('count', 'text', 'language', 'timestamps')}, f'{dt:.1f}s', st['last'], 'cache', st['cache'])
            print('  progress labels seen:', sorted(labels)); print('  captions:', caps)
            check(f'real Whisper {model} ({lang}) ran in a {st["last"] and st["last"]["mode"]} on {st["last"] and st["last"]["device"]}', not e and r and r['count'] > 0 and st['last']['mode'] == 'worker', e)
            if not e:
                txt = r['text'].lower()
                if part == 'fa':
                    check('Persian output is in Persian (Arabic) script', any('\u0600' <= ch <= '\u06ff' for ch in r['text']), r['text'])
                else:
                    check('English transcript recognisable ("caption" / "test" / "fast")', sum(w in txt for w in ('caption', 'test', 'fast', 'drive')) >= 2, r['text'])
                check('word timestamps (not the chunk fallback)', r['timestamps'] == 'word', r['timestamps'])
                if part == 'fa': check('captions end inside the clip', caps and caps[-1][1] <= await pg.evaluate(f"()=>clip('{cid}').start+clip('{cid}').dur") + .05, caps[-1:])
                else: check('captions start after the 0.5 s of silence and end inside the clip', caps and caps[0][0] >= .3 and caps[-1][1] <= 6.05, caps[:1])
                check('progress was reported', len(labels) > 0, sorted(labels))
                check('Transformers.js cache available (models cached by the browser)', st['cache'] is True, st['cache'])
        elif part == 'cancel':
            await pg.evaluate("()=>{const c=P.clips.find(c=>c.mediaId&&media(c.mediaId).name==='talk.webm');window.__cid=c.id}")
            await pg.evaluate("()=>{window.__r=null;window.__e=null;NDS.api.autoCaptions({clipId:window.__cid,model:'base',language:'en'}).then(r=>window.__r=r,e=>window.__e=e.message)}")
            for _ in range(200):
                await pg.wait_for_timeout(100)
                st = await pg.evaluate("()=>NDS.ai.status()")
                if st['progress'] and st['progress']['label'].startswith('Transcribing') and st['worker'] == 'worker': break
            t0 = time.time(); await pg.evaluate("()=>NDS.ai.cancel()")
            for _ in range(50):
                await pg.wait_for_timeout(100)
                if await pg.evaluate("()=>window.__e||window.__r"): break
            e = await pg.evaluate("()=>window.__e"); st = await pg.evaluate("()=>NDS.ai.status()")
            check('cancel stops a real transcription at once (worker terminated)', e == 'Cancelled' and st['busy'] is None and st['worker'] != 'worker' and time.time() - t0 < 3, (e, st['worker'], round(time.time() - t0, 2)))
            check('nothing was added', await pg.evaluate("()=>P.clips.filter(c=>c.sub).length") == 0)
            r, e, labels, dt = await poll_labels("NDS.api.autoCaptions({clipId:window.__cid,model:'base',language:'en'})")
            check('runs again after cancel (new worker, model from cache)', not e and r['count'] > 0, (e, f'{dt:.1f}s'))
        elif part in ('seg', 'ormbg'):
            f = 'portrait.webm' if part == 'seg' else 'portrait.png'
            await pg.set_input_files('#fileIn', [f'{HERE}/{f}']); await pg.wait_for_timeout(2500)
            await pg.evaluate("()=>{P.aspect='16:9';changed()}")
            cid = await pg.evaluate(f"()=>P.clips.find(c=>c.mediaId&&media(c.mediaId).name==='{f}').id")
            W, H = await pg.evaluate("()=>NDS.dims(360)")
            base = img_of(await pg.evaluate(f"()=>NDS.frameAt(0.5,{W},{H},.9)"))
            r, e, labels, dt = await poll_labels(f"NDS.api.removeBackground({{clipId:'{cid}',model:'{'modnet' if part == 'seg' else 'ormbg'}',mode:'color',color:'#ff0000',fps:2,res:384}})")
            st = await pg.evaluate("()=>NDS.ai.status()")
            print('  result:', e or r, f'{dt:.1f}s', st['last'], sorted(labels))
            check(f'real {part} model ran in the worker', not e and r and r['frames'] >= (4 if part == 'seg' else 1) and st['last']['mode'] == 'worker', e)
            if not e:
                im = img_of(await pg.evaluate(f"()=>NDS.frameAt(0.5,{W},{H},.9)"))
                im.save('/tmp/nds_seg_real.png'); base.save('/tmp/nds_seg_base.png')
                # the video is pillar-boxed inside 16:9: find its horizontal extent from the base frame
                cols = [x for x in range(W) if max(base.getpixel((x, H // 2))) > 12]
                x0, x1 = cols[0], cols[-1]; w = x1 - x0
                red = lambda c: c[0] > 170 and c[1] < 90 and c[2] < 90
                corners = [im.getpixel((x0 + int(w * fx), int(H * fy))) for fx, fy in ((.05, .06), (.95, .06), (.05, .5), (.95, .5))]
                pt = (x0 + int(w * .44), int(H * .30)); centre = im.getpixel(pt)  # her face (mask) in the sample photo
                check('background (frame edges) replaced by the colour', sum(red(c) for c in corners) >= 3, corners)
                check('the person is kept', not red(centre) and sum(abs(a - b) for a, b in zip(centre, base.getpixel(pt))) < 12, (centre, base.getpixel(pt)))
        check('no page errors', not errs, errs[:3])
        await ctx.close()
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    raise SystemExit(0 if asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else 'asr')) else 1)
