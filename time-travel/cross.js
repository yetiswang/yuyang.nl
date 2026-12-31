// The crossing between the two banks: 1298 and 1473. Used by both pages.
// The words and years live here once. The bank you leave keeps moving while the files of the other bank download;
// then it hands over its last picture, so the other page opens on the same view.
export const YR=[[1298,'大德二年','Jingde, Anhui','旌德','「不一月而百部齊成。」','Wang Zhen prints the county gazetteer with wooden type: a hundred copies in less than a month.'],
[1313,'皇慶二年','Book of Agriculture','農書','「以字就人則易。」','Wang Zhen describes his revolving type table: bring the characters to the person.'],
[1345,'至正五年','Zhu Bishan, silversmith','朱碧山','張騫乘槎，誤入銀河。','He signs the silver raft that carries you now. Its rider is Zhang Qian, who in the legend lost his way in the Milky Way, in Chinese the Silver River.'],
[1455,'MCCCCLV','Mainz, on the Rhine','美因茲','古騰堡聖經約於此時印成。','Gutenberg\'s Bible is finished, about this year.'],
[1473,'MCCCCLXXIII','Utrecht, Trajectum ad Rhenum','烏特勒支','北尼德蘭第一部印有年份的書。','The first dated book of the northern Netherlands is printed here. The old name means the crossing on the Rhine.']];
// Under way the silver cup is a raft for a grown man: twelve times its size on the bench, 16 metres out and in the water itself.
// Both banks look at it from the same height, so the picture handed over fits. eye: metres above the river. draught and half, the half width of the hull, are those of the cup
export const RAFT={size:12,far:16,aside:-.1,eye:1.85,draught:.0154,half:.045,turn:.12};
// from the bank (k=0) to that place (k=1): it swells to its full size over the bank, comes down on the water not half way, and sails off. rise: how much higher its path goes over the bank
export function sail(from,to,river,k,rise=0){const part=(a,b)=>io(Math.min(1,Math.max(0,(k-a)/(b-a)))),s=from.s+(to.s-from.s)*part(0,.42),p=from.p.clone().lerp(to.p,k);p.z=from.p.z+(river-RAFT.draught*s-from.p.z)*part(.10,.48)+rise*Math.sin(Math.PI*Math.min(1,k/.48)**.6);return{p,q:from.q.clone().slerp(to.q,part(0,.6)),s}}
const $=s=>document.querySelector(s),io=x=>x*x*(3-2*x),PAGE={1298:'index.html',1473:'utrecht.html'};
export default function({here,still,phone,Q}){
 const to=here===1298?1473:1298,o=$('#over'),y=o.querySelector('.yr span'),ca=o.querySelector('.yr i'),pl=o.querySelector('.pl'),zt=o.querySelector('.zt'),nt=o.querySelector('.nt'),gn=o.querySelector('.gn'),bk=o.querySelector('.bk'),br=o.querySelector('.br');
 const put=e=>{const sp=document.createElement('span');sp.lang='zh-Hant';sp.textContent=e[3];y.textContent=e[0];ca.textContent=e[1];ca.lang=e[0]<1400?'zh-Hant':'la';pl.replaceChildren(e[2],sp);zt.textContent=e[4];nt.textContent=e[5]},clr=()=>{ca.textContent=pl.textContent=zt.textContent=nt.textContent=''};
 // one press, click or tap moves on to the next stop
 let next=null,way=null,leaving=false;const wait=ms=>new Promise(r=>{const t=setTimeout(d,still?20:ms);function d(){clearTimeout(t);next=null;r()}next=d}),
 count=(a,b,ms)=>new Promise(r=>{const t0=performance.now();let end=still;next=()=>end=true;(function f(){const k=end?1:Math.min(1,(performance.now()-t0)/ms);y.textContent=Math.round(a+(b-a)*io(k));if(k<1)return setTimeout(f,33);next=null;r()})()});
 gn.onclick=e=>{e.stopPropagation();next?.()};o.addEventListener('click',e=>{if(!e.target.closest('button'))next?.()});
 addEventListener('keydown',e=>{if(o.classList.contains('on')&&e.key==='ArrowRight'&&!e.altKey&&!e.metaKey&&!e.ctrlKey){e.preventDefault();next?.()}});
 // the other bank's files, fetched while the raft is under way
 let job=null;async function files(hour){const m=await(await fetch('banks.json')).json(),b=m[to][phone||Q.has('small')?'phone':'desk'];return[...new Set([PAGE[to],...b.all,...(b[hour]||[]),...(b.night||[])])]}
 function ahead(hour){if(job&&!job.bad)return job;const j=job={k:0,bad:false};j.done=(async()=>{try{const L=await files(hour);let i=0,n=0;await Promise.all(Array.from({length:6},async()=>{while(i<L.length&&!j.bad){const u=L[i++];for(let t=0;;t++){try{const r=await fetch(u,{priority:'low'});if(!r.ok)throw Error(u);await r.arrayBuffer();break}catch(e){if(t>1)throw e;await new Promise(r=>setTimeout(r,500))}}j.k=++n/L.length}}))}catch{j.bad=true}return!j.bad})();return j}
 const trips=()=>{try{return+(sessionStorage.getItem('trips')||0)}catch{return 0}};
 return{to,put,clr,YR,get next(){return next},ahead,
  open(){way={};o.classList.remove('done','lost');clr();y.textContent=here;put(YR.find(e=>e[0]===here));o.classList.add('on');gn.focus({preventScroll:true})},
  // turning back ends this trip: years() and ready() then return false
  close(){way=null;next?.();if(leaving){leaving=false;stop()}o.classList.remove('on','done','lost','last','slow');try{sessionStorage.removeItem('cross')}catch{}},
  // the years go by. The first time with a stop at each date; after that straight across
  async years(tick){const me=way;if(!me)return false;const L=here<to?YR:[...YR].reverse(),short=trips()>0||still;await wait(short?500:3200);if(me!==way)return false;
   if(short){clr();tick(0);await count(here,to,2800);if(me!==way)return false;put(L[L.length-1])}else for(let i=1;i<L.length;i++){const a=L[i-1][0],b=L[i][0],end=i===L.length-1;clr();tick(i);await count(a,b,1000+Math.abs(b-a)*8);if(me!==way)return false;put(L[i]);await wait(end?500:3800);if(me!==way)return false}
   o.classList.add('last');return true},
  // wait until the other bank is here. Returns false when it does not come
  async ready(hour){const me=way;if(!me)return false;const j=ahead(hour);let live=true;const t=setTimeout(()=>{if(me!==way)return;o.classList.add('slow');(function f(){if(!live||me!==way)return;br.firstChild.style.transform=`scaleX(${j.k})`;setTimeout(f,120)})()},350);const ok=await Promise.race([j.done,new Promise(r=>setTimeout(()=>r(false),90000))]);live=false;clearTimeout(t);if(me!==way)return false;o.classList.remove('slow');if(!ok){job=null;o.classList.remove('last');o.classList.add('lost');nt.textContent='The other bank did not load. Check your connection and try again.';zt.textContent='';bk.focus({preventScroll:true})}return ok},
  // three pictures a moment apart: shown in turn, the water goes on moving while the next page starts
  hand(shots,state){const s={to,t:Date.now(),pic:shots,words:YR.find(e=>e[0]===to),first:trips()===0,...state};try{sessionStorage.setItem('cross',JSON.stringify(s))}catch{s.pic=shots.slice(0,1);try{sessionStorage.setItem('cross',JSON.stringify(s))}catch{}}try{sessionStorage.setItem('trips',trips()+1)}catch{}const q=new URLSearchParams;for(const k of['dpr','small','t'])if(Q.has(k))q.set(k,Q.get(k));leaving=true;location.href=PAGE[to]+(q.size?'?'+q:'')},
  shrink(cv){const w=Math.min(1600,cv.width),c=document.createElement('canvas');c.width=w;c.height=Math.round(w*cv.height/cv.width);c.getContext('2d').drawImage(cv,0,0,c.width,c.height);return c.toDataURL('image/jpeg',.82)},
  bar(k){o.classList.add('slow');br.firstChild.style.transform=`scaleX(${k})`},
  // the new page is running underneath: let go of the picture first, then of the words
  async arrive(ms=1500){o.classList.remove('slow');o.classList.add('fade');await new Promise(r=>setTimeout(r,still?20:ms))},
  async gone(){o.classList.remove('on');await new Promise(r=>setTimeout(r,still?20:800));document.documentElement.classList.replace('came','landed');o.classList.remove('fade','last');o.querySelectorAll('img').forEach(i=>i.remove())},
  back:bk};
}
