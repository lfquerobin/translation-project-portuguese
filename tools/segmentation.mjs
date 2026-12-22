export const luma=(p,k)=>(3*p[4*k]+6*p[4*k+1]+p[4*k+2])/10;
export function checkBox(box,W,H) {
  if(!Array.isArray(box)||box.length!==4||!box.every(Number.isInteger)) throw Error('Retângulo inválido');
  const [x,y,w,h]=box;
  if(x<0||y<0||w<=0||h<=0||x+w>W||y+h>H) throw Error('Fora da página');
  return box;
}
export const intersects=([x,y,w,h],[i,j,u,v])=>x<i+u&&i<x+w&&y<j+v&&j<y+h;

// Divida recursivamente pelas sarjetas claras. Preserve páginas duplas ambíguas.
export function splitPanels(p,W,H,rtl=true) {
  const panels=[];
  const s=Math.max(1,Math.ceil(Math.max(W,H)/1200));
  const cols=Math.ceil(W/s),rows=Math.ceil(H/s),ink=new Uint8Array(cols*rows);
  for(let y=0;y<H;y++) for(let x=0;x<W;x++)
    if(luma(p,y*W+x)<128) ink[Math.floor(y/s)*cols+Math.floor(x/s)]=1;
  function split(x,y,w,h,depth) {
    const col=new Uint16Array(w),row=new Uint16Array(h);
    for(let j=0;j<h;j++) for(let i=0;i<w;i++) if(ink[(y+j)*cols+x+i]) {col[i]++;row[j]++;}
    let best;
    for(const horizontal of [true,false]) {
      const counts=horizontal?row:col,n=counts.length,edge=horizontal?w:h;
      for(let i=0;i<n;) {
        if(counts[i]) {i++;continue;}
        const a=i;
        while(i<n&&!counts[i]) i++;
        if(i-a<Math.max(2,Math.ceil(4/s))||a<Math.max(12,n*.1)||n-i<Math.max(12,n*.1)) continue;
        if(Math.min(counts[a-1],counts[i])<edge*.1 && Math.max(counts[a-1],counts[i])<edge*.45) continue;
        const score=(i-a)/n*(horizontal?1.2:1);
        if(!best||best.score<score) best={horizontal,a,i,score};
      }
    }
    if(best&&depth<6) {
      const {horizontal,a,i}=best;
      if(horizontal) {split(x,y,w,a,depth+1);split(x,y+i,w,h-i,depth+1);}
      else {
        const pair=[[x,y,a,h],[x+i,y,w-i,h]];
        for(const part of rtl?pair.reverse():pair) split(...part,depth+1);
      }
      return;
    }
    panels.push({id:panels.length+1,box:[x*s,y*s,Math.min(W-x*s,w*s),Math.min(H-y*s,h*s)],review:true});
  }
  split(0,0,cols,rows,0);
  return panels;
}

// Localize interiores claros ou escuros em grade limitada e estime a tinta interna.
export function proposals(p,W,H,inverse=false) {
  const s=Math.max(1,Math.ceil(Math.max(W,H)/1450)),w=Math.ceil(W/s),h=Math.ceil(H/s);
  const grid=new Uint8Array(w*h),queue=new Int32Array(w*h),out=[];
  for(let j=0;j<h;j++) for(let i=0;i<w;i++) {
    const value=luma(p,j*s*W+i*s);
    grid[j*w+i]=inverse?value<50:value>220;
  }
  for(let k=0;k<grid.length&&out.length<150;k++) {
    if(!grid[k]) continue;
    let n=1,l=w,t=h,r=0,b=0;
    grid[k]=0;queue[0]=k;
    for(let a=0;a<n;a++) {
      const q=queue[a],i=q%w,j=Math.floor(q/w);
      l=Math.min(l,i);r=Math.max(r,i);t=Math.min(t,j);b=Math.max(b,j);
      for(const z of [i?q-1:-1,i<w-1?q+1:-1,q-w,q+w]) if(grid[z]) {grid[z]=0;queue[n++]=z;}
    }
    const u=r-l+1,v=b-t+1;
    if(u<16||v<16||n<u*v*.55||u*v>w*h*.7||u>7*v||v>7*u) continue;
    const left=new Int32Array(v).fill(w),right=new Int32Array(v);
    for(let a=0;a<n;a++) {
      const q=queue[a],i=q%w,j=Math.floor(q/w)-t;
      left[j]=Math.min(left[j],i);right[j]=Math.max(right[j],i);
    }
    let minX=w,minY=h,maxX=0,maxY=0,count=0;
    for(let j=t+3;j<=b-3;j++) for(let i=left[j-t]+3;i<=right[j-t]-3;i++) {
      const value=luma(p,j*s*W+i*s);
      if(inverse?value<180:value>100) continue;
      count++;
      minX=Math.min(minX,i);maxX=Math.max(maxX,i);minY=Math.min(minY,j);maxY=Math.max(maxY,j);
    }
    if(count<12||maxX-minX>.85*u||maxY-minY>.89*v) continue;
    out.push({box:[l*s,t*s,Math.min(W-l*s,u*s),Math.min(H-t*s,v*s)],
      masks:[[(minX-1)*s,(minY-1)*s,(maxX-minX+3)*s,(maxY-minY+3)*s]],inverse});
  }
  return out;
}

