"""v0.7.0 tests (offline, mocked provider): music sections + energy, energy-paced cuts, hero on the first drop, best-moment trimming,
beat hits, setTransition sections, and the AI self-review loop (frames rendered from the applied edit, corrected plan, rounds,
review off / ok / failed correction / text-only model).  Media: tools/make_test_assets.sh.  Editor path: env NDS_ED."""
import asyncio, json, os, subprocess, base64, io
from playwright.async_api import async_playwright
ED = os.environ.get('NDS_ED', 'file:///workspace/work/editor/editor.html')
HERE = os.environ.get('NDS_MEDIA', '/workspace/work/editor')
SEC = f'{HERE}/sections.wav'
if not os.path.exists(SEC):  # quiet kicks 0-5 s, rising 5-7 s, loud 7-16 s
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', "aevalsrc='(0.1+0.25*clip((t-5)/2\\,0\\,1)+0.5*gte(t\\,7))*sin(2*PI*55*t)*exp(-18*mod(t\\,0.5))':s=44100:d=16", SEC], check=True)
KEY = 'AIza-test-KEY-v07'
CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST,OPTIONS'}

def gem_reply(obj):
    return json.dumps({'candidates': [{'content': {'role': 'model', 'parts': [{'text': json.dumps(obj)}]}, 'finishReason': 'STOP'}]})

def jpeg_size(b64):
    b = base64.b64decode(b64); i = 2
    while i < len(b):
        if b[i] != 0xFF: i += 1; continue
        m = b[i + 1]
        if m in (0xC0, 0xC2): return int.from_bytes(b[i + 7:i + 9], 'big'), int.from_bytes(b[i + 5:i + 7], 'big')
        i += 2 + int.from_bytes(b[i + 2:i + 4], 'big')
    return None

