"""Real-provider test of the v0.7 AI tab (vision + music sections + self-review). Clips are named neutrally (clip1..clip5), so the model has to look.
Usage: python3 ai_vision_test.py <model> <gemini|groq> [tag] [vision=1]
The browser's request is forwarded from the sandbox (page.route) so the connector key is injected on the wire; the page itself
only holds a placeholder key. Gemini goes to the native generateContent endpoint unchanged (inline_data frames)."""
import asyncio, json, glob, sys, os, requests, time
from playwright.async_api import async_playwright
ED = 'file:///workspace/work/editor/editor.html'
HERE = os.environ.get('NDS_CLIPS', '/workspace/work/reels/ai-test/v7')  # src/shot1..9.mp4 + src/music.mp3
OUT = HERE + '/run'
FILES = sorted(glob.glob(f'{HERE}/src/shot*.mp4')) + [f'{HERE}/src/music.mp3']
MODEL = sys.argv[1]; PROV = sys.argv[2]; TAG = sys.argv[3] if len(sys.argv) > 3 else PROV + '_' + MODEL.replace('/', '_')
VISION = (sys.argv[4] if len(sys.argv) > 4 else '1') == '1'
INSTR = "Make a 15 second 9:16 phonk car reel with the best drift moments, fast cuts on the drops, speed ramps on the drifts, GL transitions only on section changes, Night city grade, and a short glitch title at the start."
ROUNDS = int(os.environ.get('NDS_ROUNDS', '2'))
CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST,OPTIONS'}
def log(*a):
    print(*a, flush=True)
