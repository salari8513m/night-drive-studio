/* ===== Timeline operations ===== */
const clipsOn=tid=>P.clips.filter(c=>c.trackId===tid).sort((a,b)=>a.start-b.start);
function free(tid,s,e,ignore){return !P.clips.some(c=>c.trackId===tid&&!(ignore&&ignore.includes(c.id))&&c.start<e-1e-4&&c.start+c.dur>s+1e-4)}
function trackFor(type,s,e,pref,ignore){const tt=type==='image'?'video':type;if(pref){const t=track(pref);if(t&&compat(t.type,type)&&free(t.id,s,e,ignore))return t}
 for(const t of P.tracks)if(t.type===tt&&free(t.id,s,e,ignore))return t;return addTrack(tt)}
function addTrack(tt){const n=P.tracks.filter(t=>t.type===tt).length+1;const t=mkTrack(tt,(tt==='video'?'Video ':tt==='text'?'Text ':'Audio ')+n);if(tt==='audio')P.tracks.push(t);else if(tt==='text')P.tracks.unshift(t);else{const i=P.tracks.findIndex(x=>x.type==='video');P.tracks.splice(i<0?P.tracks.length:i,0,t)}return t}
function addToTimeline(m,at,pref,noUndo){if(!noUndo)pushUndo();const type=m.type;const dur=type==='image'?5:m.dur;const c=defClip(type,{mediaId:m.id,start:Math.max(0,at||0),dur});if(type==='image'||type==='video'){c.fit='contain'}const t=trackFor(type,c.start,c.start+dur,pref);c.trackId=t.id;P.clips.push(c);sel=c.id;if(!noUndo)changed();return c}
function addText(preset){pushUndo();const c=defClip('text',Object.assign({start:playhead,dur:4},preset||{}));c.trackId=trackFor('text',c.start,c.start+c.dur).id;P.clips.push(c);sel=c.id;changed();return c}
function removeClip(id){pushUndo();P.clips=P.clips.filter(c=>c.id!==id);if(sel===id)sel=null;dropVid(id);changed()}
function splitKf(kf,at){const a={},b={};for(const p in kf){a[p]=kf[p].filter(k=>k.t<=at+1e-6);b[p]=kf[p].filter(k=>k.t>=at-1e-6).map(k=>({...k,t:k.t-at}))}return [a,b]}
function splitClip(c,t,noUndo){if(!c||t<=c.start+0.04||t>=c.start+c.dur-0.04)return null;if(!noUndo)pushUndo();const d1=t-c.start,d2=c.dur-d1;const c2=deep(c);c2.id=uid();
 if(c.reverse){c2.in=c.in;c.in=c.in+d2*c.speed}else{c2.in=c.in+d1*c.speed}
 if(c.ramp&&c.ramp!=='none'){c.ramp='none';c2.ramp='none';toast('Speed ramp removed on split parts','warn')}c2.xt={type:'none',dur:.6};c.dur=d1;c2.start=t;c2.dur=d2;const [k1,k2]=splitKf(c.kf,d1);c.kf=k1;c2.kf=k2;c2.tIn={type:'none',dur:.5};c.tOut={type:'none',dur:.5};c2.fadeIn=0;c.fadeOut=0;c2.fx.flash=0;
 P.clips.push(c2);if(!noUndo){sel=c2.id;changed()}return c2}
