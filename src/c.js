/* ===== Render engine (shared by preview and export) ===== */
const LC={};let NS='';
function layer(k,W,H){k=NS+k;let c=LC[k];if(!c)c=LC[k]=document.createElement('canvas');if(c.width!==W||c.height!==H){c.width=W;c.height=H}return c}
const hex=h=>{h=(h||'#000').replace('#','');if(h.length===3)h=h.split('').map(x=>x+x).join('');const n=parseInt(h,16);return[(n>>16)&255,(n>>8)&255,n&255]};
const backOut=k=>{const s=1.70158;k-=1;return k*k*((s+1)*k+s)+1};
let NOISE=null,SCAN=null;
function noiseCanvas(){if(NOISE)return NOISE;const c=document.createElement('canvas');c.width=c.height=256;const x=c.getContext('2d'),id=x.createImageData(256,256);for(let i=0;i<id.data.length;i+=4){const v=Math.random()*255;id.data[i]=id.data[i+1]=id.data[i+2]=v;id.data[i+3]=255}x.putImageData(id,0,0);return NOISE=c}
function scanCanvas(){if(SCAN)return SCAN;const c=document.createElement('canvas');c.width=4;c.height=4;const x=c.getContext('2d');x.fillStyle='rgba(0,0,0,.9)';x.fillRect(0,0,4,2);return SCAN=c}
function transState(c,lt){const S={dx:0,dy:0,sc:1,rot:0,a:1,blur:0,white:0,black:0,wipe:null,glitch:0};
 const ap=(tr,k,isIn)=>{const e=ease('inout',k),q=1-e;switch(tr.type){case'fade':S.a*=e;break;case'black':S.black=Math.max(S.black,q);break;case'white':S.white=Math.max(S.white,q);break;
  case'zoomIn':S.sc*=isIn?1-0.4*q:1+0.6*q;S.a*=e;break;case'zoomOut':S.sc*=isIn?1+0.6*q:1-0.4*q;S.a*=e;break;
  case'slideL':S.dx+=isIn?q:-q;break;case'slideR':S.dx+=isIn?-q:q;break;case'slideU':S.dy+=isIn?q:-q;break;case'slideD':S.dy+=isIn?-q:q;break;
  case'wipeL':case'wipeR':case'wipeU':case'wipeD':S.wipe={d:tr.type.slice(4),p:e};break;case'blur':S.blur+=q*0.04;S.a*=e;break;case'spin':S.rot+=(isIn?-1:1)*q*180;S.sc*=Math.max(.01,e);break;case'glitchT':S.glitch=Math.max(S.glitch,q);S.a*=q>.5&&rnd(Math.floor(lt*30))>.5?.25:1;break}};
 const di=Math.min(c.tIn.dur,c.dur),dout=Math.min(c.tOut.dur,c.dur);
 if(c.tIn.type!=='none'&&lt<di)ap(c.tIn,clamp(lt/di,0,1),true);
 if(c.tOut.type!=='none'&&c.dur-lt<dout)ap(c.tOut,clamp((c.dur-lt)/dout,0,1),false);return S}
function filterCss(c,W,T){const b=[];const br=(1+c.bright)*Math.pow(2,c.exposure);if(Math.abs(br-1)>1e-3)b.push(`brightness(${br.toFixed(3)})`);if(c.contrast)b.push(`contrast(${(1+c.contrast).toFixed(3)})`);if(c.sat)b.push(`saturate(${Math.max(0,1+c.sat).toFixed(3)})`);
 const bl=c.blur*W/1000+T.blur*W;if(bl>0.05)b.push(`blur(${bl.toFixed(2)}px)`);if(c.fx&&c.fx.oldFilm)b.push(`sepia(${(c.fx.oldFilm*.7).toFixed(2)}) contrast(${1+c.fx.oldFilm*.15})`);if(c.fx&&c.fx.bwFlash&&Math.floor(T._t*8)%4===0)b.push(`grayscale(${c.fx.bwFlash}) contrast(1.4)`);if(c.fx&&c.fx.vhs)b.push(`saturate(${1+c.fx.vhs*.35}) contrast(${1+c.fx.vhs*.1})`);const f=FILTERS[c.filter]||FILTERS.none;return{base:b.join(' '),preset:f.css,f}}
function rgbSplit(L,W,H,dx,dy){const out=layer('RGB',W,H),o=out.getContext('2d');o.setTransform(1,0,0,1,0,0);o.globalAlpha=1;o.globalCompositeOperation='source-over';o.clearRect(0,0,W,H);
 for(const [col,ox,oy] of [['#ff0000',dx,dy],['#00ff00',0,0],['#0000ff',-dx,-dy]]){const tmp=layer('CH',W,H),t=tmp.getContext('2d');t.globalCompositeOperation='source-over';t.clearRect(0,0,W,H);t.drawImage(L,0,0);t.globalCompositeOperation='multiply';t.fillStyle=col;t.fillRect(0,0,W,H);t.globalCompositeOperation='destination-in';t.drawImage(L,0,0);o.globalCompositeOperation='lighter';o.drawImage(tmp,ox,oy)}o.globalCompositeOperation='source-over';return out}
