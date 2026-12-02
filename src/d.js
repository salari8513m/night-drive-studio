/* ===== Preview, playback ===== */
const pv=$('#pv'),pctx=pv.getContext('2d'),ov=$('#ov'),octx=ov.getContext('2d');const boxes=new Map();let pickMode=false;
function resizeStage(){const [W,H]=dims(P.aspect,720);if(pv.width!==W||pv.height!==H){pv.width=ov.width=W;pv.height=ov.height=H}const wrap=$('#stageWrap'),st=$('#stage');const full=wrap.classList.contains('theater');const aw=wrap.clientWidth-(full?0:24),ah=wrap.clientHeight-(full?0:24);const s=Math.min(aw/W,ah/H);st.style.width=Math.max(10,W*s)+'px';st.style.height=Math.max(10,H*s)+'px';dirty=true}
let NDSR=0;
function loop(){requestAnimationFrame(loop);if(exporting||NDSR||!P)return;if(playing){playhead=Math.max(playStartPos,playStartPos+(AC.currentTime-playStartAC));const d=projDur();if(playhead>=d){playhead=d;pause()}dirty=true}
 if(dirty){dirty=false;syncVideos(playhead,playing);boxes.clear();renderFrame(pctx,playhead,pv.width,pv.height,{boxes});drawOverlay();updTime()}
 if(playing&&analyser){const a=new Uint8Array(analyser.fftSize);analyser.getByteTimeDomainData(a);let m=0;for(const v of a)m=Math.max(m,Math.abs(v-128));$('#meter i').style.width=Math.min(100,m/128*140)+'%'}else $('#meter i').style.width='0'}
function play(){const d=projDur();if(d<=0)return toast('Add media to the timeline first');if(playhead>=d-0.02)playhead=0;ac().resume();playStartAC=AC.currentTime+0.06;playStartPos=playhead;liveNodes=scheduleAudio(AC,master,playhead,playStartAC);playing=true;setBtn('bPlay','pause');dirty=true}
function pause(){if(!playing)return;playing=false;liveNodes.forEach(n=>{try{n.stop()}catch(e){}});liveNodes=[];setBtn('bPlay','play');for(const v of VE.values())v.pause();dirty=true}
function toggle(){playing?pause():play()}
function seek(t){const was=playing;if(was)pause();playhead=clamp(t,0,Math.max(projDur(),0));dirty=true;updPH();if(was)play();refreshKfUI()}
function updTime(){$('#tc').innerHTML=`<b>${fmt(playhead)}</b> / ${fmt(projDur())}`;updPH()}
function updPH(){$('#ph').style.left=(playhead*pps)+'px';if(playing){const s=$('#tls'),x=playhead*pps;if(x>s.scrollLeft+s.clientWidth-40||x<s.scrollLeft)s.scrollLeft=x-60}}
function drawOverlay(){octx.clearRect(0,0,ov.width,ov.height);const c=selClip();if(!c||playing)return;const b=boxes.get(c.id);if(!b)return;const k=ov.width/720;octx.save();octx.translate(b.cx,b.cy);octx.rotate(b.rot*Math.PI/180);octx.strokeStyle='#22d3ee';octx.lineWidth=2*k;octx.setLineDash([6*k,4*k]);octx.strokeRect(-b.w/2,-b.h/2,b.w,b.h);octx.setLineDash([]);octx.fillStyle='#fff';const hs=10*k;octx.fillRect(b.w/2-hs/2,b.h/2-hs/2,hs,hs);octx.beginPath();octx.arc(0,-b.h/2-22*k,6*k,0,Math.PI*2);octx.fill();octx.beginPath();octx.moveTo(0,-b.h/2);octx.lineTo(0,-b.h/2-16*k);octx.stroke();octx.restore()}
function toLocal(b,px,py){const dx=px-b.cx,dy=py-b.cy,a=-b.rot*Math.PI/180;return[dx*Math.cos(a)-dy*Math.sin(a),dx*Math.sin(a)+dy*Math.cos(a)]}
function hit(px,py){for(const tr of P.tracks){if(tr.type==='audio'||tr.hidden)continue;const cs=P.clips.filter(c=>c.trackId===tr.id&&playhead>=c.start&&playhead<c.start+c.dur).reverse();for(const c of cs){const b=boxes.get(c.id);if(!b)continue;const [lx,ly]=toLocal(b,px,py);if(Math.abs(lx)<=b.w/2&&Math.abs(ly)<=b.h/2)return c}}return null}
let pd=null;
ov.addEventListener('pointerdown',e=>{if(playing)pause();const r=ov.getBoundingClientRect(),px=(e.clientX-r.left)*ov.width/r.width,py=(e.clientY-r.top)*ov.height/r.height;
 if(pickMode){const c=selClip();pickMode=false;ov.style.cursor='';if(c){renderFrame(pctx,playhead,pv.width,pv.height,{noKey:true});const d=pctx.getImageData(Math.floor(px),Math.floor(py),1,1).data;pushUndo();c.chroma.color='#'+[d[0],d[1],d[2]].map(v=>v.toString(16).padStart(2,'0')).join('');c.chroma.on=true;changed();toast('Key color picked')}return}
 const k=ov.width/720;let c=selClip(),b=c&&boxes.get(c.id),mode=null;
 if(b){const [lx,ly]=toLocal(b,px,py);if(Math.abs(lx-b.w/2)<14*k&&Math.abs(ly-b.h/2)<14*k)mode='scale';else if(Math.hypot(lx,ly+b.h/2+22*k)<12*k)mode='rot';else if(Math.abs(lx)<=b.w/2&&Math.abs(ly)<=b.h/2)mode='move'}
 if(!mode){c=hit(px,py);if(!c){if(sel){sel=null;renderAll()}return}sel=c.id;b=boxes.get(c.id);mode='move';renderAll()}
 pd={c,mode,px,py,b,x0:propVal(c,'x'),y0:propVal(c,'y'),s0:propVal(c,'scale'),r0:propVal(c,'rot'),d0:Math.hypot(px-b.cx,py-b.cy)||1,a0:Math.atan2(py-b.cy,px-b.cx),moved:false};ov.setPointerCapture(e.pointerId)});
