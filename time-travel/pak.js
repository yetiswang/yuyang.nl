// unpacks a shape file to exactly the numbers it was made from.
const TY={pos:[2,4,1],uv:[2,2,1],nor:[1,4,0]};
export async function unpak(buf){
 const b=new Uint8Array(await new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()),dv=new DataView(b.buffer),hl=dv.getUint32(0,true),il=dv.getUint32(4,true),td=new TextDecoder(),H0=JSON.parse(td.decode(b.subarray(8,8+hl))),INF=JSON.parse(td.decode(b.subarray(8+hl,8+hl+il))),H=H0.idx?{one:H0}:H0;let at=8+hl+il,end=0;
 for(const k in INF)for(const q in H[k]){const v=H[k][q];if(Array.isArray(v)&&v.length===2)end=Math.max(end,v[0]+v[1]*(q==='idx'?4:(TY[q]||[1])[0]))}
 const D=4+hl,out=new ArrayBuffer(D+end);new Uint32Array(out,0,1)[0]=hl;new Uint8Array(out,4,hl).set(b.subarray(8,8+hl));
 for(const k in INF){const h=H[k],[cl,vl,lost]=INF[k],n=h.n,I=new Uint32Array(out,D+h.idx[0],h.idx[1]),m=I.length/3,P=new Int32Array(n*3).fill(-1),fa=new Int32Array(48),vf=new Int32Array(15);let c=at,f=at+cl,hw=0,fn=0,vn=0,np=0;at+=cl+vl;
  const ref=r=>{if(r===0)return hw++;if(r<15)return vf[vn-r];let e=0,s=0,x;do{x=b[f++];e|=(x&127)<<s;s+=7}while(x&128);return hw-1-e},
   seen=v=>{let i=0;while(i<vn&&vf[i]!==v)i++;if(i<vn){for(;i<vn-1;i++)vf[i]=vf[i+1];vf[vn-1]=v}else if(vn<14)vf[vn++]=v;else{for(i=0;i<13;i++)vf[i]=vf[i+1];vf[13]=v}},
   edge=(x,y,v)=>{const o=(fn++&15)*3;fa[o]=x;fa[o+1]=y;fa[o+2]=v};
  for(let t=0;t<m;t++){const q=b[c++];let x,y,v;if(q===240){const t3=[0,0,0];for(let i=0;i<3;i++){const w=hw;t3[i]=ref(b[c++]);if(hw>w)P[np++*3]=w-1}[x,y,v]=t3}
   else{const o=(fn-1-(q>>4)&15)*3,a0=fa[o],b0=fa[o+1],w=hw;v=ref(q&15);if(hw>w){const p=np++*3;P[p]=a0;P[p+1]=b0;P[p+2]=fa[o+2]}x=b0;y=a0}
   I[t*3]=x;I[t*3+1]=y;I[t*3+2]=v;seen(x);seen(y);seen(v);edge(x,y,v);edge(y,v,x);edge(v,x,y)}
  for(;np<n;np++)P[np*3]=np-1;
  for(const q in h){const v=h[q];if(q==='idx'||!Array.isArray(v)||v.length!==2)continue;const[by,w,par]=TY[q]||[1,4,0],A=by===2?new Uint16Array(out,D+v[0],v[1]):new Uint8Array(out,D+v[0],v[1]);
   for(let j=0;j<w;j++){const lo=at,hi=at+n;at+=n*by;for(let i=0;i<n;i++){const u=by===2?b[lo+i]|b[hi+i]<<8:b[lo+i],d=u>>1^-(u&1),a=P[i*3],e=P[i*3+1];let p=0;if(a>=0){p=A[a*w+j];if(e>=0)p=par?p+A[e*w+j]-A[P[i*3+2]*w+j]:p+A[e*w+j]>>1}A[i*w+j]=p+d}}}}
 return out}
