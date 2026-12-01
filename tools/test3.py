import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width':1440,'height':900})
        logs=[]
        pg.on('pageerror', lambda e: logs.append(f'PAGEERROR: {e}'))
        pg.on('console', lambda m: m.type in('error','warning') and 'willReadFrequently' not in m.text and logs.append(m.text))
        await pg.goto('file:///workspace/work/editor/editor.html')
        await pg.wait_for_timeout(1200)
        await pg.set_input_files('#fileIn', ['/workspace/work/editor/test.webm','/workspace/work/reels/music/luna_bala.mp3','/workspace/work/reels/2026-11-30/c1.mp4'])
        await pg.wait_for_timeout(5000)
        print(await pg.evaluate("()=>P.media.map(m=>[m.name,m.type,m.dur,m.w])"))
        await pg.evaluate("""()=>{const v=P.clips.find(c=>c.type==='video');sel=v.id;seek(2);splitAtPlayhead();const b=P.clips.filter(c=>c.type==='video').sort((a,b)=>a.start-b.start)[1];b.xt={type:'circleOpen',dur:1};b.ramp='montage';
          const a=P.clips.find(c=>c.type==='audio');markBeats(a,1.1);sel=b.id;changed()}""")
        await pg.wait_for_timeout(300)
        print('markers',await pg.evaluate("()=>P.markers.length"), await pg.evaluate("()=>P.markers.slice(0,8).map(m=>m.t.toFixed(2))"))
        await pg.evaluate("()=>seek(2.1)")
        await pg.wait_for_timeout(800)
        await pg.click('#tabs button[title="Transitions"]'); await pg.wait_for_timeout(1500)
        await pg.screenshot(path='/workspace/work/editor/s_trans.png')
        await pg.click('#tabs button[title="Effects"]'); await pg.wait_for_timeout(1500)
        await pg.screenshot(path='/workspace/work/editor/s_fx.png')
        await pg.evaluate("()=>{const f=P.clips.filter(c=>c.type==='audio');P.clips=P.clips.filter(c=>c.type!=='audio'||c===f[0]);f[0].dur=Math.min(f[0].dur,8);changed()}")
        await pg.evaluate("()=>{runExport({mime:pickMime('webm'),ext:'webm',short:360,fps:30,q:'med',name:'t3'})}")
        for i in range(40):
            await pg.wait_for_timeout(1000)
            if not await pg.evaluate("()=>exporting"): break
        res = await pg.evaluate("""async()=>{const v=document.querySelector('#mbox video');if(!v)return document.querySelector('#mbox').innerText;const r=await fetch(v.src);const b=await r.blob();const ab=await b.arrayBuffer();let s='';const u=new Uint8Array(ab);for(let i=0;i<u.length;i+=8192)s+=String.fromCharCode.apply(null,u.subarray(i,i+8192));return {size:b.size,b64:btoa(s)}}""")
        if isinstance(res,dict):
            import base64; open('/workspace/work/editor/out3.webm','wb').write(base64.b64decode(res['b64'])); print('export',res['size'])
        else: print('EXPORT',res)
        print(logs[:20])
        await b.close()
asyncio.run(main())
