#!/usr/bin/env python3
"""Render a reel with the Night Drive Studio editor (editor.html) in headless Chromium.
Usage: python3 render_reel.py plan.json
Plan keys: out, aspect ('9:16'), short (1080), fps (30), music{file,start,dur,volume,fadeIn,fadeOut},
 beats{sens,minCut,maxCut,introCut}, clips[{file,in,speed,ramp,fx{},filter,xt,xtDur,scale,x,y,reverse}],
 global{filter,filterAmt,fx{}}, texts[{text,start,dur,...textprops}], extra JS in 'js' (optional, runs after build).
The timeline is built inside the editor and every frame is rendered by the editor's own engine;
Python only pipes the frames + the editor's audio mix into ffmpeg.
"""
import asyncio, json, sys, base64, subprocess, os, tempfile
def _ensure():
    try:
        import playwright  # noqa
    except ImportError:
        subprocess.run([sys.executable,'-m','pip','install','-q','playwright'],check=True)
    r=subprocess.run([sys.executable,'-m','playwright','install','chromium'],capture_output=True)
    subprocess.run('sudo '+sys.executable+' -m playwright install-deps chromium || '+sys.executable+' -m playwright install-deps chromium',shell=True,capture_output=True)
if not os.path.isdir(os.path.expanduser('~/.cache/ms-playwright')) or os.environ.get('NDS_SETUP'):
    _ensure()
else:
    try:
        import playwright  # noqa
    except ImportError:
        _ensure()
from playwright.async_api import async_playwright
EDITOR = 'file:///workspace/work/editor/editor.html'

BUILD_JS = r"""async (plan)=>{
 const byName=n=>P.media.find(m=>m.name===n);
 P.clips=[];P.markers=[];P.aspect=plan.aspect||'9:16';P.tracks=[mkTrack('text','Text 1'),mkTrack('video','Video 1'),mkTrack('audio','Music')];
 const vt=P.tracks[1].id,at=P.tracks[2].id,tt=P.tracks[0].id;
 const mu=plan.music;const mm=byName(mu.file.split('/').pop());
 const mc=defClip('audio',{mediaId:mm.id,trackId:at,start:0,in:mu.start||0,dur:Math.min(mu.dur,mm.dur-(mu.start||0)),volume:mu.volume??1,fadeIn:mu.fadeIn||0,fadeOut:mu.fadeOut??.6});P.clips.push(mc);
 const B=plan.beats||{};let beats=beatsForClip(mc,B.sens??1.1);
 // choose cut points
 const cuts=[0];const minC=B.minCut??.45,maxC=B.maxCut??1.6;let last=0;
 if(B.introCut){cuts.push(B.introCut);last=B.introCut}
 for(const b of beats){if(b<=last+minC)continue;while(b-last>maxC+1e-6){last+=maxC*0.999;cuts.push(last)}if(b>=mc.dur-0.2)break;cuts.push(b);last=b}
 if(mc.dur-last>maxC){while(mc.dur-last>maxC){last+=maxC*.999;cuts.push(last)}}
 cuts.push(mc.dur);
 const cursor={};const G=plan.global||{};
 for(let i=0;i<cuts.length-1;i++){const spec=plan.clips[i%plan.clips.length];const m=byName(spec.file.split('/').pop());const d=cuts[i+1]-cuts[i];const sp=spec.speed||1;
  let inn=spec.in!=null&&!(spec.file in cursor)?spec.in:(cursor[spec.file]??(spec.in||0));if(inn+d*sp>m.dur-.05)inn=Math.max(0,(spec.in||0)%Math.max(.1,m.dur-d*sp-.1));
  cursor[spec.file]=inn+d*sp+(spec.gap??0.3);
  const c=defClip('video',{mediaId:m.id,trackId:vt,start:cuts[i],dur:d,in:inn,speed:sp,ramp:spec.ramp||'none',fit:spec.fit||'cover',reverse:!!spec.reverse,muted:true});
  c.filter=spec.filter||G.filter||'none';c.filterAmt=spec.filterAmt??G.filterAmt??1;Object.assign(c.fx,G.fx||{},spec.fx||{});for(const k of ['bright','contrast','sat','exposure','scale','x','y','rot'])if(spec[k]!=null)c[k]=spec[k];else if(G[k]!=null)c[k]=G[k];
  if(spec.kf)c.kf=deep(spec.kf);
  if(i>0&&spec.xt)c.xt={type:spec.xt,dur:spec.xtDur||.3};
  if(spec.tIn)c.tIn=spec.tIn;P.clips.push(c)}
 if(plan.segments){P.clips=P.clips.filter(c=>c.type!=='video');const G2=plan.global||{};plan.segments.forEach((sg,i)=>{const m=byName(sg.file.split('/').pop());const d=sg.end-sg.start;const c=defClip('video',{mediaId:m.id,trackId:vt,start:sg.start,dur:d,in:sg.in||0,speed:sg.speed||1,ramp:sg.ramp||'none',fit:'cover',reverse:!!sg.reverse,muted:true});
  if(c.in+d*c.speed>m.dur-.05)c.in=Math.max(0,m.dur-.05-d*c.speed);c.filter=sg.filter||G2.filter||'none';c.filterAmt=sg.filterAmt??G2.filterAmt??1;Object.assign(c.fx,G2.fx||{},sg.fx||{});for(const k of ['bright','contrast','sat','exposure','scale','x','y','rot'])if(sg[k]!=null)c[k]=sg[k];else if(G2[k]!=null)c[k]=G2[k];
  if(sg.xt)c.xt={type:sg.xt,dur:sg.xtDur||.3};if(sg.tIn)c.tIn=sg.tIn;if(sg.tOut)c.tOut=sg.tOut;if(sg.kf)c.kf=deep(sg.kf);P.clips.push(c)})}
 for(const t of (plan.texts||[])){const c=defClip('text',Object.assign({trackId:tt},t));P.clips.push(c)}
 if(plan.js){(new Function('P',plan.js))(P)}
 resizeStage();renderAll();exporting=true;return {cuts:cuts.length-1,dur:projDur(),beats:beats.length}
}"""

