"""v0.5.0 tests (no network needed): on-device AI with MOCKED Transformers.js pipelines.
UI section in the AI tab, actions registered (and offered to the AI assistant), auto captions (preview -> confirm -> one undo
step, words-per-caption, speed mapping, caption style reuse, Persian / RTL, whole timeline, SRT export), cancel + busy,
AI background removal (remove / blur / colour in frameAt and in a real export, undo, mask cache), chroma key still works.
Real model runs are in tools/test7_real.py.  Media: tools/make_test_assets.sh.  Editor path: env NDS_ED."""
import asyncio, base64, io, os, subprocess, tempfile
from playwright.async_api import async_playwright
from PIL import Image, ImageStat
ED = os.environ.get('NDS_ED', 'file:///workspace/work/editor/editor.html')
HERE = '/workspace/work/editor'
def img_of(d): return Image.open(io.BytesIO(base64.b64decode(d.split(',')[1]))).convert('RGB')
def px(im, fx, fy): return im.getpixel((int(im.width * fx), int(im.height * fy)))
def is_red(c): return c[0] > 180 and c[1] < 70 and c[2] < 70
def region_mean(im, box): return ImageStat.Stat(im.crop(box)).mean

MOCK = """()=>{
 const EN=['night','drive','studio','makes','car','edits','fast.','this','is','a','caption','test.'];
 const FA=['سلام.','این','یک','آزمایش','زیرنویس','است.','ماشین','در','شب'];
 window.__asrCalls=[];window.__segCalls=0;
 NDS.ai.mock({
  asr: async (p)=>{window.__asrCalls.push({len:p.audio.length,lang:p.opts.language,words:p.opts.words});const W=p.opts.language==='fa'?FA:EN;const n=Math.min(W.length,Math.floor(p.audio.length/16000/0.4));
    if(window.__asrDelay)await new Promise(r=>setTimeout(r,window.__asrDelay));
    const chunks=W.slice(0,n).map((w,i)=>({text:' '+w,timestamp:[+(0.2+i*0.4).toFixed(2),+(0.2+i*0.4+0.32).toFixed(2)]}));return{text:chunks.map(c=>c.text).join(''),chunks,words:true}},
  seg: async (p)=>{window.__segCalls++;const a=new Uint8Array(p.w*p.h);for(let y=0;y<p.h;y++)for(let x=0;x<p.w;x++)a[y*p.w+x]=x<p.w/2?255:0;return a}
 })}"""

