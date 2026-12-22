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
  for(const k of kept) { ink.delete(k); guard[k] ||= 1; }
  const selected=new Set(ink);
  for(const k of ink) for(const n of [k-1,k+1,k-W,k+W])
    if(!guard[n] && Math.abs(k%W-n%W)<=1 && n%W>=x && n%W<x+w && n>=y*W && n<(y+h)*W) selected.add(n);
  return {selected,kept:kept.size};
}

// Interpole as bordas livres antes da mistura para não arrastar um traço protegido.
export function repairField(p,W,[x,y,w,h],guard) {
  function edge(start,stride,len) {
    const samples=[];
    for(let i=0;i<len;i++) if(!guard[start+stride*i]) samples.push(i);
    if(!samples.length) return null;
    const line=new Float64Array(len*3);
    let next=0;
    for(let i=0;i<len;i++) {
      while(next<samples.length-1 && samples[next]<i) next++;
      const a=samples[Math.max(0,next-1)], b=samples[next];
      const f=a===b ? 0 : Math.min(1,(i-a)/(b-a));
      for(let c=0;c<3;c++) {
        const value=j=>p[4*(start+stride*j)+c];
        line[3*i+c]=(1-f)*value(a)+f*value(b);
      }
    }
    // Remova picos isolados de brilho e preserve degradês e extremos.
    const out=line.slice();
    for(let i=3;i<line.length-3;i++) {
      const lo=Math.min(line[i-3],line[i+3]), hi=Math.max(line[i-3],line[i+3]);
      if(line[i]<lo-12 || line[i]>hi+12) out[i]=(lo+hi)/2;
    }
    return out;
  }
  const origin=(y-1)*W+x-1;
  const top=edge(origin,1,w+2), bottom=edge(origin+(h+1)*W,1,w+2);
  const left=edge(origin,W,h+2), right=edge(origin+w+1,W,h+2);
  if(!(top && bottom || left && right)) throw Error('O reparo precisa de duas bordas opostas livres');
  const corners=[origin,origin+w+1,origin+(h+1)*W,origin+(h+1)*W+w+1];
  const smooth=corners.every((k,i)=>{
    const a=k+(i%2 ? -1 : 1),b=k+(i<2 ? W : -W);
    if(guard[k] || guard[a] || guard[b]) return false;
    const c=lum(p,k);
    return c>=Math.min(lum(p,a),lum(p,b))-24 && c<=Math.max(lum(p,a),lum(p,b))+24;
  });
  return (a,b,c)=>{
    const i=a-x+1,j=b-y+1,u=i/(w+1),v=j/(h+1);
    const across=left && right && (1-u)*left[3*j+c]+u*right[3*j+c];
    const down=top && bottom && (1-v)*top[3*i+c]+v*bottom[3*i+c];
    if(across===null) return down;
    if(down===null) return across;
    if(!smooth) return (across+down)/2;
    // Desconte a sobreposição bilinear das duas interpolações (superfície de Coons).
    const end=3*(w+1)+c;
    const overlap=(1-v)*((1-u)*top[c]+u*top[end])+v*((1-u)*bottom[c]+u*bottom[end]);
    return Math.max(0,Math.min(255,across+down-overlap));
  };
}

export function background(p,W,selected,inverse,box,guard) {
  // Só recupere preto ou branco puro se a borda confirmar o fundo.
  if(box && selected.size) {
    const [x,y,w,h]=box, target=inverse?0:255;
    let count=0, flat=0;
    function sample(a,b) {
      const k=b*W+a;
      if(selected.has(k) || guard?.[k]) return;
      count++;
      if(p[4*k]===target && p[4*k+1]===target && p[4*k+2]===target) flat++;
    }
    for(let i=x;i<x+w;i++) { sample(i,y); if(h>1) sample(i,y+h-1); }
    for(let j=y+1;j<y+h-1;j++) { sample(x,j); if(w>1) sample(x+w-1,j); }
    if(count>=12 && flat/count>=.85) return [target,target,target];
  }
  const samples=[[],[],[]], seen=new Set();
  for(const k of selected) for(const n of [k-1,k+1,k-W,k+W]) {
    if(n<0 || n>=p.length/4 || selected.has(n) || Math.abs(k%W-n%W)>1) continue;
    if(seen.has(n) || (inverse?lum(p,n)>50:lum(p,n)<205)) continue;
    seen.add(n);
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
  // Evite emendas quando a amostra termina no meio de uma repetição.
  function axisPeriod(length,horizontal) {
    const axes=vectors.filter(({dx,dy})=>horizontal ? dy===0 : dx===0);
    const best=axes[0];
    if(!best || best.error>5) return length;
    const cycle=Math.abs(horizontal ? best.dx : best.dy);
    return length-length%cycle;
  }
  const tw=axisPeriod(u,true), th=axisPeriod(v,false);
  const samples=[];
  const H=src.length/(W*4);
  const erased=(a,b)=>a>=0 && b>=0 && a<w && b<h && excluded.has((y+b)*W+x+a);
  // Inclua a borda externa mesmo quando a tinta cobre toda a região.
  for(let j=Math.max(-1,-y);j<Math.min(h+1,H-y);j++)
    for(let i=Math.max(-1,-x);i<Math.min(w+1,W-x);i++) {
      const k=(y+j)*W+x+i;
      if(excluded.has(k)) continue;
      if(erased(i-1,j)||erased(i+1,j)||erased(i,j-1)||erased(i,j+1)) samples.push([i,j,lum(src,k)]);
    }
  const mod=(a,b)=>(a%b+b)%b;
  let best={error:Infinity};
  // Em caso de empate, preserve a fase original da página.
  const originX=mod(x-l,tw),originY=mod(y-t,th);
  for(let j=0;j<Math.min(th,64) && best.error>0;j++) for(let i=0;i<Math.min(tw,64) && best.error>0;i++) {
    const a=(originX+i)%tw,b=(originY+j)%th;
    let cost=0,n=0;
    for(let k=0;k<samples.length;k+=Math.ceil(samples.length/256)) {
      const [dx,dy,c]=samples[k];
      cost+=Math.abs(intensity(mod(dx+a,tw),mod(dy+b,th))-c); n++;
    }
    if(cost/(n||1)<best.error) best={a,b,error:cost/(n||1)};
  }
  const {dx,dy}=first;
  return {period:Math.hypot(dx,dy),frequency:1/Math.hypot(dx,dy),angle:Math.atan2(dy,dx)*180/Math.PI,
    repeatError:first.error,phase:best,samples:samples.length,tileSize:[tw,th],
    review:!samples.length || best.error>12 || first.error>5,
    offset:(a,b)=>4*((t+mod(b+best.b,th))*W+l+mod(a+best.a,tw))};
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
