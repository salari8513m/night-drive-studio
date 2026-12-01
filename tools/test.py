import asyncio, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg = await b.new_page(viewport={'width':1440,'height':900})
        logs=[]
        pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}'))
        pg.on('pageerror', lambda e: logs.append(f'PAGEERROR: {e}'))
        await pg.goto('file:///workspace/work/editor/editor.html')
        await pg.wait_for_timeout(1500)
        await pg.set_input_files('#fileIn', ['/workspace/work/editor/test.webm','/workspace/work/editor/test.wav'])
        await pg.wait_for_timeout(3000)
        info = await pg.evaluate("()=>({media:P.media.map(m=>[m.name,m.type,m.dur]),clips:P.clips.map(c=>[c.type,c.start,c.dur,c.trackId]),tracks:P.tracks.map(t=>t.type)})")
        print(info)
        # add text, effects, transition, keyframes
        await pg.evaluate("""()=>{const v=P.clips.find(c=>c.type==='video');sel=v.id;v.fx.glitch=.5;v.fx.vignette=.6;v.filter='night';v.tIn={type:'fade',dur:.5};v.tOut={type:'slideL',dur:.5};v.mask={type:'ellipse',x:0,y:0,w:.8,h:.8,rot:0,feather:.3,invert:false};v.chroma.on=true;v.chroma.color='#ff0000';
          setKey(v,'scale',0,1);setKey(v,'scale',3,1.5);
          addText({text:'Hello سلام',anim:'pop',stroke:3,glow:.5});
          const a=P.clips.find(c=>c.type==='audio');a.fadeIn=1;a.fadeOut=1;
          splitAtPlayhead; changed(); }""")
        await pg.wait_for_timeout(500)
        await pg.evaluate("()=>{seek(1.5)}")
        await pg.wait_for_timeout(800)
        await pg.screenshot(path='/workspace/work/editor/shot1.png')
        # split test
        await pg.evaluate("()=>{const v=P.clips.find(c=>c.type==='video');sel=v.id;seek(2);splitAtPlayhead();}")
        await pg.wait_for_timeout(300)
        print(await pg.evaluate("()=>P.clips.map(c=>[c.type,c.start.toFixed(2),c.dur.toFixed(2),c.in.toFixed(2)])"))
        await pg.evaluate("()=>{undo()}")
        print('after undo', await pg.evaluate("()=>P.clips.length"))
        # play test
        await pg.evaluate("()=>{seek(0);play()}")
        await pg.wait_for_timeout(1500)
        print('playhead', await pg.evaluate("()=>playhead"))
        await pg.evaluate("()=>pause()")
        # export
        await pg.evaluate("()=>{runExport({mime:pickMime('webm'),ext:'webm',short:360,fps:30,q:'med',name:'t'})}")
        for i in range(30):
            await pg.wait_for_timeout(1000)
            if not await pg.evaluate("()=>exporting"): break
        await pg.wait_for_timeout(800)
        res = await pg.evaluate("""async()=>{const v=document.querySelector('#mbox video');if(!v)return document.querySelector('#mbox').innerText;const r=await fetch(v.src);const b=await r.blob();const ab=await b.arrayBuffer();let s='';const u=new Uint8Array(ab);for(let i=0;i<u.length;i+=8192)s+=String.fromCharCode.apply(null,u.subarray(i,i+8192));return {size:b.size,type:b.type,b64:btoa(s)}}""")
        if isinstance(res,dict):
            import base64
            open('/workspace/work/editor/out.webm','wb').write(base64.b64decode(res['b64'])); print('export',res['size'],res['type'])
        else: print('EXPORT RESULT', res)
        await pg.screenshot(path='/workspace/work/editor/shot2.png')
        print('\n'.join(logs[:40]))
        await b.close()
asyncio.run(main())