ov.addEventListener('pointermove',e=>{const r=ov.getBoundingClientRect(),px=(e.clientX-r.left)*ov.width/r.width,py=(e.clientY-r.top)*ov.height/r.height;
 if(!pd){const c=selClip(),b=c&&boxes.get(c.id);let cur='';if(pickMode)cur='crosshair';else if(b){const k=ov.width/720,[lx,ly]=toLocal(b,px,py);if(Math.abs(lx-b.w/2)<14*k&&Math.abs(ly-b.h/2)<14*k)cur='nwse-resize';else if(Math.hypot(lx,ly+b.h/2+22*k)<12*k)cur='grab';else if(Math.abs(lx)<=b.w/2&&Math.abs(ly)<=b.h/2)cur='move'}ov.style.cursor=cur;return}
 if(!pd.moved){if(Math.hypot(px-pd.px,py-pd.py)<2)return;pd.moved=true;beginEdit()}const c=pd.c;
 if(pd.mode==='move'){let nx=pd.x0+(px-pd.px)/ov.width,ny=pd.y0+(py-pd.py)/ov.height;if(snapOn){if(Math.abs(nx)<.012)nx=0;if(Math.abs(ny)<.012)ny=0}setProp(c,'x',+nx.toFixed(4));setProp(c,'y',+ny.toFixed(4))}
 else if(pd.mode==='scale'){setProp(c,'scale',+clamp(pd.s0*Math.hypot(px-pd.b.cx,py-pd.b.cy)/pd.d0,.02,20).toFixed(3))}
 else if(pd.mode==='rot'){let a=pd.r0+(Math.atan2(py-pd.b.cy,px-pd.b.cx)-pd.a0)*180/Math.PI;if(snapOn&&Math.abs(a%90)<4)a=Math.round(a/90)*90;setProp(c,'rot',+a.toFixed(1))}dirty=true});
