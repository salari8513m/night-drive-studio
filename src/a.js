'use strict';
/* ===== Utilities ===== */
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const uid=()=>Math.random().toString(36).slice(2,10)+Date.now().toString(36).slice(-3);
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const fmt=t=>{t=Math.max(0,t||0);const m=Math.floor(t/60),s=Math.floor(t%60),f=Math.floor((t%1)*100);return String(m).padStart(2,'0')+':'+String(s).padStart(2,'0')+'.'+String(f).padStart(2,'0')};
const rnd=s=>{const x=Math.sin(s*12.9898+78.233)*43758.5453;return x-Math.floor(x)};
const deep=o=>JSON.parse(JSON.stringify(o));
function el(tag,attrs,...kids){const e=document.createElement(tag);attrs=attrs||{};for(const k in attrs){const v=attrs[k];if(v==null||v===false)continue;if(k==='class')e.className=v;else if(k==='style')e.style.cssText=v;else if(k.startsWith('on'))e.addEventListener(k.slice(2),v);else if(k==='html')e.innerHTML=v;else if(k in e&&k!=='list'&&typeof v!=='string')e[k]=v;else e.setAttribute(k,v===true?'':v)}for(const c of kids.flat())if(c!=null&&c!==false)e.append(c.nodeType?c:document.createTextNode(String(c)));return e}
function toast(msg,type){const t=el('div',{class:'toast '+(type||'')},msg);$('#toasts').append(t);setTimeout(()=>t.remove(),type==='err'?7000:4200)}
const P_={play:'M7 4v16l13-8z',pause:'M6 4h4v16H6zM14 4h4v16h-4z',split:'M6 3a3 3 0 1 0 2.6 4.5L12 9.6l-3.4 2A3 3 0 1 0 9.6 13L20 7V5zM6 7a1 1 0 1 1 0-2 1 1 0 0 1 0 2zm0 12a1 1 0 1 1 0-2 1 1 0 0 1 0 2zm8-5.6L20 17v2l-8-4.6z',trash:'M9 3h6l1 2h4v2H4V5h4zm-3 6h12l-1 12H7z',copy:'M8 8h12v12H8zM4 4h12v2H6v10H4z',undo:'M9 7V3L2 10l7 7v-4c6 0 9 2 11 6-1-6-4-12-11-12z',redo:'M15 7V3l7 7-7 7v-4c-6 0-9 2-11 6 1-6 4-12 11-12z',plus:'M11 4h2v7h7v2h-7v7h-2v-7H4v-2h7z',upload:'M12 3l5 5h-3v6h-4V8H7zM4 17h16v4H4z',film:'M4 4h16v16H4zm2 2v2h2V6zm10 0v2h2V6zM6 10v4h2v-4zm10 0v4h2v-4zM6 16v2h2v-2zm10 0v2h2v-2z',music:'M9 3v11.6A3.5 3.5 0 1 0 11 18V7h8V3z',text:'M4 4h16v4h-2V6h-5v12h2v2H9v-2h2V6H6v2H4z',eye:'M12 5C6 5 2 12 2 12s4 7 10 7 10-7 10-7-4-7-10-7zm0 11a4 4 0 1 1 0-8 4 4 0 0 1 0 8z',eyeoff:'M3 4l17 17-1.4 1.4-3.2-3.2A11 11 0 0 1 12 19C6 19 2 12 2 12a18 18 0 0 1 4.2-4.9L1.6 5.4zM12 5c6 0 10 7 10 7a18 18 0 0 1-3 3.8L8.3 5.6A10 10 0 0 1 12 5z',vol:'M3 9h4l5-4v14l-5-4H3zm13-1a5 5 0 0 1 0 8l-1.4-1.4a3 3 0 0 0 0-5.2z',voloff:'M3 9h4l5-4v14l-5-4H3zm13.6.2L18 7.8l2 2 2-2 1.4 1.4-2 2 2 2-1.4 1.4-2-2-2 2-1.4-1.4 2-2z',full:'M3 3h7v2H5v5H3zm11 0h7v7h-2V5h-5zM3 14h2v5h5v2H3zm16 0h2v7h-7v-2h5z',magnet:'M5 3h4v8a3 3 0 0 0 6 0V3h4v8a7 7 0 0 1-14 0zm0 0v3h4V3zm10 0v3h4V3z',zin:'M10 3a7 7 0 0 1 5.6 11.2l5.6 5.6-1.4 1.4-5.6-5.6A7 7 0 1 1 10 3zm-1 3v3H6v2h3v3h2v-3h3V9h-3V6z',zout:'M10 3a7 7 0 0 1 5.6 11.2l5.6 5.6-1.4 1.4-5.6-5.6A7 7 0 1 1 10 3zM6 9v2h8V9z',start:'M5 4h2v16H5zm3 8l11-8v16z',end:'M17 4h2v16h-2zM5 4l11 8-11 8z',prev:'M14 5l-7 7 7 7z',next:'M10 5l7 7-7 7z',folder:'M3 5h7l2 2h9v12H3z',save:'M4 3h13l4 4v14H4zm3 2v5h9V5zm5 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z',open:'M3 6h7l2 2h9v3H7l-3 8H3zm4 7h16l-3 7H4z',dl:'M11 3h2v10l4-4 1.4 1.4L12 16.8l-6.4-6.4L7 9l4 4zM4 19h16v2H4z',help:'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm1 16h-2v-2h2zm2-7.5c-.8.9-2 1.4-2 3h-2c0-2.5 1.5-3.2 2.3-4 .9-.9.3-2.5-1.3-2.5-1.1 0-2 .9-2 2H8a4 4 0 0 1 8 0c0 1.2-.4 2-.9 2.5z',diamond:'M12 2l10 10-10 10L2 12z',freeze:'M11 2h2v4l3-2 1 1.7-4 2.5v2.6l2.3-1.3 4-2.5 1 1.7-3 2 3.6 2-1 1.8-4.5-2.5L13 13v2.6l4 2.5-1 1.7-3-2v4h-2v-4l-3 2-1-1.7 4-2.5V13l-2.3 1.3-4.5 2.5-1-1.8 3.6-2-3-2 1-1.7 4 2.5L11 10.8V8.2l-4-2.5L8 4l3 2z',img:'M3 4h18v16H3zm2 2v9l4-4 3 3 4-5 3 4V6zm3 1a2 2 0 1 1 0 4 2 2 0 0 1 0-4z',wand:'M3 19L14 8l2 2L5 21zm12-15l1-2 1 2 2 1-2 1-1 2-1-2-2-1zm4 6l.7-1.3L21 8l-1.3-.7L19 6l-.7 1.3L17 8l1.3.7z',trans:'M3 5h8v14H3zm10 0h8v14h-8zm-2 6h2v2h-2z',fx:'M12 2l2.4 6.9H22l-6 4.6 2.3 7.2L12 16.3 5.7 20.7 8 13.5 2 8.9h7.6z',sub:'M3 5h18v14H3zm3 8v2h5v-2zm7 0v2h5v-2zm-7-3v2h12v-2z',x:'M6.4 5L12 10.6 17.6 5 19 6.4 13.4 12l5.6 5.6-1.4 1.4-5.6-5.6L6.4 19 5 17.6 10.6 12 5 6.4z',audio2:'M12 3v18M8 7v10M4 10v4M16 6v12M20 9v6'};
Object.assign(P_,{speed:'M12 4A10 10 0 0 0 2 14h2a8 8 0 0 1 16 0h2A10 10 0 0 0 12 4zm5 3.5l-6.2 5.3a2 2 0 1 0 2.4 2.4z',star:'M12 2l3 6.6 7.2.8-5.4 4.9 1.5 7.1L12 17.8l-6.3 3.6 1.5-7.1-5.4-4.9L9 8.6z',staro:'M12 3.5l2.6 5.6 6.1.7-4.6 4.2 1.3 6-5.4-3.1-5.4 3.1 1.3-6-4.6-4.2 6.1-.7z',search:'M10 3a7 7 0 0 1 5.6 11.2l5.6 5.6-1.4 1.4-5.6-5.6A7 7 0 1 1 10 3zm0 2a5 5 0 1 0 0 10 5 5 0 0 0 0-10z',bolt:'M13 2L4 14h7l-1 8 9-12h-7z',more:'M5 10a2 2 0 1 1 0 4 2 2 0 0 1 0-4zm7 0a2 2 0 1 1 0 4 2 2 0 0 1 0-4zm7 0a2 2 0 1 1 0 4 2 2 0 0 1 0-4z',brush:'M20 2l2 2-9 9-2-2zM9 13l2 2c0 3-2 6-7 6 1-1 2-2 2-4 0-2 1-4 3-4z',paste:'M9 2h6v2h3a1 1 0 0 1 1 1v16a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h3zm0 4v2h6V6zM8 11h8v2H8zm0 4h6v2H8z',chev:'M7 9l5 5 5-5z',sliders:'M4 6h10v2H4zm14 0h2v2h-2zM14 4h2v6h-2zM4 16h4v2H4zm8 0h8v2h-8zM8 14h2v6H8z',palette:'M12 3a9 9 0 0 0 0 18c1 0 1.5-.7 1.5-1.5 0-.9-.7-1.2-.7-2s.7-1.5 1.5-1.5H17a4 4 0 0 0 4-4c0-5-4-9-9-9zM7 12a1.5 1.5 0 1 1 0-3 1.5 1.5 0 0 1 0 3zm3-4a1.5 1.5 0 1 1 0-3 1.5 1.5 0 0 1 0 3zm5 0a1.5 1.5 0 1 1 0-3 1.5 1.5 0 0 1 0 3z',clock:'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm0 2a8 8 0 1 1 0 16 8 8 0 0 1 0-16zm-1 3v6l5 3 1-1.7-4-2.3V7z',fit:'M2 12l5-5v4h10V7l5 5-5 5v-4H7v4z',layers:'M12 2l10 5-10 5L2 7zm-8.5 9L12 15.2 20.5 11 22 12l-10 5-10-5z',sparkle:'M12 2l2.2 6.8L21 11l-6.8 2.2L12 20l-2.2-6.8L3 11l6.8-2.2zM19 16l1 2.5 2.5 1-2.5 1L19 23l-1-2.5-2.5-1 2.5-1z',gl:'M3 5h18v14H3zm2 2v10h6V7zm8 0v10h6V7z',info:'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm-1 5h2v2h-2zm0 4h2v6h-2z'});
const IC_EO=new Set(['search','paste','palette','clock','info','gl']),IC_STROKE=new Set(['audio2','staro']);
const ic=(n)=>{const s=document.createElementNS('http://www.w3.org/2000/svg','svg');s.setAttribute('viewBox','0 0 24 24');const p=document.createElementNS('http://www.w3.org/2000/svg','path');p.setAttribute('d',P_[n]||'');if(IC_STROKE.has(n)){p.setAttribute('stroke','currentColor');p.setAttribute('stroke-width','2');p.setAttribute('fill','none');p.setAttribute('stroke-linejoin','round')}else{p.setAttribute('fill','currentColor');if(IC_EO.has(n))p.setAttribute('fill-rule','evenodd')}s.setAttribute('aria-hidden','true');s.append(p);return s};
const setBtn=(id,icon,label)=>{const b=$('#'+id);b.textContent='';b.append(ic(icon));if(label)b.append(label)};