async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + name, '' if cond else extra)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg = await b.new_page(viewport={'width': 1440, 'height': 900}); errs = []; logs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: logs.append(m.text))
        await pg.goto(ED); await pg.wait_for_timeout(1200)
        await pg.set_input_files('#fileIn', [f'{HERE}/scenes.webm', f'{HERE}/move.webm', f'{HERE}/portrait.webm', SEC]); await pg.wait_for_timeout(3500)
        med = await pg.evaluate("()=>P.media.filter(m=>m.type==='video').map(m=>({id:m.id,name:m.name,dur:m.dur}))")
        info = await pg.evaluate("()=>({v:NDS.version,acts:NDS.api.listActions({ai:true}).map(a=>a.name),abe:Object.keys(NDS.api.listActions().find(a=>a.name==='autoBeatEdit').args),st:Object.keys(NDS.api.listActions().find(a=>a.name==='setTransition').args)})")
        check('NDS.version 0.7.0; addHits / clearHits for the AI; autoBeatEdit pace / onDrop / peaks; setTransition sections', info['v'] == '0.7.0' and {'addHits', 'clearHits'} <= set(info['acts']) and {'pace', 'onDrop', 'peaks'} <= set(info['abe']) and 'sections' in info['st'], info)
        # ---- music understanding ----
        mi = await pg.evaluate("()=>NDS.ai.assistant.music()")
        secs = mi['sections']; types = [s['type'] for s in secs]; drop = next((s for s in secs if s['type'] == 'drop'), None)
        check('sections: intro first, a drop starting near 7 s (the loud part), each with energy + cut range', types[0] == 'intro' and drop and abs(drop['start'] - 7) < .7 and all('energy' in s and len(s['cut']) == 2 for s in secs), secs)
        check('build detected before the drop (rising energy)', 'build' in types and types.index('build') < types.index('drop'), types)
        e = mi['energy']['values']
        check('energy curve every 0.5 s, low in the intro, high after the drop', mi['energy']['step'] == .5 and len(e) >= 30 and max(e[:8]) < .4 and min(e[16:30]) > .6, e)
        check('firstDrop = the drop after the calm part (not the song start)', mi['firstDrop'] is not None and abs(mi['firstDrop'] - 7) < .7, mi['firstDrop'])
        sp = await pg.evaluate("()=>NDS.ai.assistant.systemPrompt()")
        check('system prompt: sections / pace / onDrop / hits / section transitions + Car preset rules', all(x in sp for x in ['sections', '"pace": "music"', '"onDrop"', 'addHits', '"sections": true', 'first drop', 'static']), sp[:120])
        # ---- energy-paced cuts + hero on the first drop ----
        r = await pg.evaluate("""async()=>{const v=P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start);const d0=undoStack.length;
          await NDS.api.arrangeClips({order:[{clipId:v[0].id,in:0},{clipId:v[1].id,in:0},{clipId:v[2].id},{mediaId:v[0].mediaId,in:3.5},{mediaId:v[1].mediaId,in:1.8},{mediaId:v[2].mediaId,in:0}]});const r0=await NDS.api.autoBeatEdit({dur:12,maxCut:.5,pace:'music',mix:true,peaks:false});const w0=P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start);
          const fd0=NDS.ai.assistant.music().firstDrop;const avg=a=>a.reduce((s,c)=>s+c.dur,0)/Math.max(1,a.length);const pi=w0.filter(c=>c.start+c.dur<=5+1e-3),pd=w0.filter(c=>c.start>=fd0-1e-3);
          const pace={intro:avg(pi),dropAvg:avg(pd),nI:pi.length,nD:pd.length,end:projDur(),gapless:w0.slice(1).every((c,i)=>Math.abs(w0[i].start+w0[i].dur-c.start)<1e-6),inok:w0.every(c=>{const m=media(c.mediaId);return c.in>=-1e-6&&c.in+c.dur*c.speed<=m.dur+1e-3})};while(undoStack.length>d0)undo();
          await NDS.api.arrangeClips({order:[{clipId:v[0].id,in:0},{clipId:v[1].id,in:0},{clipId:v[2].id},{mediaId:v[0].mediaId,in:3.5},{mediaId:v[1].mediaId,in:1.8},{mediaId:v[2].mediaId,in:0}]});const r=await NDS.api.autoBeatEdit({dur:12,maxCut:.5,pace:'music',mix:true,hold:[v[1].id],onDrop:v[1].id,peaks:false});const w=P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start);
          const fd=NDS.ai.assistant.music().firstDrop;const hero=w.find(c=>c.id===v[1].id);          const o=Object.assign(pace,{drop:r.drop,fd,heroStart:hero.start,held:w.filter(c=>c.id===hero.id).length,end2:projDur(),gap2:w.slice(1).every((c,i)=>Math.abs(w[i].start+w[i].dur-c.start)<1e-6)});while(undoStack.length>d0)undo();return o}""")
        check('onDrop: the hero clip starts exactly on the first drop (held whole), still gapless and 12 s', r['drop'] is not None and abs(r['heroStart'] - r['fd']) < .02 and r['held'] == 1 and r['gap2'] and abs(r['end2'] - 12) < .02, r)
        check('pace "music": intro cuts clearly longer than drop cuts', r['nI'] >= 2 and r['nD'] >= 2 and r['intro'] > 1.5 * r['dropAvg'], r)
        check('paced edit is gapless, in range, exactly 12 s', r['gapless'] and r['inok'] and abs(r['end'] - 12) < .02, r)
        # ---- best-moment trimming ----
        r = await pg.evaluate("""async(mid)=>{const m=media(mid);m.ai={v:1,shot:'medium',subject:'box',action:'fast slide',tags:['drift'],energy:5,best:[{t:2.2,why:'peak'}],hook:true};const d0=undoStack.length;
          const v=P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start);
          const r=await NDS.api.autoBeatEdit({dur:6,maxCut:.6,mix:true});const pcs=P.clips.filter(c=>c.type==='video'&&c.mediaId===mid).sort((a,b)=>a.start-b.start).map(c=>({in:c.in,len:c.dur*c.speed}));
          const ov=pcs.some((a,i)=>pcs.some((b,j)=>i<j&&Math.min(a.in+a.len,b.in+b.len)-Math.max(a.in,b.in)>.06));const mot=!!M.get(mid).mot;while(undoStack.length>d0)undo();
          const r2=await NDS.api.autoBeatEdit({dur:6,maxCut:.6,mix:true,peaks:false});const p2=P.clips.filter(c=>c.type==='video'&&c.mediaId===mid).sort((a,b)=>a.start-b.start).map(c=>c.in);while(undoStack.length>d0)undo();delete m.ai;return {trimmed:r.trimmed,pcs,ov,mot,p2}}""", med[1]['id'])
        first = r['pcs'][0] if r['pcs'] else {'in': -9, 'len': 0}
        check('peaks (default with clip notes): first piece shows the analyzed best moment (2.2 s inside its window)', first['in'] - .05 <= 2.2 <= first['in'] + first['len'] + .05 and r['trimmed'] >= 1 and r['mot'], r)
        check('peaks: pieces of one media never overlap in the source; peaks:false keeps the old spread', not r['ov'] and r['p2'] != [x['in'] for x in r['pcs']], r)
        # ---- hits ----
        r = await pg.evaluate("""async()=>{const d0=undoStack.length;await NDS.api.setProject({aspect:'9:16'});const v=P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start);await NDS.api.arrangeClips({order:[{clipId:v[0].id,in:0},{clipId:v[1].id,in:0},{clipId:v[2].id},{mediaId:v[0].mediaId,in:3.5},{mediaId:v[1].mediaId,in:1.8},{mediaId:v[2].mediaId,in:0}]});await NDS.api.autoBeatEdit({dur:12,maxCut:.5,pace:'music',hold:[v[1].id],onDrop:v[1].id,peaks:false});
          const h=await NDS.api.addHits({effect:'flash',firstDrop:true,amount:.8});const t=h.times[0];const hero=P.clips.find(c=>c.id===v[1].id);
          const lum=async tt=>{const u=await NDS.frameAt(tt,90,160,.9);const im=new Image();im.src=u;await im.decode();const c=document.createElement('canvas');c.width=90;c.height=160;const x=c.getContext('2d');x.drawImage(im,0,0);const d=x.getImageData(0,0,90,160).data;let s=0;for(let i=0;i<d.length;i+=4)s+=d[i]+d[i+1]+d[i+2];return s/(d.length/4)/3};
          const at=await lum(t+.02),after=await lum(t+.5);const tl=NDS.api.getTimeline();const n1=tl.hits.length;await NDS.api.clearHits({});const n0=(P.hits||[]).length;await NDS.api.applyPlan(tl);const back=(P.hits||[]).length;
          let many=null;try{await NDS.api.addHits({effect:'shake',at:Array.from({length:20},(_,i)=>i*.5)})}catch(e){many=e.message}
          let bad=null;try{await NDS.api.addHits({effect:'sparkle',at:1})}catch(e){bad=e.message}
          await NDS.api.setTransition({sections:true,type:'gl:CrossZoom',dur:.4});const xt=P.clips.filter(c=>c.xt&&c.xt.type==='gl:CrossZoom').map(c=>c.start);
          const o={t,heroStart:hero.start,at,after,n1,n0,back,many,bad,xt,fd:NDS.ai.assistant.music().firstDrop};while(undoStack.length>d0)undo();return o}""")
        check('addHits firstDrop: one flash snapped onto the hero cut at the drop', abs(r['t'] - r['heroStart']) < .02 and r['n1'] == 1, r)
        check('the flash renders (frame at the hit much brighter than 0.5 s later)', r['at'] > r['after'] + 40, (r['at'], r['after']))
        check('hits round-trip through the timeline JSON; clearHits; max 16; unknown effect rejected', r['n0'] == 0 and r['back'] == 1 and 'max 16' in (r['many'] or '') and 'Unknown hit effect' in (r['bad'] or ''), r)
        check('setTransition sections:true puts the GL transition on the cut at a section change only', len(r['xt']) >= 1 and all(any(abs(x - s['start']) < 1.05 for s in secs[1:]) for x in r['xt']), (r['xt'], secs))
        # ---- media ids passed where clip ids are expected (common model mistake) ----
        r = await pg.evaluate("""async(ids)=>{const d0=undoStack.length;let err=null;try{await NDS.api.applyPlan({actions:[{action:'arrangeClips',args:{order:[{clipId:ids[1],in:.5},{clipId:ids[0]},{clipId:ids[1],in:2}]}},{action:'autoBeatEdit',args:{dur:6,hold:[ids[1]],onDrop:ids[1],peaks:false}},{action:'setRamp',args:{clipId:ids[1],ramp:'hero'}}]})}catch(e){err=e.message}
          const w=P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start).map(c=>({m:c.mediaId,ramp:c.ramp,in:c.in}));while(undoStack.length>d0)undo();return {err,w}}""", [m['id'] for m in med])
        check('media ids used as clip ids are mapped to their clips (arrangeClips, hold, onDrop, setRamp; repeated media = another moment)', r['err'] is None and sum(1 for c in r['w'] if c['m'] == med[1]['id']) >= 2 and any(c['ramp'] == 'hero' for c in r['w']), r)
        # ---- self-review loop (Gemini mock) ----
        await pg.click('#bAI'); await pg.wait_for_timeout(300)
        await pg.evaluate("()=>{document.querySelector('#aiUrl').closest('details').open=true}")
        await pg.select_option('#aiPreset', 'gemini'); await pg.fill('#aiKey', KEY); await pg.click('#aiSave'); await pg.wait_for_timeout(200)
        ui = await pg.evaluate("()=>({r:!!document.querySelector('#aiReview')&&document.querySelector('#aiReview').checked,rr:(document.querySelector('#aiReviewRounds')||{}).value,on:NDS.ai.assistant.review().on})")
        check('"AI reviews its edit" is on by default for a vision model (1 round)', ui == {'r': True, 'rr': '1', 'on': True}, ui)
        vids = await pg.evaluate("()=>P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start).map(c=>({id:c.id,m:c.mediaId}))")
        ids = [m['id'] for m in med]; vm = {v['m']: v['id'] for v in vids}
        analysis = {'clips': [{'mediaId': ids[0], 'shot': 'wide', 'action': 'colour blocks', 'tags': ['static'], 'energy': 2, 'best': [{'t': 1.0}]},
                              {'mediaId': ids[1], 'shot': 'medium', 'action': 'box slides fast', 'tags': ['drift'], 'energy': 5, 'best': [{'t': 2.2}], 'hook': True},
                              {'mediaId': ids[2], 'shot': 'close-up', 'action': 'portrait', 'energy': 3, 'best': [{'t': .5}]}]}
        base_acts = [{'action': 'setProject', 'args': {'aspect': '9:16'}},
                     {'action': 'arrangeClips', 'args': {'order': [{'clipId': vm[ids[0]], 'in': 0.5}, {'clipId': vm[ids[1]], 'in': 1.2}, {'clipId': vm[ids[2]]}]}},
                     {'action': 'autoBeatEdit', 'args': {'dur': 12, 'maxCut': 0.5, 'pace': 'music', 'mix': True, 'hold': [vm[ids[1]]]}}]
        plan = {'summary': 'first try', 'actions': base_acts + [{'action': 'setGrade', 'args': {'all': True, 'grade': 'film'}}]}
        fixed = base_acts[:2] + [{'action': 'autoBeatEdit', 'args': {'dur': 12, 'maxCut': 0.5, 'pace': 'music', 'mix': True, 'hold': [vm[ids[1]]], 'onDrop': vm[ids[1]]}},
                                 {'action': 'setGrade', 'args': {'all': True, 'grade': 'nightcity'}}, {'action': 'addHits', 'args': {'effect': 'flash', 'firstDrop': True}}]
        reviews = []; seen = []
        async def gem(route):
            rq = route.request
            if rq.method == 'OPTIONS':
                await route.fulfill(status=204, headers=CORS); return
            body = json.loads(rq.post_data); sysx = body['systemInstruction']['parts'][0]['text']; seen.append(body)
            if 'REVIEW MODE' in sysx: reply = reviews.pop(0) if reviews else {'ok': True, 'critique': 'fine', 'changes': [], 'actions': []}
            elif 'Analyze these' in json.dumps(body['contents'][0]['parts'][0]): reply = analysis
            else: reply = plan
            await route.fulfill(status=200, headers=CORS, content_type='application/json', body=gem_reply(reply))
        await pg.route('https://generativelanguage.googleapis.com/**', gem)
        async def ask_apply(text):
            await pg.fill('#aiPrompt', text); await pg.click('#aiAsk')
            for _ in range(150):
                await pg.wait_for_timeout(200)
                if await pg.evaluate("()=>!AI.busy"): break
            d0 = await pg.evaluate("()=>undoStack.length")
            await pg.click('#aiApply')
            for _ in range(300):
                await pg.wait_for_timeout(200)
                if await pg.evaluate("()=>!AI.busy&&!!AI.last&&(AI.last.applied||!!AI.last.err)"): break
            return d0, await pg.evaluate("""()=>({review:AI.last.review,applied:AI.last.applied,err:AI.last.err,depth:undoStack.length,ui:(document.querySelector('#aiReviewInfo')||{}).innerText||'',
              grades:[...new Set(P.clips.filter(c=>c.type==='video').map(c=>c.grade))],hits:(P.hits||[]).length,acts:AI.last.actions.map(a=>a.action)})""")
        reviews[:] = [{'ok': False, 'critique': 'The film grade is too warm for night footage and the drift is not on the drop.', 'changes': ['Night city grade instead of film', 'Drift clip moved onto the first drop', 'Flash on the first drop'], 'actions': fixed}]
        d0, st = await ask_apply('make a 12 s phonk reel')
        rv = [s for s in seen if 'REVIEW MODE' in s['systemInstruction']['parts'][0]['text']]
        check('review: one extra request after apply (analysis, edit, review)', len(seen) == 3 and len(rv) == 1, len(seen))
        imgs = [p['inline_data'] for p in rv[0]['contents'][0]['parts'] if 'inline_data' in p] if rv else []
        labels = [p['text'] for p in rv[0]['contents'][0]['parts'] if 'text' in p and p['text'].startswith('t=')] if rv else []
        check('review request: 8 small JPEG frames (216x384) rendered from the edit, each labelled with time / clip / music section', len(imgs) == 8 and all(jpeg_size(i['data']) == (216, 384) for i in imgs) and len(labels) == 8 and any('opening frame' in l for l in labels) and any('first drop' in l for l in labels) and all('music ' in l for l in labels), (len(imgs), labels[:3], [jpeg_size(i['data']) for i in imgs[:2]]))
        um = json.loads(rv[0]['contents'][0]['parts'][0]['text']) if rv else {}
        check('review payload: instruction, applied plan, base timeline (ids), result pieces, music sections', um.get('task') == 'review' and len(um.get('plan', [])) == 4 and um.get('baseTimeline', {}).get('schema') == 'nds.timeline' and len(um.get('result', {}).get('pieces', [])) > 3 and um.get('music', {}).get('sections'), list(um.keys()))
        check('corrected plan applied: night city grade, flash hit, plan list updated', st['applied'] and st['grades'] == ['nightcity'] and st['hits'] == 1 and 'addHits' in st['acts'] and st['review']['status'] == 'changed', st)
        check('"AI reviewed its edit" with the list of changes in the result box', 'AI reviewed its edit' in st['ui'] and 'Night city grade instead of film' in st['ui'] and 'Drift clip moved onto the first drop' in st['ui'], st['ui'])
        check('whole AI edit (incl. review) is one undo step', st['depth'] == d0 + 1, (d0, st['depth']))
        await pg.click('#aiUndo'); await pg.wait_for_timeout(300)
        und = await pg.evaluate("()=>({g:[...new Set(P.clips.filter(c=>c.type==='video').map(c=>c.grade))],h:(P.hits||[]).length})")
        check('Undo AI edit restores the state before the AI edit', und['h'] == 0 and 'nightcity' not in und['g'] and 'film' not in und['g'], und)
        # 2 rounds: the second review says ok -> stops
        await pg.evaluate("()=>{AI.cfg.reviewRounds=2;renderLeft()}")
        seen.clear(); reviews[:] = [{'ok': False, 'critique': 'grade', 'changes': ['Night city grade'], 'actions': base_acts + [{'action': 'setGrade', 'args': {'all': True, 'grade': 'nightcity'}}]}, {'ok': True, 'critique': 'Looks right now.', 'changes': [], 'actions': []}]
        d0, st = await ask_apply('again')
        n_rv = sum(1 for s in seen if 'REVIEW MODE' in s['systemInstruction']['parts'][0]['text'])
        check('2 rounds: the second review sees the corrected edit and approves it (2 review requests, changes kept)', n_rv == 2 and st['review']['rounds'] == 2 and st['review']['status'] == 'changed' and st['grades'] == ['nightcity'], (n_rv, st['review']))
        await pg.click('#aiUndo'); await pg.wait_for_timeout(300)
        await pg.evaluate("()=>{AI.cfg.reviewRounds=1}")
        # review says ok
        seen.clear(); reviews[:] = [{'ok': True, 'critique': 'Strong hook, drift on the drop.', 'changes': [], 'actions': []}]
        d0, st = await ask_apply('again')
        check('review ok: nothing changed, "no changes needed" shown', st['review']['status'] == 'ok' and st['grades'] == ['film'] and 'no changes needed' in st['ui'], st)
        await pg.click('#aiUndo'); await pg.wait_for_timeout(300)
        # correction that fails -> previous version kept
        seen.clear(); reviews[:] = [{'ok': False, 'critique': 'x', 'changes': ['bad fix'], 'actions': base_acts + [{'action': 'setGrade', 'args': {'clipId': 'nope', 'grade': 'nightcity'}}]}]
        d0, st = await ask_apply('again')
        check('failed correction: the first version stays applied, review marked failed with a note', st['applied'] and st['grades'] == ['film'] and st['review']['status'] == 'failed' and 'previous version was kept' in (st['review'].get('note') or '') and st['depth'] == d0 + 1, st)
        await pg.click('#aiUndo'); await pg.wait_for_timeout(300)
        # review off
        await pg.click('#aiReview'); await pg.wait_for_timeout(100)
        seen.clear(); d0, st = await ask_apply('again')
        check('review off: no review request, no review block', not any('REVIEW MODE' in s['systemInstruction']['parts'][0]['text'] for s in seen) and st['review'] is None and st['ui'] == '', (len(seen), st['review']))
        await pg.click('#aiUndo'); await pg.wait_for_timeout(300)
        await pg.click('#aiReview'); await pg.wait_for_timeout(100)
        # text-only model: vision off by default -> no review
        on = await pg.evaluate("()=>{const k=deep(AI.cfg);AI.cfg.url='https://api.groq.com/openai/v1';AI.cfg.model='openai/gpt-oss-120b';AI.cfg.vision=null;const r=NDS.ai.assistant.review().on;Object.assign(AI.cfg,k);return r}")
        check('no review for a text-only model (vision off)', on is False)
        leak = await pg.evaluate(f"()=>{{const k='{KEY}';return JSON.stringify(deep(P)).includes(k)||(localStorage.getItem('nds-ai-cfg')||'').includes(k)}}")
        check('key not in project or settings; not logged', not leak and not any(KEY in l for l in logs))
        check('no page errors', not errs, errs[:3])
        await b.close()
    print('ALL OK' if ok else 'SOME FAILED')
asyncio.run(main())
