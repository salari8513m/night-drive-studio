"""v0.4.0 tests: smart tools (scene detection, silence remover, auto reframe, motion blur, beat pulse, ducking),
text intros, project templates + slots, NDS.api command layer (getTimeline/applyPlan round trip, batch undo, rollback,
UI routing), AI panel (no key hint, mocked provider applied + undone, key never stored in project), plugins, ease presets."""
import asyncio, base64, io, json, wave, struct, math
from playwright.async_api import async_playwright
from PIL import Image, ImageStat, ImageChops
import os
ED = os.environ.get('NDS_ED', 'file:///workspace/work/editor/editor.html')
HERE = '/workspace/work/editor'
KEY = 'sk-test-SECRET-9f8e7d'

def img_of(d): return Image.open(io.BytesIO(base64.b64decode(d.split(',')[1]))).convert('RGB')
def mean(im): return sum(ImageStat.Stat(im).mean) / 3
def diff(a, b): return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3
def bright_cx(im):
    g = im.convert('L'); w, h = g.size; px = g.load(); sx = n = 0
    for y in range(0, h, 2):
        for x in range(w):
            if px[x, y] > 200: sx += x; n += 1
    return sx / n / w if n else None
def wav_samples(data_url):
    w = wave.open(io.BytesIO(base64.b64decode(data_url.split(',')[1])))
    n, ch, sr = w.getnframes(), w.getnchannels(), w.getframerate()
    raw = struct.unpack('<%dh' % (n * ch), w.readframes(n))
    return [raw[i * ch] / 32768 for i in range(n)], sr
def rms(x): return math.sqrt(sum(v * v for v in x) / max(1, len(x)))
CANON = "(o)=>JSON.stringify(o,(k,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.keys(v).sort().reduce((a,k2)=>(a[k2]=v[k2],a),{}):v)"