function chromaKey(lx,W,H,ch){const id=lx.getImageData(0,0,W,H),d=id.data;const [kr,kg,kb]=hex(ch.color);const kcb=-0.168736*kr-0.331264*kg+0.5*kb,kcr=0.5*kr-0.418688*kg-0.081312*kb;const sim=ch.sim*180,sm=Math.max(1,ch.smooth*180),sp=ch.spill||0;const dom=kg>=kr&&kg>=kb?1:kb>=kr?2:0;
 for(let i=0;i<d.length;i+=4){if(!d[i+3])continue;const r=d[i],g=d[i+1],b=d[i+2];const cb=-0.168736*r-0.331264*g+0.5*b,cr=0.5*r-0.418688*g-0.081312*b;const dist=Math.sqrt((cb-kcb)*(cb-kcb)+(cr-kcr)*(cr-kcr));
  if(dist<sim){d[i+3]=0;continue}if(dist<sim+sm)d[i+3]=d[i+3]*(dist-sim)/sm;if(sp){const o1=d[i+(dom+1)%3],o2=d[i+(dom+2)%3],lim=(o1+o2)/2,v=d[i+dom];if(v>lim)d[i+dom]=lim+(v-lim)*(1-sp*(dist<sim+sm*2?1:.4))}}lx.putImageData(id,0,0)}
function drawText(x,c,lt,W,H,sc){const u=H/1080,fs=Math.max(1,c.size*u);const txt=String(c.text==null?'':c.text);const lines=txt.split('\n');const rtl=/[\u0590-\u08FF\uFB1D-\uFEFC]/.test(txt);
 let n=Infinity,a=1,dy=0,s=1,trk=0,letters=false;const d=Math.max(.05,c.animDur||.6),k=clamp(lt/d,0,1),ko=clamp((c.dur-lt)/d,0,1);
 switch(c.anim){case'fade':a*=k;break;case'slideUp':a*=k;dy+=(1-ease('out',k))*fs*1.2;break;case'pop':s*=Math.max(.01,backOut(k));a*=Math.min(1,k*3);break;case'zoom':s*=.3+.7*ease('out',k);a*=k;break;
  case'bounce':dy-=Math.abs(Math.sin(k*Math.PI*2.5))*(1-k)*fs;a*=Math.min(1,k*4);break;case'typewriter':{const tot=txt.length;n=Math.floor(tot*clamp(lt/Math.max(d,tot*.06),0,1));break}
  case'letters':if(rtl)a*=k;else{letters=true;n=txt.length*clamp(lt/Math.max(d,txt.length*.05),0,1)}break;case'tracking':trk=(1-ease('out',k))*fs*.6;a*=k;break}
 switch(c.animOut){case'fade':a*=ko;break;case'slideDown':dy+=(1-ko)*fs*1.2;a*=ko;break;case'zoomOut':s*=.3+.7*ko;a*=ko;break;case'pop':s*=Math.max(.01,ko);break}
 x.translate(0,dy);x.scale(s*sc*(c.flipH?-1:1),s*sc*(c.flipV?-1:1));x.globalAlpha*=clamp(a,0,1);
 x.font=`${c.italic?'italic ':''}${c.bold?'700':'400'} ${fs}px "${c.font}", Vazirmatn, sans-serif`;x.textBaseline='middle';x.direction=rtl?'rtl':'ltr';
 if('letterSpacing' in x)x.letterSpacing=((c.spacing||0)*u+trk)+'px';
 const lh=fs*(c.lineH||1.2),ws=lines.map(l=>x.measureText(l).width),mw=Math.max(1,...ws),th=lh*lines.length,pad=fs*.35;
 if(c.bg){x.save();x.globalAlpha*=c.bgOpacity;x.fillStyle=c.bgColor;const r=fs*.2,bx=-mw/2-pad,by=-th/2-pad*.6;x.beginPath();x.roundRect?x.roundRect(bx,by,mw+pad*2,th+pad*1.2,r):x.rect(bx,by,mw+pad*2,th+pad*1.2);x.fill();x.restore()}
 const ax=c.align==='left'?-mw/2:c.align==='right'?mw/2:0;x.textAlign=c.align==='left'?'left':c.align==='right'?'right':'center';
 let glow=c.glow||0;if(c.anim==='glow')glow=Math.max(glow,.4+.6*Math.abs(Math.sin(lt*3)));
 let used=0;
 lines.forEach((ln,i)=>{const y=-th/2+lh*(i+.5);let show=ln;if(isFinite(n)&&!letters){const rem=Math.max(0,Math.floor(n)-used);show=ln.slice(0,rem)}used+=ln.length+1;if(!show&&!letters)return;
  const pass=(fill)=>{if(letters){let px=ax-(x.textAlign==='center'?ws[i]/2:x.textAlign==='right'?ws[i]:0);const sa=x.textAlign;x.textAlign='left';for(let j=0;j<ln.length;j++){const idx=used-ln.length-1+j;const al=clamp(n-idx,0,1);if(al<=0)break;x.save();x.globalAlpha*=al;x.translate(0,(1-al)*fs*.4);fill(ln[j],px,y);x.restore();px+=x.measureText(ln[j]).width+((c.spacing||0)*u)}x.textAlign=sa}else fill(show,ax,y)};
  if(glow){x.save();x.shadowColor=c.glowColor;x.shadowBlur=fs*.5*glow;x.fillStyle=c.glowColor;pass((t,px,py)=>x.fillText(t,px,py));x.restore()}
  x.save();if(c.shadow){x.shadowColor=c.shadowColor;x.shadowBlur=c.shadow*u;x.shadowOffsetX=c.shadowX*u;x.shadowOffsetY=c.shadowY*u}
  if(c.stroke>0){x.lineJoin='round';x.lineWidth=c.stroke*u*2;x.strokeStyle=c.strokeColor;pass((t,px,py)=>x.strokeText(t,px,py));x.shadowColor='transparent'}
  x.fillStyle=c.color;pass((t,px,py)=>x.fillText(t,px,py));x.restore()});
 return{bw:mw+pad*2,bh:th+pad*1.2,s}}
