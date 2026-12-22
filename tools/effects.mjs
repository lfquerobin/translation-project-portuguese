// Efeitos usam a tinta de origem e uma camada transparente separada.
import { texture } from './art.mjs';
import {createRequire} from 'node:module';
const {createCanvas, Path2D, SvgExportFlag, GlobalFonts}=createRequire(import.meta.url)('@napi-rs/canvas');

function valid(condition, message) {
  if (!condition) throw Error(message);
}

function color(value) {
  valid(typeof value==='string' && /^#[0-9a-f]{6}$/i.test(value),'Cor inválida');
  return value;
}

// Cada ponto seleciona um traço conectado. Pare se ele alcançar o desenho.
export function select(group, area, src, W, H, guard) {
  const {seeds,limit,threshold=147,grow=1,inverse=false}=group;
  const [x,y,w,h]=area;
  valid(Array.isArray(seeds) && seeds.length && Number.isInteger(limit) && limit>0 &&
    limit<=w*h && Number.isInteger(grow) && grow>=0 && grow<=12 &&
    typeof inverse==='boolean' && Number.isInteger(threshold) && threshold>0 && threshold<255,'Configuração de traços inválida');
  const inside=(a,b)=>a>=x && a<x+w && b>=y && b<y+h;
  const matches=k=>{
    const brightness=3*src[k*4]+6*src[k*4+1]+src[k*4+2];
    return inverse ? brightness>=10*threshold : brightness<=10*threshold;
  };
  const pixels=new Set();
  for(const seed of seeds) {
    valid(Array.isArray(seed) && seed.length===2 && seed.every(Number.isInteger) &&
          inside(...seed) && matches(seed[1]*W+seed[0]),'Ponto fora da tinta: '+seed);
    valid(!guard[seed[1]*W+seed[0]],'protected seed');
    pixels.add(seed[1]*W+seed[0]);
  }
  for(const k of pixels) {
    valid(pixels.size<=limit,'Tinta além do limite');
    const a=k%W;
    for(const n of [a?k-1:-1,a<W-1?k+1:-1,k-W,k+W]) {
      if(n<0 || n>=W*H || guard[n] || !matches(n) || pixels.has(n)) continue;
      valid(inside(n%W,Math.floor(n/W)),'Traço cruza o limite');
      pixels.add(n);
    }
  }
  let edge=[...pixels];
  for(let j=0;j<grow;j++) {
    const next=[];
    for(const k of edge) {
      const a=k%W;
      for(const n of [a?k-1:-1,a<W-1?k+1:-1,k-W,k+W]) {
        if(n<0 || n>=W*H || guard[n] || pixels.has(n)) continue;
        valid(inside(n%W,Math.floor(n/W)),'Máscara cruza o limite');
        pixels.add(n); next.push(n);
      }
    }
    edge=next;
  }
  return pixels;
}

function checkPath(path,W,H) {
  valid(typeof path==='string' && path.length<50000 &&
    /^M[MLCQZ0-9.,\s-]+$/.test(path),'Caminho vetorial inválido');
  const tokens=path.replaceAll(/([MLCQZ])/g,' $1 ').trim().split(/[\s,]+/);
  const arity={M:2,L:2,C:6,Q:4,Z:0};
  let draws=false;
  for(let i=0;i<tokens.length;) {
    const op=tokens[i++];
    valid(Object.hasOwn(arity,op),'Caminho vetorial inválido');
    for(let j=0;j<arity[op];j++) {
      const v=Number(tokens[i++]), limit=j%2?H:W;
      valid(Number.isFinite(v) && v>=-limit && v<=2*limit,'Caminho vetorial inválido');
    }
    if(op!=='M' && op!=='Z') draws=true;
  }
  valid(draws,'Inscrição vazia');
}

// Recorte adaptativo das curvas após a projeção, em pixels da página.
function vectorGlyphs(part,font,weight,italic,halo) {
  const {curve=0,perspective=0,weights,text,frame:[x,y,w,h]}=part;
  const error='Deformação vetorial inválida';
  valid(text.length<=160 && Number.isFinite(curve) && Number.isFinite(perspective) &&
    Math.abs(perspective)<=.8 && w>halo*2 && h>halo*2+Math.abs(curve),error);
  const shapes=createCanvas(32768,512,SvgExportFlag.ConvertTextToPaths);
  const ctx=shapes.getContext('2d');
  const runs=weights===undefined?[text]:Array.from(new Intl.Segmenter('und',{granularity:'grapheme'}).segment(text),s=>s.segment);
  valid(weights===undefined || (Array.isArray(weights) && weights.length===runs.length &&
    weights.every(n=>Number.isInteger(n) && n>=100 && n<=900 && n%100===0)),error);
  let advance=100;
  for(const [i,run] of runs.entries()) {
    ctx.font=(italic?'italic ':'')+(weights?.[i]??weight)+' 100px "'+font+'"';
    ctx.fillText(run,advance,256);
    advance+=ctx.measureText(run).width;
  }
  valid(advance<32668,error);
  const svg=shapes.getContent().toString();
  const paths=Array.from(svg.matchAll(/<path d="([^"]+)"/g),m=>m[1]).join('');
  valid(paths.length>0 && paths.length<800000 && !/<image|<text|transform=/.test(svg),error);
  const [left,top,right,bottom]=new Path2D(paths).computeTightBounds();
  const iw=right-left, ih=bottom-top;
  valid(iw>0 && ih>0,error);
  let sx=(w-2*halo)/iw, sy=(h-2*halo-Math.abs(curve))/ih;
  if(part.fit!=='stretch') sx=sy=Math.min(sx,sy);
  const rad=(part.angle??0)*Math.PI/180, cos=Math.cos(rad), sin=Math.sin(rad);
  function map([a,b]) {
    const u=(a-left)/iw, denom=1+perspective*(1-2*u);
    const t=u*(1-perspective)/denom;
    const dx=(t-.5)*iw*sx;
    const dy=(b-(top+bottom)/2)*sy*(1-Math.abs(perspective))/denom + curve*(.5-4*t*(1-t));
    return [x+w/2+dx*cos-dy*sin,y+h/2+dy*cos+dx*sin];
  }
  const out=new Path2D();
  let count=0;
  function draw(points,depth=0) {
    valid(++count<=120000,error);
    const a=map(points[0]),b=map(points.at(-1));
    const point=t=>{
      let row=points;
      while(row.length>1) row=row.slice(1).map(([x,y],i)=>[(1-t)*row[i][0]+t*x,(1-t)*row[i][1]+t*y]);
      return map(row[0]);
    };
    if([.25,.5,.75].every(t=>{
      const [x,y]=point(t);
      return Math.hypot(x-a[0]-t*(b[0]-a[0]),y-a[1]-t*(b[1]-a[1]))<.15;
    })) {out.lineTo(...b);return;}
    valid(depth<16,error);
    const l=[],r=[];
    let row=points;
    while(row.length) {
      l.push(row[0]);r.unshift(row.at(-1));
      row=row.slice(1).map(([x,y],i)=>[(row[i][0]+x)/2,(row[i][1]+y)/2]);
    }
    draw(l,depth+1);draw(r,depth+1);
  }
  const tokens=paths.match(/[a-zA-Z]|-?[\d.]+(?:e[+-]?\d+)?/g);
  let first,last;
  for(let i=0;i<tokens.length;) {
    const op=tokens[i++], arity={M:1,L:1,Q:2,C:3,Z:0}[op];
    valid(arity!==undefined,error);
    const points=Array.from({length:arity},()=>[Number(tokens[i++]),Number(tokens[i++])]);
    valid(points.flat().every(Number.isFinite),error);
    if(op==='M') { first=last=points[0];out.moveTo(...map(first)); }
    else if(op==='Z') {draw([last,first]);out.closePath();last=first;}
    else {draw([last,...points]);last=points.at(-1);}
  }
  return {shape:out,scale:[sx,sy]};
}

export function lettering(parts, text, layer, family, style) {
  valid(Array.isArray(parts) && parts.length && parts.map(p=>p.text).join('')===text,'Texto do efeito divergente');
  const ctx=layer.getContext('2d'), svg=[], styles=[];
  ctx.lineJoin='round';ctx.lineCap='round';
  for(const part of parts) {
    const {outline=4,angle=0,fill='#000000',edge='#ffffff',font=family,stroke=0}=part;
    valid(typeof part.text==='string' && part.text.trim() &&
          [outline,angle,stroke].every(Number.isFinite) && outline>=0 && outline<=80 &&
          stroke>=0 && stroke<=100 && Math.abs(angle)<=360,'Estilo de efeito inválido');
    const {outer,vector=false}=part;
    valid(typeof vector==='boolean' && (outer===undefined || (outer && Number.isFinite(outer.width) &&
      outer.width>0 && outer.width<=80 && color(outer.color))),'Contorno inválido');
    const advanced=vector || ['curve','perspective','weights'].some(k=>part[k]!==undefined) ||
      (outer!==undefined && part.path===undefined);
    valid(!advanced || part.path===undefined,'Use uma fonte para deformar as letras');
    ctx.save();
    let draw, node, transform='', halo=outline;
    if(part.path!==undefined) {
      valid(angle===0,'Caminho vetorial inválido');
      checkPath(part.path,layer.width,layer.height);
      styles.push({text:part.text,fit:'path',stroke,outline,outer});
      const shape=new Path2D(part.path);
      node='<path d="'+part.path+'"';
      draw=s=>s ? ctx.stroke(shape) : ctx.fill(shape,'evenodd');
    } else {
      valid(typeof font==='string' && !/["\\<> &]/.test(font.replaceAll(' ','')) &&
        GlobalFonts.families.some(f=>f.family===font),'Fonte de efeito inválida');
      valid(Array.isArray(part.frame) && part.frame.length===4 && part.frame.every(Number.isInteger) &&
        part.frame[2]>0 && part.frame[3]>0 && stroke===0,'Quadro de efeito inválido');
      const [x,y,w,h]=part.frame;
      const {weight=style.weight??900,italic=style.italic??false,fit='contain'}=part;
      valid(['contain','stretch','inside'].includes(fit) && typeof italic==='boolean' &&
        Number.isInteger(weight) && weight>=100 && weight<=900 && weight%100===0,
        'Estilo de efeito inválido');
      valid(fit!=='inside' || !advanced,'inside.vector');
      if(advanced) {
        const radius=outline+(outer?.width??0);
        const {shape,scale}=vectorGlyphs(part,font,weight,italic,radius);
        const [l,t,r,b]=shape.computeTightBounds();
        valid(l>=radius-.001 && t>=radius-.001 && r<=layer.width-radius+.001 &&
          b<=layer.height-radius+.001,'Inscrição cortada pela página');
        node='<path fill-rule="nonzero" d="'+shape.toSVGString()+'"';
        draw=s=>s ? ctx.stroke(shape) : ctx.fill(shape,'nonzero');
        styles.push({text:part.text,font,fit,weight,italic,angle,outline,outer,scale,
          vector:true,curve:part.curve??0,perspective:part.perspective??0,weights:part.weights});
      } else {
        ctx.font=(italic?'italic ':'')+weight+' 100px "'+font+'"';
        const m=ctx.measureText(part.text);
        const iw=m.actualBoundingBoxLeft+m.actualBoundingBoxRight;
        const ih=m.actualBoundingBoxAscent+m.actualBoundingBoxDescent;
        valid(iw>0 && ih>0 && Number.isFinite(iw+ih),'Glifo ausente');
        let sx=w/iw, sy=h/ih;
        if(fit==='inside') {
          const theta=angle*Math.PI/180, c=Math.abs(Math.cos(theta)), s=Math.abs(Math.sin(theta));
          const gap=2*(outline+1)*(c+s);
          const scale=Math.min((w-gap)/(iw*c+ih*s),(h-gap)/(ih*c+iw*s));
          valid(scale>0,'inside.frame');
          sx=sy=scale;
          halo=outline/scale;
        } else if(fit==='contain') {
          // Reserve o halo no quadro em pixels da página antes da rotação.
          const scale=Math.min((w-2*outline)/iw,(h-2*outline)/ih);
          valid(scale>0,'Contorno maior que o quadro');
          sx=sy=scale;
          halo=outline/scale;
        }
        const rad=angle*Math.PI/180, cos=Math.abs(Math.cos(rad)), sin=Math.abs(Math.sin(rad));
        const halfW=(iw/2+halo)*sx, halfH=(ih/2+halo)*sy;
        const rx=halfW*cos+halfH*sin, ry=halfW*sin+halfH*cos;
        valid(rx<=Math.min(x+w/2,layer.width-x-w/2)+1e-6 &&
              ry<=Math.min(y+h/2,layer.height-y-h/2)+1e-6,
              'Inscrição cortada pela página');
        styles.push({text:part.text,font,fit,weight,italic,angle,outline,scale:[sx,sy]});
        const dx=(m.actualBoundingBoxLeft-m.actualBoundingBoxRight)/2;
        const dy=(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2;
        ctx.translate(x+w/2,y+h/2);ctx.rotate(rad);ctx.scale(sx,sy);
        transform='translate('+(x+w/2)+' '+(y+h/2)+') rotate('+angle+') scale('+sx+' '+sy+')';
        node='<text font-size="100" font-weight="'+weight+'" font-style="'+(italic?'italic':'normal')+'" font-family="'+font+'" x="'+dx+'" y="'+dy+'"';
        draw=s=>s ? ctx.strokeText(part.text,dx,dy) : ctx.fillText(part.text,dx,dy);
      }
    }
    const escaped=part.text.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
    const end=!advanced && part.path===undefined ? '>'+escaped+'</text>' : '/>';
    svg.push('<g transform="'+(transform||'translate(0 0)')+'" stroke-linejoin="round" stroke-linecap="round" fill-rule="evenodd"><title>'+escaped+'</title>');
    function render(c,width) {
      ctx.strokeStyle=ctx.fillStyle=color(c);
      if(width) ctx.lineWidth=width;
      draw(width>0);
      svg.push(node+' fill="'+(width?'none':c)+'" stroke="'+(width?c:'none')+'" stroke-width="'+width+'"'+end);
    }
    if(outer) render(outer.color,stroke+2*(halo+outer.width));
    if(halo) render(edge,stroke+2*halo);
    render(fill,stroke);
    svg.push('</g>');
    ctx.restore();
  }
  return {svg:svg.join(''),styles};
}

// Só podem mudar pixels selecionados ou cobertos pela nova inscrição.
export function prepareEffect(r,book,raw,before,allowed,owner,index,rect,plate,guard) {
  const {width:W,height:H,data}=raw;
  const src=new Uint8ClampedArray(before.buffer,before.byteOffset,before.byteLength);
  const {area,ink=[],parts,mode='replace'}=r.effect;
  const inline=mode==='inline';
  valid(inline || mode==='replace','effect.mode');
  if(inline) valid(!ink.length && !r.effect.patches && book.inArt!=='replace' &&
    typeof r.effect.reason==='string' && r.effect.reason.trim(),'inline.reason');
  const [x,y,w,h]=rect(area,W,H);
  valid(r.role==='effect' && !r.keep && Array.isArray(ink) && (inline || ink.length),'Faltam traços da fonte');
  const protectedAreas=(r.effect.protect??[]).map(b=>rect(b,W,H));
  const erased=new Set(), tones=[];
  for(const group of ink) {
    const selected=select(group,area,src,W,H,guard);
    const rgb=color(group.fill??(group.inverse?'#000000':'#ffffff')).slice(1).match(/../g).map(v=>parseInt(v,16));
    valid([group.fill,group.sample,group.plate].filter(v=>v!==undefined).length<=1,'Amostra inválida');
    if(group.sample) valid(Array.isArray(group.sample) && group.sample.length===2 &&
       group.sample.every(Number.isInteger),'Amostra inválida');
    if(group.plate) valid(plate && plate.width===W && plate.height===H,'Falta fundo de mesmas dimensões');
    for(const k of selected) {
      let a=k%W,b=Math.floor(k/W);
      if(group.sample) {a+=group.sample[0];b+=group.sample[1];}
      valid(a>=0 && a<W && b>=0 && b<H,'Amostra fora da página');
      const source=group.plate?plate.data:src;
      for(let c=0;c<3;c++) data[k*4+c]=group.sample||group.plate ? source[(b*W+a)*4+c] : rgb[c];
      erased.add(k);
    }
  }
  for(const patch of r.effect.patches??[]) {
    const [l,t,width,height]=rect(patch.box,W,H);
    const tile=patch.tile && rect(patch.tile,W,H);
    const aligned=tile && patch.align && texture(src,W,patch.box,tile,erased);
    if(aligned) tones.push(aligned);
    const rgb=color(patch.fill??'#ffffff').slice(1).match(/../g).map(v=>parseInt(v,16));
    for(const k of erased) {
      const a=k%W-l,b=Math.floor(k/W)-t;
      if(a<0 || b<0 || a>=width || b>=height) continue;
      const offset=aligned ? aligned.offset(a,b) : tile && ((tile[1]+b%tile[3])*W+tile[0]+a%tile[2])*4;
      for(let c=0;c<3;c++) data[k*4+c]=tile ? src[offset+c] : rgb[c];
    }
  }
  const layer=createCanvas(W,H);
  const speaker=book.typography?.speakers?.[r.speaker];
  const style={...book.typography?.roles?.effect,...(speaker?.approved===true ? speaker.roles?.effect : {})};
  const {svg,styles}=lettering(parts,r.text,layer,r.font??style.font??book.fonts?.effect??book.font??'Impact',style);
  const pixels=layer.getContext('2d').getImageData(0,0,W,H).data;
  let printed=0;
  for(let k=0;k<W*H;k++) {
    const alpha=pixels[4*k+3];
    if(!alpha && !erased.has(k)) continue;
    const a=k%W,b=Math.floor(k/W);
    valid(a>=x && a<x+w && b>=y && b<y+h,'Efeito fora da área: '+a+','+b);
    valid(!guard[k] && !allowed[k] && !owner[k],'Colisão de efeitos'+' '+index+' '+a+','+b);
    if(alpha) printed++;
    valid(!protectedAreas.some(([l,t,rw,rh])=>a>=l && a<l+rw && b>=t && b<t+rh),'Colisão de efeitos');
    owner[k]=(erased.has(k)?1:0) | (alpha?2:0);
  }
  valid(printed>0,'Inscrição vazia');
  const crop=createCanvas(w,h);
  crop.getContext('2d').drawImage(layer,x,y,w,h,0,0,w,h);
  return {layer:crop,x,y,svg,report:{index,role:'effect',mode,reason:r.effect.reason,text:r.text,area,tones,lettering:styles,erased:erased.size,printed}};
}

// Preflight only. Inspect skipped components and the proposed seeds before printing.
export function proposeInk(rgba,W,H,box,{threshold=196,inverse=false,minPixels=3}={}) {
  valid(Number.isInteger(W)&&W>0&&Number.isInteger(H)&&H>0&&rgba?.length===4*W*H &&
    Array.isArray(box)&&box.length===4&&box.every(Number.isInteger),'proposeInk.box');
  const [x,y,w,h]=box;
  valid(x>=0&&y>=0&&w>=3&&h>=3&&x+w<=W&&y+h<=H&&typeof inverse==='boolean'&&
    Number.isInteger(minPixels)&&minPixels>0&&Number.isInteger(threshold)&&threshold>0&&threshold<255,'proposeInk.options');
  const field=new Uint8Array(w*h),queue=new Int32Array(w*h),seeds=[];
  for(let i=0;i<field.length;i++) {
    const k=4*((y+Math.floor(i/w))*W+x+i%w);
    const l=rgba[k]*3+rgba[k+1]*6+rgba[k+2];
    field[i]=inverse?l>=threshold*10:l<=threshold*10;
  }
  let limit=0,edge=0;
  for(let i=0;i<field.length;i++) {
    if(!field[i]) continue;
    queue[0]=i;field[i]=0;
    let border=false,n=1;
    for(let j=0;j<n;j++) {
      const k=queue[j],a=k%w;
      if(!a||a===w-1||k<w||k>=w*(h-1)) border=true;
      for(const t of [a?k-1:-1,a<w-1?k+1:-1,k-w,k+w])
        if(field[t]) {field[t]=0;queue[n++]=t;}
    }
    if(border) {edge+=n;continue;}
    if(n<minPixels) continue;
    seeds.push([x+i%w,y+Math.floor(i/w)]);
    limit+=n;
  }
  return {edge,review:true,group:limit?{seeds,limit,inverse,threshold,grow:1}:null};
}