function splitAtPlayhead(){let c=selClip();if(!c||playhead<=c.start||playhead>=c.start+c.dur){const hits=P.clips.filter(x=>playhead>x.start&&playhead<x.start+x.dur);if(!hits.length)return toast('Move the playhead over a clip to split it');if(c&&!hits.includes(c))c=null;if(!c){pushUndo();hits.forEach(h=>splitClip(h,playhead,true));changed();return}}splitClip(c,playhead)}
function dupClip(){const c=selClip();if(!c){toast('Select a clip first');return}pushUndo();const d=deep(c);d.id=uid();d.start=c.start+c.dur;d.trackId=trackFor(c.type,d.start,d.start+d.dur,c.trackId).id;P.clips.push(d);sel=d.id;changed()}
function freezeFrame(){const c=selClip();if(!c||c.type!=='video')return toast('Select a video clip, then put the playhead on the frame to freeze','warn');if(playhead<c.start||playhead>c.start+c.dur)return toast('Put the playhead inside the selected clip','warn');
 const v=getVid(c);const m=media(c.mediaId);if(!v||v.readyState<2)return toast('Frame not ready yet, try again in a moment','warn');const cv=el('canvas');cv.width=m.w;cv.height=m.h;cv.getContext('2d').drawImage(v,0,0,m.w,m.h);
 cv.toBlob(async b=>{const im={id:uid(),name:'Freeze '+fmt(playhead)+'.png',type:'image',dur:2,w:m.w,h:m.h,size:b.size};await loadMedia(im,b);Store.putMedia(im.id,b);pushUndo();P.media.push(im);
  const fd=2;let rest=null;if(playhead>c.start+0.04&&playhead<c.start+c.dur-0.04)rest=splitClip(c,playhead,true);for(const o of P.clips)if(o.trackId===c.trackId&&o.start>=playhead-1e-4&&o.id!==c.id)o.start+=fd;
  const f=deep(c);Object.assign(f,{id:uid(),type:'image',mediaId:im.id,start:playhead,dur:fd,in:0,speed:1,reverse:false,kf:{},tIn:{type:'none',dur:.5},tOut:{type:'none',dur:.5},volume:1,fadeIn:0,fadeOut:0});P.clips.push(f);sel=f.id;changed();toast('Freeze frame added (2 s)')},'image/png')}
function extractAudio(){const c=selClip();if(!c||c.type!=='video')return toast('Select a video clip','warn');const rt=M.get(c.mediaId);if(!rt||!rt.buffer)return toast('This video has no decodable audio','warn');pushUndo();const a=defClip('audio',{mediaId:c.mediaId,start:c.start,dur:c.dur,in:c.in,speed:c.speed,reverse:c.reverse,volume:c.volume,fadeIn:c.fadeIn,fadeOut:c.fadeOut});a.trackId=trackFor('audio',a.start,a.start+a.dur).id;P.clips.push(a);c.muted=true;sel=a.id;changed();toast('Audio extracted to its own track')}
function setSpeed(c,s){const span=srcSpan(c);c.speed=s;c.dur=Math.max(.05,span/s)}

/* ===== Keyframes ===== */
function bez(x1,y1,x2,y2,x){const cx=3*x1,bx=3*(x2-x1)-cx,ax=1-cx-bx,cy=3*y1,by=3*(y2-y1)-cy,ay=1-cy-by;let t=x;for(let i=0;i<8;i++){const xx=((ax*t+bx)*t+cx)*t-x,d=(3*ax*t+2*bx)*t+cx;if(Math.abs(xx)<1e-5||!d)break;t-=xx/d}t=clamp(t,0,1);return((ay*t+by)*t+cy)*t}
function ease(e,u,b){switch(e){case'in':return u*u;case'out':return 1-(1-u)*(1-u);case'inout':return u<.5?4*u*u*u:1-Math.pow(-2*u+2,3)/2;case'hold':return 0;case'bezier':{const z=b||[.25,.1,.25,1];return bez(z[0],z[1],z[2],z[3],u)}default:return u}}
function kv(c,p,lt){const a=c.kf&&c.kf[p];if(!a||!a.length)return c[p];if(lt<=a[0].t)return a[0].v;const L=a[a.length-1];if(lt>=L.t)return L.v;for(let i=0;i<a.length-1;i++){const A=a[i],B=a[i+1];if(lt>=A.t&&lt<=B.t){const u=(lt-A.t)/Math.max(1e-6,B.t-A.t);return A.v+(B.v-A.v)*ease(A.e,u,A.bz)}}return c[p]}
function kfAt(c,p,lt){const a=c.kf[p]||[];return a.find(k=>Math.abs(k.t-lt)<0.02)}
function setKey(c,p,lt,v){c.kf[p]=c.kf[p]||[];const k=kfAt(c,p,lt);if(k)k.v=v;else{c.kf[p].push({t:lt,v,e:'inout'});c.kf[p].sort((a,b)=>a.t-b.t)}}
function setProp(c,p,v){if(KFP.includes(p)&&c.kf[p]&&c.kf[p].length){setKey(c,p,clamp(playhead-c.start,0,c.dur),v)}else setPath(c,p,v)}
function propVal(c,p){return KFP.includes(p)?kv(c,p,clamp(playhead-c.start,0,c.dur)):getPath(c,p)}

