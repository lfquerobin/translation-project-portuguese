import {checkBox,luma} from './segmentation.mjs';

function check(ok,label) {
  if(!ok) throw Error('structure.'+label);
}
const point=p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite);
function unit(v) {
  check(point(v)&&Math.hypot(...v)>1e-8,'direction');
  const n=Math.hypot(...v);
  return v.map(d=>d/n);
}
function validate(src,W,H,mask,guard) {
  check(Number.isInteger(W)&&Number.isInteger(H)&&W>0&&H>0&&src?.length===4*W*H,'rgba');
  check(guard?.length===W*H&&mask instanceof Set,'selection');
  for(const k of mask) check(Number.isInteger(k)&&k>=0&&k<W*H,'index');
}
function neighbours(k,W,H,diagonal=false) {
  const x=k%W,y=Math.floor(k/W),out=[];
  for(let j=Math.max(0,y-1);j<=Math.min(H-1,y+1);j++)
    for(let i=Math.max(0,x-1);i<=Math.min(W-1,x+1);i++)
      if((i!==x||j!==y)&&(diagonal||i===x||j===y))out.push(j*W+i);
  return out;
}
function inkTest(src,{threshold=128,inverse=false}) {
  check(Number.isFinite(threshold)&&threshold>=0&&threshold<=255&&typeof inverse==='boolean','threshold');
  return k=>inverse?luma(src,k)>=threshold:luma(src,k)<=threshold;
}

// Connected ink reaching unselected art is ambiguous. Never infer permission to erase it.
export function structuralInk(src,W,H,mask,guard,options={}) {
  validate(src,W,H,mask,guard);
  const ink=inkTest(src,options),isolated=new Set(),crossing=new Set(),protectedPixels=new Set();
  for(const k of mask) {
    if(guard[k]) {protectedPixels.add(k);continue;}
    if(!ink(k)||isolated.has(k)||crossing.has(k))continue;
    const part=new Set([k]);
    let connected=false;
    for(const i of part) {
      if(i%W===0||i%W===W-1||i<W||i>=W*(H-1))connected=true;
      for(const n of neighbours(i,W,H,true))if(ink(n)){
        if(guard[n]||!mask.has(n))connected=true;
        else part.add(n);
      }
    }
    const target=connected?crossing:isolated;
    for(const n of part)target.add(n);
  }
  return {isolated,crossing,protectedPixels};
}

// Estimate the incoming direction from the visible side only, using a local principal axis.
export function edgeTangents(src,W,H,mask,guard,options={}) {
  validate(src,W,H,mask,guard);
  const ink=inkTest(src,options),radius=options.radius??8;
  check(Number.isInteger(radius)&&radius>=2&&radius<=64,'radius');
  const edge=new Set(),ends=[];
  for(const k of mask)if(!guard[k])for(const n of neighbours(k,W,H,true))
    if(!guard[n]&&!mask.has(n)&&ink(n))edge.add(n);
  for(const first of edge) {
    const group=new Set([first]);
    let x=0,y=0;
    for(const k of group) {
      edge.delete(k);
      x+=k%W;y+=Math.floor(k/W);
      for(const n of neighbours(k,W,H,true))if(edge.has(n))group.add(n);
    }
    x/=group.size;y/=group.size;
    const sample=new Set(group);
    let xx=0,yy=0,xy=0,sx=0,sy=0;
    for(const k of sample) {
      const a=k%W-x,b=Math.floor(k/W)-y;
      xx+=a*a;yy+=b*b;xy+=a*b;sx+=a;sy+=b;
      for(const n of neighbours(k,W,H,true))
        if(!guard[n]&&!mask.has(n)&&ink(n)&&Math.hypot(n%W-x,Math.floor(n/W)-y)<=radius)sample.add(n);
    }
    const angle=.5*Math.atan2(2*xy,xx-yy);
    let dx=Math.cos(angle),dy=Math.sin(angle);
    if(dx*sx+dy*sy>0){dx=-dx;dy=-dy;}
    const coherence=xx+yy?Math.hypot(xx-yy,2*xy)/(xx+yy):0;
    const review=sample.size<3||coherence<.55||Math.abs(dx*sx+dy*sy)<sample.size*.5||group.size>radius;
    ends.push({point:[x,y],tangent:[dx,dy],width:group.size,coherence,review});
  }
  return ends.sort((a,b)=>a.point[1]-b.point[1]||a.point[0]-b.point[0]);
}