function maskShape(mx,m,bw,bh){const mw=m.w*bw,mh=m.h*bh;mx.save();mx.translate(m.x*bw,m.y*bh);mx.rotate(m.rot*Math.PI/180);mx.beginPath();
 if(m.type==='rect')mx.rect(-mw/2,-mh/2,mw,mh);else if(m.type==='round'){if(mx.roundRect)mx.roundRect(-mw/2,-mh/2,mw,mh,Math.min(mw,mh)*.25);else mx.rect(-mw/2,-mh/2,mw,mh)}else if(m.type==='ellipse')mx.ellipse(0,0,Math.max(1,mw/2),Math.max(1,mh/2),0,0,Math.PI*2);
 else if(m.type==='linear')mx.rect(-bw*4,0,bw*8,bh*4);else if(m.type==='mirror')mx.rect(-bw*4,-mh/2,bw*8,mh);else if(m.type==='star'){for(let i=0;i<10;i++){const r=(i%2?.45:1)*Math.min(mw,mh)/2,a=-Math.PI/2+i*Math.PI/5;mx.lineTo(Math.cos(a)*r,Math.sin(a)*r)}mx.closePath()}
 else if(m.type==='heart'){const s=Math.min(mw,mh)/2;mx.moveTo(0,s*.35);mx.bezierCurveTo(-s*1.1,-s*.35,-s*.55,-s*1.1,0,-s*.45);mx.bezierCurveTo(s*.55,-s*1.1,s*1.1,-s*.35,0,s*.35+s*.6);mx.closePath()}
 mx.fill();mx.restore()}