async def main(plan):
    files = sorted({c['file'] for c in plan['clips']} | {plan['music']['file']})
    W0 = plan.get('short', 1080); fps = plan.get('fps', 30)
    async with async_playwright() as p:
        br = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg = await br.new_page(viewport={'width': 1400, 'height': 900})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(EDITOR); await pg.wait_for_timeout(1200)
        await pg.set_input_files('#fileIn', files)
        for _ in range(120):
            await pg.wait_for_timeout(500)
            n = await pg.evaluate('()=>P.media.length')
            if n >= len(files): break
        info = await pg.evaluate(BUILD_JS, plan)
        print('timeline', info, flush=True)
        dur = info['dur']; W, H = await pg.evaluate(f'()=>NDS.dims({W0})')
        wav = await pg.evaluate(f'()=>NDS.mixWav({dur})')
        out_final = os.path.abspath(plan['out']); os.makedirs(os.path.dirname(out_final), exist_ok=True)
        # intermediates live next to the output (never directly in /tmp)
        tmp = tempfile.mkdtemp(prefix='.nds_render_', dir=os.path.dirname(out_final)); wavp = os.path.join(tmp, 'mix.wav')
        open(wavp, 'wb').write(base64.b64decode(wav.split(',')[1]))
        out = os.path.join(tmp, os.path.basename(out_final))
        ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(fps), '-c:v', 'mjpeg', '-i', '-', '-i', wavp,
                               '-af', plan.get('af', 'loudnorm=I=-14:TP=-1'), '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-maxrate', '16M', '-bufsize', '32M', '-pix_fmt', 'yuv420p',
                               '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
        n = int(dur * fps)
        for i in range(n):
            d = await pg.evaluate('([t,W,H])=>NDS.frameAt(t,W,H,.93)', [i / fps, W, H])
            ff.stdin.write(base64.b64decode(d.split(',')[1]))
            if i % 60 == 0: print(f'frame {i}/{n}', flush=True)
        ff.stdin.close(); ff.wait()
        import shutil; shutil.move(out, out_final); shutil.rmtree(tmp, ignore_errors=True); out = out_final
        if plan.get('project_out'):
            await pg.evaluate('()=>{exporting=false}')
        print('errors', errs[:5]); print('wrote', out)
        await br.close()

if __name__ == '__main__':
    asyncio.run(main(json.load(open(sys.argv[1]))))