export function contour(p,W,box,inverse) {
  const [x,y,w,h]=box;
  const occupied=(i,j)=>inverse?luma(p,(y+j)*W+x+i)<65:luma(p,(y+j)*W+x+i)>205;
  const shape=[];
  let tail=null,body=box.slice(),filled=0;
  for(const vertical of [true,false]) {
    const n=vertical?h:w,m=vertical?w:h,spans=[];
    const inside=(i,j)=>vertical?occupied(i,j):occupied(j,i);
    for(let j=0;j<n;j++) {
      let a=0,b=m-1;
      while(a<m&&!inside(a,j)) a++;
      while(b>=a&&!inside(b,j)) b--;
      spans.push([a,b,b-a+1]);
      if(vertical&&b>=a) {
        filled+=b-a+1;
        if(j%Math.ceil(n/24)===0||j===n-1) shape.push([y+j,x+a,x+b]);
      }
    }
    for(const reverse of [false,true]) {
      const at=j=>spans[reverse?n-j-1:j];
      let k=0;
      while(k<n*.35 && at(k)[2]<=m*.28) k++;
      if(k<Math.max(3,n*.07)||k>=n*.35||at(k)[2]<m*.36) continue;
      const active=spans.slice(reverse?n-k:0,reverse?n:k).filter(s=>s[2]>0);
      if(active.length<k*.7) continue;
      const lo=Math.min(...active.map(s=>s[0])),hi=Math.max(...active.map(s=>s[1]));
      const start=reverse?n-k:0;
      tail=vertical?[x+lo,y+start,hi-lo+1,k]:[x+start,y+lo,k,hi-lo+1];
      body=vertical?[x,y+(reverse?0:k),w,h-k]:[x+(reverse?0:k),y,w-k,h];
      break;
    }
    if(tail) break;
  }
  return {shape,body,tail,coverage:filled/(w*h)};
}

export function segmentInk(p,W,H,mask,inverse,protect) {
  const [x,y,w,h]=checkBox(mask,W,H);
  const ink=new Uint8Array(w*h),queue=new Int32Array(w*h),pieces=[];
  let touches=false;
  for(let j=0;j<h;j++) for(let i=0;i<w;i++) {
    const c=luma(p,(y+j)*W+x+i);
    if(inverse?c>145:c<135) ink[j*w+i]=1;
  }
  for(let k=0;k<ink.length;k++) {
    if(!ink[k]) continue;
    let n=1,l=w,t=h,r=0,b=0;
    ink[k]=0;queue[0]=k;
    for(let a=0;a<n;a++) {
      const q=queue[a],i=q%w,j=Math.floor(q/w);
      l=Math.min(l,i);r=Math.max(r,i);t=Math.min(t,j);b=Math.max(b,j);
      for(let dy=-1;dy<=1;dy++) for(let dx=-1;dx<=1;dx++) {
        const z=q+dx+dy*w;
        if(i+dx>=0&&i+dx<w&&ink[z]) {ink[z]=0;queue[n++]=z;}
      }
    }
    if(n<2) continue;
    const box=[x+l,y+t,r-l+1,b-t+1];
    if(!l||!t||r===w-1||b===h-1||protect.some(q=>intersects(q,box))) {touches=true;continue;}
    pieces.push(box);
    if(pieces.length===512) {touches=true;break;}
  }
  return {pieces,touches};
}
