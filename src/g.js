/* ===== v0.4 smart tools: scene detection, silence remover, auto reframe, beat pulse, ducking, motion blur, templates ===== */
/* Analysis functions are pure (read media, return numbers); timeline changes happen in the NDS.api actions (h.js). */
async function sampleFrames(m,times,w,h,onProg){const rt=M.get(m.id);if(!rt||m.type!=='video')throw new Error('not a video');const v=el('video',{muted:true,preload:'auto',playsInline:true});v.src=rt.url;vpool().append(v);
 try{await waitEv(v,'loadeddata','error',20000);const cv=document.createElement('canvas');cv.width=w;cv.height=h;const x=cv.getContext('2d',{willReadFrequently:true});const out=[];
  for(let i=0;i<times.length;i++){const tt=clamp(times[i],0,Math.max(0,(m.dur||v.duration)-.02));if(Math.abs(v.currentTime-tt)>1e-4){v.currentTime=tt;await waitEv(v,'seeked','error',8000)}x.drawImage(v,0,0,w,h);const d=x.getImageData(0,0,w,h).data;const L=new Float32Array(w*h);for(let j=0,k=0;j<d.length;j+=4,k++)L[k]=.299*d[j]+.587*d[j+1]+.114*d[j+2];out.push(L);if(onProg&&i%10===0)onProg(i/times.length)}
  return out}finally{v.removeAttribute('src');v.load();v.remove()}}
const progToast=msg=>{const t=toastProg(msg);return{set:p=>{t.textContent=msg+' '+Math.round(p*100)+'%'},done:()=>t.remove()}};
function srcToTl(c,s){return c.reverse?c.start+(c.in+srcSpan(c)-s)/c.speed:c.start+(s-c.in)/c.speed}
/* Scene detection: luma difference + 16-bin histogram distance between sampled frames; a cut is a local peak above the threshold */
async function analyzeScenes(c,opt){opt=opt||{};const m=media(c.mediaId);if(!m||c.type!=='video')throw new Error('Detect scenes needs a video clip');if(c.ramp&&c.ramp!=='none')throw new Error('Turn off the speed ramp before detecting scenes');
 const s0=c.in,s1=c.in+srcSpan(c),span=s1-s0;const step=Math.max(1/8,span/600);const times=[];for(let t=s0;t<=s1+1e-6;t+=step)times.push(t);if(times.length<3)return{cuts:[],scores:[]};
 const pt=opt.quiet?null:progToast('Detecting scenes…');let F;try{F=await sampleFrames(m,times,64,36,pt&&pt.set)}finally{pt&&pt.done()}
 const hist=L=>{const hh=new Float32Array(16);for(const v of L)hh[Math.min(15,v>>4)]++;for(let i=0;i<16;i++)hh[i]/=L.length;return hh};const H=F.map(hist);
 const sc=[0];for(let i=1;i<F.length;i++){let d=0;const a=F[i-1],b=F[i];for(let j=0;j<a.length;j++)d+=Math.abs(a[j]-b[j]);d/=a.length*255;let hd=0;for(let j=0;j<16;j++)hd+=Math.abs(H[i][j]-H[i-1][j]);sc.push(.5*Math.min(1,d*2.5)+.5*hd/2)}
 const thr=opt.threshold==null?.3:opt.threshold,minLen=opt.minLen==null?.6:opt.minLen;const cuts=[];let last=s0;
 for(let i=1;i<sc.length;i++){if(sc[i]<thr)continue;if(sc[i]<(sc[i-1]||0)||sc[i]<(sc[i+1]||0))continue;const st=(times[i-1]+times[i])/2;if(st-last<minLen||s1-st<minLen*.5)continue;cuts.push(st);last=st}
 /* refine each cut to the first frame of the new shot (sampled at 30 fps between the two coarse samples) */
 if(cuts.length&&step>1/30+1e-6&&opt.refine!==false){const fr=1/30,sub=[];for(const st of cuts){const a0=st-step/2,nn=Math.ceil(step/fr)+1;const ts=[];for(let k=0;k<=nn;k++)ts.push(a0+k*fr);sub.push(ts)}
  const flat=sub.flat();const SF=await sampleFrames(m,flat,64,36);let o=0;cuts.forEach((st,ci)=>{const ts=sub[ci];let best=-1,bi=-1;for(let i=1;i<ts.length;i++){const a=SF[o+i-1],b=SF[o+i];let d=0;for(let j=0;j<a.length;j++)d+=Math.abs(a[j]-b[j]);if(d>best){best=d;bi=i}}if(bi>0)cuts[ci]=ts[bi]+.001;o+=ts.length})}
 return{cuts:cuts.map(s=>srcToTl(c,s)),srcCuts:cuts,scores:sc.length}}