ov.addEventListener('pointerup',()=>{if(pd&&pd.moved){endEdit()}pd=null});
ov.addEventListener('dblclick',e=>{const c=selClip();if(!c||c.type!=='text')return;const te=$('#txtEdit'),st=$('#stage').getBoundingClientRect(),b=boxes.get(c.id);if(!b)return;const s=st.width/ov.width;te.style.left=Math.max(0,(b.cx-b.w/2)*s)+'px';te.style.top=Math.max(0,(b.cy-b.h/2)*s)+'px';te.style.width=Math.max(200,b.w*s)+'px';te.value=c.text;te.style.display='block';te.focus();te.select();
 const done=()=>{te.removeEventListener('blur',done);te.style.display='none';if(te.value!==c.text){pushUndo();c.text=te.value;changed()}};te.addEventListener('blur',done);te.onkeydown=ev=>{if(ev.key==='Escape'||(ev.key==='Enter'&&(ev.ctrlKey||ev.metaKey)))te.blur();ev.stopPropagation()}});
ov.addEventListener('wheel',e=>{const c=selClip();if(!c||c.type==='audio'||!boxes.get(c.id))return;e.preventDefault();pushUndo();setProp(c,'scale',+clamp(propVal(c,'scale')*(e.deltaY<0?1.05:1/1.05),.02,20).toFixed(3));changed(true);renderProps()},{passive:false});
function fullscreen(){const w=$('#stageWrap');const fsOK=document.fullscreenEnabled&&w.requestFullscreen;if(document.fullscreenElement){document.exitFullscreen();return}if(w.classList.contains('theater')){w.classList.remove('theater');resizeStage();return}
 if(fsOK)w.requestFullscreen().then(()=>setTimeout(resizeStage,100)).catch(()=>{w.classList.add('theater');resizeStage()});else{w.classList.add('theater');resizeStage();toast('Press Esc to leave full view')}}
document.addEventListener('fullscreenchange',()=>setTimeout(resizeStage,80));

/* ===== Timeline UI ===== */
const TH=54;
function renderTimeline(){const tls=$('#tls');const d=Math.max(projDur()+15,(tls.clientWidth||800)/pps+2);const W=d*pps;$('#tlin').style.width=W+'px';$('#timeline').style.setProperty('--th',TH+'px');
 const ru=$('#ruler');ru.textContent='';const steps=[.1,.25,.5,1,2,5,10,15,30,60,120,300];const st=steps.find(s=>s*pps>=70)||600,sub=st/5;for(let t=0;t<=d;t+=sub){const major=Math.abs(t/st-Math.round(t/st))<1e-6;const k=el('div',{class:'tk'+(major?'':' s'),style:`left:${t*pps}px`},major?(st<1?fmt(t):fmt(t).slice(0,5)):'');ru.append(k)}
 for(const mk of (P.markers||[])){const m=el('div',{title:(mk.beat?'Beat':'Marker')+' at '+fmt(mk.t)+' — right-click to remove',style:`position:absolute;left:${mk.t*pps-4}px;bottom:0;width:8px;height:10px;background:${mk.beat?'#fde047':'#f472b6'};clip-path:polygon(50% 100%,0 0,100% 0);cursor:pointer`});m.addEventListener('contextmenu',e=>{e.preventDefault();pushUndo();P.markers=P.markers.filter(x=>x!==mk);changed()});m.addEventListener('pointerdown',e=>{e.stopPropagation();seek(mk.t)});ru.append(m)}
 const heads=$('#heads'),rows=$('#tracks');heads.textContent='';rows.textContent='';
 P.tracks.forEach((tr,i)=>{const icon=tr.type==='video'?'film':tr.type==='text'?'text':'music';
  const h=el('div',{class:'head '+tr.type},ic(icon),el('span',{title:tr.name},tr.name));
  if(tr.type!=='audio')h.append(el('button',{title:tr.hidden?'Show track':'Hide track',onclick:()=>{pushUndo();tr.hidden=!tr.hidden;changed()}},ic(tr.hidden?'eyeoff':'eye')));
  if(tr.type!=='text')h.append(el('button',{title:tr.muted?'Unmute track':'Mute track',onclick:()=>{pushUndo();tr.muted=!tr.muted;changed()}},ic(tr.muted?'voloff':'vol')));
  h.append(el('button',{title:'Move track up',onclick:()=>{if(i>0){pushUndo();[P.tracks[i-1],P.tracks[i]]=[P.tracks[i],P.tracks[i-1]];changed()}}},'▲'));
  h.append(el('button',{title:'Delete track (and its clips)',onclick:()=>{const n=P.clips.filter(c=>c.trackId===tr.id).length;if(n&&!h._arm){h._arm=1;toast('Click delete again to remove the track and its '+n+' clip(s)','warn');setTimeout(()=>h._arm=0,3000);return}pushUndo();P.clips=P.clips.filter(c=>c.trackId!==tr.id);P.tracks=P.tracks.filter(t=>t!==tr);changed()}},ic('x')));
  heads.append(h);
  const row=el('div',{class:'track '+tr.type});row.dataset.tid=tr.id;if(tr.hidden||tr.muted)row.style.opacity=.55;
  for(const c of P.clips.filter(c=>c.trackId===tr.id))row.append(clipEl(c));rows.append(row)});
 if(!P.clips.length&&rows.firstChild){const r=rows.children[Math.min(1,rows.children.length-1)];r.append(el('div',{class:'tlempty'},ic('upload'),'Drag media here, or use Import media'))}
 updPH()}