async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + name, extra)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900}, accept_downloads=True)
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(ED); await pg.wait_for_timeout(1200)
        # ---- API surface ----
        info = await pg.evaluate("()=>({v:NDS.version,ai:typeof NDS.ai,acts:NDS.api.listActions().map(a=>a.name),aiacts:NDS.api.listActions({ai:true}).map(a=>a.name),m:[typeof NDS.api.autoCaptions,typeof NDS.api.removeBackground,typeof NDS.api.transcribe],sp:aiSystemPrompt()})")
        need = ['transcribe', 'addCaptions', 'autoCaptions', 'exportSRT', 'removeBackground']
        check('NDS.version >= 0.5.0 + NDS.ai', tuple(map(int, info['v'].split('.'))) >= (0, 5, 0) and info['ai'] == 'object', info['v'])
        check('on-device AI actions registered', all(a in info['acts'] for a in need) and all(x == 'function' for x in info['m']), [a for a in need if a not in info['acts']])
        check('assistant may use autoCaptions / removeBackground / addCaptions, not transcribe / exportSRT',
              all(a in info['aiacts'] for a in ['autoCaptions', 'removeBackground', 'addCaptions']) and 'transcribe' not in info['aiacts'] and 'exportSRT' not in info['aiacts'] and 'autoCaptions(' in info['sp'])
        st = await pg.evaluate("()=>NDS.ai.status()")
        check('status reports runtime (worker not started yet)', st['busy'] is None and 'worker' in st['worker'], st)
        dev = await pg.evaluate("()=>NDS.ai.device()")
        check('device detection: WebGPU if an adapter exists, else WASM', dev in ('webgpu', 'wasm'), dev)
        # ---- AI tab section ----
        await pg.evaluate("()=>{tab='ai';renderLeft()}"); await pg.wait_for_timeout(200)
        ui = await pg.evaluate("""()=>{const box=document.querySelector('#odaBox'),prov=document.querySelector('#aiUrl');return{box:!!box,
          title:box&&box.querySelector('h4').textContent,above:!!(box&&prov&&(box.compareDocumentPosition(prov)&Node.DOCUMENT_POSITION_FOLLOWING)),
          btns:['#odaTranscribe','#odaBgRun','#odaCapModel','#odaCapLang','#odaBgModel','#odaBgMode','#odaDevSel','#odaWorker'].filter(s=>!document.querySelector(s)),
          dev:document.querySelector('#odaDev').textContent,first:document.querySelector('#left .pb, #left')&&box&&box.getBoundingClientRect().top<prov.getBoundingClientRect().top}}""")
        check('AI tab has "On-device AI (free, no key)" above the provider settings', ui['box'] and 'On-device AI (free, no key)' in ui['title'] and ui['above'] and ui['first'], ui)
        check('section controls present (transcribe, bg, model, language, device, worker)', not ui['btns'], ui['btns'])
        check('device badge shown', ui['dev'] in ('WebGPU', 'WASM'), ui['dev'])
        await pg.screenshot(path=f'{tempfile.gettempdir()}/nds_v5_aitab.png')
        await pg.evaluate(MOCK)
        # ---- captions via the UI: transcribe -> preview -> confirm ----
        await pg.set_input_files('#fileIn', [f'{HERE}/talk.webm']); await pg.wait_for_timeout(2500)
        vid = await pg.evaluate("()=>P.clips.find(c=>c.type==='video').id")
        await pg.evaluate(f"()=>{{sel='{vid}';tab='ai';renderAll();renderLeft()}}")
        await pg.select_option('#odaCapSrc', 'clip'); await pg.select_option('#odaCapLang', 'en')
        await pg.fill('#odaWpc', '4'); await pg.dispatch_event('#odaWpc', 'change')
        depth0 = await pg.evaluate("()=>undoStack.length")
        await pg.click('#odaTranscribe')
        await pg.wait_for_selector('#odaCapPreview', timeout=10000)
        prev = await pg.evaluate("()=>({t:document.querySelector('#odaCapPreview').textContent,n:ODA.preview.caps.length,subs:P.clips.filter(c=>c.sub).length,depth:undoStack.length})")
        check('Transcribe shows a preview and changes nothing yet', prev['n'] == 4 and 'Will add 4 captions' in prev['t'] and prev['subs'] == 0 and prev['depth'] == depth0, prev)
        await pg.fill('#odaWpc', '2'); await pg.dispatch_event('#odaWpc', 'change'); await pg.wait_for_timeout(150)
        n2 = await pg.evaluate("()=>ODA.preview.caps.length")
        check('words-per-caption regroups the preview (2 words -> more captions)', n2 == 7, n2)
        await pg.click('#odaCapApply'); await pg.wait_for_timeout(300)
        caps = await pg.evaluate("()=>P.clips.filter(c=>c.sub).sort((a,b)=>a.start-b.start).map(c=>({s:c.start,e:c.start+c.dur,t:c.text,tr:track(c.trackId).name}))")
        check('Apply adds the previewed captions on the Captions track', len(caps) == 7 and all(c['tr'] == 'Captions' for c in caps) and caps[0]['t'] == 'night drive', caps[:2])
        check('captions do not overlap and follow the speech timing', all(caps[i]['e'] <= caps[i + 1]['s'] + 1e-6 for i in range(6)) and abs(caps[0]['s'] - 0.2) < 1e-3, [(round(c['s'], 2), round(c['e'], 2)) for c in caps])
        await pg.evaluate("()=>undo()")
        check('adding captions is one undo step', await pg.evaluate("()=>P.clips.filter(c=>c.sub).length") == 0)
        # ---- API: autoCaptions with speed mapping + style reuse ----
        await pg.evaluate(f"()=>NDS.api.setSpeed({{clipId:'{vid}',speed:2}})")
        r = await pg.evaluate(f"()=>NDS.api.autoCaptions({{clipId:'{vid}',language:'en',wordsPerCaption:3}})")
        cs = await pg.evaluate("()=>P.clips.filter(c=>c.sub).sort((a,b)=>a.start-b.start).map(c=>[c.start,c.start+c.dur,c.text])")
        check('autoCaptions maps source time through clip speed (2x -> half the times)', r['count'] == 5 and abs(cs[0][0] - 0.1) < 1e-3 and cs[-1][1] <= 3.0 + 1e-6, (r['count'], cs[:2]))
        check('audio sent to Whisper is 16 kHz mono of the clip (6 s)', await pg.evaluate("()=>{const c=__asrCalls[__asrCalls.length-1];return Math.abs(c.len-96000)<200&&c.words===true&&c.lang==='en'}"))
        await pg.evaluate("()=>{const c=P.clips.find(c=>c.sub);c.color='#ff0000';c.size=70}")
        await pg.evaluate(f"()=>NDS.api.autoCaptions({{clipId:'{vid}',language:'en',wordsPerCaption:3}})")
        sty = await pg.evaluate("()=>P.clips.filter(c=>c.sub).map(c=>[c.color,c.size])")
        check('new captions reuse the existing caption style and replace the old ones', len(sty) == 5 and all(s == ['#ff0000', 70] for s in sty), sty)
        await pg.evaluate("()=>{undo();undo();undo()}")
        # ---- Persian ----
        r = await pg.evaluate(f"()=>NDS.api.autoCaptions({{clipId:'{vid}',language:'fa',wordsPerCaption:3}})")
        fa = await pg.evaluate("()=>P.clips.filter(c=>c.sub).sort((a,b)=>a.start-b.start).map(c=>c.text)")
        check('Persian captions (language fa) split at sentence ends', fa[:2] == ['سلام.', 'این یک آزمایش'] and r['language'] == 'fa', fa)
        W, H = await pg.evaluate("()=>NDS.dims(360)")
        t_cap = await pg.evaluate("()=>{const c=P.clips.filter(c=>c.sub).sort((a,b)=>a.start-b.start)[1];return c.start+c.dur/2}")
        with_cap = img_of(await pg.evaluate(f"()=>NDS.frameAt({t_cap},{W},{H},.9)"))
        await pg.evaluate("()=>{for(const c of P.clips)if(c.sub)c.opacity=0}")
        no_cap = img_of(await pg.evaluate(f"()=>NDS.frameAt({t_cap},{W},{H},.9)"))
        await pg.evaluate("()=>{for(const c of P.clips)if(c.sub)c.opacity=1}")
        from PIL import ImageChops
        cdiff = sum(ImageStat.Stat(ImageChops.difference(with_cap, no_cap)).mean) / 3
        check('Persian caption renders in the frame (RTL text path)', cdiff > 0.5 and await pg.evaluate("()=>/rtl/.test(drawText.toString())"), round(cdiff, 2))
        srt = await pg.evaluate("()=>NDS.api.exportSRT({download:false})")
        check('exportSRT returns SRT with the Persian text', srt['count'] == r['count'] and '00:00:00,200 --> ' in srt['srt'] and 'آزمایش' in srt['srt'], srt['srt'][:80])
        async with pg.expect_download() as dl:
            await pg.evaluate("()=>NDS.api.exportSRT({})")
        check('exportSRT downloads a .srt file', (await dl.value).suggested_filename.endswith('.srt'))
        await pg.evaluate("()=>undo()")
        # ---- whole timeline ----
        tr = await pg.evaluate("()=>NDS.api.transcribe({all:true,language:'en'})")
        check('transcribe all:true mixes the timeline and changes nothing', tr['source'] == 'timeline' and len(tr['words']) > 3 and await pg.evaluate("()=>P.clips.filter(c=>c.sub).length") == 0, (tr['source'], len(tr['words'])))
        e = await pg.evaluate("()=>NDS.api.transcribe({language:'xx'}).then(()=>null,e=>e.message)")
        check('bad language rejected', e and 'language' in e, e)
        # ---- cancel + busy ----
        await pg.evaluate(f"()=>{{window.__asrDelay=3000;window.__cr=NDS.api.autoCaptions({{clipId:'{vid}',language:'en'}}).then(()=>'resolved',e=>e.message)}}")
        await pg.wait_for_timeout(300)
        busy = await pg.evaluate(f"()=>NDS.api.removeBackground({{clipId:'{vid}',fps:2,res:128}}).then(()=>'ran',e=>e.message)")
        check('a second on-device job while one runs is refused (busy)', 'busy' in busy, busy)
        st = await pg.evaluate("()=>NDS.ai.status()")
        check('progress is reported while running', st['busy'] == 'auto captions' and st['progress'] and 'Transcribing' in st['progress']['label'], st['progress'])
        check('Cancel button shown in the AI tab while busy', await pg.evaluate("()=>!!document.querySelector('#odaCancel')"))
        await pg.click('#odaCancel')
        res = await pg.evaluate("()=>window.__cr")
        check('Cancel stops the job: rejected, nothing added, not busy', res == 'Cancelled' and await pg.evaluate("()=>P.clips.filter(c=>c.sub).length===0&&!NDS.ai.status().busy"), res)
        await pg.evaluate("()=>{window.__asrDelay=0}")
        r = await pg.evaluate(f"()=>NDS.api.autoCaptions({{clipId:'{vid}',language:'en'}})")
        check('runs again after cancel', r['count'] > 0, r.get('count'))
        await pg.evaluate("()=>undo()")
        # ---- background removal (mock mask: left half = subject) ----
        await pg.evaluate("()=>{P.aspect='16:9';changed()}")
        W, H = await pg.evaluate("()=>NDS.dims(360)")
        base = img_of(await pg.evaluate(f"()=>NDS.frameAt(1.0,{W},{H},.9)"))
        r = await pg.evaluate(f"()=>NDS.api.removeBackground({{clipId:'{vid}',mode:'color',color:'#ff0000',fps:5,res:128,feather:0}})")
        col = img_of(await pg.evaluate(f"()=>NDS.frameAt(1.0,{W},{H},.9)"))
        check('removeBackground processes the clip frames at the chosen rate', r['frames'] == 31 and await pg.evaluate("()=>__segCalls") == 31, r)
        check('colour mode: background (right half) becomes the colour, subject kept', is_red(px(col, .75, .5)) and is_red(px(col, .9, .2)) and not is_red(px(col, .25, .5)) and px(col, .25, .5) == px(base, .25, .5), (px(col, .75, .5), px(col, .25, .5)))
        await pg.evaluate(f"()=>NDS.api.setProps({{clipId:'{vid}',props:{{'bgr.mode':'remove'}}}})")
        rem = img_of(await pg.evaluate(f"()=>NDS.frameAt(1.0,{W},{H},.9)"))
        check('remove mode: background transparent (project background shows)', max(px(rem, .75, .5)) < 20 and px(rem, .25, .5) == px(base, .25, .5), px(rem, .75, .5))
        await pg.evaluate(f"()=>NDS.api.setProps({{clipId:'{vid}',props:{{'bgr.mode':'blur'}}}})")
        blr = img_of(await pg.evaluate(f"()=>NDS.frameAt(1.0,{W},{H},.9)"))
        rb = region_mean(blr, (int(W * .55), int(H * .1), int(W * .95), int(H * .9))); ro = region_mean(base, (int(W * .55), int(H * .1), int(W * .95), int(H * .9)))
        check('blur mode: background kept but blurred', sum(rb) > 60 and not is_red(px(blr, .75, .5)) and ImageStat.Stat(blr.crop((int(W * .55), int(H * .1), int(W * .95), int(H * .9)))).stddev[0] < ImageStat.Stat(base.crop((int(W * .55), int(H * .1), int(W * .95), int(H * .9)))).stddev[0], (rb, ro))
        await pg.evaluate("()=>renderAll()")
        check('timeline clip shows the AI BG badge', await pg.evaluate("()=>[...document.querySelectorAll('#timeline .clip')].some(e=>(e.textContent+e.title).includes('AI BG'))"))
        await pg.evaluate("()=>{undo();undo()}")
        check('undoing the two mode changes keeps background removal on (colour)', await pg.evaluate(f"()=>clip('{vid}').bgr.on&&clip('{vid}').bgr.mode==='color'"))
        await pg.evaluate("()=>undo()")
        off = img_of(await pg.evaluate(f"()=>NDS.frameAt(1.0,{W},{H},.9)"))
        check('one more undo turns removeBackground off; clip drawn without the mask', not await pg.evaluate(f"()=>clip('{vid}').bgr.on") and px(off, .75, .5) == px(base, .75, .5))
        tl = await pg.evaluate("()=>{const t=NDS.api.getTimeline();return t.clips.some(c=>'bgr' in c)}")
        check('compact timeline JSON omits default bgr', not tl)
        # props panel controls
        await pg.evaluate(f"()=>{{sel='{vid}';secOpen['Mask & chroma key']=true;renderAll()}}")
        check('clip panel has AI background controls', await pg.evaluate("()=>!!document.querySelector('#props .bgproc')&&document.querySelector('#props').textContent.includes('AI background (on-device)')"))
        # ---- AI tab button path ----
        await pg.evaluate("()=>{tab='ai';renderLeft()}")
        await pg.select_option('#odaBgMode', 'color'); await pg.select_option('#odaBgFps', '5'); await pg.select_option('#odaBgRes', '256')
        await pg.click('#odaBgRun')
        for _ in range(30):
            await pg.wait_for_timeout(200)
            if await pg.evaluate(f"()=>clip('{vid}').bgr.on&&!NDS.ai.status().busy"): break
        check('AI tab "Remove background" applies to the selected clip', await pg.evaluate(f"()=>{{const b=clip('{vid}').bgr;return b.on&&b.mode==='color'&&b.res===256&&b.fps===5}}"))
        await pg.click('#odaBgOff'); await pg.wait_for_timeout(300)
        check('"Turn off" switches it off', not await pg.evaluate(f"()=>clip('{vid}').bgr.on"))
        # ---- export uses the masks (and recomputes missing ones) ----
        await pg.evaluate(f"()=>NDS.api.removeBackground({{clipId:'{vid}',mode:'color',color:'#ff0000',fps:5,res:128}})")
        await pg.evaluate(f"()=>{{NDS.ai.clearMasks();window.__segCalls=0;return NDS.api.trim({{clipId:'{vid}',end:1.2}})}}")
        async with pg.expect_download(timeout=60000) as dl:
            await pg.evaluate("()=>NDS.api.export({format:'webm',short:180,fps:24,quality:'low',name:'bgtest'})")
        out = os.path.join(tempfile.gettempdir(), 'nds_bgtest.webm'); await (await dl.value).save_as(out)
        fr = os.path.join(tempfile.gettempdir(), 'nds_bgtest.png')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '0.6', '-i', out, '-frames:v', '1', fr], check=True)
        ex = Image.open(fr).convert('RGB')
        check('export recomputes missing masks and renders the background removal', await pg.evaluate("()=>__segCalls") > 0 and is_red(px(ex, .8, .5)) and not is_red(px(ex, .2, .5)), (px(ex, .8, .5), px(ex, .2, .5)))
        # ---- chroma key path unchanged ----
        await pg.evaluate(f"()=>NDS.api.removeBackground({{clipId:'{vid}',on:false}})")
        a = img_of(await pg.evaluate(f"()=>NDS.frameAt(0.6,{W},{H},.9)"))
        await pg.evaluate(f"()=>NDS.api.setProps({{clipId:'{vid}',props:{{'chroma.on':true,'chroma.color':'#ffff00','chroma.sim':.4}}}})")
        k = img_of(await pg.evaluate(f"()=>NDS.frameAt(0.6,{W},{H},.9)"))
        from PIL import ImageChops as IC
        check('chroma key still keys colours out', sum(ImageStat.Stat(IC.difference(a, k)).mean) / 3 > 1)
        check('no page errors', not errs, errs[:3])
        await b.close()
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    raise SystemExit(0 if asyncio.run(main()) else 1)
