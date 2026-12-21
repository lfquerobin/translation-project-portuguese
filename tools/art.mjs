const lum=(p,k)=>(3*p[4*k]+6*p[4*k+1]+p[4*k+2])/10;

export function frames(p,W,H,protect,rect) {
  const map=new Uint8Array(W*H);
  function scan(n,lines,dx,dy) {
    for(let j=0;j<lines;j++) {
      let start=0;
      for(let i=0;i<=n;i++) {
        if(i<n && lum(p,j*dy+i*dx)<90) continue;
        if(i-start>=Math.max(48,n*.38)) {
          let edge=0;
          for(let a=start;a<i;a++) {
            const k=j*dy+a*dx;
            if(j<6 || j+6>=lines || lum(p,k-6*dy)>180 || lum(p,k+6*dy)>180) edge++;
          }
          if(edge>=(i-start)*.5) for(let a=start;a<i;a++) map[j*dy+a*dx]=1;
        }
        start=i+1;
      }
    }
  }
  scan(W,H,1,W); scan(H,W,W,1);
  for(const box of protect??[]) {
    const [x,y,w,h]=rect(box,W,H);
    for(let b=y;b<y+h;b++) map.fill(2,b*W+x,b*W+x+w);
  }
  return map;
}

export function isolate(p,W,H,[x,y,w,h],inverse,guard,union) {
  const kept=new Set(), ink=new Set();
  const dark=k=>inverse?lum(p,k)>34:lum(p,k)<221;
  for(let b=y;b<y+h;b++) for(let a=x;a<x+w;a++) {
    const k=b*W+a;
    if(!dark(k)) continue;
    ink.add(k);
    const crosses=n=>!union.has(n) && (inverse?lum(p,n)>128:lum(p,n)<128);
    if(inverse && guard[k]===1) continue;
    if(guard[k] || (a===x && a && crosses(k-1)) || (a===x+w-1 && a<W-1 && crosses(k+1)) ||
      (b===y && b && crosses(k-W)) || (b===y+h-1 && b<H-1 && crosses(k+W))) kept.add(k);
  }
  for(const k of kept) for(const n of [k-1,k+1,k-W,k+W])
    if(ink.has(n) && Math.abs(n%W-k%W)<=1) kept.add(n);
  for(const k of kept) { ink.delete(k); guard[k]=1; }
  const selected=new Set(ink);
  for(const k of ink) for(const n of [k-1,k+1,k-W,k+W])
    if(!guard[n] && n%W>=x && n%W<x+w && n>=y*W && n<(y+h)*W) selected.add(n);
  return {selected,kept:kept.size};
}

export function background(p,W,selected,inverse) {
  const samples=[[],[],[]];
  for(const k of selected) for(const n of [k-1,k+1,k-W,k+W]) {
    if(n<0 || n>=p.length/4 || selected.has(n) || Math.abs(k%W-n%W)>1) continue;
    if(inverse?lum(p,n)>50:lum(p,n)<205) continue;
    for(let c=0;c<3;c++) samples[c].push(p[4*n+c]);
  }
  return samples.map(a=>a.sort((x,y)=>x-y)[a.length>>1]??(inverse?0:255));
}
export function texture(src,W,[x,y,w,h],[l,t,u,v],excluded) {
  const intensity=(a,b)=>lum(src,(t+b)*W+l+a);
  const vectors=[];
  for(let dy=0;dy<=Math.min(16,v>>1);dy++) for(let dx=-Math.min(16,u>>1);dx<=Math.min(16,u>>1);dx++) {
    if(!dy && dx<=0 || Math.hypot(dx,dy)<2) continue;
    let cost=0,count=0;
    for(let j=0;j<v-dy;j+=Math.ceil(v/48)) for(let i=Math.max(0,-dx);i<u-Math.max(0,dx);i+=Math.ceil(u/48)) {
      cost+=Math.abs(intensity(i,j)-intensity(i+dx,j+dy)); count++;
    }
    vectors.push({dx,dy,error:cost/count});
  }
  vectors.sort((a,b)=>a.error-b.error || Math.hypot(a.dx,a.dy)-Math.hypot(b.dx,b.dy));
  const first=vectors[0];
  if(!first) throw Error('tile');
  const samples=[];
  for(let j=0;j<h;j++) for(let i=0;i<w;i++) {
    const k=(y+j)*W+x+i;
    if(excluded.has(k)) continue;
    if([k-1,k+1,k-W,k+W].some(n=>excluded.has(n))) samples.push([i,j,lum(src,k)]);
  }
  const mod=(a,b)=>(a%b+b)%b;
  let best={error:Infinity};
  for(let b=0;b<Math.min(v,64);b++) for(let a=0;a<Math.min(u,64);a++) {
    let cost=0,n=0;
    for(let i=0;i<samples.length;i+=Math.ceil(samples.length/256)) {
      const [dx,dy,c]=samples[i];
      cost+=Math.abs(intensity((dx+a)%u,(dy+b)%v)-c); n++;
    }
    if(cost/(n||1)<best.error) best={a,b,error:cost/(n||1)};
  }
  const {dx,dy}=first;
  return {period:Math.hypot(dx,dy),frequency:1/Math.hypot(dx,dy),angle:Math.atan2(dy,dx)*180/Math.PI,
    repeatError:first.error,phase:best,samples:samples.length,
    offset:(a,b)=>4*((t+mod(b+best.b,v))*W+l+mod(a+best.a,u))};
}

export function rank(candidates,W,H,rtl) {
  const pending=candidates.filter(({box:[,,w,h],masks:[[,,a,b]]})=>
    w*h<W*H*.8 && a*b>w*h*.008 && Math.max(w/h,h/w)<7);
  const result=[];
  while(pending.length) {
    pending.sort((a,b)=>a.box[1]-b.box[1]);
    const [,t,,h]=pending[0].box;
    const row=pending.filter(r=>r.box[1]<t+h*.45);
    row.sort((a,b)=>(rtl?-1:1)*(a.box[0]-b.box[0]));
    for(const r of row) {
      pending.splice(pending.indexOf(r),1);
      result.push({...r,order:result.length+1});
    }
  }
  return result;
}
