import {repairField,texture} from './art.mjs';
import {checkBox,luma} from './segmentation.mjs';

function matchingPatch(p,W,H,[x,y,w,h],guard,radius) {
  const ring=[];
  const add=(i,j)=>{
    const k=(j+y)*W+i+x;
    if(!guard[k]) ring.push([i,j,k]);
  };
  for(let i=0;i<w;i++) {add(i,-1);add(i,h);}
  for(let j=0;j<h;j++) {add(-1,j);add(w,j);}
  if(!ring.length) throw Error('Não há borda livre para a amostra');
  let best;
  const step=Math.max(1,Math.ceil(ring.length/192));
  for(let b=Math.max(1,y-radius);b<=Math.min(H-h-1,y+radius);b++)
    for(let a=Math.max(1,x-radius);a<=Math.min(W-w-1,x+radius);a++) {
      if(Math.abs(a-x)<=w && Math.abs(b-y)<=h) continue;
      let cost=0,n=0;
      for(let i=0;i<ring.length;i+=step) {
        const [u,v,k]=ring[i],other=(b+v)*W+a+u;
        if(guard[other]) {cost=Infinity;break;}
        for(let c=0;c<3;c++) cost+=Math.abs(p[4*k+c]-p[4*other+c]);
        n+=3;
      }
      const error=cost/n,distance=(a-x)**2+(b-y)**2;
      if(!Number.isFinite(error) || best && (error>best.error || error===best.error && distance>=best.distance)) continue;
      let clear=true;
      for(let j=0;j<h && clear;j++) for(let i=0;i<w;i++) if(guard[(b+j)*W+a+i]) {clear=false;break;}
      if(clear) best={source:[a,b,w,h],error,distance};
    }
  if(!best) throw Error('Não há amostra livre');
  return best;
}

function bridges(p,W,[x,y,w,h],guard) {
  const paths=[];
  let unmatched=0;
  function runs(start,stride,n) {
    const ranges=[];
    for(let i=0;i<n;) {
      const k=start+i*stride;
      if(guard[k] || luma(p,k)>112) {i++;continue;}
      const first=i++;
      while(i<n && !guard[start+i*stride] && luma(p,start+i*stride)<=112) i++;
      if(i-first<=Math.max(2,n*.2)) ranges.push({center:(first+i-1)/2,width:i-first});
    }
    return ranges;
  }
  for(const vertical of [true,false]) {
    const stride=vertical?1:W, direction=vertical?W:1;
    const n=vertical?w:h, span=vertical?h:w;
    const start=y*W+x-direction,end=start+(span+1)*direction;
    const far=runs(end,stride,n);
    for(const from of runs(start,stride,n)) {
      const valid=far.filter(to=>Math.abs(to.center-from.center)<=span*.65+1 &&
        Math.max(to.width,from.width)<=2*Math.min(to.width,from.width));
      valid.sort((a,b)=>Math.abs(a.center-from.center)-Math.abs(b.center-from.center));
      if(!valid.length) {unmatched++;continue;}
      const to=valid[0];
      far.splice(far.indexOf(to),1);
      const a=start+Math.round(from.center)*stride,b=end+Math.round(to.center)*stride;
      paths.push({vertical,from,to,span,a,b});
    }
    unmatched+=far.length;
  }
  return {paths,unmatched};
}

// Só altere o RGB da seleção desprotegida. Preserve o alfa e a amostra.
export function restore(p,W,H,box,options,guard=new Uint8Array(W*H),selected) {
  const [x,y,w,h]=checkBox(box,W,H);
  if(p.length!==4*W*H || guard.length!==W*H) throw Error('Dados de pixels inválidos');
  const {method,tile,color,radius=32}=options;
  if(!['patch','lines','gradient','tone','solid'].includes(method)) throw Error('Método de restauração desconhecido');
  const audit={method,pixels:0,review:true};
  const allowed=k=>!guard[k] && (selected==null || selected.has(k));
  let source;
  if(method==='solid') {
    if(!Array.isArray(color)||color.length!==3||!color.every(n=>Number.isInteger(n)&&n>=0&&n<=255)) throw Error('RGB inválido');
    source=(_i,_j,c)=>color[c];
  } else if(method==='tone') {
    const [a,b,u,v]=checkBox(tile,W,H);
    if(a<x+w && x<a+u && b<y+h && y<b+v) throw Error('Amostra sobreposta ao destino');
    const excluded=new Set();
    for(let j=y;j<y+h;j++) for(let i=x;i<x+w;i++) if(allowed(j*W+i)) excluded.add(j*W+i);
    const tone=texture(p,W,box,tile,excluded);
    const {offset,...report}=tone;
    audit.tone=report;
    source=(i,j,c)=>p[offset(i-x,j-y)+c];
  } else {
    if(!x||!y||x+w>=W||y+h>=H) throw Error('Falta borda para a restauração');
    if(method==='patch') {
      if(!Number.isInteger(radius)||radius<1||radius>192) throw Error('Raio de busca inválido');
      const match=matchingPatch(p,W,H,box,guard,radius);
      const [a,b]=match.source;
      Object.assign(audit,match);
      source=(i,j,c)=>p[4*((j-y+b)*W+i-x+a)+c];
    } else {
      source=repairField(p,W,box,guard);
      if(method==='lines') {
        const {paths,unmatched}=bridges(p,W,box,guard);
        audit.bridges=paths.length;
        audit.unmatched=unmatched;
        if(!paths.length) throw Error('Faltam extremidades opostas do traço');
        // Use a cor do papel ao redor antes de unir as extremidades correspondentes.
        const paper=[[],[],[]];
        for(let j=y-1;j<=y+h;j++) for(let i=x-1;i<=x+w;i++) {
          if(i>=x&&i<x+w&&j>=y&&j<y+h) continue;
          const k=j*W+i;
          if(!guard[k]&&luma(p,k)>112) for(let c=0;c<3;c++) paper[c].push(p[4*k+c]);
        }
        if(!paper[0].length) throw Error('Falta amostra do papel');
        const fill=paper.map(a=>a.sort((a,b)=>a-b)[a.length>>1]);
        source=(i,j,c)=>{
          let value=fill[c];
          for(const {vertical,from,to,span,a,b} of paths) {
            const t=(vertical?j-y+1:i-x+1)/(span+1);
            const center=(1-t)*from.center+t*to.center;
            const width=(1-t)*from.width+t*to.width;
            const alpha=Math.min(1,Math.max(0,(width+1)/2-Math.abs((vertical?i-x:j-y)-center)));
            if(alpha) value=Math.min(value,(1-alpha)*fill[c]+alpha*((1-t)*p[4*a+c]+t*p[4*b+c]));
          }
          return value;
        };
      }
    }
  }
  for(let j=y;j<y+h;j++) for(let i=x;i<x+w;i++) {
    const k=j*W+i;
    if(!allowed(k)) continue;
    for(let c=0;c<3;c++) p[4*k+c]=Math.round(source(i,j,c));
    audit.pixels++;
  }
  return audit;
}
