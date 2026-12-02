"""v0.5.1 tests: AI assistant robustness with free / small models (Groq etc.): tolerant JSON parsing (markdown fences,
<think> blocks, prose around JSON, trailing commas), action-name aliases and flattened args, clipId "all" / arrays,
JSON-mode fallback on json_validate_failed, 429 retry, partial apply (failed action unchecked), provider presets,
autoBeatEdit dur/maxCut, setTransition drops/at, music beats + drops in the request, addText dur with a template."""
import asyncio, json, os, subprocess
from playwright.async_api import async_playwright
ED = os.environ.get('NDS_ED', 'file:///workspace/work/editor/editor.html')
HERE = '/workspace/work/editor'
BEATS = f'{HERE}/beats.wav'
if not os.path.exists(BEATS):  # 8 s kick-like pulse at 120 BPM with a louder second half (a "drop" at 4 s)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', "aevalsrc='(0.35+0.6*gte(t,4))*sin(2*PI*55*t)*exp(-18*mod(t,0.5))':s=44100:d=8", BEATS], check=True)
async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + name, extra)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg = await b.new_page(viewport={'width': 1440, 'height': 900}); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(ED); await pg.wait_for_timeout(1200)
        await pg.set_input_files('#fileIn', [f'{HERE}/scenes.webm', f'{HERE}/move.webm', f'{HERE}/portrait.webm', BEATS]); await pg.wait_for_timeout(3500)
        tl = await pg.evaluate("()=>NDS.api.getTimeline()")
        vids = [c['id'] for c in sorted([c for c in tl['clips'] if c['type'] == 'video'], key=lambda c: c['start'])]
        # ---- parser ----
        cases = {
          'fenced': '```json\n{"summary":"s","actions":[{"action":"setProject","args":{"aspect":"9:16"}}]}\n```',
          'think': '<think>maybe {"x":1} first</think>\n{"summary":"s","actions":[{"action":"setProject","args":{"aspect":"9:16"}}]}',
          'prose': 'Sure! Here is the plan:\n{"summary":"s","actions":[{"action":"setProject","args":{"aspect":"9:16"},},]}\nEnjoy.',
          'alias': '{"actions":[{"action":"set_aspect_ratio","args":{"aspect":"9:16"}},{"action":"addTransition","clipId":"X","type":"gl:WhipPan"},{"setGrade":{"clip_id":"all","grade":"nightcity"}},{"name":"NDS.api.addText","arguments":"{\\"text\\":\\"GT86\\"}"}]}',
          'bare': '[{"action":"setRamp","args":{"clipIds":["A","B"],"ramp":"hero"}},{"action":"setRamp","args":{"clipId":["C"],"ramp":"hero"}}]',
          'nested': '{"result":{"plan":[{"action":"seek","args":{"time":1}}]},"summary":"n"}',
          'bad': '{"summary":"x","actions":[{"action":"deleteEverything","args":{}},{"action":"export","args":{}}]}'}
        r = await pg.evaluate("(cs)=>{const o={};for(const k in cs){try{o[k]=parseAiContent(cs[k])}catch(e){o[k]=e.message}}return o}", cases)
        for k in ['fenced', 'think', 'prose']:
            check(f'parses {k} JSON', isinstance(r[k], dict) and [a['action'] for a in r[k]['actions']] == ['setProject'], r[k])
        al = r['alias']['actions']
        check('aliases + flattened / snake_case / string args normalised', [a['action'] for a in al] == ['setProject', 'setTransition', 'setGrade', 'addText'] and al[1]['args'] == {'clipId': 'X', 'type': 'gl:WhipPan'} and al[2]['args'] == {'clipId': 'all', 'grade': 'nightcity'} and al[3]['args'] == {'text': 'GT86'} and all(a['ok'] for a in al), al)
        check('alias shown as renamed', al[0]['renamed'] == 'set_aspect_ratio')
        bl = r['bare']['actions']
        check('single-clip action with clipIds[] / clipId[] expands per clip', [a['args'].get('clipId') for a in bl] == ['A', 'B', 'C'] and all(a['action'] == 'setRamp' for a in bl), bl)
        check('nested plan found', [a['action'] for a in r['nested']['actions']] == ['seek'])
        check('unknown action and export flagged', [a['ok'] for a in r['bad']['actions']] == [False, False])
        # ---- clipId "all" in the command layer ----
        n = await pg.evaluate("async()=>{const r=await NDS.api.setGrade({clipId:'all',grade:'nightcity'});NDS.api.undo();return r.count}")
        check('clipId:"all" means all:true', n == 3, n)
        g = await pg.evaluate("async()=>{const o=[];await NDS.api.setGrade({all:true,grade:'Night city'});o.push(P.clips.find(c=>c.type==='video').grade);NDS.api.undo();await NDS.api.setGrade({all:true,grade:'night'});const c=P.clips.find(c=>c.type==='video');o.push(c.filter,c.grade);NDS.api.undo();return o}")
        check('setGrade accepts display names and a filter name given as grade', g == ['nightcity', 'night', 'none'], g)
        # ---- autoBeatEdit dur / maxCut, transitions on drops / at ----
        depth = await pg.evaluate("()=>undoStack.length")
        res = await pg.evaluate("""async()=>{await NDS.api.setProject({aspect:'9:16'});const r=await NDS.api.autoBeatEdit({dur:5,maxCut:1});
          const v=P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start);const end=Math.max(...v.map(c=>c.start+c.dur));
          const gaps=v.slice(1).every((c,i)=>Math.abs(v[i].start+v[i].dur-c.start)<1e-6);const mu=P.clips.find(c=>c.type==='audio');
          const t=await NDS.api.setTransition({at:[2],type:'gl:CrossZoom',dur:.3});const d=await NDS.api.setTransition({drops:true,type:'gl:WhipPan'}).catch(e=>({err:e.message}));
          return {r,end,gaps,maxd:Math.max(...v.map(c=>c.dur)),mu:[mu.start,mu.dur,mu.fadeOut],dur:projDur(),t,d,ids:v.map(c=>c.id),info:musicInfo()}}""")
        check('autoBeatEdit dur: video ends at dur, back-to-back, music trimmed + fade', abs(res['end'] - 5) < .02 and res['gaps'] and abs(res['dur'] - 5) < .02 and abs(res['mu'][1] - 5) < .02 and res['mu'][2] > 0, (res['end'], res['mu'], res['dur']))
        check('autoBeatEdit maxCut splits long clips, returns clipIds in order', res['maxd'] <= 1.0 + 1e-3 and res['r']['clipIds'] == res['ids'] and len(res['ids']) >= 5, (res['maxd'], len(res['ids'])))
        check('setTransition at: picks the cut nearest the time', res['t']['count'] == 1 and len(res['t']['clipIds']) == 1, res['t'])
        check('setTransition drops:true applies to cuts near music drops (or explains)', ('count' in res['d'] and res['d']['count'] >= 1) or 'No drops' in res['d'].get('err', ''), res['d'])
        check('musicInfo has beats + drops in timeline seconds', res['info'] and len(res['info']['beats']) > 3 and isinstance(res['info']['drops'], list) and all(0 <= x <= 5 for x in res['info']['beats']), res['info'] and res['info']['beats'][:5])
        await pg.evaluate(f"()=>{{while(undoStack.length>{depth})undo()}}")
        tx = await pg.evaluate("async()=>{const r=await NDS.api.addText({text:'GT86',template:'glitchTitle',start:0,dur:1.5});const d=clip(r.clipId).dur;NDS.api.undo();return d}")
        check('addText: explicit dur wins over the template', abs(tx - 1.5) < 1e-6, tx)
        # ---- provider: presets, JSON-mode fallback, 429 retry, partial apply ----
        await pg.click('#bAI'); await pg.wait_for_timeout(300)
        if not await pg.evaluate("()=>document.querySelector('#aiUrl').offsetParent!==null"):
            await pg.click('#leftBody details.sec summary:has-text("Provider settings")')
        await pg.select_option('#aiPreset', 'groq')
        pv = await pg.evaluate("()=>[aiUrl.value,aiModel.value,document.querySelector('#aiKeyLink').innerText]")
        check('Groq preset fills base URL + model and links the free key page', pv[0] == 'https://api.groq.com/openai/v1' and pv[1] == 'openai/gpt-oss-120b' and 'console.groq.com/keys' in pv[2], pv)
        await pg.fill('#aiKey', 'gsk-test-KEY-123'); await pg.click('#aiSave'); await pg.wait_for_timeout(200)
        check('preset select reflects saved URL', await pg.evaluate("()=>document.querySelector('#aiPreset').value") == 'groq')
        seen = []
        state = {'n': 0}
        reply = {'summary': 'grade + bad + title', 'actions': [
            {'action': 'setGrade', 'args': {'all': True, 'grade': 'nightcity'}},
            {'action': 'setRamp', 'args': {'clipId': 'nope', 'ramp': 'hero'}},
            {'action': 'addText', 'args': {'text': 'GT86', 'template': 'glitchTitle', 'start': 0, 'dur': 1.5}}]}
        async def handle(route):
            rq = route.request; body = json.loads(rq.post_data); seen.append(body); state['n'] += 1
            if state['n'] == 1:
                await route.fulfill(status=429, headers={'retry-after': '0.2', 'Access-Control-Allow-Origin': '*'}, content_type='application/json', body='{"error":{"message":"rate limited"}}'); return
            if 'response_format' in body:
                await route.fulfill(status=400, headers={'Access-Control-Allow-Origin': '*'}, content_type='application/json', body=json.dumps({'error': {'message': 'Failed to validate JSON.', 'code': 'json_validate_failed', 'failed_generation': ''}})); return
            await route.fulfill(status=200, headers={'Access-Control-Allow-Origin': '*'}, content_type='application/json', body=json.dumps({'choices': [{'message': {'role': 'assistant', 'content': '```json\n' + json.dumps(reply) + '\n```'}}]}))
        await pg.route('https://api.groq.com/**', handle)
        await pg.fill('#aiPrompt', 'night city grade and a glitch title'); await pg.click('#aiAsk')
        for _ in range(50):
            await pg.wait_for_timeout(200)
            if await pg.evaluate("()=>!AI.busy"): break
        st = await pg.evaluate("()=>({err:AI.err,n:AI.last&&AI.last.actions.length})")
        check('429 retried, json_validate_failed retried without response_format, fenced reply parsed', st['err'] is None and st['n'] == 3 and len(seen) == 3 and 'response_format' in seen[1] and 'response_format' not in seen[2], (st, len(seen)))
        um = json.loads(seen[-1]['messages'][1]['content'])
        check('request carries music beats/drops + timeline', um.get('music') and len(um['music']['beats']) > 3 and um['timeline']['schema'] == 'nds.timeline')
        check('system prompt names the reel recipe and all:true rule', all(x in seen[-1]['messages'][0]['content'] for x in ['autoBeatEdit with dur', '"all": true', 'drops']))
        await pg.click('#aiApply'); await pg.wait_for_timeout(500)
        f = await pg.evaluate("()=>({applied:AI.last.applied,on:AI.last.actions.map(a=>a.on),err:AI.last.err,txt:P.clips.filter(c=>c.type==='text').length})")
        check('failed action unchecked, nothing applied, clear message', not f['applied'] and f['on'] == [True, False, True] and 'Action 2 failed' in (f['err'] or '') and f['txt'] == 0, f)
        await pg.click('#aiApply'); await pg.wait_for_timeout(500)
        f2 = await pg.evaluate("()=>({applied:AI.last.applied,txt:P.clips.filter(c=>c.type==='text').length,g:P.clips.filter(c=>c.type==='video').every(c=>c.grade==='nightcity')})")
        check('second Apply applies the rest', f2['applied'] and f2['txt'] == 1 and f2['g'], f2)
        check('no page errors', not errs, errs[:3])
        await b.close()
    print('ALL OK' if ok else 'SOME FAILED')
asyncio.run(main())