/* ===== Video element pool (one per clip) ===== */
const VE=new Map();let VP=null;function vpool(){if(!VP){VP=el('div',{style:'position:fixed;left:0;bottom:0;width:2px;height:2px;overflow:hidden;opacity:.01;pointer-events:none;z-index:-1'});document.body.append(VP)}return VP}
function getVid(c){let v=VE.get(c.id);const rt=M.get(c.mediaId);if(!rt)return null;if(!v||v._src!==rt.url){if(v){v.pause();v.removeAttribute('src')}v=el('video',{muted:true,preload:'auto',playsInline:true});v.crossOrigin=null;v.src=rt.url;v._src=rt.url;v.addEventListener('seeked',()=>{dirty=true});vpool().append(v);v.addEventListener('loadeddata',()=>{dirty=true});VE.set(c.id,v)}return v}
function dropVid(id){const v=VE.get(id);if(v){v.pause();v.removeAttribute('src');v.load();v.remove();VE.delete(id)}}
function gcVids(){for(const id of [...VE.keys()])if(!clip(id))dropVid(id)}
function prevOf(c){let best=null;for(const o of P.clips)if(o.trackId===c.trackId&&o.id!==c.id&&Math.abs(o.start+o.dur-c.start)<.06)best=o;return best}
function xtInfo(){const pre=new Map(),post=new Map(),pairs=[];for(const B of P.clips){if(!B.xt||B.xt.type==='none')continue;const A=prevOf(B);if(!A)continue;const d=Math.min(B.xt.dur,A.dur,B.dur);if(d<.05)continue;pre.set(B.id,d/2);post.set(A.id,d/2);pairs.push({A,B,d,s:B.start-d/2,e:B.start+d/2,type:B.xt.type})}return{pre,post,pairs}}
function syncVideos(t,live){const X=xtInfo();for(const c of P.clips){if(c.type!=='video')continue;const tr=track(c.trackId);const s0=c.start-(X.pre.get(c.id)||0),e0=c.start+c.dur+(X.post.get(c.id)||0);const act=t>=s0-0.001&&t<e0&&tr&&!tr.hidden;const near=act||(t<s0&&s0-t<1.5&&tr&&!tr.hidden);const v=near?getVid(c):VE.get(c.id);if(!v)continue;
  if(act){const target=srcTimeX(c,t);const rate=c.speed*rampS(c,(t-c.start)/c.dur);if(live&&!c.reverse){const r=clamp(rate,.0625,16);if(Math.abs(v.playbackRate-r)>.01)v.playbackRate=r;if(v.paused){if(Math.abs(v.currentTime-target)>.05&&!v.seeking)v.currentTime=target;v.play().catch(()=>{})}else if(Math.abs(v.currentTime-target)>.3&&!v.seeking)v.currentTime=target}
   else{if(!v.paused)v.pause();if(Math.abs(v.currentTime-target)>0.015&&!v.seeking)v.currentTime=target}}
  else{if(!v.paused)v.pause();const pre=srcTimeX(c,s0);if(t<s0&&s0-t<1.5&&Math.abs(v.currentTime-pre)>.05&&!v.seeking)v.currentTime=pre}}}
function rippleDelete(){const c=selClip();if(!c)return toast('Select a clip first');pushUndo();const s=c.start,d=c.dur;P.clips=P.clips.filter(x=>x.id!==c.id);for(const o of P.clips)if(o.trackId===c.trackId&&o.start>=s-1e-4)o.start-=d;dropVid(c.id);sel=null;changed()}
function closeGaps(tid){const tr=tid||(selClip()&&selClip().trackId);if(!tr)return toast('Select a clip on the track to tidy','warn');pushUndo();let t=0;for(const c of clipsOn(tr)){c.start=t;t+=c.dur}changed();toast('Gaps closed')}
/* beats */
function detectBeats(rt,s0,s1,sens){const pk=rt.peaks;if(!pk)return[];const a=Math.max(0,Math.floor(s0*100)),b=Math.min(pk.length,Math.ceil(s1*100));const e=[];for(let i=a;i<b;i++)e.push(pk[i]*pk[i]);const fl=e.map((v,i)=>{let m=0,n=0;for(let j=Math.max(0,i-25);j<i;j++){m+=e[j];n++}return Math.max(0,v-(n?m/n:0)*1.35)});
 const mean=fl.reduce((x,y)=>x+y,0)/Math.max(1,fl.length),sd=Math.sqrt(fl.reduce((x,y)=>x+(y-mean)*(y-mean),0)/Math.max(1,fl.length));const th=mean+sd*(sens==null?1.1:sens);const out=[];let last=-1e9;
 for(let i=2;i<fl.length-2;i++){if(fl[i]>th&&fl[i]>=fl[i-1]&&fl[i]>=fl[i+1]&&fl[i]>=fl[i-2]&&fl[i]>=fl[i+2]){const t=(a+i)/100;if(t-last>=.24){out.push(t);last=t}}}return out}