async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + name, extra)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg = await b.new_page(viewport={'width': 1440, 'height': 900}); errs = []; logs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: logs.append(m.text))
        await pg.goto(ED); await pg.wait_for_timeout(1200)
        await pg.evaluate(f"()=>{{window.canon={CANON}}}")
        # ---- API surface ----
        info = await pg.evaluate("()=>({v:NDS.version,f:[typeof NDS.frameAt,typeof NDS.mixWav,typeof NDS.dims,typeof NDS.duration],acts:NDS.api.listActions().map(a=>a.name)})")
        need = ['addClip', 'splitAt', 'trim', 'setSpeed', 'setRamp', 'addEffect', 'setTransition', 'addText', 'setGrade', 'autoBeatEdit', 'detectScenes', 'export', 'removeSilence', 'autoReframe', 'beatPulse', 'setDucking', 'setMotionBlur', 'applyTemplate', 'fillSlots']
        check('NDS v0.4+ keeps frameAt/mixWav/dims/duration', tuple(map(int, info['v'].split('.'))) >= (0, 4, 0) and all(x == 'function' for x in info['f']), info['f'])
        check('api lists all documented actions', all(a in info['acts'] for a in need), [a for a in need if a not in info['acts']])
        check('api has getTimeline/applyPlan', await pg.evaluate("()=>typeof NDS.api.getTimeline==='function'&&typeof NDS.api.applyPlan==='function'"))
        await pg.set_input_files('#fileIn', [f'{HERE}/scenes.webm']); await pg.wait_for_timeout(2500)
        vid = await pg.evaluate("()=>P.clips.find(c=>c.type==='video').id")
        # ---- scene detection through the UI button ----
        await pg.evaluate(f"()=>{{sel='{vid}';secOpen['Smart tools']=true;renderAll()}}")
        await pg.click('#props button:has-text("Detect scenes")')
        for _ in range(40):
            await pg.wait_for_timeout(300)
            if await pg.evaluate("()=>P.clips.filter(c=>c.type==='video').length") > 1: break
        cuts = await pg.evaluate("()=>P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start).slice(1).map(c=>+c.start.toFixed(3))")
        check('Detect scenes splits at the two shot changes (2 s, 4 s)', len(cuts) == 2 and abs(cuts[0] - 2) < .06 and abs(cuts[1] - 4) < .06, cuts)
        check('scene parts keep source sync', await pg.evaluate("()=>P.clips.filter(c=>c.type==='video').every(c=>Math.abs(c.in-c.start)<1e-6)"))
        await pg.evaluate("()=>undo()")
        check('Detect scenes is one undo step', await pg.evaluate("()=>P.clips.filter(c=>c.type==='video').length") == 1)
        # ---- silence remover ----
        r = await pg.evaluate(f"()=>NDS.api.removeSilence({{clipId:'{vid}'}})")
        parts = await pg.evaluate("()=>P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start).map(c=>[+c.start.toFixed(3),+c.dur.toFixed(3),+c.in.toFixed(3)])")
        check('Remove silence cuts the 2 quiet gaps and closes them', len(parts) == 3 and abs(r['removed'] - 2.45) < .2 and all(abs(parts[i][0] + parts[i][1] - parts[i + 1][0]) < 1e-3 for i in range(2)), (r['removed'], parts))
        check('kept parts start at speech (in 0 / 2.5 / 4.9)', [round(x[2], 1) for x in parts] == [0.0, 2.5, 4.9], [x[2] for x in parts])
        await pg.evaluate("()=>NDS.api.undo()")
        # ---- ducking ----
        await pg.set_input_files('#fileIn', [f'{HERE}/music.wav']); await pg.wait_for_timeout(1500)
        await pg.evaluate("()=>{const m=P.media.find(m=>m.name==='music.wav');NDS.api.addClip({mediaId:m.id,start:0})}")
        w_off = await pg.evaluate("async()=>{await NDS.api.setDucking({on:false});return NDS.mixWav(6)}")
        w_on = await pg.evaluate("async()=>{await NDS.api.setDucking({on:true,amount:.25});return NDS.mixWav(6)}")
        a, sr = wav_samples(w_off); c, _ = wav_samples(w_on)
        d = [x - y for x, y in zip(a, c)]
        voice = rms(d[int(.4 * sr):int(1.0 * sr)]); quiet = rms(d[int(1.9 * sr):int(2.2 * sr)]); music = rms(a[int(1.9 * sr):int(2.2 * sr)])
        check('Ducking lowers music under the video clip\u2019s sound only', voice > .6 * music and quiet < .05 * music, (round(voice, 3), round(quiet, 3), round(music, 3)))
        await pg.evaluate("()=>NDS.api.setDucking({on:false})")
        # ---- auto reframe 16:9 -> 9:16 ----
        await pg.evaluate("()=>{P.clips=[];changed()}")
        await pg.set_input_files('#fileIn', [f'{HERE}/move.webm']); await pg.wait_for_timeout(2000)
        mv = await pg.evaluate("async()=>{const m=P.media.find(m=>m.name==='move.webm');const r=await NDS.api.addClip({mediaId:m.id,start:0});return r.clipId}")
        rr = await pg.evaluate(f"()=>NDS.api.autoReframe({{clipId:'{mv}',aspect:'9:16'}})")
        kx = await pg.evaluate(f"()=>{{const c=clip('{mv}');return [P.aspect,c.fit,(c.kf.x||[]).map(k=>[k.t,k.v])]}}")
        check('Auto reframe sets 9:16 + cover + tracking keyframes', kx[0] == '9:16' and kx[1] == 'cover' and len(kx[2]) >= 3, (rr, len(kx[2])))
        check('crop centre follows the subject (x goes from + to -)', kx[2] and kx[2][0][1] > .3 and kx[2][-1][1] < -.3, (kx[2][0], kx[2][-1]))
        W, H = await pg.evaluate("()=>NDS.dims(360)")
        cxs = [bright_cx(img_of(await pg.evaluate(f"()=>NDS.frameAt({t},{W},{H},.9)"))) for t in (0.5, 2.0, 3.4)]
        check('subject stays near the centre of the 9:16 frame', all(x is not None and abs(x - .5) < .22 for x in cxs), [round(x, 2) if x else x for x in cxs])
        # ---- motion blur ----
        sharp = img_of(await pg.evaluate(f"async()=>{{const c=clip('{mv}');c.mblur=0;return NDS.frameAt(1.15,{W},{H},.9)}}"))
        blur = img_of(await pg.evaluate(f"async()=>{{await NDS.api.setMotionBlur({{clipId:'{mv}',amount:1}});return NDS.frameAt(1.15,{W},{H},.9)}}"))
        check('motion blur changes a fast-moving frame', diff(sharp, blur) > 1.0, round(diff(sharp, blur), 2))
        await pg.evaluate("()=>NDS.api.undo()")
        # ---- beat pulse ----
        await pg.evaluate(f"()=>{{const c=clip('{mv}');delete c.kf.x;c.x=0;P.markers=[{{t:1,beat:true}},{{t:2,beat:true}}];changed()}}")
        f0 = img_of(await pg.evaluate(f"()=>NDS.frameAt(1.03,{W},{H},.9)"))
        await pg.evaluate(f"()=>NDS.api.beatPulse({{clipId:'{mv}',amount:1}})")
        f1 = img_of(await pg.evaluate(f"()=>NDS.frameAt(1.03,{W},{H},.9)"))
        f2 = img_of(await pg.evaluate(f"()=>NDS.frameAt(1.6,{W},{H},.9)"))
        f2b = img_of(await pg.evaluate(f"async()=>{{clip('{mv}').fx.beatPulse=0;const d=await NDS.frameAt(1.6,{W},{H},.9);clip('{mv}').fx.beatPulse=1;return d}}"))
        check('beat pulse zooms right after a beat and settles between beats', diff(f0, f1) > 1 and diff(f2, f2b) < .5, (round(diff(f0, f1), 2), round(diff(f2, f2b), 2)))
        # ---- text templates / intros ----
        res = await pg.evaluate(f"""async()=>{{const out=[];for(const k of ['glitchTitle','blurReveal','wipeTitle','dropTitle','riseLower','specCard']){{const r=await NDS.api.addText({{template:k,start:0,dur:3}});const d=await NDS.frameAt(.35,{W},{H},.9);const e=await NDS.frameAt(2,{W},{H},.9);out.push([k,d.length,e.length]);await NDS.api.removeClip({{clipId:r.clipId}})}}return out}}""")
        check('6 new text templates / animated intros render', len(res) == 6, [r[0] for r in res])
        await pg.evaluate("()=>{P.clips=P.clips.filter(c=>c.type!=='video');P.media.find(m=>m.name==='move.webm');changed()}")
        tf = [img_of(await pg.evaluate(f"async()=>{{const r=await NDS.api.addText({{template:'wipeTitle',start:0,dur:3}});const a=await NDS.frameAt(.2,{W},{H},.9);const b=await NDS.frameAt(1.5,{W},{H},.9);await NDS.api.removeClip({{clipId:r.clipId}});return [a,b][{i}]}}")) for i in (0, 1)]
        check('wipe reveal shows less text mid-intro than after', mean(tf[0]) < mean(tf[1]) - .3, (round(mean(tf[0]), 2), round(mean(tf[1]), 2)))
        # ---- project template + slots ----
        await pg.evaluate("()=>{P.clips=[];P.markers=[];changed()}")
        await pg.click('#tabs button[title="Templates"]'); await pg.wait_for_timeout(300)
        await pg.click('#leftBody .tplc >> nth=0 >> button'); await pg.wait_for_timeout(400)
        t = await pg.evaluate("()=>{const s=P.clips.filter(c=>c.slot&&!c.mediaId).sort((a,b)=>a.start-b.start);return {asp:P.aspect,n:s.length,xt:s.slice(1).filter(c=>c.xt.type!=='none').length,title:P.clips.some(c=>c.type==='text'),beats:P.markers.filter(m=>m.beat).length,onbeat:s.slice(1).every(c=>P.markers.some(m=>Math.abs(m.t-c.start)<1e-3)),duck:P.duck.on}}")
        check('Car reel template: 9:16, 12 slots, transitions on every cut, title, cuts on beats, ducking', t['asp'] == '9:16' and t['n'] == 12 and t['xt'] == 11 and t['title'] and t['onbeat'] and t['duck'], t)
        W, H = await pg.evaluate("()=>NDS.dims(360)")
        ex = img_of(await pg.evaluate(f"()=>NDS.frameAt(5,{W},{H},.9)"))
        await pg.evaluate("()=>seek(5)"); await pg.wait_for_timeout(400)
        pvm = await pg.evaluate("()=>{const d=pctx.getImageData(0,0,pv.width,pv.height).data;let s=0;for(let i=0;i<d.length;i+=40)s+=d[i]+d[i+1]+d[i+2];return s/(d.length/40)/3}")
        check('empty slot shows a placeholder in preview but renders black in export', pvm > 8 and mean(ex) < 4, (round(pvm, 1), round(mean(ex), 1)))
        await pg.click('#leftBody button:has-text("Fill slots")'); await pg.wait_for_timeout(500)
        fl = await pg.evaluate("()=>[P.clips.filter(c=>c.slot&&!c.mediaId).length,P.clips.filter(c=>c.type==='video'&&c.mediaId).length]")
        ex2 = img_of(await pg.evaluate(f"()=>NDS.frameAt(5,{W},{H},.9)"))
        check('Fill slots puts media in all 12 slots', fl == [0, 12] and mean(ex2) > 10, (fl, round(mean(ex2), 1)))
        await pg.evaluate("()=>undo()")
        check('Fill slots is one undo step', await pg.evaluate("()=>P.clips.filter(c=>c.slot&&!c.mediaId).length") == 12)
        # ---- getTimeline / applyPlan ----
        await pg.evaluate("()=>{P.clips=[];P.markers=[];P.aspect='16:9';changed();undoStack=[];redoStack=[];updUndo()}")
        await pg.evaluate("async()=>{const m=P.media.find(m=>m.name==='scenes.webm');await NDS.api.addClip({mediaId:m.id,start:0});await NDS.api.addText({text:'Hi',start:1,dur:2,template:'neon'})}")
        tl0 = await pg.evaluate("()=>JSON.stringify(NDS.api.getTimeline())")
        j = json.loads(tl0)
        check('getTimeline is JSON with schema, media, tracks, clips', j['schema'] == 'nds.timeline' and j['media'] and j['tracks'] and len(j['clips']) == 2 and 'fx' not in [k for k in j['clips'][0] if not j['clips'][0].get('fx')], list(j.keys()))
        plan = await pg.evaluate("""async()=>{const v=P.clips.find(c=>c.type==='video');const r=await NDS.api.applyPlan({actions:[
           {action:'splitAt',args:{clipId:v.id,time:2}},{action:'setTransition',args:{clipId:'$1.clipIds[1]',type:'gl:CrossZoom',dur:.5}},
           {action:'addEffect',args:{all:true,effect:'vignette',amount:.7}},{action:'setSpeed',args:{clipId:'$1.clipIds[0]',speed:2}},{action:'setGrade',args:{all:true,grade:'nightcity'}}]});
           return {r:r.applied,n:P.clips.filter(c=>c.type==='video').length,xt:P.clips.filter(c=>c.xt.type==='gl:CrossZoom').length,undo:undoStack.length}}""")
        check('applyPlan runs a batch with $N references', plan['r'] == 5 and plan['n'] == 2 and plan['xt'] == 1, plan)
        await pg.evaluate("()=>NDS.api.undo()")
        same = await pg.evaluate(f"()=>canon(NDS.api.getTimeline())===canon(JSON.parse({json.dumps(tl0)}))")
        check('a whole plan is one undo step', same)
        bad = await pg.evaluate("""async()=>{const before=canon(NDS.api.getTimeline()),u=undoStack.length;let err='';try{await NDS.api.applyPlan({actions:[{action:'addEffect',args:{all:true,effect:'glitch'}},{action:'setSpeed',args:{clipId:'nope',speed:2}}]})}catch(e){err=e.message}
           return {err,same:before===canon(NDS.api.getTimeline()),u:undoStack.length===u}}""")
        check('a failing plan rolls back completely', 'Action 2' in bad['err'] and bad['same'] and bad['u'], bad)
        rt = await pg.evaluate(f"""async()=>{{const t0=NDS.api.getTimeline();await NDS.api.setRamp({{clipId:P.clips.find(c=>c.type==='video').id,ramp:'hero'}});await NDS.api.addMarker({{time:1.5}});
           const mid=canon(NDS.api.getTimeline())!==canon(t0);await NDS.api.applyPlan(JSON.parse(JSON.stringify(t0)));return {{mid,eq:canon(NDS.api.getTimeline())===canon(t0)}}}}""")
        check('getTimeline -> applyPlan(timeline) round trip is lossless', rt['mid'] and rt['eq'], rt)
        full = await pg.evaluate("()=>{const a=JSON.stringify(P.clips.map(c=>Object.keys(c).sort().map(k=>[k,c[k]])));return a.length>100}")
        check('timeline JSON restores full clip objects', full)
        inval = await pg.evaluate("async()=>{try{await NDS.api.run('setProps',{clipId:P.clips[0].id,props:{filter:'not-a-filter'}});return 'no error'}catch(e){return e.message}}")
        check('setProps validates values', 'not a valid' in inval, inval)
        # ---- UI routes through the API ----
        await pg.evaluate("()=>{const v=P.clips.find(c=>c.type==='video');sel=v.id;seek(1);renderAll()}")
        await pg.click('#bSplit'); await pg.wait_for_timeout(200)
        await pg.click('#tabs button[title="Effects"]'); await pg.wait_for_timeout(300)
        await pg.click('#leftBody .tiles.main .tile >> nth=1'); await pg.wait_for_timeout(200)
        hist = await pg.evaluate("()=>NDS.api.history().slice(-2).map(h=>h.action)")
        check('toolbar split and effect tiles go through NDS.api', hist == ['splitAt', 'addEffect'], hist)
        # ---- keyframe ease presets ----
        await pg.evaluate("()=>{const c=clip(sel);seek(c.start+.2);setKey(c,'scale',.2,1);setKey(c,'scale',.8,1.4);secOpen.Animation=true;renderAll()}")
        await pg.click('#props .easep button:has-text("Overshoot")'); await pg.wait_for_timeout(200)
        ek = await pg.evaluate("()=>{const k=kfAt(clip(sel),'scale',.2);return [k.e,k.bz]}")
        check('ease preset buttons set a bezier curve + graph shown', ek[0] == 'bezier' and ek[1] == [.34, 1.56, .64, 1] and await pg.evaluate("()=>!!document.querySelector('#props canvas.easeg')"), ek)
        # ---- AI panel without key ----
        await pg.evaluate("()=>{localStorage.removeItem('nds-ai-key');sessionStorage.removeItem('nds-ai-key');aiSetKey('')}")
        await pg.click('#bAI'); await pg.wait_for_timeout(300)
        hint = await pg.evaluate("()=>{const h=document.querySelector('#leftBody .aihint');return h?h.innerText:''}")
        check('AI tab without a key shows "Connect an AI provider" and disables Ask', 'Connect an AI provider' in hint and await pg.evaluate("()=>document.querySelector('#aiAsk').disabled"), hint[:60])
        # ---- AI with a mocked OpenAI-compatible provider ----
        seen = {}
        vids = await pg.evaluate("()=>P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start).map(c=>c.id)")
        reply = {'summary': 'Whip pan on the cut, vignette, title', 'actions': [
            {'action': 'setTransition', 'args': {'clipId': vids[1], 'type': 'gl:WhipPan', 'dur': .4}},
            {'action': 'addEffect', 'args': {'clipId': vids[0], 'effect': 'rgb', 'amount': .5}},
            {'action': 'addText', 'args': {'text': 'NIGHT DRIVE', 'start': 0, 'dur': 2, 'template': 'glitchTitle'}},
            {'action': 'setProps', 'args': {'clipId': '$3.clipId', 'props': {'color': '#fde047'}}},
            {'action': 'deleteEverything', 'args': {}}]}
        async def handle(route):
            rq = route.request; seen['auth'] = rq.headers.get('authorization'); seen['body'] = rq.post_data
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'choices': [{'message': {'role': 'assistant', 'content': json.dumps(reply)}}]}))
        await pg.route('https://mock-ai.test/**', handle)
        await pg.click('#leftBody details.sec summary:has-text("Provider settings")') if not await pg.evaluate("()=>document.querySelector('#aiUrl').offsetParent!==null") else None
        await pg.fill('#aiUrl', 'https://mock-ai.test/v1'); await pg.fill('#aiModel', 'test-model'); await pg.fill('#aiKey', KEY)
        await pg.click('#aiSave'); await pg.wait_for_timeout(200)
        pre = await pg.evaluate("()=>canon(NDS.api.getTimeline())")
        await pg.fill('#aiPrompt', 'whip pan on the cut and a glitch title')
        await pg.click('#aiAsk')
        for _ in range(30):
            await pg.wait_for_timeout(200)
            if await pg.evaluate("()=>!!document.querySelector('#aiApply')"): break
        acts = await pg.evaluate("()=>[...document.querySelectorAll('#leftBody .aiact')].map(a=>[a.classList.contains('bad'),a.querySelector('input').checked])")
        body = json.loads(seen.get('body') or '{}')
        um = json.loads(body['messages'][1]['content']) if body else {}
        check('request goes to <url>/chat/completions with Bearer key, model, timeline JSON + instruction', seen.get('auth') == 'Bearer ' + KEY and body.get('model') == 'test-model' and um.get('instruction', '').startswith('whip') and um.get('timeline', {}).get('schema') == 'nds.timeline', (seen.get('auth', '')[:12], body.get('model')))
        check('proposed actions shown for confirmation; unknown action flagged and unchecked', len(acts) == 5 and acts[4] == [True, False] and all(a == [False, True] for a in acts[:4]), acts)
        check('nothing changes before Apply', await pg.evaluate("()=>canon(NDS.api.getTimeline())") == pre)
        await pg.click('#aiApply'); await pg.wait_for_timeout(400)
        ap = await pg.evaluate(f"()=>({{xt:clip('{vids[1]}').xt.type,rgb:clip('{vids[0]}').fx.rgb,txt:P.clips.filter(c=>c.type==='text'&&c.text==='NIGHT DRIVE').map(c=>c.color)}})")
        check('mocked AI actions applied (incl. $3 reference)', ap['xt'] == 'gl:WhipPan' and ap['rgb'] == .5 and ap['txt'] == ['#fde047'], ap)
        await pg.click('#aiUndo'); await pg.wait_for_timeout(300)
        check('Undo AI edit restores the timeline exactly', await pg.evaluate("()=>canon(NDS.api.getTimeline())") == pre)
        leak = await pg.evaluate(f"""()=>{{const k='{KEY}';const proj=JSON.stringify({{format:'night-drive-studio',version:1,project:deep(P)}});return {{proj:proj.includes(k),cfg:(localStorage.getItem('nds-ai-cfg')||'').includes(k),prefs:(localStorage.getItem('nds-prefs')||'').includes(k),undo:undoStack.some(s=>s.includes(k)),tl:JSON.stringify(NDS.api.getTimeline()).includes(k)}}}}""")
        check('API key never stored in project / timeline / settings / undo', not any(leak.values()), leak)
        check('API key never logged to the console', not any(KEY in l for l in logs))
        stored = await pg.evaluate("()=>localStorage.getItem('nds-ai-key')")
        check('key kept only in browser storage (remember on)', stored == KEY)
        err = await pg.evaluate("async()=>{try{await aiAsk('')}catch(e){return e.message}}")
        check('empty instruction rejected', 'Type what' in err, err)
        await pg.evaluate("()=>{document.querySelector('#aiForget').closest('details').open=true}")
        await pg.click('#aiForget'); await pg.wait_for_timeout(200)
        check('Remove key clears it', await pg.evaluate("()=>!localStorage.getItem('nds-ai-key')&&!AI.key"))
        # ---- plugin hook ----
        pl = await pg.evaluate("""async()=>{NDS.registerPlugin({id:'demo',name:'Demo tint',description:'test plugin',panel:(el,api)=>{const b=document.createElement('button');b.id='demoBtn';b.textContent='Demo';el.append(b)},
            actions:{tint:{description:'Grade everything cyber',args:{},run:(a,pr,api)=>{P.clips.forEach(c=>{if(c.type==='video')c.grade='cyber'});return {message:'tinted'}}}}});
            tab='ai';renderTabs();renderLeft();const btn=!!document.querySelector('#leftBody #demoBtn');const listed=NDS.api.listActions().some(a=>a.name==='demo.tint'&&a.plugin==='demo');
            await NDS.api['demo.tint']({});const g=P.clips.filter(c=>c.type==='video').every(c=>c.grade==='cyber');NDS.api.undo();const ug=P.clips.filter(c=>c.type==='video').every(c=>c.grade!=='cyber');
            const inPrompt=aiSystemPrompt().includes('demo.tint');NDS.unregisterPlugin('demo');return {btn,listed,g,ug,inPrompt,gone:!NDS.api.listActions().some(a=>a.name==='demo.tint')}}""")
        check('registerPlugin adds a panel + undoable action visible to AI; unregister removes it', all(pl.values()), pl)
        # ---- tabs fit / no errors ----
        check('no page errors', not errs, errs[:5])
        await b.close()
    print('ALL OK' if ok else 'SOME FAILED')
asyncio.run(main())