function drawClip(ctx,c,t,W,H,opt){const lt=t-c.start;let src=null,sw=0,sh=0;
 if(c.type==='video'){const v=getVid(c);if(!v||v.readyState<2||!v.videoWidth)return;src=v;sw=v.videoWidth;sh=v.videoHeight}
 else if(c.type==='image'){const rt=M.get(c.mediaId);if(!rt||!rt.img)return;src=rt.img;sw=src.naturalWidth||src.width;sh=src.naturalHeight||src.height}
 let x=kv(c,'x',lt),y=kv(c,'y',lt),sc=kv(c,'scale',lt),rot=kv(c,'rot',lt),op=kv(c,'opacity',lt);const T=opt&&opt.noTrans?{dx:0,dy:0,sc:1,rot:0,a:1,blur:0,white:0,black:0,wipe:null,glitch:0}:transState(c,lt);x+=T.dx;y+=T.dy;sc*=T.sc;rot+=T.rot;op*=T.a;const fx=c.fx||{};
 if(fx.shake){x+=(rnd(Math.floor(t*30))-.5)*.04*fx.shake;y+=(rnd(Math.floor(t*30)+7)-.5)*.04*fx.shake;rot+=(rnd(Math.floor(t*30)+3)-.5)*3*fx.shake}
 if(fx.zoomPulse)sc*=1+fx.zoomPulse*.12*Math.pow(Math.abs(Math.sin(lt*Math.PI)),4);
 if(fx.strobe&&Math.floor(t*12)%2)op*=1-fx.strobe*.85;if(op<=.002||sc<=0)return;
 const L=layer('L',W,H),lx=L.getContext('2d');lx.setTransform(1,0,0,1,0,0);lx.globalAlpha=1;lx.globalCompositeOperation='source-over';lx.filter='none';lx.clearRect(0,0,W,H);
 if(src&&c.fit==='blurfill'){const s2=Math.max(W/sw,H/sh);lx.filter=`blur(${(W*.035).toFixed(1)}px) brightness(.7) saturate(1.2)`;lx.drawImage(src,(W-sw*s2)/2-W*.05,(H-sh*s2)/2-H*.05,sw*s2*1.1,sh*s2*1.1);lx.filter='none'}
 const cx=W/2+x*W,cy=H/2+y*H;lx.translate(cx,cy);lx.rotate(rot*Math.PI/180);let bw,bh;T._t=t;const F=filterCss(c,W,T);
 if(src){const sx=c.cropL*sw,sy=c.cropT*sh,csw=Math.max(1,sw*(1-c.cropL-c.cropR)),csh=Math.max(1,sh*(1-c.cropT-c.cropB));if(c.fit==='stretch'){bw=W;bh=H}else{const s=c.fit==='cover'?Math.max(W/csw,H/csh):Math.min(W/csw,H/csh);bw=csw*s;bh=csh*s}
  lx.scale(sc*(c.flipH?-1:1),sc*(c.flipV?-1:1));const amt=c.filterAmt==null?1:c.filterAmt;
  if(F.preset&&amt>=.999){lx.filter=(F.base+' '+F.preset).trim();lx.drawImage(src,sx,sy,csw,csh,-bw/2,-bh/2,bw,bh)}
  else{lx.filter=F.base||'none';lx.drawImage(src,sx,sy,csw,csh,-bw/2,-bh/2,bw,bh);if(F.preset&&amt>0){lx.globalAlpha=amt;lx.filter=(F.base+' '+F.preset).trim();lx.drawImage(src,sx,sy,csw,csh,-bw/2,-bh/2,bw,bh);lx.globalAlpha=1}}
  lx.filter='none';if(F.f.tint&&amt>0){lx.save();lx.beginPath();lx.rect(-bw/2,-bh/2,bw,bh);lx.clip();lx.globalCompositeOperation='soft-light';lx.globalAlpha=F.f.ta*amt*2.2;if(F.f.tint.length>1){const g=lx.createLinearGradient(-bw/2,bh/2,bw/2,-bh/2);g.addColorStop(0,F.f.tint[0]);g.addColorStop(1,F.f.tint[1]);lx.fillStyle=g}else lx.fillStyle=F.f.tint[0];lx.fillRect(-bw/2,-bh/2,bw,bh);lx.restore()}}
 else if(c.type==='text'){lx.save();lx.filter=F.base||'none';const r=drawText(lx,c,lt,W,H,sc);lx.restore();bw=r.bw;bh=r.bh;sc*=r.s;lx.scale(sc,sc)}
 if(c.mask&&c.mask.type!=='none'){const MK=layer('MK',W,H),mx=MK.getContext('2d');mx.setTransform(1,0,0,1,0,0);mx.globalCompositeOperation='source-over';mx.filter='none';mx.clearRect(0,0,W,H);mx.setTransform(lx.getTransform());const m=c.mask;
  mx.filter=m.feather>0?`blur(${(m.feather*Math.min(W,H)*.06).toFixed(1)}px)`:'none';mx.fillStyle='#fff';if(m.invert){mx.fillRect(-bw*3,-bh*3,bw*6,bh*6);mx.globalCompositeOperation='destination-out'}maskShape(mx,m,bw,bh);mx.globalCompositeOperation='source-over';mx.filter='none';
  lx.save();lx.setTransform(1,0,0,1,0,0);lx.globalCompositeOperation='destination-in';lx.drawImage(MK,0,0);lx.restore()}
 if(opt&&opt.boxes)opt.boxes.set(c.id,{cx,cy,w:bw*Math.abs(sc),h:bh*Math.abs(sc),rot});
 lx.setTransform(1,0,0,1,0,0);
 if(c.chroma&&c.chroma.on&&!(opt&&opt.noKey))chromaKey(lx,W,H,c.chroma);
 const atop=(fn)=>{lx.save();lx.globalCompositeOperation='source-atop';fn();lx.restore()};
 if(fx.blurfx){const tmp=layer('BL',W,H),tx=tmp.getContext('2d');tx.clearRect(0,0,W,H);tx.filter=`blur(${(W*.012).toFixed(1)}px) brightness(1.25)`;tx.drawImage(L,0,0);tx.filter='none';atop(()=>{lx.globalAlpha=fx.blurfx*.6;lx.drawImage(tmp,0,0)})}
 if(fx.vignette)atop(()=>{const g=lx.createRadialGradient(cx,cy,Math.min(W,H)*.25,cx,cy,Math.hypot(W,H)*.6);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,`rgba(0,0,0,${(fx.vignette*.9).toFixed(3)})`);lx.fillStyle=g;lx.fillRect(0,0,W,H)});
 const scan=Math.max(fx.scan||0,(fx.vhs||0)*.6);if(scan)atop(()=>{lx.globalAlpha=scan*.35;lx.fillStyle=lx.createPattern(scanCanvas(),'repeat');lx.save();lx.scale(Math.max(1,H/540),Math.max(1,H/540));lx.fillRect(0,0,W,H);lx.restore()});
 const grain=Math.max(fx.grain||0,(fx.vhs||0)*.5);if(grain)atop(()=>{lx.globalAlpha=grain*.22;const p=lx.createPattern(noiseCanvas(),'repeat');lx.translate(-Math.floor(rnd(t*24)*256),-Math.floor(rnd(t*24+1)*256));lx.fillStyle=p;lx.fillRect(0,0,W+256,H+256)});
 const fl=Math.max(T.white,(fx.flash||0)*Math.max(0,1-lt/.35));if(fl>0)atop(()=>{lx.globalAlpha=clamp(fl,0,1);lx.fillStyle='#fff';lx.fillRect(0,0,W,H)});
 if(T.black>0)atop(()=>{lx.globalAlpha=clamp(T.black,0,1);lx.fillStyle='#000';lx.fillRect(0,0,W,H)});
 const cp=()=>{const tmp=layer('CP',W,H),tx=tmp.getContext('2d');tx.setTransform(1,0,0,1,0,0);tx.globalAlpha=1;tx.globalCompositeOperation='source-over';tx.filter='none';tx.clearRect(0,0,W,H);tx.drawImage(L,0,0);return tmp};
 if(fx.mirror){const tmp=cp();lx.save();lx.clearRect(W/2,0,W/2,H);lx.translate(W,0);lx.scale(-1,1);lx.drawImage(tmp,0,0,W/2,H,0,0,W/2,H);lx.restore()}
 if(fx.split4){const tmp=cp();lx.clearRect(0,0,W,H);for(let i=0;i<4;i++)lx.drawImage(tmp,(i%2)*W/2,Math.floor(i/2)*H/2,W/2,H/2)}
 if(fx.pixelate){const tmp=cp(),q=Math.max(2,Math.round(Math.min(W,H)/(6+(1-fx.pixelate)*120)));const sm=layer('PX',Math.ceil(W/q),Math.ceil(H/q)),sx=sm.getContext('2d');sx.clearRect(0,0,sm.width,sm.height);sx.drawImage(tmp,0,0,sm.width,sm.height);lx.save();lx.clearRect(0,0,W,H);lx.imageSmoothingEnabled=false;lx.drawImage(sm,0,0,W,H);lx.restore()}
 if(fx.invert||fx.hueCycle){const tmp=cp(),tx=tmp.getContext('2d');const f=[];if(fx.invert)f.push('invert(1)');if(fx.hueCycle)f.push(`hue-rotate(${(t*160)%360}deg) saturate(1.4)`);const t2=layer('CP2',W,H),x2=t2.getContext('2d');x2.clearRect(0,0,W,H);x2.filter=f.join(' ');x2.drawImage(tmp,0,0);x2.filter='none';lx.save();lx.globalAlpha=Math.max(fx.invert||0,fx.hueCycle||0);lx.drawImage(t2,0,0);lx.restore()}
 if(fx.oldFilm)atop(()=>{const fl=.85+rnd(Math.floor(t*24))*.15;lx.fillStyle=`rgba(0,0,0,${((1-fl)*fx.oldFilm).toFixed(3)})`;lx.fillRect(0,0,W,H);lx.strokeStyle=`rgba(255,255,255,${.35*fx.oldFilm})`;lx.lineWidth=Math.max(1,W/900);const s=Math.floor(t*24);for(let i=0;i<3;i++){if(rnd(s+i*11)>.55){const xx=rnd(s+i*13)*W;lx.beginPath();lx.moveTo(xx,0);lx.lineTo(xx+(rnd(s+i)-.5)*W*.02,H);lx.stroke()}}lx.fillStyle=`rgba(20,15,10,${.6*fx.oldFilm})`;for(let i=0;i<8;i++){lx.beginPath();lx.arc(rnd(s*3+i)*W,rnd(s*5+i)*H,rnd(s+i*7)*W*.003+1,0,7);lx.fill()}});
 if(fx.shine){const ph=((lt*.6)%1.6)/1.6;atop(()=>{const gx=-W*.3+ph*W*1.6;const g=lx.createLinearGradient(gx-W*.12,0,gx+W*.12,H*.4);g.addColorStop(0,'rgba(255,255,255,0)');g.addColorStop(.5,`rgba(255,255,255,${(.55*fx.shine).toFixed(3)})`);g.addColorStop(1,'rgba(255,255,255,0)');lx.fillStyle=g;lx.fillRect(0,0,W,H)})}
 if(fx.echo){const key=(opt&&opt.key||'')+c.id;let E=ECHO.get(key);if(!E||E.cv.width!==W||E.cv.height!==H||Math.abs(t-E.t)>.25){const cv=document.createElement('canvas');cv.width=W;cv.height=H;E={cv,t};ECHO.set(key,E)}E.t=t;const ex=E.cv.getContext('2d');ex.globalCompositeOperation='destination-out';ex.fillStyle=`rgba(0,0,0,${(1-fx.echo*.82).toFixed(3)})`;ex.fillRect(0,0,W,H);ex.globalCompositeOperation='source-over';ex.drawImage(L,0,0);lx.save();lx.globalCompositeOperation='destination-over';lx.drawImage(E.cv,0,0);lx.restore()}
 let out=L;const gl=Math.max(fx.glitch||0,T.glitch),seed=Math.floor(t*14),gOn=gl>0&&rnd(seed)<.3+gl*.55;
 const rs=(fx.rgb||0)*W*.012+(fx.vhs||0)*W*.004+(gOn?gl*W*.015*(rnd(seed+9)-.3):0);if(Math.abs(rs)>.4)out=rgbSplit(L,W,H,rs,(fx.rgb||0)*H*.003);
 ctx.save();ctx.globalAlpha=clamp(op,0,1);const bm=c.blend&&c.blend!=='normal'?(c.blend==='add'?'lighter':c.blend):'source-over';ctx.globalCompositeOperation=bm;
 if(T.wipe){const p=T.wipe.p;ctx.beginPath();if(T.wipe.d==='L')ctx.rect(W*(1-p),0,W*p,H);else if(T.wipe.d==='R')ctx.rect(0,0,W*p,H);else if(T.wipe.d==='U')ctx.rect(0,H*(1-p),W,H*p);else ctx.rect(0,0,W,H*p);ctx.clip()}
 if(fx.vhs){const n=24,bh2=H/n,tb=Math.floor(rnd(Math.floor(t*2))*n);for(let i=0;i<n;i++){const off=Math.sin(t*3+i*.7)*W*.003*fx.vhs+(i===tb||i===tb+1?(rnd(t*30+i)-.5)*W*.03*fx.vhs:0);ctx.drawImage(out,0,i*bh2,W,bh2+1,off,i*bh2,W,bh2+1)}}
 else ctx.drawImage(out,0,0);
 if(gOn){const ns=3+Math.floor(gl*8);for(let i=0;i<ns;i++){const y0=rnd(seed+i*3.1)*H,h=(.015+rnd(seed+i*5.3)*.1)*H,off=(rnd(seed+i*7.7)-.5)*W*.16*gl;ctx.drawImage(out,0,y0,W,h,off,y0,W,h)}}
 if(fx.zoomBlur){for(let i=1;i<=5;i++){const s=1+i*.025*fx.zoomBlur*(1+.5*Math.sin(lt*6));ctx.globalAlpha=clamp(op,0,1)*.22;ctx.drawImage(out,W/2-W*s/2,H/2-H*s/2,W*s,H*s)}}
 ctx.restore();
 if(fx.lightLeak){ctx.save();ctx.globalCompositeOperation='screen';const a=fx.lightLeak*clamp(op,0,1);const gx=W*(.5+.45*Math.sin(lt*.9)),gy=H*(.3+.3*Math.cos(lt*.7));const g=ctx.createRadialGradient(gx,gy,0,gx,gy,Math.max(W,H)*.6);g.addColorStop(0,`rgba(255,140,40,${(.75*a).toFixed(3)})`);g.addColorStop(.45,`rgba(255,60,90,${(.35*a).toFixed(3)})`);g.addColorStop(1,'rgba(0,0,0,0)');ctx.fillStyle=g;ctx.fillRect(0,0,W,H);ctx.restore()}
 if(fx.letterbox){const b=H*.13*fx.letterbox;ctx.save();ctx.fillStyle='#000';ctx.fillRect(0,0,W,b);ctx.fillRect(0,H-b,W,b);ctx.restore()}}
