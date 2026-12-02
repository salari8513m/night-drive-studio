"""v0.6.0 tests (offline, mocked providers): the AI assistant can see the clips.
Frame sampling (count, size, even spacing), native Gemini generateContent with inline_data + x-goog-api-key, the analysis pass
and its per-media cache (reused, survives undo, stored on the media item, Re-analyze / Clear), direct frames mode (analysis off),
OpenAI-compatible image_url data URLs (detail low), graceful text-only fallback (Groq-style 400 on images), vision auto default
per provider/model, style presets in the system prompt, arrangeClips (order + in-points, mediaId for another moment) and
autoBeatEdit hold. Media: tools/make_test_assets.sh.  Editor path: env NDS_ED."""
import asyncio, json, os, subprocess
from playwright.async_api import async_playwright
ED = os.environ.get('NDS_ED', 'file:///workspace/work/editor/editor.html')
HERE = os.environ.get('NDS_MEDIA', '/workspace/work/editor')
BEATS = f'{HERE}/beats.wav'
if not os.path.exists(BEATS):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', "aevalsrc='(0.35+0.6*gte(t,4))*sin(2*PI*55*t)*exp(-18*mod(t,0.5))':s=44100:d=8", BEATS], check=True)
KEY = 'AIza-test-KEY-987'
CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST,OPTIONS'}

def parts_of(body):
    """images + texts of a request, for either API"""
    imgs, texts = [], []
    if 'contents' in body:
        for c in body['contents']:
            for p in c['parts']:
                if 'inline_data' in p: imgs.append(p['inline_data'])
                elif 'text' in p: texts.append(p['text'])
    else:
        for m in body['messages']:
            if isinstance(m['content'], list):
                for p in m['content']:
                    if p['type'] == 'image_url': imgs.append(p['image_url'])
                    else: texts.append(p['text'])
            elif m['role'] != 'system': texts.append(m['content'])
    return imgs, texts

def sys_of(body):
    return body['systemInstruction']['parts'][0]['text'] if 'systemInstruction' in body else body['messages'][0]['content']