/* ===== Constants ===== */
const ASPECT={'16:9':[16,9],'9:16':[9,16],'1:1':[1,1],'4:5':[4,5],'4:3':[4,3],'21:9':[21,9]};
function dims(aspect,short){const [a,b]=ASPECT[aspect]||[16,9];let W,H;if(a>=b){H=short;W=Math.round(short*a/b/2)*2}else{W=short;H=Math.round(short*b/a/2)*2}return [W,H]}
const FONTS=['Inter','Montserrat','Bebas Neue','Oswald','Playfair Display','Permanent Marker','Vazirmatn','Arial','Georgia','Impact','Courier New'];
const FILTERS={none:{n:'None',css:''},cinematic:{n:'Cinematic',css:'contrast(1.18) saturate(1.12)',tint:['#0f766e','#f97316'],ta:.16},warm:{n:'Warm',css:'saturate(1.15) sepia(.18)',tint:['#ff9a3c'],ta:.12},cool:{n:'Cool',css:'saturate(1.05) hue-rotate(8deg)',tint:['#3c8dff'],ta:.14},night:{n:'Night drive',css:'contrast(1.35) saturate(.85) brightness(.92)',tint:['#1e3a8a'],ta:.2},bw:{n:'B&W',css:'grayscale(1) contrast(1.12)'},noir:{n:'Noir',css:'grayscale(1) contrast(1.6) brightness(.9)'},sepia:{n:'Sepia',css:'sepia(.85) contrast(1.05)'},vintage:{n:'Vintage',css:'sepia(.35) contrast(.9) saturate(.8) brightness(1.05)',tint:['#ffcc88'],ta:.1},faded:{n:'Faded film',css:'contrast(.82) saturate(.7) brightness(1.08)'},vivid:{n:'Vivid',css:'saturate(1.6) contrast(1.1)'},neon:{n:'Neon',css:'saturate(1.8) contrast(1.2) hue-rotate(-15deg)',tint:['#d946ef','#06b6d4'],ta:.14},tealorange:{n:'Teal & orange',css:'contrast(1.25) saturate(1.25)',tint:['#0e7490','#fb923c'],ta:.24},matrix:{n:'Matrix',css:'contrast(1.2) saturate(.8) hue-rotate(60deg) brightness(.95)',tint:['#16a34a'],ta:.18},moody:{n:'Moody',css:'contrast(1.25) saturate(.7) brightness(.85)',tint:['#334155'],ta:.2},golden:{n:'Golden hour',css:'saturate(1.25) sepia(.25) brightness(1.06)',tint:['#f59e0b','#fde68a'],ta:.16},bleach:{n:'Bleach bypass',css:'saturate(.45) contrast(1.45) brightness(1.04)'},cyber:{n:'Cyberpunk',css:'saturate(1.5) contrast(1.25) hue-rotate(-25deg)',tint:['#7c3aed','#ec4899'],ta:.2},arctic:{n:'Arctic',css:'saturate(.75) brightness(1.1) contrast(1.05)',tint:['#bae6fd'],ta:.2},kodak:{n:'Kodak film',css:'saturate(1.2) contrast(1.08) sepia(.12)',tint:['#facc15','#14b8a6'],ta:.1},polaroid:{n:'Polaroid',css:'contrast(.9) saturate(.85) brightness(1.12) sepia(.18)',tint:['#fef3c7'],ta:.14},drama:{n:'Drama',css:'contrast(1.55) saturate(1.1) brightness(.88)'},pastel:{n:'Pastel',css:'saturate(.6) brightness(1.15) contrast(.85)',tint:['#f9a8d4','#a5f3fc'],ta:.14},sunset:{n:'Sunset',css:'saturate(1.3) contrast(1.05)',tint:['#f43f5e','#f97316'],ta:.2},chrome:{n:'Chrome',css:'contrast(1.3) saturate(1.3) brightness(1.03)'},midnight:{n:'Midnight blue',css:'brightness(.8) contrast(1.3) saturate(.9)',tint:['#1d4ed8'],ta:.3}};
const FX={glitch:'Glitch',vhs:'VHS',rgb:'RGB split',grain:'Film grain',vignette:'Vignette',shake:'Shake',zoomPulse:'Zoom pulse',flash:'Flash in',scan:'Scanlines',letterbox:'Letterbox',blurfx:'Dream blur',pixelate:'Pixelate',mirror:'Mirror',split4:'Split ×4',invert:'Invert',hueCycle:'Rainbow',strobe:'Strobe',lightLeak:'Light leak',oldFilm:'Old film',echo:'Echo trail',zoomBlur:'Zoom blur',shine:'Shine sweep',bwFlash:'B&W flash'};
const XT={none:'None',dissolve:'Dissolve',black:'Fade black',white:'Fade white',flash:'Flash',pushL:'Push left',pushR:'Push right',pushU:'Push up',pushD:'Push down',slideL:'Slide in left',slideR:'Slide in right',whip:'Whip pan',wipeL:'Wipe left',wipeR:'Wipe right',wipeU:'Wipe up',wipeD:'Wipe down',diag:'Diagonal wipe',circleOpen:'Circle open',circleClose:'Circle close',heart:'Heart iris',doors:'Doors',blinds:'Blinds',clock:'Clock wipe',zoomIn:'Zoom in',zoomOut:'Zoom out',spin:'Spin',blur:'Blur',glitch:'Glitch',pixelate:'Pixelate',rgbx:'RGB shift',cube:'Squeeze',luma:'Luma fade'};
const XT_GROUPS=['Basic','Motion','Wipes','3D','Glitch','Distort'];
const XTG={dissolve:'Basic',black:'Basic',white:'Basic',flash:'Basic',luma:'Basic',pushL:'Motion',pushR:'Motion',pushU:'Motion',pushD:'Motion',slideL:'Motion',slideR:'Motion',whip:'Motion',zoomIn:'Motion',zoomOut:'Motion',spin:'Motion',blur:'Motion',wipeL:'Wipes',wipeR:'Wipes',wipeU:'Wipes',wipeD:'Wipes',diag:'Wipes',circleOpen:'Wipes',circleClose:'Wipes',heart:'Wipes',doors:'Wipes',blinds:'Wipes',clock:'Wipes',cube:'3D',glitch:'Glitch',rgbx:'Glitch',pixelate:'Distort'};
const RAMPS={none:'None (constant)',montage:'Montage',hero:'Hero time',bullet:'Bullet time',flashIn:'Flash in',flashOut:'Flash out',jump:'Jump cut'};
const BLEND={normal:'Normal',screen:'Screen',multiply:'Multiply',overlay:'Overlay',lighten:'Lighten',darken:'Darken',add:'Add (lighter)','color-dodge':'Color dodge','soft-light':'Soft light',difference:'Difference'};
const TRANS={none:'None',fade:'Fade',black:'Dip to black',white:'Dip to white',zoomIn:'Zoom in',zoomOut:'Zoom out',slideL:'Slide left',slideR:'Slide right',slideU:'Slide up',slideD:'Slide down',wipeL:'Wipe left',wipeR:'Wipe right',wipeU:'Wipe up',wipeD:'Wipe down',blur:'Blur',spin:'Spin',glitchT:'Glitch'};
const TANIM={none:'None',fade:'Fade',slideUp:'Slide up',pop:'Pop',typewriter:'Typewriter',letters:'Letter by letter',bounce:'Bounce',glow:'Glow pulse',zoom:'Zoom in',tracking:'Tracking in'};
const KFP=['x','y','scale','rot','opacity'];
const EASE={linear:'Linear',in:'Ease in',out:'Ease out',inout:'Ease in-out',hold:'Hold',bezier:'Custom curve'};