const ECHO=new Map();
function ovl(ctx,col,a,W,H){if(a<=0)return;ctx.save();ctx.globalAlpha=clamp(a,0,1);ctx.fillStyle=col;ctx.fillRect(0,0,W,H);ctx.restore()}
function heartPath(ctx,cx,cy,s){ctx.moveTo(cx,cy+s*.35);ctx.bezierCurveTo(cx-s*1.1,cy-s*.35,cx-s*.55,cy-s*1.1,cx,cy-s*.45);ctx.bezierCurveTo(cx+s*.55,cy-s*1.1,cx+s*1.1,cy-s*.35,cx,cy+s*.95);ctx.closePath()}
function xcomp(ctx,A,B,p,type,W,H){const e=ease('inout',clamp(p,0,1)),R=Math.hypot(W,H)/2;const dr=(im,x,y,a,s,r,f)=>{ctx.save();ctx.globalAlpha=clamp(a==null?1:a,0,1);if(f)ctx.filter=f;ctx.translate(W/2+(x||0),H/2+(y||0));if(r)ctx.rotate(r);if(s!=null&&s!==1)ctx.scale(s,s);ctx.drawImage(im,-W/2,-H/2);ctx.restore()};const clipB=(fn)=>{dr(A);ctx.save();ctx.beginPath();fn();ctx.clip();dr(B);ctx.restore()};
 switch(type){case'black':if(p<.5){dr(A);ovl(ctx,'#000',p*2,W,H)}else{dr(B);ovl(ctx,'#000',(1-p)*2,W,H)}break;case'white':if(p<.5){dr(A);ovl(ctx,'#fff',p*2,W,H)}else{dr(B);ovl(ctx,'#fff',(1-p)*2,W,H)}break;
  case'flash':dr(p<.5?A:B);ovl(ctx,'#fff',Math.pow(1-Math.abs(p-.5)*2,2),W,H);break;
  case'pushL':dr(A,-e*W);dr(B,(1-e)*W);break;case'pushR':dr(A,e*W);dr(B,-(1-e)*W);break;case'pushU':dr(A,0,-e*H);dr(B,0,(1-e)*H);break;case'pushD':dr(A,0,e*H);dr(B,0,-(1-e)*H);break;
  case'slideL':dr(A);dr(B,(1-e)*W);break;case'slideR':dr(A);dr(B,-(1-e)*W);break;
  case'whip':{const bl=`blur(${(Math.sin(p*Math.PI)*W*.025).toFixed(1)}px)`;dr(A,-e*W*1.2,0,1,1,0,bl);dr(B,(1-e)*W*1.2,0,1,1,0,bl);break}
  case'wipeL':clipB(()=>ctx.rect(W*(1-e),0,W*e,H));break;case'wipeR':clipB(()=>ctx.rect(0,0,W*e,H));break;case'wipeU':clipB(()=>ctx.rect(0,H*(1-e),W,H*e));break;case'wipeD':clipB(()=>ctx.rect(0,0,W,H*e));break;
  case'diag':{const k=e*(W+H);clipB(()=>{ctx.moveTo(0,0);ctx.lineTo(k,0);ctx.lineTo(0,k);ctx.closePath()});break}
  case'circleOpen':clipB(()=>ctx.arc(W/2,H/2,Math.max(.1,e*R),0,7));break;case'circleClose':{dr(B);ctx.save();ctx.beginPath();ctx.arc(W/2,H/2,Math.max(.1,(1-e)*R),0,7);ctx.clip();dr(A);ctx.restore();break}
  case'heart':clipB(()=>heartPath(ctx,W/2,H/2,Math.max(.1,e*Math.max(W,H)*1.3)));break;
  case'doors':clipB(()=>ctx.rect(W/2-e*W/2,0,e*W,H));break;case'blinds':clipB(()=>{const n=8,bw=W/n;for(let i=0;i<n;i++)ctx.rect(i*bw,0,bw*e,H)});break;
  case'clock':clipB(()=>{ctx.moveTo(W/2,H/2);ctx.arc(W/2,H/2,R*1.2,-Math.PI/2,-Math.PI/2+e*Math.PI*2);ctx.closePath()});break;
  case'zoomIn':dr(B,0,0,e,.8+.2*e);dr(A,0,0,1-e,1+e*1.2);break;case'zoomOut':dr(A,0,0,1,1-e*.5);dr(B,0,0,e,1.6-.6*e);break;
  case'spin':dr(A,0,0,1-e,Math.max(.01,1-e),e*Math.PI);dr(B,0,0,e,Math.max(.01,e),-(1-e)*Math.PI);break;
  case'blur':dr(A,0,0,1,1,0,`blur(${(e*W*.03).toFixed(1)}px)`);dr(B,0,0,e,1,0,`blur(${((1-e)*W*.03).toFixed(1)}px)`);break;
  case'glitch':{dr(p<.5?A:B);const o=p<.5?B:A,sd=Math.floor(p*40);const ns=4+Math.floor(Math.sin(p*Math.PI)*10);for(let i=0;i<ns;i++){const y0=rnd(sd+i*3.3)*H,h=(.02+rnd(sd+i*5.1)*.1)*H,off=(rnd(sd+i*7.9)-.5)*W*.25*Math.sin(p*Math.PI);ctx.drawImage(rnd(sd+i)>.5?o:(p<.5?A:B),0,y0,W,h,off,y0,W,h)}break}
  case'pixelate':{const src=p<.5?A:B,q=Math.max(1,Math.round(Math.pow(1-Math.abs(p-.5)*2,1.5)*Math.min(W,H)/12));const sm=layer('XPX',Math.max(1,Math.ceil(W/q)),Math.max(1,Math.ceil(H/q))),sx=sm.getContext('2d');sx.clearRect(0,0,sm.width,sm.height);sx.drawImage(src,0,0,sm.width,sm.height);ctx.save();ctx.imageSmoothingEnabled=false;ctx.drawImage(sm,0,0,W,H);ctx.restore();break}
  case'rgbx':{const k=Math.sin(p*Math.PI)*W*.03;dr(rgbSplit(A,W,H,k,0),0,0,1-e);dr(rgbSplit(B,W,H,-k,0),0,0,e);break}
  case'cube':{ctx.save();ctx.drawImage(A,0,0,W,H,0,0,W*(1-e),H);ovl(ctx,'#000',e*.5,W*(1-e),H);ctx.drawImage(B,0,0,W,H,W*(1-e),0,W*e,H);ctx.restore();break}
  case'luma':{dr(A);dr(B,0,0,e,1,0,`brightness(${(1+(1-e)*1.5).toFixed(2)}) contrast(${(1+(1-e)).toFixed(2)})`);break}
  default:dr(A);dr(B,0,0,e)}}
