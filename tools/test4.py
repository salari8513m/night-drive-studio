import asyncio, subprocess, base64
from playwright.async_api import async_playwright
ED='file:///workspace/work/editor/editor.html'
async def main():
    ok=True
    def check(name,cond,extra=''):
        nonlocal ok; ok&=bool(cond); print(('PASS ' if cond else 'FAIL ')+name, extra)
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg=await b.new_page(viewport={'width':1440,'height':900}); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(ED); await pg.wait_for_timeout(1200)
        await pg.set_input_files('#fileIn',['/workspace/work/editor/test.webm'])
        await pg.wait_for_timeout(2500)
        # duplicate with nothing selected
        await pg.evaluate("()=>{sel=null;renderAll();document.querySelectorAll('#toasts .toast').forEach(t=>t.remove())}")
        n0=await pg.evaluate("()=>P.clips.length")
        await pg.mouse.click(700,850) if False else None
        await pg.keyboard.press('Control+d'); await pg.wait_for_timeout(200)
        t=await pg.evaluate("()=>[...document.querySelectorAll('#toasts .toast')].map(x=>x.textContent).join('|')")
        check('dup w/o selection toast','Select a clip first' in t, t)
        check('dup w/o selection no change', await pg.evaluate("()=>P.clips.length")==n0)
        # shortcuts
        await pg.evaluate("()=>{const v=P.clips.find(c=>c.type==='video');sel=v.id;seek(1);renderAll();document.activeElement&&document.activeElement.blur()}")
        await pg.keyboard.press('Control+d'); await pg.wait_for_timeout(150)
        check('Ctrl+D duplicates', await pg.evaluate("()=>P.clips.length")==n0+1)
        await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(150)
        check('Ctrl+Z undo', await pg.evaluate("()=>P.clips.length")==n0)
        await pg.keyboard.press('Control+y'); await pg.wait_for_timeout(150)
        check('Ctrl+Y redo', await pg.evaluate("()=>P.clips.length")==n0+1)
        await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(150)
        await pg.evaluate("()=>{const v=P.clips.find(c=>c.type==='video');sel=v.id;seek(Math.min(1,v.dur/2))}")
        await pg.keyboard.press('s'); await pg.wait_for_timeout(150)
        check('S split', await pg.evaluate("()=>P.clips.length")==n0+1)
        mk0=await pg.evaluate("()=>(P.markers||[]).length")
        await pg.keyboard.press('m'); await pg.wait_for_timeout(150)
        check('M marker', await pg.evaluate("()=>(P.markers||[]).length")==mk0+1)
        await pg.evaluate("()=>{sel=P.clips[0].id}")
        n1=await pg.evaluate("()=>P.clips.length")
        await pg.keyboard.press('Delete'); await pg.wait_for_timeout(150)
        check('Delete removes', await pg.evaluate("()=>P.clips.length")==n1-1)
        await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(150)
        await pg.evaluate("()=>seek(0)")
        await pg.keyboard.press(' '); await pg.wait_for_timeout(600)
        pl=await pg.evaluate("()=>playing")
        await pg.keyboard.press(' '); await pg.wait_for_timeout(200)
        check('Space play/pause', pl and not await pg.evaluate("()=>playing"))
        await pg.evaluate("()=>helpModal()"); await pg.wait_for_timeout(200)
        h=await pg.evaluate("()=>document.querySelector('#mbox').innerText")
        for k in ['Space','S','Ctrl+Z','Ctrl+Y','Delete','Ctrl+D','M']:
            check('help lists '+k, k in h)
        await pg.evaluate("()=>closeModal()")
        # font sizes desktop
        small=await pg.evaluate("""()=>{const out=[];for(const e of document.querySelectorAll('body *')){if(!e.offsetParent&&e.tagName!=='BODY')continue;const has=[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());if(!has)continue;const fs=parseFloat(getComputedStyle(e).fontSize);if(fs<12)out.push(e.tagName+'.'+e.className+':'+fs+':'+e.textContent.trim().slice(0,20))}return out}""")
        check('all visible text >=12px (1440)', not small, small[:10])
        # WebM export duration
        await pg.evaluate("()=>{runExport({mime:pickMime('webm'),ext:'webm',short:360,fps:30,q:'med',name:'t4'})}")
        for i in range(40):
            await pg.wait_for_timeout(1000)
            if not await pg.evaluate("()=>exporting"): break
        await pg.wait_for_timeout(800)
        res=await pg.evaluate("""async()=>{const v=document.querySelector('#mbox video');if(!v)return document.querySelector('#mbox').innerText;await new Promise(r=>{if(v.readyState>=1)r();else v.onloadedmetadata=r});const d=v.duration;const r=await fetch(v.src);const u=new Uint8Array(await (await r.blob()).arrayBuffer());let s='';for(let i=0;i<u.length;i+=8192)s+=String.fromCharCode.apply(null,u.subarray(i,i+8192));return {dur:d,b64:btoa(s),proj:projDur()}}""")
        if isinstance(res,dict):
            open('/workspace/work/editor/out4.webm','wb').write(base64.b64decode(res['b64']))
            check('browser sees finite duration', res['dur'] not in (None,float('inf')) and res['dur']>0, f"video.duration={res['dur']} proj={res['proj']}")
            fp=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0','/workspace/work/editor/out4.webm'],capture_output=True,text=True).stdout.strip()
            check('ffprobe duration', fp not in ('','N/A') , fp)
        else: check('export',False,res)
        # mobile
        m=await b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        m.on('pageerror',lambda e:errs.append(str(e)))
        await m.goto(ED); await m.wait_for_timeout(1500)
        bad=await m.evaluate("""()=>{const out=[];for(const e of document.querySelectorAll('button,select')){if(!e.offsetParent)continue;const r=e.getBoundingClientRect();if(r.width===0)continue;if(r.height<44||r.width<44)out.push(e.title||e.textContent.trim().slice(0,15)||e.id,Math.round(r.width)+'x'+Math.round(r.height))}return out}""")
        check('mobile tap targets >=44px', not bad, bad[:12])
        small=await m.evaluate("""()=>{const out=[];for(const e of document.querySelectorAll('body *')){if(!e.offsetParent)continue;const has=[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());if(!has)continue;const fs=parseFloat(getComputedStyle(e).fontSize);if(fs<12)out.push(e.tagName+':'+fs)}return out}""")
        check('mobile text >=12px', not small, small[:10])
        await m.screenshot(path='/workspace/work/editor/mobile.png')
        check('no page errors', not errs, errs[:5])
        await b.close()
    print('ALL OK' if ok else 'SOME FAILED')
asyncio.run(main())