function clipEl(c){const m=c.mediaId?media(c.mediaId):null,rt=c.mediaId?M.get(c.mediaId):null;const w=Math.max(4,c.dur*pps);
 const e=el('div',{class:'clip '+c.type+(sel===c.id?' sel':'')+(c.slot&&!c.mediaId?' slot':''),style:`left:${c.start*pps}px;width:${w}px`});e.dataset.id=c.id;
 if(rt&&rt.thumb&&c.type!=='audio')e.style.backgroundImage=`url("${rt.thumb}")`;
 const name=c.type==='text'?(c.sub?'CC ':'T ')+String(c.text).replace(/\n/g,' '):(m?m.name:c.slot?'Slot '+(c.slotN||'')+' · drop a clip':'(missing media)');
 e.append(el('div',{class:'lb',style:(c.xt&&c.xt.type!=='none'?'left:16px;':'')+(w<44?'display:none':'')},name));const badges=[];if(c.speed!==1)badges.push(c.speed+'x');if(c.reverse)badges.push('REV');if(c.filter!=='none')badges.push('FLT');if(c.grade&&c.grade!=='none')badges.push('GRD');if(Object.values(c.fx||{}).some(v=>v>0))badges.push('FX');if(c.chroma&&c.chroma.on)badges.push('KEY');if(c.bgr&&c.bgr.on)badges.push('AI BG');if(c.mblur>0)badges.push('MB');if(c.reframe)badges.push('REFRAME');if(c.mask&&c.mask.type!=='none')badges.push('MASK');if(c.muted&&c.type!=='text'&&c.type!=='image')badges.push('MUTE');if(badges.length&&w>=120)e.append(el('div',{class:'fx',title:badges.join(' · ')},badges.join(' · ')));else if(badges.length)e.title=name+' · '+badges.join(' · ');
 if(c.type==='audio'&&rt&&rt.peaks){const cv=el('canvas');const cw=Math.min(4000,Math.ceil(w));cv.width=cw;cv.height=40;const x=cv.getContext('2d');x.fillStyle='#6ee7b7';const pk=rt.peaks;for(let i=0;i<cw;i++){const lt=i/cw*c.dur;const s=c.reverse?c.in+(c.dur-lt)*c.speed:c.in+lt*c.speed;const j=Math.floor(s*100);const v=(pk[j]||0)/(rt.pmax||1)*.95*Math.min(1.5,c.volume);const h=Math.max(1,Math.min(1,v)*38);x.fillRect(i,20-h/2,1,h)}e.append(cv)}
 if(c.tIn.type!=='none')e.append(el('div',{class:'tri',style:`left:0;width:${Math.min(w,c.tIn.dur*pps)}px`}));if(c.tOut.type!=='none')e.append(el('div',{class:'tro',style:`right:0;width:${Math.min(w,c.tOut.dur*pps)}px`}));
 if(c.fadeIn>0)e.append(el('div',{class:'tri',style:`left:0;width:${Math.min(w,c.fadeIn*pps)}px;background:linear-gradient(90deg,#0009,transparent)`}));if(c.fadeOut>0)e.append(el('div',{class:'tro',style:`right:0;width:${Math.min(w,c.fadeOut*pps)}px;background:linear-gradient(270deg,#0009,transparent)`}));
 const ts=new Set();for(const p in c.kf)for(const k of c.kf[p])ts.add(k.t.toFixed(3));ts.forEach(t=>e.append(el('div',{class:'kfd',style:`left:${t*pps}px`})));
 if(c.xt&&c.xt.type!=='none'&&prevOf(c))e.append(el('div',{class:'xtm'+(c.xt.type.startsWith('gl:')?' gl':''),title:'Transition: '+(XT[c.xt.type]||c.xt.type)},'⧓'));
 e.append(el('div',{class:'hl',title:'Drag to trim start'}),el('div',{class:'hr',title:'Drag to trim end'}));return e}