function drawClipTo(key,c,t,W,H,opt){const cv=layer(key,W,H),x=cv.getContext('2d');x.setTransform(1,0,0,1,0,0);x.globalAlpha=1;x.globalCompositeOperation='source-over';x.filter='none';x.clearRect(0,0,W,H);drawClip(x,c,t,W,H,Object.assign({},opt,{noTrans:true,key}));return cv}
function renderFrame(ctx,t,W,H,opt){ctx.save();ctx.setTransform(1,0,0,1,0,0);ctx.globalAlpha=1;ctx.globalCompositeOperation='source-over';ctx.filter='none';ctx.fillStyle=P.bg||'#000';ctx.fillRect(0,0,W,H);const X=xtInfo();
 for(let i=P.tracks.length-1;i>=0;i--){const tr=P.tracks[i];if(tr.type==='audio'||tr.hidden)continue;const done=new Set();
  for(const pr of X.pairs){if(pr.B.trackId!==tr.id||t<pr.s||t>=pr.e)continue;done.add(pr.A.id);done.add(pr.B.id);try{const A=drawClipTo('XA',pr.A,t,W,H,opt),B=drawClipTo('XB',pr.B,t,W,H,opt);xcomp(ctx,A,B,(t-pr.s)/pr.d,pr.type,W,H)}catch(e){console.warn('xfade',e)}}
  const cs=P.clips.filter(c=>c.trackId===tr.id&&!done.has(c.id)&&t>=c.start&&t<c.start+c.dur).sort((a,b)=>a.start-b.start);for(const c of cs){try{drawClip(ctx,c,t,W,H,opt)}catch(e){console.warn('draw',e)}}}ctx.restore()}