/* Silence: 20 ms RMS windows over the clip's source range; returns source intervals to keep */
function analyzeSilence(c,opt){opt=opt||{};const rt=M.get(c.mediaId);if(!rt||!rt.buffer)throw new Error('This clip has no decodable audio');if(c.ramp&&c.ramp!=='none')throw new Error('Turn off the speed ramp before removing silence');if(c.reverse)throw new Error('Remove silence does not work on reversed clips');
 const b=rt.buffer,sr=b.sampleRate,ch=[];for(let i=0;i<b.numberOfChannels;i++)ch.push(b.getChannelData(i));const s0=c.in,s1=Math.min(b.duration,c.in+srcSpan(c));const win=.02,n=Math.floor((s1-s0)/win);
 const thr=Math.pow(10,(opt.threshold==null?-40:opt.threshold)/20),minSil=opt.minSilence==null?.4:opt.minSilence,pad=opt.pad==null?.08:opt.pad;const silent=new Uint8Array(n);
 for(let i=0;i<n;i++){const a=Math.floor((s0+i*win)*sr),z=Math.min(b.length,Math.floor((s0+(i+1)*win)*sr));let e=0,k=0;for(let j=a;j<z;j+=2){let v=0;for(const d of ch)v+=d[j];v/=ch.length;e+=v*v;k++}silent[i]=Math.sqrt(e/Math.max(1,k))<thr?1:0}
 const runs=[];let st=-1;for(let i=0;i<=n;i++){if(i<n&&silent[i]){if(st<0)st=i}else if(st>=0){const a=s0+st*win,z=s0+i*win;if(z-a>=minSil)runs.push([a,z]);st=-1}}
 const cut=runs.map(([a,z])=>[a===s0?a:a+pad,z>=s1-win?s1:z-pad]).filter(([a,z])=>z-a>.05);const keep=[];let cur=s0;for(const [a,z] of cut){if(a-cur>.05)keep.push([cur,a]);cur=z}if(s1-cur>.05)keep.push([cur,s1]);
 return{keep,removed:cut.reduce((x,[a,z])=>x+z-a,0)/c.speed,runs:runs.length}}
/* Auto reframe: per-frame centroid of motion (frame difference) blended with brightness contrast, smoothed; returns source x centres 0..1 */
async function analyzeReframe(c,opt){opt=opt||{};const m=media(c.mediaId);if(!m||c.type!=='video')throw new Error('Auto reframe needs a video clip');const span=srcSpan(c);const fps=opt.fps||3;const times=[];for(let t=0;t<=span+1e-6;t+=1/fps)times.push(c.in+t);
 const w=96,h=Math.max(8,Math.round(96*m.h/Math.max(1,m.w)));const pt=opt.quiet?null:progToast('Tracking the subject…');let F;try{F=await sampleFrames(m,times,w,h,pt&&pt.set)}finally{pt&&pt.done()}
 const cxs=[];let prevC=.5;for(let i=0;i<F.length;i++){const L=F[i],Pv=F[Math.max(0,i-1)],Nx=F[Math.min(F.length-1,i+1)];let mean=0;for(const v of L)mean+=v;mean/=L.length;const col=new Float32Array(w);
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){const k=y*w+x;const mo=Math.abs(L[k]-Pv[k])+Math.abs(L[k]-Nx[k]);const br=Math.max(0,L[k]-mean);col[x]+=mo*2+br*.6}
  let sw=0,sx=0;const mx=Math.max(...col);for(let x=0;x<w;x++){const v=Math.max(0,col[x]-mx*.25);sw+=v;sx+=v*(x+.5)/w}const cx=sw>1e-3?sx/sw:prevC;cxs.push(cx);prevC=cx}
 const sm=clamp(opt.smooth==null?.5:opt.smooth,0,1),R=Math.round(sm*2);const out=cxs.map((_,i)=>{let s=0,n=0;for(let j=i-R;j<=i+R;j++)if(j>=0&&j<cxs.length){s+=cxs[j];n++}return s/n});
 return{times:times.map(s=>srcToTl(c,s)-c.start),centers:out}}