const xToTime=e=>{const r=$('#tracks').getBoundingClientRect();return Math.max(0,(e.clientX-r.left)/pps)};
function snapPts(ignore){const s=[0,playhead,...(P.markers||[]).map(m=>m.t)];for(const c of P.clips){if(c.id===ignore)continue;s.push(c.start,c.start+c.dur)}return s}
function snapT(t,pts){if(!snapOn)return[t,null];const th=8/pps;let best=null,bd=th;for(const p of pts){const d=Math.abs(p-t);if(d<bd){bd=d;best=p}}return best==null?[t,null]:[best,best]}
function showSnap(t){const s=$('#snapline');if(t==null){s.style.display='none';return}s.style.display='block';s.style.left=t*pps+'px'}
let td=null;
$('#tracks').addEventListener('pointerdown',e=>{if(e.button!==0)return;const ce=e.target.closest('.clip');if(!ce){if(e.target.closest('.track')){if(playing)pause();sel=null;seek(xToTime(e));renderAll()}return}
 const c=clip(ce.dataset.id);if(!c)return;const mode=e.target.classList.contains('hl')?'l':e.target.classList.contains('hr')?'r':'move';if(sel!==c.id){sel=c.id;$$('.clip.sel').forEach(x=>x.classList.remove('sel'));ce.classList.add('sel');renderProps();dirty=true}
 td={c,mode,x0:e.clientX,o:deep(c),el:ce,moved:false,pts:snapPts(c.id)};ce.setPointerCapture(e.pointerId)});
