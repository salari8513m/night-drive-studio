"""v0.3.0 tests: GL Transitions (compile, preview, export, frameAt), panel search/favorites,
auto beat edit, speed presets, copy/paste look, apply-to-all-cuts, grades, export presets."""
import asyncio, base64, subprocess, io, os
from playwright.async_api import async_playwright
from PIL import Image, ImageStat
ED = 'file:///workspace/work/editor/editor.html'
HERE = '/workspace/work/editor'
MUSIC = '/workspace/work/reels/music/luna_bala.mp3'

def img_of(data_url):
    return Image.open(io.BytesIO(base64.b64decode(data_url.split(',')[1]))).convert('RGB')
def mean(im): return sum(ImageStat.Stat(im).mean) / 3
def diff(a, b):
    from PIL import ImageChops
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3

async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + name, extra)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg = await b.new_page(viewport={'width': 1440, 'height': 900}); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(ED); await pg.wait_for_timeout(1200)
        n = await pg.evaluate("()=>GLT.length")
        check('GL library bundled (40-60)', 40 <= n <= 60, n)
        check('WebGL available', await pg.evaluate("()=>glInit()"))
        bad = await pg.evaluate("()=>GLT.filter(g=>!glProg(g[0])).map(g=>g[0])")
        check('all GL shaders compile', not bad, bad)
        check('GL entries in XT with groups', await pg.evaluate("()=>Object.keys(XT).filter(k=>k.startsWith('gl:')&&XT_GROUPS.includes(XTG[k])).length") == n)
        await pg.set_input_files('#fileIn', [f'{HERE}/test.webm']); await pg.wait_for_timeout(2500)
        # two clips with a GL cut at t=2
        await pg.evaluate("""()=>{const v=P.clips.find(c=>c.type==='video');v.fx.vignette=0;sel=v.id;seek(2);splitAtPlayhead();
          const B=P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start)[1];B.flipH=true;B.filter='cyber';B.xt={type:'gl:CrossZoom',dur:1};sel=B.id;changed()}""")
        fa = img_of(await pg.evaluate("()=>NDS.frameAt(1.3,320,180,.9)"))
        fb = img_of(await pg.evaluate("()=>NDS.frameAt(2.7,320,180,.9)"))
        fm = img_of(await pg.evaluate("()=>NDS.frameAt(2.0,320,180,.9)"))
        check('frameAt GL mid-transition non-black', mean(fm) > 20, round(mean(fm), 1))
        check('frameAt GL frame differs from outgoing and incoming', diff(fm, fa) > 8 and diff(fm, fb) > 8, (round(diff(fm, fa), 1), round(diff(fm, fb), 1)))
        # fallback (no WebGL) -> dissolve, still non-black and blended
        fd = img_of(await pg.evaluate("async()=>{GLX.ok=false;const d=await NDS.frameAt(2.0,320,180,.9);GLX.ok=null;return d}"))
        check('no-WebGL fallback renders a dissolve', mean(fd) > 20 and diff(fd, fa) > 4 and diff(fd, fb) > 4, round(mean(fd), 1))
        # preview canvas
        await pg.evaluate("()=>{seek(2.0)}"); await pg.wait_for_timeout(600)
        pm = await pg.evaluate("()=>{const d=pctx.getImageData(0,0,pv.width,pv.height).data;let s=0;for(let i=0;i<d.length;i+=40)s+=d[i]+d[i+1]+d[i+2];return s/(d.length/40)/3}")
        check('preview canvas shows GL transition (non-black)', pm > 20, round(pm, 1))
        # panel: tiles, search, groups, favorites
        await pg.click('#tabs button[title="Transitions"]'); await pg.wait_for_timeout(900)
        total = await pg.evaluate("()=>document.querySelectorAll('#leftBody .tiles.main .tile').length")
        builtin = await pg.evaluate("()=>Object.keys(XT).filter(k=>k!=='none'&&!k.startsWith('gl:')).length")
        check('transitions panel lists built-in + GL tiles', total == n + builtin, (total, builtin))
        drawn = await pg.evaluate("""()=>{const t=[...document.querySelectorAll('#leftBody .tiles.main .tile')].find(x=>x.querySelector('.glb'));t.scrollIntoView();return new Promise(r=>setTimeout(()=>{const c=t.querySelector('canvas').getContext('2d').getImageData(0,0,160,90).data;let s=0;for(let i=0;i<c.length;i+=16)s+=c[i]+c[i+1]+c[i+2];r(s/(c.length/16)/3)},700))}""")
        check('GL preview tile animates (non-black)', drawn > 15, round(drawn, 1))
        await pg.fill('#leftBody input[type=search]', 'zoom'); await pg.wait_for_timeout(200)
        vis = await pg.evaluate("()=>[...document.querySelectorAll('#leftBody .tiles.main .tile')].filter(t=>t.style.display!=='none').map(t=>t.textContent)")
        check('search "zoom" filters tiles', 3 <= len(vis) < total and all('zoom' in v.lower() for v in vis), vis)
        await pg.fill('#leftBody input[type=search]', 'qqqqzz'); await pg.wait_for_timeout(200)
        check('search with no match shows empty note', await pg.evaluate("()=>[...document.querySelectorAll('#leftBody .empty')].some(e=>e.style.display!=='none')"))
        await pg.fill('#leftBody input[type=search]', ''); await pg.wait_for_timeout(200)
        await pg.click('#leftBody .chiprow >> text=GL Transitions'); await pg.wait_for_timeout(300)
        gl = await pg.evaluate("()=>[...document.querySelectorAll('#leftBody .tiles.main .tile')].map(t=>!!t.querySelector('.glb'))")
        check('GL group chip shows only GL tiles', len(gl) == n and all(gl), len(gl))
        await pg.click('#leftBody .chiprow >> text=Glitch'); await pg.wait_for_timeout(300)
        gcount = await pg.evaluate("()=>document.querySelectorAll('#leftBody .tiles.main .tile').length")
        check('Glitch group chip filters', 0 < gcount < 20, gcount)
        await pg.click('#leftBody .chiprow >> text=All'); await pg.wait_for_timeout(300)
        await pg.locator('#leftBody .tiles.main .tile').nth(5).hover()
        await pg.locator('#leftBody .tiles.main .tile .star').nth(5).click(); await pg.wait_for_timeout(300)
        check('favorite star saves', await pg.evaluate("()=>(PREFS.fav.xt||[]).length===1"))
        check('Favorites row appears', await pg.evaluate("()=>[...document.querySelectorAll('#leftBody h4')].some(h=>h.textContent.includes('Favorites'))"))
        # click a GL tile -> applies to selected cut, shows in Recent
        await pg.evaluate("()=>{const B=P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start)[1];sel=B.id;renderAll()}")
        await pg.fill('#leftBody input[type=search]', 'swirl'); await pg.wait_for_timeout(200)
        await pg.locator('#leftBody .tiles.main .tile:visible').first.click(); await pg.wait_for_timeout(300)
        xt = await pg.evaluate("()=>P.clips.find(c=>c.id===sel).xt.type")
        check('clicking GL tile sets the cut transition', xt == 'gl:Swirl', xt)
        check('Recent row records it', await pg.evaluate("()=>(PREFS.recent.xt||[])[0]==='gl:Swirl'"))
        await pg.fill('#leftBody input[type=search]', '')
        # apply to all cuts
        await pg.evaluate("()=>{const B=P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start)[1];sel=B.id;seek(3);splitAtPlayhead();sel=B.id;changed();applyXtAll('gl:Cube',.5)}")
        cuts = await pg.evaluate("()=>P.clips.filter(c=>c.xt&&c.xt.type==='gl:Cube').length")
        check('apply transition to all cuts', cuts == 2, cuts)
        # export (WebM) and check a mid-transition frame
        await pg.evaluate("()=>{P.clips.forEach(c=>{if(c.xt.type!=='none')c.xt={type:'gl:CrossZoom',dur:.8}});changed();runExport({mime:pickMime('webm'),ext:'webm',short:360,fps:30,q:'med',name:'t5'})}")
        for i in range(40):
            await pg.wait_for_timeout(1000)
            if not await pg.evaluate("()=>exporting"): break
        await pg.wait_for_timeout(800)
        res = await pg.evaluate("""async()=>{const v=document.querySelector('#mbox video');if(!v)return document.querySelector('#mbox').innerText;const r=await fetch(v.src);const u=new Uint8Array(await (await r.blob()).arrayBuffer());let s='';for(let i=0;i<u.length;i+=8192)s+=String.fromCharCode.apply(null,u.subarray(i,i+8192));return btoa(s)}""")
        if res and len(res) > 1000:
            open(f'{HERE}/out5.webm', 'wb').write(base64.b64decode(res))
            fr = []
            for t in ('1.2', '2.0', '2.6'):
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', t, '-i', f'{HERE}/out5.webm', '-frames:v', '1', f'/tmp/t5_{t}.png'])
                fr.append(Image.open(f'/tmp/t5_{t}.png').convert('RGB') if os.path.exists(f'/tmp/t5_{t}.png') else None)
            good = all(fr)
            check('export frames decoded', good)
            if good:
                check('export GL mid-transition frame non-black', mean(fr[1]) > 20, round(mean(fr[1]), 1))
                check('export GL frame blends (differs from both sides)', diff(fr[1], fr[0]) > 6 and diff(fr[1], fr[2]) > 6, (round(diff(fr[1], fr[0]), 1), round(diff(fr[1], fr[2]), 1)))
        else:
            check('export', False, str(res)[:200])
        await pg.evaluate("()=>closeModal()")
        # export presets in dialog
        await pg.click('#bExport'); await pg.wait_for_timeout(300)
        txt = await pg.evaluate("()=>document.querySelector('#mbox').innerText")
        check('export presets listed', all(s in txt for s in ['Reel / Short', 'YouTube 1080p', 'Square']), '')
        await pg.click('#mbox .expre button >> nth=0'); await pg.wait_for_timeout(150)
        info = await pg.evaluate("()=>document.querySelector('#mbox').innerText")
        check('Reel preset -> 1080x1920', '1080×1920' in info)
        await pg.evaluate("()=>closeModal()")
        # speed presets + ramp
        await pg.evaluate("()=>{const v=P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start)[0];sel=v.id;renderAll()}")
        d0 = await pg.evaluate("()=>clip(sel).dur")
        await pg.click('#bSpeed'); await pg.wait_for_timeout(200)
        await pg.click('.pop >> text=2×'); await pg.wait_for_timeout(200)
        sp = await pg.evaluate("()=>[clip(sel).speed,clip(sel).dur]")
        check('toolbar Speed 2× preset', sp[0] == 2 and abs(sp[1] - d0 / 2) < 1e-3, sp)
        await pg.click('#props .seg >> text=0.5×'); await pg.wait_for_timeout(200)
        check('properties 0.5× preset', await pg.evaluate("()=>clip(sel).speed") == 0.5)
        await pg.evaluate("()=>rampPreset('hero')")
        check('ramp preset', await pg.evaluate("()=>clip(sel).ramp") == 'hero')
        # copy / paste look + grade
        await pg.evaluate("()=>{const v=clip(sel);v.filter='noir';v.grade='silver';v.fx.vignette=.7;v.bright=.2;copyLook();const o=P.clips.filter(c=>c.type==='video'&&c.id!==v.id)[0];sel=o.id;pasteLook(false)}")
        lk = await pg.evaluate("()=>{const c=clip(sel);return [c.filter,c.grade,c.fx.vignette,c.bright]}")
        check('copy/paste look', lk == ['noir', 'silver', 0.7, 0.2], lk)
        g1 = img_of(await pg.evaluate("async()=>{const c=clip(sel);c.filter='none';c.grade='none';c.fx.vignette=0;c.bright=0;c.xt={type:'none',dur:.5};return NDS.frameAt(c.start+.2,320,180,.9)}"))
        g2 = img_of(await pg.evaluate("async()=>{const c=clip(sel);c.grade='silver';return NDS.frameAt(c.start+.2,320,180,.9)}"))
        sat = lambda im: ImageStat.Stat(im.convert('HSV')).mean[1]
        check('color grade (Silver noir) desaturates', sat(g2) < sat(g1) * 0.3, (round(sat(g1), 1), round(sat(g2), 1)))
        # auto beat edit on real music
        await pg.evaluate("()=>{P.clips=P.clips.filter(c=>c.type!=='video');P.clips=P.clips.filter(c=>c.type!=='audio');changed()}")
        await pg.set_input_files('#fileIn', [MUSIC]); await pg.wait_for_timeout(4000)
        r = await pg.evaluate("""()=>{const m=P.media.find(m=>m.name==='test.webm');const c=addToTimeline(m,0);const a=P.clips.find(c=>c.type==='audio');a.dur=8;sel=null;changed();return autoBeatEdit()}""")
        info = await pg.evaluate("()=>{const v=P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start);const mk=P.markers.filter(m=>m.beat).map(m=>m.t);return {n:v.length,cuts:v.slice(1).map(c=>c.start),onbeat:v.slice(1).every(c=>mk.some(t=>Math.abs(t-c.start)<1e-6))}}")
        check('Auto beat edit cuts the clip on beats', r and info['n'] >= 3 and info['onbeat'], (r, info['n'], [round(x, 2) for x in info['cuts']]))
        await pg.evaluate("()=>undo()")
        check('Auto beat edit is one undo step', await pg.evaluate("()=>P.clips.filter(c=>c.type==='video').length") == 1)
        # help credits
        await pg.evaluate("()=>helpModal()")
        h = await pg.evaluate("()=>document.querySelector('#mbox').innerText")
        check('help credits GL Transitions + MIT', 'GL Transitions' in h and 'MIT' in h)
        await pg.evaluate("()=>closeModal()")
        # toolbar tooltips present
        tips = await pg.evaluate("()=>['bSplit','bDel','bDup','bSpeed','bFreeze','bUndo','bRedo','bSnap','bZi','bZo','bAutoBeat'].every(id=>document.getElementById(id)&&document.getElementById(id).dataset.tip)")
        check('main toolbar has split/delete/duplicate/speed/freeze/undo/redo/snap/zoom with tooltips', tips)
        check('no page errors', not errs, errs[:5])
        await b.close()
    print('ALL OK' if ok else 'SOME FAILED')
asyncio.run(main())