/* ===== UI prefs (favorites / recent), localStorage with in-memory fallback ===== */
const PREFS=(()=>{let d={fav:{},recent:{}};try{const j=JSON.parse(localStorage.getItem('nds-prefs')||'null');if(j&&j.fav)d=Object.assign(d,j)}catch(e){}return d})();
function savePrefs(){try{localStorage.setItem('nds-prefs',JSON.stringify(PREFS))}catch(e){}}
const isFav=(kind,k)=>(PREFS.fav[kind]||[]).includes(k);
function toggleFav(kind,k){const a=PREFS.fav[kind]=PREFS.fav[kind]||[];const i=a.indexOf(k);if(i>=0)a.splice(i,1);else a.unshift(k);savePrefs()}
function addRecent(kind,k){if(!k||k==='none')return;const a=(PREFS.recent[kind]||[]).filter(x=>x!==k);a.unshift(k);PREFS.recent[kind]=a.slice(0,8);savePrefs()}
/* ===== State ===== */
let P=null;const M=new Map();
let sel=null,playhead=0,playing=false,pps=60,snapOn=true,exporting=false,dirty=true;
let undoStack=[],redoStack=[];let AC=null,master=null,analyser=null,liveNodes=[],playStartAC=0,playStartPos=0;
function ac(){if(!AC){AC=new (window.AudioContext||window.webkitAudioContext)();master=AC.createGain();analyser=AC.createAnalyser();analyser.fftSize=512;master.connect(analyser);analyser.connect(AC.destination)}return AC}
function mkTrack(type,name){return {id:uid(),type,name,muted:false,hidden:false}}
function newProject(name,aspect){return {id:uid(),name:name||'Untitled project',aspect:aspect||'16:9',bg:'#000000',created:Date.now(),modified:Date.now(),markers:[],media:[],tracks:[mkTrack('text','Text 1'),mkTrack('video','Video 1'),mkTrack('audio','Audio 1')],clips:[]}}
function defClip(type,extra){return Object.assign({id:uid(),type,trackId:null,mediaId:null,start:0,dur:5,in:0,speed:1,reverse:false,
x:0,y:0,scale:1,rot:0,flipH:false,flipV:false,opacity:1,cropL:0,cropR:0,cropT:0,cropB:0,fit:'contain',
bright:0,contrast:0,sat:0,exposure:0,blur:0,filter:'none',filterAmt:1,grade:'none',gradeAmt:1,
fx:Object.fromEntries(Object.keys(FX).map(k=>[k,0])),
tIn:{type:'none',dur:.5},tOut:{type:'none',dur:.5},volume:1,fadeIn:0,fadeOut:0,muted:false,
chroma:{on:false,color:'#00ff00',sim:.3,smooth:.1,spill:.5},mask:{type:'none',x:0,y:0,w:.6,h:.6,rot:0,feather:0,invert:false},kf:{},
ramp:'none',blend:'normal',xt:{type:'none',dur:.6},text:'Your text',font:'Inter',size:80,color:'#ffffff',bold:true,italic:false,align:'center',spacing:0,lineH:1.2,stroke:0,strokeColor:'#000000',shadow:0,shadowColor:'#000000',shadowX:0,shadowY:4,glow:0,glowColor:'#22d3ee',bg:false,bgColor:'#000000',bgOpacity:.6,anim:'none',animOut:'none',animDur:.6,sub:false},extra||{})}
const media=id=>P.media.find(m=>m.id===id);
const track=id=>P.tracks.find(t=>t.id===id);
const clip=id=>P.clips.find(c=>c.id===id);
const selClip=()=>sel?clip(sel):null;
const projDur=()=>P.clips.reduce((a,c)=>Math.max(a,c.start+c.dur),0);
const compat=(tt,ct)=>tt==='video'?(ct==='video'||ct==='image'):tt===ct;
const srcSpan=c=>c.dur*c.speed;
const RAMPPTS={montage:[[0,1.7],[.33,1.7],[.43,.35],[.62,.35],[.72,1.7],[1,1.7]],hero:[[0,1],[.32,1],[.4,.22],[.7,.22],[.78,1],[1,1]],bullet:[[0,2.2],[.3,2.2],[.38,.12],[.62,.12],[.7,2.2],[1,2.2]],flashIn:[[0,.3],[1,2.4]],flashOut:[[0,2.4],[1,.3]],jump:[[0,2.6],[.45,2.6],[.5,.45],[1,.45]]};const RT={};
function rampTable(n){if(RT[n])return RT[n];const pts=RAMPPTS[n];const f=u=>{for(let i=0;i<pts.length-1;i++){const a=pts[i],b=pts[i+1];if(u>=a[0]&&u<=b[0])return a[1]+(b[1]-a[1])*(u-a[0])/Math.max(1e-6,b[0]-a[0])}return pts[pts.length-1][1]};const N=200,F=new Float32Array(N+1),S=new Float32Array(N+1);let acc=0;for(let i=0;i<=N;i++){S[i]=f(i/N);if(i)acc+=(S[i]+S[i-1])/2/N;F[i]=acc}for(let i=0;i<=N;i++){F[i]/=acc;S[i]/=acc}return RT[n]={F,S,N}}
function rampF(c,u){if(!c.ramp||c.ramp==='none'||!RAMPPTS[c.ramp])return u;if(u<=0)return u;if(u>=1)return u;const T=rampTable(c.ramp),x=u*T.N,i=Math.floor(x),fr=x-i;return T.F[i]+(T.F[Math.min(T.N,i+1)]-T.F[i])*fr}
function rampS(c,u){if(!c.ramp||c.ramp==='none'||!RAMPPTS[c.ramp])return 1;const T=rampTable(c.ramp);return T.S[clamp(Math.round(u*T.N),0,T.N)]}
function srcTimeX(c,t){const lt=t-c.start,u=lt/Math.max(1e-6,c.dur),span=c.dur*c.speed;const f=rampF(c,u);const s=c.reverse?c.in+span*(1-f):c.in+span*f;const m=c.mediaId&&P.media.find(x=>x.id===c.mediaId);return clamp(s,0,m&&m.dur?Math.max(0,m.dur-0.001):1e9)}
function srcTime(c,t){return srcTimeX(c,clamp(t,c.start,c.start+c.dur))}
function getPath(o,p){return p.split('.').reduce((a,k)=>a==null?a:a[k],o)}
function setPath(o,p,v){const ks=p.split('.');const l=ks.pop();ks.reduce((a,k)=>a[k],o)[l]=v}