function beatsForClip(c,sens){const rt=M.get(c.mediaId);if(!rt||!rt.peaks)return[];const s0=c.in,s1=c.in+c.dur*c.speed;return detectBeats(rt,s0,s1,sens).map(s=>c.start+(s-c.in)/c.speed).filter(t=>t>=c.start&&t<=c.start+c.dur)}
function markBeats(c,sens){if(!c||(c.type!=='audio'&&c.type!=='video'))return toast('Select a music or video clip','warn');const bt=beatsForClip(c,sens);if(!bt.length)return toast('No beats found in this clip','warn');pushUndo();P.markers=(P.markers||[]).filter(m=>m.t<c.start||m.t>c.start+c.dur);bt.forEach(t=>P.markers.push({t,beat:true}));P.markers.sort((a,b)=>a.t-b.t);changed();toast(bt.length+' beats marked')}
function alignCutsToBeats(tid,minLen){const tr=tid||(selClip()&&selClip().trackId);const mk=(P.markers||[]).map(m=>m.t);if(!tr||!mk.length)return toast('Mark beats first, then select a clip on the video track','warn');pushUndo();minLen=minLen||.35;let t=null;
 for(const c of clipsOn(tr)){if(t!=null)c.start=t;const m=c.mediaId&&media(c.mediaId);const maxD=(c.type==='video'&&m)?(c.reverse?(c.in+c.dur*c.speed)/c.speed:(m.dur-c.in)/c.speed):1e9;const want=c.start+c.dur;let best=null,bd=1e9;for(const x of mk){if(x<c.start+minLen||x>c.start+maxD+1e-3)continue;const d=Math.abs(x-want);if(d<bd){bd=d;best=x}}if(best!=null){const nd=best-c.start;if(c.reverse)c.in=Math.max(0,c.in+(c.dur-nd)*c.speed);c.dur=nd}t=c.start+c.dur}changed();toast('Cuts aligned to the beat')}