async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + name, '' if cond else extra)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg = await b.new_page(viewport={'width': 1440, 'height': 900}); errs = []; logs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: logs.append(m.text))
        await pg.goto(ED); await pg.wait_for_timeout(1200)
        await pg.set_input_files('#fileIn', [f'{HERE}/scenes.webm', f'{HERE}/move.webm', f'{HERE}/portrait.webm', BEATS]); await pg.wait_for_timeout(3500)
        med = await pg.evaluate("()=>P.media.filter(m=>m.type==='video').map(m=>({id:m.id,name:m.name,dur:m.dur}))")
        vids = await pg.evaluate("()=>P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start).map(c=>({id:c.id,mediaId:c.mediaId}))")
        check('3 videos + music imported', len(med) == 3 and len(vids) == 3, med)
        info = await pg.evaluate("()=>({v:NDS.version,acts:NDS.api.listActions({ai:true}).map(a=>a.name),st:NDS.ai.assistant.styles()})")
        check('NDS.version >= 0.6.0, arrangeClips offered to AI, style presets', tuple(map(int, info['v'].split('.'))) >= (0, 6, 0) and 'arrangeClips' in info['acts'] and set(info['st']) >= {'car', 'cinematic', 'vlog', 'sport', 'none'}, info)
        # ---- frames ----
        fr = await pg.evaluate("""async(id)=>{const f=await aiFrames(media(id),5);const dims=[];for(const x of f){const im=new Image();im.src='data:image/jpeg;base64,'+x.img;await im.decode();dims.push([im.naturalWidth,im.naturalHeight])}
          return {ts:f.map(x=>x.t),bytes:f.map(x=>Math.round(x.img.length*.75)),dims,again:(await aiFrames(media(id),5))===f}}""", med[0]['id'])
        d0 = med[0]['dur']; exp = [round((i + .5) / 5 * d0, 2) for i in range(5)]
        check('5 evenly spaced frames per clip', len(fr['ts']) == 5 and all(abs(a - e) < .06 for a, e in zip(fr['ts'], exp)), (fr['ts'], exp))
        check('frames are small JPEGs (long side <= 384 px, < 40 KB)', all(max(d) <= 384 for d in fr['dims']) and max(fr['bytes']) < 40000, (fr['dims'], fr['bytes']))
        check('frames cached per media (runtime only)', fr['again'])
        # ---- vision default per provider ----
        vd = await pg.evaluate("""()=>{const o={},keep=deep(AI.cfg);for(const [u,m] of [['https://generativelanguage.googleapis.com/v1beta','gemini-3-flash-preview'],['https://api.groq.com/openai/v1','openai/gpt-oss-120b'],['https://api.openai.com/v1','gpt-4o-mini'],['https://openrouter.ai/api/v1','meta-llama/llama-4-scout'],['http://localhost:11434/v1','qwen2.5:7b']]){AI.cfg.url=u;AI.cfg.model=m;AI.cfg.vision=null;o[m]=[aiVisOn(),aiKind()]}
          o.legacy=[aiPresetOf('https://generativelanguage.googleapis.com/v1beta/openai'),aiKind('https://generativelanguage.googleapis.com/v1beta/openai')];Object.assign(AI.cfg,keep);return o}""")
        check('vision default: on for Gemini / gpt-4o / llama-4, off for gpt-oss / qwen2.5; Gemini native, legacy /openai URL still OpenAI-compatible',
              vd['gemini-3-flash-preview'] == [True, 'gemini'] and vd['openai/gpt-oss-120b'] == [False, 'openai'] and vd['gpt-4o-mini'][0] and vd['meta-llama/llama-4-scout'][0] and not vd['qwen2.5:7b'][0] and vd['legacy'] == ['gemini', 'openai'], vd)
        # ---- Gemini native: analysis pass + edit ----
        await pg.click('#bAI'); await pg.wait_for_timeout(300)
        if not await pg.evaluate("()=>document.querySelector('#aiUrl').offsetParent!==null"):
            await pg.click('#leftBody details.sec summary:has-text("Provider settings")')
        await pg.select_option('#aiPreset', 'gemini')
        pv = await pg.evaluate("()=>[aiUrl.value,aiModel.value]")
        check('Gemini preset = native API + gemini-3-flash-preview', pv == ['https://generativelanguage.googleapis.com/v1beta', 'gemini-3-flash-preview'], pv)
        await pg.fill('#aiKey', KEY); await pg.click('#aiSave'); await pg.wait_for_timeout(200)
        await pg.evaluate("()=>{AI.cfg.review=false}")  # v0.7 self-review is tested in test10.py
        vis_ui = await pg.evaluate("()=>({v:document.querySelector('#aiVision').checked,s:document.querySelector('#aiStyle').value})")
        check('"Let AI see the clips" is on by default for Gemini; style defaults to Car / phonk', vis_ui == {'v': True, 's': 'car'}, vis_ui)
        seen = []
        by = {m['name']: m['id'] for m in med}
        ids = [m['id'] for m in med]
        analysis = {'clips': [
            {'mediaId': ids[0], 'shot': 'wide', 'subject': 'scenes', 'action': 'colour blocks change', 'tags': ['static'], 'energy': 2, 'best': [{'t': 1.0, 'why': 'change'}], 'hook': False},
            {'mediaId': ids[1], 'shot': 'medium', 'subject': 'moving box', 'action': 'box slides fast (drift)', 'tags': ['drift', 'fast'], 'energy': 5, 'best': [{'t': 2.2, 'why': 'peak slide'}, {'t': 99, 'why': 'out of range'}], 'hook': True},
            {'name': med[2]['name'], 'shot': 'close-up', 'subject': 'portrait', 'action': 'portrait', 'tags': ['people'], 'energy': 3, 'best': [{'t': 0.5}]}]}
        c_hook, c_other, c_third = [v['id'] for v in sorted(vids, key=lambda v: ids.index(v['mediaId']))][1], None, None
        vm = {v['mediaId']: v['id'] for v in vids}
        plan = {'summary': 'Hook on the drift', 'actions': [
            {'action': 'setProject', 'args': {'aspect': '9:16'}},
            {'action': 'arrangeClips', 'args': {'order': [{'clipId': vm[ids[1]], 'in': 1.2}, {'clipId': vm[ids[0]], 'in': 0.5}, {'clipId': vm[ids[2]]}]}},
            {'action': 'autoBeatEdit', 'args': {'dur': 6, 'maxCut': 0.8, 'hold': [vm[ids[1]]]}},
            {'action': 'setRamp', 'args': {'clipId': vm[ids[1]], 'ramp': 'hero'}},
            {'action': 'setGrade', 'args': {'all': True, 'grade': 'nightcity'}}]}
        def gem_reply(obj, thought=True):
            parts = ([{'text': 'thinking…', 'thought': True}] if thought else []) + [{'text': json.dumps(obj)}]
            return json.dumps({'candidates': [{'content': {'role': 'model', 'parts': parts}, 'finishReason': 'STOP'}], 'usageMetadata': {'totalTokenCount': 1}})
        async def gem(route):
            rq = route.request
            if rq.method == 'OPTIONS':
                await route.fulfill(status=204, headers=CORS); return
            body = json.loads(rq.post_data); seen.append({'url': rq.url, 'h': rq.headers, 'body': body})
            imgs, _ = parts_of(body)
            reply = analysis if imgs and 'Analyze these' in json.dumps(body['contents'][0]['parts'][0]) else plan
            await route.fulfill(status=200, headers=CORS, content_type='application/json', body=gem_reply(reply))
        await pg.route('https://generativelanguage.googleapis.com/**', gem)
        async def open_settings():
            await pg.evaluate("()=>{document.querySelector('#aiUrl').closest('details').open=true}")
        async def ask(text):
            await pg.fill('#aiPrompt', text); await pg.click('#aiAsk')
            for _ in range(100):
                await pg.wait_for_timeout(200)
                if await pg.evaluate("()=>!AI.busy"): break
            return await pg.evaluate("()=>({err:AI.err,last:AI.last&&{n:AI.last.actions.length,acts:AI.last.actions.map(a=>a.action),vision:AI.last.vision},ui:(document.querySelector('#aiVisInfo')||{}).innerText||''})")
        st = await ask('make a 6 s reel, ramp the drift')
        check('Gemini: two calls (analysis, then edit)', st['err'] is None and len(seen) == 2, (st, len(seen)))
        a0, e0 = seen[0], seen[1]
        check('native generateContent URL + x-goog-api-key header, no Authorization', a0['url'] == 'https://generativelanguage.googleapis.com/v1beta/models/gemini-3-flash-preview:generateContent' and a0['h'].get('x-goog-api-key') == KEY and 'authorization' not in a0['h'], a0['url'])
        im0, tx0 = parts_of(a0['body'])
        check('analysis pass sends 5 inline_data JPEG frames per clip (15), labelled with media id and source time', len(im0) == 15 and all(i['mime_type'] == 'image/jpeg' and len(i['data']) > 500 for i in im0) and sum(1 for t in tx0 if ' @ ' in t) == 15 and sum(1 for t in tx0 if 'picture change between consecutive frames' in t) == 3, (len(im0), tx0[:3]))
        check('analysis asks for shot / action / energy / best moments as JSON', all(k in sys_of(a0['body']) for k in ['"energy"', '"best"', 'shot']) and a0['body']['generationConfig'].get('responseMimeType') == 'application/json')
        im1, tx1 = parts_of(e0['body'])
        um = json.loads(tx1[0])
        check('edit call has no images, carries clipNotes from the analysis (best t clamped to the clip)', len(im1) == 0 and len(um.get('clipNotes', [])) == 3 and next(n for n in um['clipNotes'] if n['mediaId'] == ids[1])['best'][1]['t'] <= med[1]['dur'], um.get('clipNotes'))
        sp = sys_of(e0['body'])
        check('system prompt: editing rules, action schemas, few-shot examples, style, only JSON', all(x in sp for x in ['Hook', 'speed ramp', 'drops', 'safe area', 'arrangeClips(order', 'EXAMPLES', 'STYLE — Car / phonk', 'ONLY one JSON object', 'autoBeatEdit with dur', '"all": true']), sp[:200])
        check('thought parts ignored, plan parsed, vision status shown', st['last']['acts'] == ['setProject', 'arrangeClips', 'autoBeatEdit', 'setRamp', 'setGrade'] and st['last']['vision']['status'] == 'analyzed' and st['last']['vision']['images'] == 15 and 'Looked at 15 frames of 3 clips' in st['ui'], st)
        notes = await pg.evaluate("()=>({n:NDS.ai.assistant.notes(),onMedia:P.media.filter(m=>m.ai&&m.ai.v===1).length,ui:!!document.querySelector('#aiNotes')})")
        check('notes cached on the media items and listed under "What the AI saw"', len(notes['n']) == 3 and notes['onMedia'] == 3 and notes['ui'] and next(n for n in notes['n'] if n['mediaId'] == ids[1])['energy'] == 5, notes)
        # ---- apply: arrangeClips + hold ----
        await pg.click('#aiApply')
        for _ in range(100):  # v0.7: best-moment trimming measures motion first (async), so wait for the apply
            await pg.wait_for_timeout(200)
            if await pg.evaluate("()=>!!(AI.last&&(AI.last.applied||AI.last.err))&&!AI.busy"): break
        tl = await pg.evaluate("()=>({applied:AI.last.applied,err:AI.last.err,v:P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start).map(c=>({id:c.id,m:c.mediaId,in:c.in,start:c.start,dur:c.dur,ramp:c.ramp})),dur:projDur()})")
        v = tl['v']
        check('applied: drift clip first (hook) starting at its in-point, hero ramp', tl['applied'] and v[0]['m'] == ids[1] and abs(v[0]['in'] - 1.2) < 1e-6 and v[0]['ramp'] == 'hero', tl)
        check('hold keeps the ramp clip in one piece, others split by maxCut, total = 6 s', sum(1 for c in v if c['m'] == ids[1]) == 1 and len(v) > 3 and abs(tl['dur'] - 6) < .02, [(c['m'][-3:], round(c['dur'], 2)) for c in v])
        n_undo = await pg.evaluate("()=>{NDS.api.undo();return NDS.ai.assistant.notes().length}")
        mx = await pg.evaluate("""async(h)=>{const d=undoStack.length;await NDS.api.autoBeatEdit({dur:6,maxCut:0.8,hold:[h],mix:true});const w=P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start);
          const o={seq:w.map(c=>c.mediaId.slice(-3)+(c.id===h?"*":"")+":"+c.dur.toFixed(2)),n:w.length,rep:w.slice(1).filter((c,i)=>c.mediaId===w[i].mediaId).length,held:w.filter(c=>c.id===h).length,gapless:w.slice(1).every((c,i)=>Math.abs(w[i].start+w[i].dur-c.start)<1e-6),end:projDur(),maxc:Math.max(...Object.values(w.reduce((o,c)=>(o[c.mediaId]=(o[c.mediaId]||0)+1,o),{}))),inok:w.every(c=>{const m=media(c.mediaId);return c.in+c.dur*c.speed<=m.dur+1e-3})};while(undoStack.length>d)undo();return o}""", vm[ids[1]])
        check('autoBeatEdit mix: pieces of different clips alternate (same shot twice in a row only when unavoidable), held clip whole, gapless, in-range, 6 s', mx['rep'] <= max(0, mx['maxc'] - (mx['n'] - mx['maxc']) - 1) and mx['held'] == 1 and mx['gapless'] and mx['inok'] and abs(mx['end'] - 6) < .02 and mx['n'] > 4, mx)
        check('clip notes survive undo', n_undo == 3, n_undo)
        # ---- second ask: cached, no images ----
        seen.clear(); st = await ask('now 6 s again')
        check('second ask reuses cached notes: one call, no images', len(seen) == 1 and len(parts_of(seen[0]['body'])[0]) == 0 and st['last']['vision']['status'] == 'cached' and 'cached' in st['ui'], (len(seen), st))
        # ---- direct frames (analysis off) ----
        await pg.evaluate("()=>{AI.cfg.analyze=false;aiClearNotes();renderLeft()}")
        seen.clear(); st = await ask('cut it on beats')
        im, tx = parts_of(seen[0]['body'])
        check('analysis off: one call with the frames attached to the edit request', len(seen) == 1 and len(im) == 15 and 'After the JSON come frames' in sys_of(seen[0]['body']) and st['last']['vision']['status'] == 'frames', (len(seen), len(im), st['last']['vision']))
        await pg.evaluate("()=>{AI.cfg.analyze=true;renderLeft()}")
        # ---- image cap ----
        cap = await pg.evaluate("()=>{const keep=AIV.maxImages;AIV.maxImages=8;const a=aiFramePlan(P.media.filter(m=>m.type==='video'));AIV.maxImages=keep;return {per:a.per,n:a.ms.length}}")
        check('image cap: fewer frames per clip (min 2) and fewer clips when over the cap', cap == {'per': 2, 'n': 3}, cap)
        # ---- OpenAI-compatible (OpenRouter) vision ----
        await open_settings()
        await pg.select_option('#aiPreset', 'openrouter'); await pg.fill('#aiModel', 'openai/gpt-4o-mini'); await pg.fill('#aiKey', KEY); await pg.click('#aiSave'); await pg.wait_for_timeout(200)
        await pg.evaluate("()=>aiClearNotes()")
        oseen = []
        async def orr(route):
            rq = route.request
            if rq.method == 'OPTIONS':
                await route.fulfill(status=204, headers=CORS); return
            body = json.loads(rq.post_data); oseen.append({'h': rq.headers, 'body': body}); imgs, _ = parts_of(body)
            content = json.dumps(analysis if imgs else plan)
            await route.fulfill(status=200, headers=CORS, content_type='application/json', body=json.dumps({'choices': [{'message': {'role': 'assistant', 'content': content}}]}))
        await pg.route('https://openrouter.ai/**', orr)
        st = await ask('make a 6 s reel')
        im, _ = parts_of(oseen[0]['body']) if oseen else ([], [])
        check('OpenAI-compatible: image_url data URLs (detail low) with Bearer key, then text-only edit', len(oseen) == 2 and len(im) == 15 and all(i['url'].startswith('data:image/jpeg;base64,') and i.get('detail') == 'low' for i in im) and oseen[0]['h'].get('authorization') == 'Bearer ' + KEY and len(parts_of(oseen[1]['body'])[0]) == 0 and st['last']['vision']['status'] == 'analyzed', (len(oseen), len(im), st))
        # ---- text-only fallback (Groq-style) ----
        await open_settings()
        await pg.select_option('#aiPreset', 'groq'); await pg.fill('#aiKey', KEY); await pg.click('#aiSave'); await pg.wait_for_timeout(200)
        off = await pg.evaluate("()=>document.querySelector('#aiVision').checked")
        check('vision off by default for openai/gpt-oss-120b', off is False)
        await pg.click('#aiVision'); await pg.wait_for_timeout(100)
        await pg.evaluate("()=>aiClearNotes()")
        gseen = []
        async def groq(route):
            rq = route.request
            body = json.loads(rq.post_data); gseen.append(body); imgs, _ = parts_of(body)
            if imgs or any(isinstance(m['content'], list) for m in body['messages']):
                await route.fulfill(status=400, headers=CORS, content_type='application/json', body=json.dumps({'error': {'message': "'messages.1' : for 'role:user' the following must be satisfied[('messages.1.content' : value must be a string)]", 'type': 'invalid_request_error'}})); return
            await route.fulfill(status=200, headers=CORS, content_type='application/json', body=json.dumps({'choices': [{'message': {'role': 'assistant', 'content': json.dumps(plan)}}]}))
        await pg.route('https://api.groq.com/**', groq)
        st = await ask('make a 6 s reel')
        check('text-only model: analysis 400 -> edit still runs text-only, status explains it', st['err'] is None and len(gseen) == 2 and isinstance(gseen[1]['messages'][1]['content'], str) and st['last']['vision']['status'] == 'unsupported' and "can’t see images" in st['ui'] and st['last']['n'] == 5, (st, len(gseen)))
        badge = await pg.evaluate("()=>document.body.innerText.includes('text-only model')")
        check('"text-only model" badge next to the toggle', badge)
        gseen.clear(); st = await ask('again')
        check('after a fallback the model is remembered as text-only (no image request this session)', len(gseen) == 1 and st['last']['vision']['status'] == 'unsupported', len(gseen))
        await pg.evaluate("()=>{AI.noVis={};AI.cfg.analyze=false}")
        gseen.clear(); st = await ask('again, frames direct')
        check('direct-frames mode on a text-only model retries without images', st['err'] is None and len(gseen) == 2 and isinstance(gseen[1]['messages'][1]['content'], str) and st['last']['vision']['status'] == 'unsupported', (len(gseen), st))
        await pg.evaluate("()=>{AI.cfg.analyze=true}")
        # ---- arrangeClips edge cases ----
        r = await pg.evaluate("""async(ids)=>{const o={};const v=P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start);
          try{await NDS.api.arrangeClips({order:[v[0].id,v[0].id]})}catch(e){o.twice=e.message}
          const r=await NDS.api.arrangeClips({order:[{clipId:v[1].id,in:0.3},{mediaId:v[1].mediaId,in:2},{clipId:v[0].id}]});const w=P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start);
          o.r=r;o.n=w.length;o.same=w[0].mediaId===w[1].mediaId&&w[0].in!==w[1].in;o.gapless=w.slice(1).every((c,i)=>Math.abs(w[i].start+w[i].dur-c.start)<1e-6);o.start0=w[0].start;NDS.api.undo();
          const r2=await NDS.api.arrangeClips({order:[v[2].id],keepOthers:true});o.keep=P.clips.filter(c=>c.type==='video').length;NDS.api.undo();
          const r3=await NDS.api.arrangeClips({order:[{mediaId:v[2].mediaId},{mediaId:v[0].mediaId,in:0.2}]});o.reuse=r3.clipIds.join()===[v[2].id,v[0].id].join();NDS.api.undo();return o}""", ids)
        check('arrangeClips: duplicate clip rejected, mediaId reuses the media clip (keeps ids) or adds another moment, back-to-back from 0, unlisted removed / kept', 'listed twice' in r.get('twice', '') and r['n'] == 3 and r['same'] and r['gapless'] and r['start0'] == 0 and r['keep'] == 3 and r['reuse'], r)
        # ---- privacy ----
        leak = await pg.evaluate(f"()=>{{const k='{KEY}';return JSON.stringify(deep(P)).includes(k)||(localStorage.getItem('nds-ai-cfg')||'').includes(k)}}")
        check('key not in project or settings; not logged', not leak and not any(KEY in l for l in logs))
        check('no page errors', not errs, errs[:3])
        await b.close()
    print('ALL OK' if ok else 'SOME FAILED')
asyncio.run(main())