/* ===== Undo / autosave ===== */
let editSession=false;
function pushUndo(){undoStack.push(JSON.stringify(P));if(undoStack.length>150)undoStack.shift();redoStack=[];updUndo()}
function beginEdit(){if(!editSession){pushUndo();editSession=true}}
function endEdit(){if(editSession){editSession=false;changed()}}
function undo(){if(!undoStack.length)return;redoStack.push(JSON.stringify(P));P=JSON.parse(undoStack.pop());afterLoad(true)}
function redo(){if(!redoStack.length)return;undoStack.push(JSON.stringify(P));P=JSON.parse(redoStack.pop());afterLoad(true)}
function updUndo(){$('#bUndo').disabled=!undoStack.length;$('#bRedo').disabled=!redoStack.length}
function afterLoad(keepSel){P.markers=P.markers||[];for(const c of P.clips){const d=defClip(c.type);for(const k in d)if(c[k]===undefined)c[k]=deep(d[k]);for(const k in d.fx)if(c.fx[k]===undefined)c.fx[k]=0}if(!keepSel||!selClip())sel=null;$('#pname').value=P.name;$('#aspect').value=P.aspect;resizeStage();renderAll();dirty=true;scheduleSave()}
let saveT=null;
function changed(light){dirty=true;scheduleSave();if(!light)renderAll();updUndo()}
function scheduleSave(){clearTimeout(saveT);saveT=setTimeout(saveProject,700)}
let lastThumb=0;
async function saveProject(){if(!P)return;P.modified=Date.now();if(Date.now()-lastThumb>8000){lastThumb=Date.now();try{const c=el('canvas');const [w,h]=dims(P.aspect,120);c.width=w;c.height=h;c.getContext('2d').drawImage($('#pv'),0,0,w,h);P.thumb=c.toDataURL('image/jpeg',.6)}catch(e){}}
 try{await Store.put(deep(P));$('#saveBadge').textContent=Store.ok?'Autosaved ✓':'Saved in session'}catch(e){$('#saveBadge').textContent='Save failed';console.warn(e)}}