function cutToBeats(){const c=selClip();if(!c||c.type!=='video')return toast('Select a video clip','warn');const mk=(P.markers||[]).map(m=>m.t).filter(t=>t>c.start+.1&&t<c.start+c.dur-.1);if(!mk.length)return toast('No beat markers inside this clip. Mark beats on your music first.','warn');pushUndo();let cur=c;for(const t of mk){const n=splitClip(cur,t,true);if(n)cur=n}changed();toast('Split into '+(mk.length+1)+' parts on the beat')}
/* ===== One-click helpers (v0.3) ===== */
function musicClip(){const c=selClip();if(c&&c.type==='audio'&&(M.get(c.mediaId)||{}).peaks)return c;const as=P.clips.filter(x=>x.type==='audio'&&(M.get(x.mediaId)||{}).peaks);return as.sort((a,b)=>b.dur-a.dur)[0]||null}
function autoBeatEdit(opt){opt=opt||{};const mu=musicClip();if(!mu)return toast('Add music first (Audio tab), then use Auto beat edit','warn');
 const sc=selClip();let tid=sc&&(sc.type==='video'||sc.type==='image')?sc.trackId:null;if(!tid){const t=P.tracks.find(t=>t.type==='video'&&!t.hidden&&P.clips.some(c=>c.trackId===t.id));tid=t&&t.id}
 if(!tid)return toast('Add video clips to the timeline first','warn');
 const minCut=opt.minCut||.4;const raw=beatsForClip(mu,opt.sens==null?1.1:opt.sens);const beats=[];let last=-1e9;for(const t of raw){if(t-last>=minCut-1e-6){beats.push(t);last=t}}
 if(beats.length<2)return toast('Not enough beats found in this music','warn');
 pushUndo();P.markers=(P.markers||[]).filter(m=>!m.beat||m.t<mu.start||m.t>mu.start+mu.dur);beats.forEach(t=>P.markers.push({t,beat:true}));P.markers.sort((a,b)=>a.t-b.t);
 const cs=clipsOn(tid).filter(c=>c.type==='video'||c.type==='image');let n=0;
 if(cs.length===1){let cur=cs[0];for(const t of beats){if(t<cur.start+minCut-1e-3||t>cur.start+cur.dur-.1)continue;const nx=splitClip(cur,t,true);if(nx){cur=nx;n++}}}
 else{let t=cs[0].start;for(const c of cs){c.start=t;const m=c.mediaId&&media(c.mediaId);const maxD=c.type==='video'&&m?(c.reverse?(c.in+c.dur*c.speed)/c.speed:(m.dur-c.in)/c.speed):60;const want=t+Math.min(maxD,c.dur);let best=null,bd=1e9;
   for(const b of beats){if(b<t+minCut-1e-3||b>t+maxD+1e-3)continue;const d=Math.abs(b-want);if(d<bd){bd=d;best=b}}
   if(best!=null){const nd=best-t;if(c.reverse)c.in=Math.max(0,c.in+(c.dur-nd)*c.speed);c.dur=nd;n++}t=c.start+c.dur}}
 changed();toast(cs.length===1?`Auto beat edit: ${beats.length} beats, clip cut into ${n+1} parts`:`Auto beat edit: ${n} clips snapped to ${beats.length} beats`);return{beats:beats.length,cuts:n}}
const LOOK_KEYS=['filter','filterAmt','grade','gradeAmt','bright','contrast','sat','exposure','blur','fx'];let lookClip=null;
function copyLook(){const c=selClip();if(!c||c.type==='audio')return toast('Select a video, image or text clip to copy its look','warn');lookClip={};for(const k of LOOK_KEYS)lookClip[k]=deep(c[k]);toast('Look copied (filter, grade, adjust, effects)');updLookBtns()}
function pasteLook(all){if(!lookClip)return toast('Copy a clip\u2019s look first','warn');const c=selClip();const tg=all?P.clips.filter(x=>x.type==='video'||x.type==='image'):(c&&c.type!=='audio'?[c]:[]);if(!tg.length)return toast('Select a clip to paste onto','warn');pushUndo();for(const t of tg)for(const k of LOOK_KEYS)t[k]=deep(lookClip[k]);changed();toast('Look pasted'+(all?' to '+tg.length+' clips':''))}
function updLookBtns(){const b=$('#bPasteLook');if(b)b.disabled=!lookClip}
function applyXtAll(type,dur,trackId){if(!type||type==='none')return toast('Pick a transition first','warn');pushUndo();let n=0;for(const x of P.clips){if(x.type==='audio')continue;if(trackId&&x.trackId!==trackId)continue;if(prevOf(x)){x.xt={type,dur:dur||.6};n++}}
 if(!n){undoStack.pop();updUndo();return toast('No back-to-back clips found. Split a clip or line clips up without gaps.','warn')}addRecent('xt',type);changed();toast(`${XT[type]||type} applied to ${n} cut${n>1?'s':''}`)}
function speedPreset(s){const c=selClip();if(!c||(c.type!=='video'&&c.type!=='audio'))return toast('Select a video or audio clip','warn');pushUndo();const m=c.mediaId&&media(c.mediaId);setSpeed(c,s);if(m&&!c.reverse&&c.in+c.dur*c.speed>m.dur)c.dur=Math.max(.05,(m.dur-c.in)/c.speed);changed();toast('Speed '+s+'×')}
function rampPreset(r){const c=selClip();if(!c||(c.type!=='video'&&c.type!=='audio'))return toast('Select a video or audio clip','warn');pushUndo();c.ramp=r;changed();toast(r==='none'?'Speed ramp off':'Speed ramp: '+RAMPS[r])}