/* ===== Audio engine (preview + export share it) ===== */
function scheduleAudio(actx,dest,from,when){const nodes=[];const X=xtInfo();for(const c of P.clips){if(c.type!=='audio'&&c.type!=='video')continue;const tr=track(c.trackId);if(!tr||tr.muted||c.muted||(c.type==='video'&&tr.hidden))continue;const rt=M.get(c.mediaId);if(!rt||!rt.buffer)continue;
  const pre=X.pre.get(c.id)||0,post=X.post.get(c.id)||0;const s0=c.start-pre,end=c.start+c.dur+post;if(end<=from+1e-3)continue;const buf=c.reverse?revBuf(rt):rt.buffer;const D=buf.duration;const tl0=Math.max(from,s0);
  const map=tt=>{const s=srcTimeX(c,tt);return c.reverse?D-s:s};let off=clamp(map(tl0),0,D);const len=Math.abs(map(end)-map(tl0));if(len<=0.001)continue;
  const s=actx.createBufferSource();s.buffer=buf;const ramp=c.ramp&&c.ramp!=='none';const rateAt=tt=>clamp(c.speed*rampS(c,(tt-c.start)/c.dur),.0625,16);s.playbackRate.setValueAtTime(rateAt(tl0),when);
  const at=tt=>when+(tt-from);if(ramp){const N=48;for(let i=1;i<=N;i++){const tt=tl0+(end-tl0)*i/N;s.playbackRate.linearRampToValueAtTime(rateAt(tt),at(tt))}}
  const g=actx.createGain();const base=c.volume;const fi=pre>0?pre*2:Math.min(c.fadeIn,c.dur),fo=post>0?post*2:Math.min(c.fadeOut,c.dur);
  const gAt=tt=>{let v=base;const l=tt-s0;if(fi>0&&l<fi)v*=l/fi;if(fo>0&&end-tt<fo)v*=(end-tt)/fo;return clamp(v,0,4)};
  g.gain.setValueAtTime(gAt(tl0),at(tl0));if(fi>0&&s0+fi>tl0)g.gain.linearRampToValueAtTime(gAt(s0+fi),at(s0+fi));if(fo>0){const fs=Math.max(tl0,end-fo);g.gain.setValueAtTime(gAt(fs),at(fs));g.gain.linearRampToValueAtTime(0,at(end))}
  s.connect(g);g.connect(dest);try{s.start(at(tl0),off,ramp?undefined:len)}catch(e){continue}if(ramp)try{s.stop(at(end))}catch(e){}nodes.push(s)}return nodes}
