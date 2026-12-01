import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width':1440,'height':900})
        logs=[]
        pg.on('pageerror', lambda e: logs.append(f'PAGEERROR: {e}'))
        pg.on('console', lambda m: m.type=='error' and logs.append(m.text))
        await pg.goto('file:///workspace/work/editor/editor.html')
        await pg.wait_for_timeout(1200)
        await pg.set_input_files('#fileIn', ['/workspace/work/editor/test.webm','/workspace/work/editor/test.wav'])
        await pg.wait_for_timeout(2500)
        print(await pg.evaluate("()=>P.clips.map(c=>[c.type,c.start,c.dur])"))
        # trim right edge of video via mouse
        box = await pg.locator('.clip.video .hr').bounding_box()
        await pg.mouse.move(box['x']+4, box['y']+10); await pg.mouse.down(); await pg.mouse.move(box['x']-60, box['y']+10, steps=5); await pg.mouse.up()
        # move audio clip right
        ab = await pg.locator('.clip.audio').bounding_box()
        await pg.mouse.move(ab['x']+30, ab['y']+10); await pg.mouse.down(); await pg.mouse.move(ab['x']+130, ab['y']+10, steps=5); await pg.mouse.up()
        await pg.wait_for_timeout(300)
        print(await pg.evaluate("()=>P.clips.map(c=>[c.type,+c.start.toFixed(2),+c.dur.toFixed(2),+c.in.toFixed(2)])"))
        # click tabs
        for t in ['Audio','Text','Captions','Filters','Effects','Transitions','Media']:
            await pg.click(f'#tabs button[title="{t}"]'); await pg.wait_for_timeout(100)
        await pg.click('#tabs button[title="Audio"]'); await pg.click('text=Whoosh'); await pg.wait_for_timeout(800)
        await pg.click('#tabs button[title="Text"]'); await pg.click('text=Big title'); await pg.wait_for_timeout(300)
        await pg.click('#tabs button[title="Transitions"]'); await pg.locator('#leftBody >> text=In').first.click(); await pg.wait_for_timeout(200)
        await pg.click('#bProjects'); await pg.wait_for_timeout(500)
        await pg.screenshot(path='/workspace/work/editor/shot3.png')
        await pg.keyboard.press('Escape')
        await pg.click('#bExport'); await pg.wait_for_timeout(300)
        await pg.screenshot(path='/workspace/work/editor/shot4.png')
        await pg.keyboard.press('Escape')
        await pg.evaluate("()=>{sel=P.clips.find(c=>c.type==='video').id;seek(1);renderAll()}")
        await pg.wait_for_timeout(300)
        await pg.click('#bFreeze'); await pg.wait_for_timeout(800)
        print(await pg.evaluate("()=>P.clips.map(c=>[c.type,+c.start.toFixed(2),+c.dur.toFixed(2)])"))
        await pg.evaluate("()=>{sel=null;renderAll()}")
        await pg.wait_for_timeout(300)
        await pg.screenshot(path='/workspace/work/editor/shot5.png')
        print(logs)
        await b.close()
asyncio.run(main())
