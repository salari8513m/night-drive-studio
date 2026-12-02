"""Render a Night Drive Studio timeline JSON (NDS.api.getTimeline() output, e.g. after an AI edit) to MP4 with the editor's own engine.
Usage: python3 render_timeline.py timeline.json media_dir out.mp4 [short=1080] [fps=30]
Media are loaded from media_dir by the names in timeline.media and re-linked by name; frames come from NDS.frameAt, audio from NDS.mixWav."""
import asyncio, json, sys, base64, subprocess, os, glob, tempfile, shutil
from playwright.async_api import async_playwright
ED=os.environ.get('NDS_ED','file://'+os.path.abspath(os.path.join(os.path.dirname(__file__),'..','index.html')))
tl=json.load(open(sys.argv[1])); SRC=sys.argv[2]; OUT=os.path.abspath(sys.argv[3]); W0=int(sys.argv[4]) if len(sys.argv)>4 else 1080; FPS=int(sys.argv[5]) if len(sys.argv)>5 else 30
async def main():
    files=[os.path.join(SRC,m['name']) for m in tl['media']]
    async with async_playwright() as p:
        br=await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg=await br.new_page(viewport={'width':1400,'height':900}); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(ED); await pg.wait_for_timeout(1200)
        await pg.set_input_files('#fileIn',files)
        for _ in range(120):
            await pg.wait_for_timeout(500)
            if await pg.evaluate('()=>P.media.length')>=len(files): break
        await pg.wait_for_timeout(1500)
        r=await pg.evaluate("""(tl)=>{const byName={};P.media.forEach(m=>byName[m.name]=m.id);const map={};tl.media.forEach(m=>map[m.id]=byName[m.name]);
          tl=JSON.parse(JSON.stringify(tl));tl.clips.forEach(c=>{if(c.mediaId)c.mediaId=map[c.mediaId]});delete tl.media;return NDS.api.applyPlan(tl).then(r=>({r,dur:projDur(),aspect:P.aspect}))}""",tl)
        print('applied',r,flush=True)
        dur=r['dur']; W,H=await pg.evaluate(f'()=>NDS.dims({W0})')
        await pg.evaluate('()=>{exporting=true}')
        wav=await pg.evaluate(f'()=>NDS.mixWav({dur})')
        tmp=tempfile.mkdtemp(prefix='.nds_render_',dir=os.path.dirname(OUT)); wavp=os.path.join(tmp,'mix.wav'); open(wavp,'wb').write(base64.b64decode(wav.split(',')[1]))
        out=os.path.join(tmp,os.path.basename(OUT))
        ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate',str(FPS),'-c:v','mjpeg','-i','-','-i',wavp,'-af','loudnorm=I=-14:TP=-1','-c:v','libx264','-preset','medium','-crf','20','-pix_fmt','yuv420p','-r',str(FPS),'-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
        n=int(round(dur*FPS))
        for i in range(n):
            d=await pg.evaluate('([t,W,H])=>NDS.frameAt(t,W,H,.93)',[i/FPS,W,H])
            ff.stdin.write(base64.b64decode(d.split(',')[1]))
            if i%60==0: print(f'frame {i}/{n} {W}x{H}',flush=True)
        ff.stdin.close(); ff.wait(); shutil.move(out,OUT); shutil.rmtree(tmp,ignore_errors=True)
        print('errors',errs[:5]); print('wrote',OUT,flush=True); await br.close()
asyncio.run(main())