$('#tracks').addEventListener('pointermove',e=>{if(!td)return;let dx=(e.clientX-td.x0)/pps;if(!td.moved){if(Math.abs(e.clientX-td.x0)<3)return;td.moved=true;pushUndo()}const c=td.c,o=td.o,m=c.mediaId?media(c.mediaId):null,lim=m&&(c.type==='video'||c.type==='audio');
 if(td.mode==='move'){let ns=Math.max(0,o.start+dx);let [a,sa]=snapT(ns,td.pts);let [b,sb]=snapT(ns+o.dur,td.pts);if(sa!=null){ns=a;showSnap(sa)}else if(sb!=null){ns=b-o.dur;showSnap(sb)}else showSnap(null);c.start=Math.max(0,ns);
  const row=document.elementFromPoint(e.clientX,e.clientY);const tr=row&&row.closest&&row.closest('.track');if(tr){const t=track(tr.dataset.tid);if(t&&compat(t.type,c.type)&&t.id!==c.trackId){c.trackId=t.id;tr.append(td.el)}}td.el.style.left=c.start*pps+'px'}
 else if(td.mode==='l'){let lo=-o.start,hi=o.dur-.1;if(lim){if(!o.reverse)lo=Math.max(lo,-o.in/o.speed);else lo=Math.max(lo,o.dur-(m.dur-o.in)/o.speed)}dx=clamp(dx,lo,hi);let [s,sp]=snapT(o.start+dx,td.pts);if(sp!=null&&s-o.start>=lo&&s-o.start<=hi){dx=s-o.start;showSnap(sp)}else showSnap(null);
  c.start=o.start+dx;c.dur=o.dur-dx;if(!o.reverse)c.in=o.in+dx*o.speed;const nk={};for(const p in o.kf)nk[p]=o.kf[p].map(k=>({...k,t:k.t-dx}));c.kf=nk;td.el.style.left=c.start*pps+'px';td.el.style.width=c.dur*pps+'px'}
 else{let lo=.1-o.dur,hi=1e5;if(lim){if(!o.reverse)hi=(m.dur-o.in)/o.speed-o.dur;else hi=o.in/o.speed}dx=clamp(dx,lo,hi);let [s,sp]=snapT(o.start+o.dur+dx,td.pts);if(sp!=null&&s-o.start-o.dur>=lo&&s-o.start-o.dur<=hi){dx=s-o.start-o.dur;showSnap(sp)}else showSnap(null);c.dur=o.dur+dx;if(o.reverse)c.in=o.in-dx*o.speed;td.el.style.width=c.dur*pps+'px'}
 dirty=true});
$('#tracks').addEventListener('pointerup',()=>{if(!td)return;showSnap(null);const c=td.c;if(td.moved){if(!free(c.trackId,c.start,c.start+c.dur,[c.id])){c.trackId=trackFor(c.type,c.start,c.start+c.dur,null,[c.id]).id}changed()}else renderAll();td=null});
let rd=false;$('#ruler').addEventListener('pointerdown',e=>{rd=true;$('#ruler').setPointerCapture(e.pointerId);seek(xToTime(e))});$('#ruler').addEventListener('pointermove',e=>{if(rd){playhead=clamp(xToTime(e),0,projDur());dirty=true;updPH()}});$('#ruler').addEventListener('pointerup',()=>{rd=false;refreshKfUI()});
$('#tls').addEventListener('scroll',()=>{$('#heads').scrollTop=$('#tls').scrollTop});
$('#tls').addEventListener('wheel',e=>{if(e.ctrlKey||e.metaKey){e.preventDefault();setZoom(pps*(e.deltaY<0?1.15:1/1.15))}},{passive:false});
function setZoom(z){const s=$('#tls'),center=(s.scrollLeft+s.clientWidth/2)/pps;pps=clamp(z,8,400);$('#zoom').value=pps;renderTimeline();s.scrollLeft=center*pps-s.clientWidth/2}
$('#tracks').addEventListener('dragover',e=>{e.preventDefault();const r=e.target.closest('.track');$$('.track.dragover').forEach(x=>x!==r&&x.classList.remove('dragover'));if(r)r.classList.add('dragover')});
$('#tracks').addEventListener('dragleave',e=>{const r=e.target.closest('.track');if(r)r.classList.remove('dragover')});
$('#tracks').addEventListener('drop',e=>{e.preventDefault();e.stopPropagation();$('#dragGhost').style.display='none';$$('.track.dragover').forEach(x=>x.classList.remove('dragover'));const r=e.target.closest('.track');const t=xToTime(e);const d=e.dataTransfer.getData('text/plain');
 const sc=e.target.closest('.clip.slot');const slotId=sc&&sc.dataset.id;
 if(d&&d.startsWith('media:')){const m=media(d.slice(6));if(m){if(slotId&&m.type!=='audio')cmd('fillSlots',{slotIds:[slotId],mediaIds:[m.id]});else cmd('addClip',{mediaId:m.id,start:t,trackId:r&&r.dataset.tid})}}else if(e.dataTransfer.files.length)importFiles(e.dataTransfer.files,{time:t,trackId:r&&r.dataset.tid,slotId})});
