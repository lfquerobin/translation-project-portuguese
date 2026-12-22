// Efeitos usam a tinta de origem e uma camada transparente separada.
import { texture } from './art.mjs';
import {createRequire} from 'node:module';
const {createCanvas, Path2D, GlobalFonts}=createRequire(import.meta.url)('@napi-rs/canvas');

function valid(condition, message) {
  if (!condition) throw Error(message);
}

function color(value) {
  valid(typeof value==='string' && /^#[0-9a-f]{6}$/i.test(value),'Cor inválida');
  return value;
}

// Cada ponto seleciona um traço conectado. Pare se ele alcançar o desenho.
function select(group, area, src, W, H, guard) {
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

function lettering(parts, text, layer, family) {
  valid(Array.isArray(parts) && parts.length && parts.map(p=>p.text).join('')===text,'Texto do efeito divergente');
  const ctx=layer.getContext('2d'), svg=[], styles=[];
  ctx.lineJoin='round';ctx.lineCap='round';
  for(const part of parts) {
    const {outline=4,angle=0,fill='#000000',edge='#ffffff',font=family,stroke=0}=part;
    valid(typeof part.text==='string' && part.text.trim() &&
          [outline,angle,stroke].every(Number.isFinite) && outline>=0 && outline<=80 &&
          stroke>=0 && stroke<=100 && Math.abs(angle)<=360,'Estilo de efeito inválido');
    ctx.save();
    let draw, node, transform='', halo=outline;
    if(part.path!==undefined) {
      valid(angle===0,'Caminho vetorial inválido');
      checkPath(part.path,layer.width,layer.height);
      styles.push({text:part.text,fit:'path',stroke,outline});
      const shape=new Path2D(part.path);
      node='<path d="'+part.path+'"';
      draw=s=>s ? ctx.stroke(shape) : ctx.fill(shape,'evenodd');
    } else {
      valid(typeof font==='string' && !/["\\<> &]/.test(font.replaceAll(' ','')) &&
        GlobalFonts.families.some(f=>f.family===font),'Fonte de efeito inválida');
      valid(Array.isArray(part.frame) && part.frame.length===4 && part.frame.every(Number.isInteger) &&
        part.frame[2]>0 && part.frame[3]>0 && stroke===0,'Quadro de efeito inválido');
      const [x,y,w,h]=part.frame;
      const {weight=900,italic=false,fit='contain'}=part;
      valid(['contain','stretch'].includes(fit) && typeof italic==='boolean' &&
        Number.isInteger(weight) && weight>=100 && weight<=900 && weight%100===0,
        'Estilo de efeito inválido');
      ctx.font=(italic?'italic ':'')+weight+' 100px "'+font+'"';
      const m=ctx.measureText(part.text);
      const iw=m.actualBoundingBoxLeft+m.actualBoundingBoxRight;
      const ih=m.actualBoundingBoxAscent+m.actualBoundingBoxDescent;
      valid(iw>0 && ih>0 && Number.isFinite(iw+ih),'Glifo ausente');
      let sx=w/iw, sy=h/ih;
      if(fit==='contain') {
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
    const escaped=part.text.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
    const end=part.path===undefined ? '>'+escaped+'</text>' : '/>';
    svg.push('<g transform="'+(transform||'translate(0 0)')+'" stroke-linejoin="round" stroke-linecap="round" fill-rule="evenodd"><title>'+escaped+'</title>');
    function render(c,width) {
      ctx.strokeStyle=ctx.fillStyle=color(c);
      if(width) ctx.lineWidth=width;
      draw(width>0);
      svg.push(node+' fill="'+(width?'none':c)+'" stroke="'+(width?c:'none')+'" stroke-width="'+width+'"'+end);
    }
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
  const {area,ink,parts}=r.effect;
  const [x,y,w,h]=rect(area,W,H);
  valid(r.role==='effect' && !r.keep && Array.isArray(ink) && ink.length,'Faltam traços da fonte');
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
  const {svg,styles}=lettering(parts,r.text,layer,book.fonts?.effect??book.font??'Impact');
  const pixels=layer.getContext('2d').getImageData(0,0,W,H).data;
  let printed=0;
  for(let k=0;k<W*H;k++) {
    const alpha=pixels[4*k+3];
    if(!alpha && !erased.has(k)) continue;
    const a=k%W,b=Math.floor(k/W);
    valid(a>=x && a<x+w && b>=y && b<y+h,'Efeito fora da área: '+a+','+b);
    valid(!guard[k] && !allowed[k] && !owner[k],'Colisão de efeitos');
    if(alpha) printed++;
    valid(!protectedAreas.some(([l,t,rw,rh])=>a>=l && a<l+rw && b>=t && b<t+rh),'Colisão de efeitos');
    owner[k]=(erased.has(k)?1:0) | (alpha?2:0);
  }
  valid(printed>0,'Inscrição vazia');
  const crop=createCanvas(w,h);
  crop.getContext('2d').drawImage(layer,x,y,w,h,0,0,w,h);
  return {layer:crop,x,y,svg,report:{index,role:'effect',text:r.text,area,tones,lettering:styles,erased:erased.size,printed}};
}