/* geometry of a cover-fit clip in a frame: how far x can move and which x centres a source point */
function coverGeom(c,aspect){const m=media(c.mediaId);const [W,H]=dims(aspect||P.aspect,720);const csw=m.w*(1-c.cropL-c.cropR),csh=m.h*(1-c.cropT-c.cropB);const s=Math.max(W/csw,H/csh);const bw=csw*s*(c.scale||1);return{span:bw/W,max:Math.max(0,(bw-W)/(2*W))}}
const xForCenter=(c,u,aspect)=>{const g=coverGeom(c,aspect);return+clamp((.5-u)*g.span,-g.max,g.max).toFixed(4)};
const centerForX=(c,x)=>{const g=coverGeom(c);return clamp(.5-x/Math.max(1e-6,g.span),0,1)};
/* ===== Project templates ===== */
const PTEMPLATES={'car-reel-phonk':{n:'Car reel 9:16 · phonk',d:'12 beat-cut slots at 140 BPM (or your music\u2019s beats), whip / flash / cross-zoom cuts on the beat, a glitch title intro, beat pulse, Night city grade and music ducking.',icon:'bolt'},
 'cinematic-16x9':{n:'Cinematic 16:9 · slow',d:'6 slots of 2 bars at 90 BPM with dissolves and cross-zooms, letterbox, Film print grade and a blur-in title.',icon:'film'}};
function buildTemplate(id,opt){opt=opt||{};const T=PTEMPLATES[id];if(!T)throw new Error('Unknown template: '+id);const phonk=id==='car-reel-phonk';
 const bpm=opt.bpm||(phonk?140:90),beat=60/bpm,per=phonk?2:8,nSlots=opt.slots||(phonk?12:6);P.aspect=phonk?'9:16':'16:9';P.bg='#000000';P.duck=Object.assign({},P.duck,{on:true,amount:.3});
 const mu=P.clips.filter(c=>c.type==='audio'&&(M.get(c.mediaId)||{}).peaks).sort((a,b)=>b.dur-a.dur)[0];
 let cuts=[];if(mu){const raw=beatsForClip(mu,1.1);let last=-1e9;for(const t of raw)if(t-last>=beat*per*.8-1e-6&&t>mu.start+.1){cuts.push(t);last=t}cuts=cuts.slice(0,nSlots)}
 if(cuts.length<nSlots){const t0=cuts.length?cuts[cuts.length-1]:0;for(let i=1;cuts.length<nSlots;i++)cuts.push(t0+i*beat*per)}
 const starts=[0,...cuts.slice(0,nSlots-1)],ends=cuts.slice(0,nSlots);
 P.clips=P.clips.filter(c=>!(c.slot&&!c.mediaId));let vt=P.tracks.find(t=>t.type==='video');if(!vt||P.clips.some(c=>c.trackId===vt.id))vt=addTrack('video');
 const XS=phonk?['gl:WhipPan','flash','gl:CrossZoom','glitch','gl:Swirl','whip']:['dissolve','gl:CrossZoom','dissolve','luma'];const made=[];
 for(let i=0;i<nSlots;i++){const c=defClip('video',{slot:true,slotN:i+1,mediaId:null,trackId:vt.id,start:starts[i],dur:Math.max(.2,ends[i]-starts[i]),fit:'cover',grade:phonk?'nightcity':'film',muted:phonk});
  if(i>0)c.xt={type:XS[(i-1)%XS.length],dur:phonk?.3:.8};if(phonk){c.fx.beatPulse=.5;c.mblur=.6;if(i===4){c.fx.flash=.9;c.fx.shake=.35;c.ramp='none'}if(i===0)c.fx.letterbox=.5}else c.fx.letterbox=1;P.clips.push(c);made.push(c)}
 P.markers=(P.markers||[]).filter(m=>!m.beat);const total=ends[nSlots-1];for(let t=0;t<=total+1e-6;t+=beat)P.markers.push({t:+t.toFixed(4),beat:true});if(mu){P.markers=P.markers.filter(m=>!m.beat);beatsForClip(mu,1.1).forEach(t=>P.markers.push({t,beat:true}))}P.markers.sort((a,b)=>a.t-b.t);
 let tt=P.tracks.find(t=>t.type==='text');if(!tt)tt=addTrack('text');
 const title=defClip('text',phonk?{text:opt.title||'NIGHT\nDRIVE',font:'Bebas Neue',size:150,lineH:.95,spacing:6,color:'#ffffff',anim:'glitchIn',animDur:.7,animOut:'fade',glow:.5,glowColor:'#22d3ee',y:-.05,start:0,dur:Math.min(2.4,total)}:{text:opt.title||'Chapter One',font:'Playfair Display',size:140,anim:'blurIn',animDur:1.4,animOut:'fade',start:.3,dur:Math.min(4,total)});
 title.trackId=trackFor('text',title.start,title.start+title.dur,tt.id).id;P.clips.push(title);
 return{slots:made.map(c=>c.id),duration:total,usedMusicBeats:!!mu}}