async def main():
    reqs = []
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg = await b.new_page(viewport={'width': 1440, 'height': 900}); errs = []; logs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: logs.append(m.text))
        async def fwd(route):
            rq = route.request
            if rq.method == 'OPTIONS':
                await route.fulfill(status=204, headers=CORS); return
            body = rq.post_data; ob = json.loads(body)
            n_img = json.dumps(ob).count('inline_data') + json.dumps(ob).count('image_url')
            hdr = {'Content-Type': 'application/json'}
            if PROV == 'groq': hdr['Authorization'] = 'Bearer ' + os.environ.get('GROQ_API_KEY', 'x')  # replaced on the wire by the connector
            t = time.time()
            def go(): return requests.post(rq.url, data=body, headers=hdr, timeout=240)
            r = await asyncio.get_event_loop().run_in_executor(None, go)
            for _w in range(int(os.environ.get('NDS_HOLD503', '4'))):  # test harness: hold 503 "high demand" here with a long backoff instead of letting the page burn retries
                if r.status_code != 503: break
                log('  503 held, waiting', 40 * (_w + 1), 's'); await asyncio.sleep(40 * (_w + 1)); r = await asyncio.get_event_loop().run_in_executor(None, go)
            kind = 'review' if 'REVIEW MODE' in body else ('analysis' if 'Analyze these' in body else 'edit')
            reqs.append({'kind': kind, 'url': rq.url.split('?')[0], 'images': n_img, 'bytes': len(body), 'status': r.status_code, 's': round(time.time() - t, 1)})
            if kind == 'review':
                import base64
                k = sum(1 for x in reqs if x['kind'] == 'review'); imgs = [p['inline_data']['data'] for c in ob.get('contents', []) for p in c['parts'] if 'inline_data' in p]
                labels = [p['text'] for c in ob.get('contents', []) for p in c['parts'] if 'text' in p and p['text'].startswith('t=')]
                for i, d in enumerate(imgs): open(f'{OUT}/review{k}_{i}.jpg', 'wb').write(base64.b64decode(d))
                open(f'{OUT}/review{k}_labels.txt', 'w').write('\n'.join(labels) + '\n\nREPLY:\n' + r.text[:6000])
            log('request', reqs[-1])
            await route.fulfill(status=r.status_code, body=r.text, headers=dict(CORS, **{'Content-Type': 'application/json'}))
        await pg.route('https://generativelanguage.googleapis.com/**' if PROV == 'gemini' else 'https://api.groq.com/**', fwd)
        await pg.goto(ED); await pg.wait_for_timeout(1200)
        await pg.set_input_files('#fileIn', FILES)
        for _ in range(120):
            await pg.wait_for_timeout(500)
            if await pg.evaluate('()=>P.media.length') >= len(FILES): break
        await pg.wait_for_timeout(1500)
        await pg.click('#bAI'); await pg.wait_for_timeout(300)
        await pg.evaluate("()=>{document.querySelector('#aiUrl').closest('details').open=true}")
        await pg.select_option('#aiPreset', PROV); await pg.fill('#aiModel', MODEL); await pg.fill('#aiKey', 'placeholder-key-not-real'); await pg.click('#aiSave'); await pg.wait_for_timeout(200)
        await pg.evaluate(f"()=>{{AI.cfg.review=true;AI.cfg.reviewRounds={ROUNDS}}}")
        vis_default = await pg.evaluate("()=>document.querySelector('#aiVision').checked")
        if vis_default != VISION: await pg.click('#aiVision')
        log('vision default', vis_default, '-> using', VISION, 'style', await pg.evaluate("()=>AI.cfg.style"))
        await pg.fill('#aiPrompt', INSTR); t = time.time(); await pg.click('#aiAsk')
        for _ in range(1200):
            await pg.wait_for_timeout(300)
            st = await pg.evaluate("()=>({busy:AI.busy,err:AI.err,has:!!AI.last,stage:AI.stage})")
            if not st['busy']: break
        log('ask took', round(time.time() - t, 1), 's', st)
        last = await pg.evaluate("()=>AI.last"); notes = await pg.evaluate("()=>NDS.ai.assistant.notes()")
        out = {'model': MODEL, 'provider': PROV, 'instruction': INSTR, 'vision_toggle': VISION, 'last': last, 'err': st['err'], 'requests': reqs, 'notes': notes}
        json.dump(out, open(f'{OUT}/ai_{TAG}.json', 'w'), indent=1)
        for n in notes: log('NOTE', n['name'], '|', n['shot'], '|', n['action'], '| energy', n['energy'], '| tags', n['tags'], '| best', n['best'], '| hook', n['hook'])
        if not last: log('ERR', st['err']); await b.close(); return
        log('VISION', last.get('vision')); log('SUMMARY', last['summary'])
        for i, a in enumerate(last['actions']): log(i + 1, a['action'], json.dumps(a['args']), '' if a['ok'] else a['err'])
        for attempt in range(4):
            await pg.evaluate("()=>{if(AI.last)AI.last.err=null}")
            await pg.click('#aiApply')
            for _ in range(1200):
                await pg.wait_for_timeout(500)
                if await pg.evaluate("()=>!AI.busy&&!!AI.last&&(AI.last.applied||!!AI.last.err)"): break
            ap = await pg.evaluate("()=>({applied:!!AI.last.applied,err:AI.last.err,review:AI.last.review})")
            log('apply', attempt, ap, await pg.evaluate("()=>AI.last.actions.map((a,i)=>a.err?(i+1)+' '+a.action+': '+a.err:null).filter(Boolean)"))
            if ap['applied'] or not await pg.evaluate("()=>!!document.querySelector('#aiApply')&&!document.querySelector('#aiApply').disabled"): break
        last2 = await pg.evaluate("()=>({review:AI.last.review,actions:AI.last.actions.map(a=>({action:a.action,args:a.args,ok:a.ok})),base:AI.last.base})")
        json.dump({'first_plan': last['actions'], 'final': last2, 'requests': reqs}, open(f'{OUT}/review_{TAG}.json', 'w'), indent=1)
        log('REVIEW', json.dumps(last2['review']))
        for i, a in enumerate(last2['actions']): log(' final', i + 1, a['action'], json.dumps(a['args']))
        tl = await pg.evaluate('()=>NDS.api.getTimeline()')
        json.dump(tl, open(f'{OUT}/tl_{TAG}.json', 'w'), indent=1)
        log('aspect', tl['aspect'], 'duration', tl['duration'])
        names = {m['id']: m['name'] for m in tl['media']}
        for c in sorted(tl['clips'], key=lambda c: (c['trackId'], c['start'])):
            log(' ', c['type'], names.get(c.get('mediaId'), c.get('text')), round(c['start'], 2), round(c['dur'], 2), {k: v for k, v in c.items() if k in ('ramp', 'xt', 'grade', 'in', 'mblur', 'template', 'fadeOut')})
        await pg.screenshot(path=f'{OUT}/shot_{TAG}.png')
        log('pageerrors', errs[:5]); log('placeholder key in console logs', any('placeholder-key' in l for l in logs))
        await b.close()
asyncio.run(main())