/* ===== Storage (IndexedDB with in-memory fallback) ===== */
const Store={db:null,ok:false,memP:new Map(),memM:new Map(),
 async init(){try{if(!window.indexedDB)throw 0;this.db=await new Promise((res,rej)=>{const r=indexedDB.open('nds-editor',1);r.onupgradeneeded=()=>{const d=r.result;d.createObjectStore('projects',{keyPath:'id'});d.createObjectStore('media')};r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error);setTimeout(()=>rej('timeout'),4000)});this.ok=true}catch(e){this.ok=false}
  $('#saveBadge').textContent=this.ok?'Autosave: on':'Autosave: session only';$('#saveBadge').title=this.ok?'Projects and media are saved in this browser (IndexedDB).':'Browser storage is blocked here. Projects live in this session; use Save project file to keep them.';return this.ok},
 req(store,mode,fn){return new Promise((res,rej)=>{try{const t=this.db.transaction(store,mode);const r=fn(t.objectStore(store));t.oncomplete=()=>res(r&&r.result);t.onerror=()=>rej(t.error);t.onabort=()=>rej(t.error)}catch(e){rej(e)}})},
 async put(p){if(this.ok)return this.req('projects','readwrite',s=>s.put(p));this.memP.set(p.id,p)},
 async all(){if(this.ok)return(await this.req('projects','readonly',s=>s.getAll()))||[];return[...this.memP.values()]},
 async get(id){if(this.ok)return this.req('projects','readonly',s=>s.get(id));return this.memP.get(id)},
 async del(id){if(this.ok)return this.req('projects','readwrite',s=>s.delete(id));this.memP.delete(id)},
 async putMedia(k,b){if(this.ok){try{return await this.req('media','readwrite',s=>s.put(b,k))}catch(e){toast('Could not store media in the browser (storage full?). It works this session; use Save project file.','warn')}}else this.memM.set(k,b)},
 async getMedia(k){if(this.ok)return this.req('media','readonly',s=>s.get(k));return this.memM.get(k)},
 async delMedia(k){if(this.ok)return this.req('media','readwrite',s=>s.delete(k));this.memM.delete(k)}};