function style(width,color) {
  check(Number.isFinite(width)&&width>0&&width<=32&&/^#[0-9a-f]{6}$/i.test(color),'stroke');
  return {width,color};
}
// The two endpoints both point into the missing section. The caller chooses the pairing.
export function continuation(a,b,{width=(a.width+b.width)/2,color='#000000',tension=1/3}={}) {
  check(point(a.point)&&point(b.point)&&!a.review&&!b.review,'ambiguous');
  const u=unit(a.tangent),v=unit(b.tangent),d=b.point.map((x,i)=>x-a.point[i]);
  const distance=Math.hypot(...d);
  check(distance>0&&Number.isFinite(distance)&&tension>0&&tension<=1,'span');
  check(u[0]*d[0]+u[1]*d[1]>0&&v[0]*d[0]+v[1]*d[1]<0,'orientation');
  const control=(p,t)=>p.map((x,i)=>x+distance*tension*t[i]);
  return {points:[a.point,control(a.point,u),control(b.point,v),b.point],...style(width,color)};
}

// Straight or radial speed lines. The renderer clips these curves to the verified mask.
export function speedStrokes(starts,{direction,focus,length,width=1,color='#000000'}) {
  check(Array.isArray(starts)&&starts.length&&starts.every(point)&&
    (direction===undefined)!==(focus===undefined)&&Number.isFinite(length)&&length>0,'strokes');
  const radial=focus!==undefined;
  check(point(radial?focus:direction),'vector');
  return starts.map(p=>{
    const d=radial?focus.map((x,i)=>x-p[i]):direction;
    const u=unit(d),span=radial?Math.min(length,Math.hypot(...d)):length;
    return {points:[0,1,2,3].map(j=>p.map((x,i)=>x+span*u[i]*j/3)),...style(width,color)};
  });
}

// Two explicit landmark pairs define a similarity transform. Never search other panels.
export function referencePatch(src,W,H,mask,guard,{data,width,height,box,from,to,sourceGuard}) {
  validate(src,W,H,mask,guard);
  check(Number.isInteger(width)&&Number.isInteger(height)&&data?.length===width*height*4,'reference');
  check(!sourceGuard||sourceGuard.length===width*height,'sourceGuard');
  const [x,y,w,h]=checkBox(box,width,height);
  const inside=([a,b])=>a>=x&&a<=x+w-1&&b>=y&&b<=y+h-1;
  for(const pair of [from,to])check(Array.isArray(pair)&&pair.length===2&&pair.every(point),'anchors');
  check(from.every(inside)&&to.every(([a,b])=>a>=0&&a<W&&b>=0&&b<H),'anchors');
  const vector=([a,b])=>b.map((v,i)=>v-a[i]);
  const s=vector(from),t=vector(to),u=unit(s),v=unit(t);
  const scale=Math.hypot(...t)/Math.hypot(...s);
  const cos=u[0]*v[0]+u[1]*v[1],sin=u[0]*v[1]-u[1]*v[0];
  const p=new Uint8ClampedArray(src);
  let pixels=0;
  for(const k of mask) {
    if(guard[k])continue;
    const dx=(k%W-to[0][0])/scale,dy=(Math.floor(k/W)-to[0][1])/scale;
    const a=from[0][0]+cos*dx+sin*dy,b=from[0][1]-sin*dx+cos*dy;
    const i=Math.floor(a),j=Math.floor(b),rgb=[0,0,0];
    for(const m of [i,i+1])for(const n of [j,j+1]){
      const weight=(1-Math.abs(m-a))*(1-Math.abs(n-b));
      if(weight<=1e-10)continue;
      const z=n*width+m;
      check(inside([m,n])&&!sourceGuard?.[z]&&data[4*z+3]===255,'sample');
      for(let c=0;c<3;c++)rgb[c]+=weight*data[4*z+c];
    }
    p.set(rgb,k*4);pixels++;
  }
  return {p,pixels,scale,angle:Math.atan2(sin,cos)*180/Math.PI,review:true};
}

// Heuristic risk. Distance to visible support, local contrast, protection and page limits.
export function uncertainty(src,W,H,mask,guard) {
  validate(src,W,H,mask,guard);
  const risk=new Uint8Array(W*H),depth=new Uint8Array(W*H),queue=new Uint32Array(mask.size);
  let count=0;
  for(const k of mask) {
    if(guard[k]){risk[k]=255;continue;}
    let lo=255,hi=0,blocked=0,visible=false;
    if(k%W===0||k%W===W-1||k<W||k>=W*(H-1))blocked=180;
    for(const n of neighbours(k,W,H,true)){
      if(guard[n]){blocked=210;continue;}
      if(mask.has(n))continue;
      const v=luma(src,n);
      lo=Math.min(lo,v);hi=Math.max(hi,v);visible=true;
    }
    if(visible) {
      depth[k]=1;queue[count++]=k;
      risk[k]=Math.max(blocked,Math.round(8+.72*(hi-lo)));
    } else risk[k]=blocked;
  }
  for(let i=0;i<count;i++){
    const k=queue[i];
    for(const n of neighbours(k,W,H))if(mask.has(n)&&!guard[n]&&!depth[n]){
      depth[n]=Math.min(255,depth[k]+1);queue[count++]=n;
    }
  }
  for(const k of mask)risk[k]=Math.max(risk[k],depth[k]?Math.min(255,8+12*(depth[k]-1)):255);
  return risk;
}