function fillSlot(c,m,inn){c.slot=false;c.type=m.type==='image'?'image':'video';c.mediaId=m.id;c.in=0;if(m.type==='video'){const need=c.dur*c.speed;c.in=clamp(inn==null?Math.min(1,Math.max(0,m.dur-need)/3):inn,0,Math.max(0,m.dur-need-.02));if(need>m.dur){c.dur=Math.max(.2,m.dur/c.speed)}}dropVid(c.id);return c}
/* ===== UI: Smart tools menu, Templates panel, reframe controls ===== */
function smartMenu(anchor){const c=selClip();const v=c&&c.type==='video',av=c&&(c.type==='video'||c.type==='audio'),vis=c&&c.type!=='audio';
 popMenu(anchor,[{label:'Smart tools'},{t:'Detect scenes (split at shot changes)',icon:'split',disabled:!v,fn:()=>cmd('detectScenes',{clipId:c.id})},{t:'Remove silence / dead air',icon:'voloff',disabled:!av,fn:()=>cmd('removeSilence',{clipId:c.id})},{t:'Auto reframe to 9:16',icon:'fit',disabled:!v,fn:()=>cmd('autoReframe',{clipId:c.id,aspect:'9:16'})},{t:'Auto reframe all clips to 9:16',icon:'fit',fn:()=>cmd('autoReframe',{all:true,aspect:'9:16'})},'-',
  {t:'Beat pulse on all clips',icon:'bolt',fn:()=>cmd('beatPulse',{all:true,amount:.5})},{t:'Motion blur on selected clip',icon:'speed',on:vis&&c.mblur>0,disabled:!vis,fn:()=>cmd('setMotionBlur',{clipId:c.id,amount:c.mblur>0?0:.6})},{t:(P.duck&&P.duck.on?'Turn off':'Turn on')+' music ducking',icon:'vol',on:P.duck&&P.duck.on,fn:()=>cmd('setDucking',{on:!(P.duck&&P.duck.on)})},'-',{t:'Templates…',icon:'layers',fn:()=>{tab='tpl';renderTabs();renderLeft()}},{t:'Ask AI…',icon:'sparkle',fn:()=>{tab='ai';renderTabs();renderLeft()}},c?null:{label:'Select a clip for clip tools'}])}
function renderTemplates(b){b.append(el('div',{class:'muted',style:'margin-bottom:8px'},'Start from a template, then drop your clips onto the slots (or press Fill slots). Undo with Ctrl+Z.'));
 for(const k in PTEMPLATES){const T=PTEMPLATES[k];b.append(el('div',{class:'tplc'},el('div',{class:'tpli'},ic(T.icon)),el('div',{style:'flex:1;min-width:0'},el('b',{},T.n),el('div',{class:'muted'},T.d)),el('button',{class:'accent',onclick:()=>cmd('applyTemplate',{id:k})},'Use')))}
 const slots=P.clips.filter(c=>c.slot&&!c.mediaId).length,vm=P.media.filter(m=>m.type==='video'||m.type==='image').length;
 b.append(el('h4',{style:'margin-top:16px'},'Slots'),el('div',{class:'muted'},slots?slots+' empty slot'+(slots>1?'s':'')+' on the timeline.':'No empty slots.'),el('div',{class:'row2'},el('button',{disabled:!slots||!vm,onclick:()=>cmd('fillSlots',{})},ic('film'),'Fill slots with my clips'),el('button',{disabled:!slots,onclick:()=>cmd('autoBeatEdit',{})},ic('bolt'),'Re-time to my music')));
 b.append(el('h4',{style:'margin-top:16px'},'Text templates'),el('div',{class:'muted',style:'margin-bottom:6px'},'Animated title intros and styled text; adds at the playhead.'));const ch=el('div',{class:'chips'});for(const k of ['glitchTitle','blurReveal','wipeTitle','dropTitle','riseLower','specCard','title','subtitle','lower','neon']){const p=TEXTP[k];if(!p)continue;ch.append(el('button',{class:'preset',style:`font-family:"${p.p.font||'Inter'}";color:${p.p.color||'#fff'}`,onclick:()=>cmd('addText',{template:k})},p.n))}b.append(ch);
 b.append(el('h4',{style:'margin-top:16px'},'Import'),el('label',{class:'pr',style:'cursor:pointer'},(()=>{const i=el('input',{type:'checkbox'});i.checked=!!PREFS.autoScenes;i.onchange=()=>{PREFS.autoScenes=i.checked;savePrefs()};return i})(),el('span',{},'Split long videos into scenes on import')))}