/* ===== Media loading ===== */
function sniff(f){const t=f.type||'',n=(f.name||'').toLowerCase();if(t.startsWith('video')||/\.(mp4|webm|mov|mkv|m4v|ogv)$/.test(n))return'video';if(t.startsWith('image')||/\.(png|jpe?g|gif|webp|bmp|avif)$/.test(n))return'image';if(t.startsWith('audio')||/\.(mp3|wav|ogg|m4a|aac|flac|opus)$/.test(n))return'audio';return null}
const waitEv=(o,ok,bad,ms)=>new Promise((res,rej)=>{const T=setTimeout(()=>{cl();rej(new Error('timed out'))},ms||20000);const a=()=>{cl();res()},b=()=>{cl();rej(new Error('cannot decode this file in this browser'))};const cl=()=>{clearTimeout(T);o.removeEventListener(ok,a);if(bad)o.removeEventListener(bad,b)};o.addEventListener(ok,a);if(bad)o.addEventListener(bad,b)});
function peaksOf(buf){const n=Math.ceil(buf.duration*100),ch=buf.numberOfChannels,len=buf.length,step=len/n,out=new Float32Array(n);const d0=buf.getChannelData(0),d1=ch>1?buf.getChannelData(1):d0;for(let i=0;i<n;i++){let m=0;const s=Math.floor(i*step),e=Math.min(len,Math.floor((i+1)*step));for(let j=s;j<e;j+=4){const v=Math.abs(d0[j])+Math.abs(d1[j]);if(v>m)m=v}out[i]=m/2}return out}
async function loadMedia(m,blob){const rt={blob,url:URL.createObjectURL(blob)};M.set(m.id,rt);
 if(m.type==='video'){const v=el('video',{muted:true,preload:'auto',playsInline:true});v.src=rt.url;await waitEv(v,'loadedmetadata','error',30000);if(!v.videoWidth){throw new Error('video codec not supported by this browser (try MP4 H.264 or WebM)')}m.dur=isFinite(v.duration)?v.duration:m.dur||10;m.w=v.videoWidth;m.h=v.videoHeight;
  try{v.currentTime=Math.min(1,m.dur/3);await waitEv(v,'seeked','error',8000);const c=el('canvas');c.height=90;c.width=Math.round(90*m.w/m.h);c.getContext('2d').drawImage(v,0,0,c.width,c.height);rt.thumb=c.toDataURL('image/jpeg',.7)}catch(e){}
  v.removeAttribute('src');v.load();
  if(blob.size<450e6){try{const ab=await blob.arrayBuffer();rt.buffer=await ac().decodeAudioData(ab);rt.peaks=peaksOf(rt.buffer);rt.pmax=rt.peaks.reduce((x,y)=>y>x?y:x,.01)}catch(e){rt.noAudio=true}}else{rt.noAudio=true;m.bigNoAudio=true}}
 else if(m.type==='image'){const im=new Image();im.src=rt.url;await waitEv(im,'load','error',20000);m.w=im.naturalWidth;m.h=im.naturalHeight;rt.img=im;rt.thumb=rt.url;if(!m.dur)m.dur=5}
 else if(m.type==='audio'){const ab=await blob.arrayBuffer();rt.buffer=await ac().decodeAudioData(ab);rt.peaks=peaksOf(rt.buffer);rt.pmax=rt.peaks.reduce((x,y)=>y>x?y:x,.01);m.dur=rt.buffer.duration}
 return rt}
function revBuf(rt){if(rt.rbuffer)return rt.rbuffer;const b=rt.buffer,r=ac().createBuffer(b.numberOfChannels,b.length,b.sampleRate);for(let c=0;c<b.numberOfChannels;c++){const s=b.getChannelData(c),d=r.getChannelData(c);for(let i=0,n=s.length;i<n;i++)d[i]=s[n-1-i]}return rt.rbuffer=r}
async function importFiles(files,dropAt){files=[...files];if(!files.length)return;let added=[];
 for(const f of files){const type=sniff(f);if(!type){toast('Unsupported file: '+f.name,'err');continue}
  if(f.size>2e9)toast(f.name+' is very large ('+(f.size/1e9).toFixed(1)+' GB). It may be slow or run out of memory.','warn');
  const m={id:uid(),name:f.name,type,dur:0,w:0,h:0,size:f.size};const tt=toastProg('Importing '+f.name+'…');
  try{await loadMedia(m,f);pushUndo();P.media.push(m);added.push(m);Store.putMedia(m.id,f);if(m.bigNoAudio)toast(f.name+': audio not decoded (file > 450 MB). Use a smaller file for sound.','warn')}catch(e){toast("Couldn't import "+f.name+': '+(e.message||e),'err');M.delete(m.id)}tt.remove()}
 if(added.length){if(dropAt){let t=dropAt.time;for(const m of added){const c=addToTimeline(m,t,dropAt.trackId,true);if(c)t=c.start+c.dur}}else if(!P.clips.length){let tv=0,ta=0;for(const m of added){const isA=m.type==='audio';const c=addToTimeline(m,isA?ta:tv,null,true);if(c){if(isA)ta=c.start+c.dur;else tv=c.start+c.dur}}}
  changed();toast('Imported '+added.length+' file'+(added.length>1?'s':''))}}
function toastProg(msg){const t=el('div',{class:'toast'},msg);$('#toasts').append(t);return t}
