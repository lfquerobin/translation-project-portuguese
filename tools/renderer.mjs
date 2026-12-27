import {fontAt} from './typography.mjs';
import {fit} from './optimizer.mjs';
import {restore} from './restoration.mjs';
import { background,frames,isolate,repairField } from './art.mjs';
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

const require = createRequire(import.meta.url);
const { createCanvas, loadImage } = require('@napi-rs/canvas');
export function check(ok, msg) { if (!ok) throw Error(msg); }
export function esc(s) {
  check(typeof s === 'string' && s.trim() && !/[\x00-\x1f]/.test(s), 'Texto inválido');
  return s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
}
function rect(b, W, H) {
  check(Array.isArray(b) && b.length === 4 && b.every(Number.isInteger), 'Retângulo inválido');
  const [x,y,w,h] = b;
  check(x>=0 && y>=0 && w>0 && h>0 && x+w<=W && y+h<=H, 'Fora da página');
  return b;
}
const overlaps = ([x,y,w,h],[a,b,c,d]) => x<a+c && a<x+w && y<b+d && b<y+h;
const light = (p,i) => (p[4*i]*3+p[4*i+1]*6+p[4*i+2])/10;

// Localiza áreas claras e estima os limites da tinta em cada uma.
export function detect(p,W,H) {
  const seen = new Uint8Array(W*H), queue = new Int32Array(W*H), result = [];
  for (let i=0;i<W*H;i++) {
    if (seen[i] || light(p,i)<226) continue;
    let l=W,r=0,t=H,b=0,n=1;
    seen[i]=1; queue[0]=i;
    for (let j=0;j<n;j++) {
      const k=queue[j], x=k%W, y=Math.floor(k/W);
      l=Math.min(l,x); r=Math.max(r,x); t=Math.min(t,y); b=Math.max(b,y);
      for (const m of [x?k-1:-1,x<W-1?k+1:-1,k-W,k+W]) {
        if (m>=0 && m<W*H && !seen[m] && light(p,m)>=226) {
          seen[m]=1; queue[n++]=m;
        }
      }
    }
    if (r-l<36 || b-t<36 || n<.45*(r-l)*(b-t) || (n>W*H*.16 && (l===0||r===W-1||t===0||b===H-1))) continue;
    const left=new Int32Array(b-t+1).fill(W), right=new Int32Array(b-t+1);
    for (let j=0;j<n;j++) {
      const x=queue[j]%W, y=Math.floor(queue[j]/W)-t;
      left[y]=Math.min(left[y],x); right[y]=Math.max(right[y],x);
    }
    let x0=W,x1=0,y0=H,y1=0,count=0;
    for (let y=t+5;y<b-4;y++) for(let x=left[y-t]+5;x<right[y-t]-4;x++) {
      if (light(p,y*W+x)<130) {
        x0=Math.min(x0,x); x1=Math.max(x1,x); y0=Math.min(y0,y); y1=Math.max(y1,y); count++;
      }
    }
    if (count>60 && x1>x0 && y1>y0 && (x1-x0<.78*(r-l) || y1-y0<.78*(b-t)))
      result.push({box:[l,t,r-l+1,b-t+1],masks:[[x0-2,y0-2,x1-x0+5,y1-y0+5]]});
  }
  return result;
}

function paint(p,W,H,mask,r,selected,guard) {
  const [x,y,w,h]=rect(mask,W,H);
  if(r.restoration) return restore(p,W,H,mask,r.restoration,guard,selected);
  const fill=selected && background(p,W,selected,r.inverse,mask,guard);
  if (r.repair) check(x>0 && y>0 && x+w<W && y+h<H, 'O reparo precisa de borda');
  const repair=r.repair && repairField(p,W,mask,guard);
  for (let j=y;j<y+h;j++) for (let i=x;i<x+w;i++) {
    const k=j*W+i;
    if (guard[k] || selected && !selected.has(k)) continue;
    if (!selected && !r.repair && !r.inverse && light(p,k)>250) continue;
    for (let c=0;c<3;c++) {
      p[4*k+c]=repair ? repair(i,j,c) : fill ? fill[c] : r.inverse ? 0 : 255;
    }
  }
}

export async function openPage(file) {
  const bytes=readFileSync(file);
  check(bytes.length<64*1024*1024 && ['89504e47','ffd8'].some(s=>bytes.subarray(0,4).toString('hex').startsWith(s)), 'Use PNG ou JPEG');
  const img=await loadImage(bytes);
  const W=img.width,H=img.height;
  check(W*H<=32000000,'Página grande demais');
  const canvas=createCanvas(W,H),ctx=canvas.getContext('2d');
  ctx.drawImage(img,0,0);
  return {canvas,ctx,W,H,raw:ctx.getImageData(0,0,W,H),bytes};
}

export async function compose(page,book,base) {
  const {canvas,ctx,W,H,raw,bytes}=await openPage(resolve(base,page.image));
  const p=raw.data, used=[], masks=[], report=[], captions=[], layers=[];
  const before=new Uint32Array(p.buffer,p.byteOffset,W*H).slice();
  const allowed=new Uint8Array(W*H);
  const guard=book.delivery || book.smart || page.protect ? frames(p,W,H,page.protect,rect) : new Uint8Array(W*H);
  const checks=[];
  const direct=book.inArt && book.delivery?.mode!=='original';
  check([undefined,false,true,'replace'].includes(book.inArt),'inArt');
  const punctuation=r=>r.unchanged===true && typeof r.source==='string' &&
    /^[!?…！？‼。．.]+$/u.test(r.source) && r.text===r.source && !r.keep && !r.effect;
  for(const [i,r] of page.regions.entries()) {
    if(r.unchanged!==undefined) check(punctuation(r),'unchanged '+(i+1));
    if(direct) check(!r.keep,'inArt '+(i+1)+' '+r.text);
  }
  const scan=async stage=>{
    if(!book.read) return;
    for(const [i,r] of page.regions.entries()) {
      if(r.keep || r.unchanged || r.ocr===false) continue;
      const box=rect(r.ocrBox??r.effect?.area??r.box,W,H);
      const audit=checks[i]??={};
      if(!r.effect && !r.ocrBox) {
        const [x,y,w,h]=box;
        const clip=createCanvas(w,h),brush=clip.getContext('2d');
        brush.fillStyle=r.inverse?'black':'white';
        brush.fillRect(0,0,w,h);
        for(const m of r.masks) {
          const [a,b,u,v]=rect(m,W,H);
          brush.drawImage(canvas,a,b,u,v,a-x,b-y,u,v);
        }
        if(r.inverse) {
          const data=brush.getImageData(0,0,w,h);
          for(let k=0;k<data.data.length;k++) if(k%4!==3) data.data[k]=255-data.data[k];
          brush.putImageData(data,0,0);
        }
        audit[stage]=await book.read(clip,[0,0,w,h]);
      } else audit[stage]=await book.read(canvas,box);
    }
  };
  await scan('source');
  for (const [i,r] of page.regions.entries()) {
    const text=esc(r.text);
    check(r.keep===undefined || typeof r.keep==='boolean','Região inválida');
    captions.push('<li>'+text+'</li>');
    if (r.unchanged) { report.push({index:i+1,unchanged:true,text:r.text}); continue; }
    if (r.keep) { report.push({index:i+1,keep:true,text:r.text}); continue; }
    if(r.effect) continue;
    rect(r.box,W,H);
    const [x,y,w,h]=r.box;
    for(let row=y;row<y+h;row++) allowed.fill(1,row*W+x,row*W+x+w);
    check(Array.isArray(r.masks)&&r.masks.length,'Faltam máscaras');
    const union=new Set();
    if(r.isolate??book.smart) for(const box of r.masks) {
      const [l,t,u,v]=rect(box,W,H);
      for(let b=t;b<t+v;b++) for(let a=l;a<l+u;a++) union.add(b*W+a);
    }
    for (const m of r.masks) {
      rect(m,W,H);
      check(!masks.some(k=>k.i!==i && overlaps(m,k.m)), 'Máscaras sobrepostas');
      masks.push({i,m});
      const mask=(r.isolate??book.smart) && !r.repair ? isolate(p,W,H,m,r.inverse,guard,union) : null;
      const info=checks[i]??={};
      info.protected=(info.protected??0)+(mask?.kept??0);
      info.selected=(info.selected??0)+(mask?.selected.size??m[2]*m[3]);
      const repaired=paint(p,W,H,m,r,mask?.selected,guard);
      if(repaired) (info.restorations??=[]).push(repaired);
      const [left,top,width,height]=m;
      for(let row=top;row<top+height;row++) allowed.fill(1,row*W+left,row*W+left+width);
    }
  }
  const effects=[], owner=new Uint8Array(W*H);
  const reserved=direct ? new Uint8Array(W*H) : allowed;
  if(direct) for(const {m:[x,y,w,h]} of masks)
    for(let row=y;row<y+h;row++) reserved.fill(1,row*W+x,row*W+x+w);
  if(page.regions.some(r=>r.effect)) {
    const {prepareEffect}=await import('./effects.mjs');
    const plate=page.plate ? (await openPage(resolve(base,page.plate))).raw : null;
    for(const [i,r] of page.regions.entries()) {
      if(!r.effect) continue;
      const effect=prepareEffect(r,book,raw,before,reserved,owner,i+1,rect,plate,guard);
      effects.push(effect);
      report.push(effect.report);
    }
  }
  ctx.putImageData(raw,0,0);
  await scan('clean');
  for(const [i,r] of page.regions.entries()) if(!r.keep && !r.unchanged && !r.effect) {
    const info=checks[i];
    const current=new Uint32Array(p.buffer,p.byteOffset,W*H);
    let residual=0, changed=0;
    for(const [x,y,w,h] of r.masks) for(let b=y;b<y+h;b++) for(let a=x;a<x+w;a++) {
      const k=b*W+a;
      if((r.inverse?light(p,k)>128:light(p,k)<128)) residual++;
      if(before[k]!==current[k]) changed++;
    }
    Object.assign(info,{residual,changed,review:!!(residual || info.clean?.japanese || !changed || info.restorations?.some(a=>a.review || a.unmatched))});
  }
  const clean=canvas.toBuffer('image/png').toString('base64');
  for(const [i,r] of page.regions.entries()) {
    if(r.keep || r.unchanged || r.effect) continue;
    const {max,family,weight,italic,size,lines,optimization}=fit(ctx,p,W,r,book);
    ctx.fillStyle=r.inverse?'#ffffff':'#000000';
    const [a,b,w,h]=r.box, cx=a+w/2,cy=b+h/2, angle=r.angle??0;
    ctx.save();
    ctx.translate(cx,cy); ctx.rotate(angle*Math.PI/180); ctx.translate(-cx,-cy);
    layers.push('<g transform="rotate('+angle+' '+cx+' '+cy+')" font-family="'+esc(family)+'" font-weight="'+weight+'" font-size="'+size+
      '" font-style="'+(italic?'italic':'normal')+'" fill="'+ctx.fillStyle+'">');
    for(const line of lines) {
      check(!used.some(b=>overlaps(b,line.bounds)) &&
        !masks.some(k=>k.i!==i && overlaps(k.m,line.bounds)), 'Colisão: '+r.text);
      used.push(line.bounds);
      ctx.fillText(line.str,line.x,line.y);
      layers.push('<text x="'+line.x+'" y="'+line.y+'">'+esc(line.str)+'</text>');
    }
    ctx.restore();
    layers.push('</g>');
    const density=lines.reduce((s,l)=>s+l.bounds[2]*l.bounds[3],0)/(w*h);
    const variation=book.variation??.15;
    check(variation>=0 && variation<=1,'variation');
    if(book.smart && size<max*(1-variation) && !r.exception) throw Error('variation '+r.text);
    report.push({index:i+1,family,weight,italic,optimization,size,max,density,angle,role:r.role??'dialogue',lines});
  }
  if(direct && effects.length) {
    const ink=createCanvas(W,H), pen=ink.getContext('2d');
    for(const item of report) {
      if(!item.lines) continue;
      const [x,y,w,h]=page.regions[item.index-1].box;
      pen.save();
      pen.font=fontAt(item);
      pen.translate(x+w/2,y+h/2);pen.rotate(item.angle*Math.PI/180);pen.translate(-x-w/2,-y-h/2);
      for(const l of item.lines) pen.fillText(l.str,l.x,l.y);
      pen.restore();
    }
    const pixels=pen.getImageData(0,0,W,H).data;
    for(let k=0;k<owner.length;k++) if(owner[k] && pixels[4*k+3])
      throw Error('effect.dialogue '+k%W+','+Math.floor(k/W));
  }
  for(const effect of effects) {
    ctx.drawImage(effect.layer,effect.x,effect.y);
    layers.push(effect.svg);
  }
  const svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+W+' '+H+'"><image width="'+W+
    '" height="'+H+'" href="data:image/png;base64,'+clean+'"/>'+layers.join('\n')+'</svg>';
  const original='data:image/'+(bytes[0]===255?'jpeg':'png')+';base64,'+bytes.toString('base64');
  const png=canvas.toBuffer('image/png');
  if(book.delivery) {
    const saved=await loadImage(png);
    check(saved.width===W && saved.height===H,'PNG');
    ctx.clearRect(0,0,W,H);
    ctx.drawImage(saved,0,0);
  }
  const rendered=ctx.getImageData(0,0,W,H).data;
  const after=new Uint32Array(rendered.buffer,rendered.byteOffset,W*H);
  let changed=0;
  for(let k=0;k<before.length;k++) {
    if(before[k]===after[k]) continue;
    check(!guard[k],'protected '+k%W+','+Math.floor(k/W));
    check(allowed[k] || owner[k], 'Fora da página');
    changed++;
  }
  for(const item of report) {
    item.audit=checks[item.index-1];
    if(item.role==='effect') {
      const toneReview=item.tones?.some(t=>t.review)??false;
      if(toneReview || item.audit || item.mode==='inline') {
        item.audit??={};
        item.audit.toneReview=toneReview;
        item.audit.review=!!(item.audit.review || toneReview || item.mode==='inline' || item.audit.clean?.japanese);
      }
    }
  }
  report.sort((a,b)=>a.index-b.index);
  let mask;
  if(effects.length) {
    const map=createCanvas(W,H), brush=map.getContext('2d');
    const preview=brush.createImageData(W,H);
    const colors=[null,[255,80,56,255],[0,166,204,255],[157,64,220,255]];
    for(let k=0;k<owner.length;k++) if(owner[k]) preview.data.set(colors[owner[k]],4*k);
    brush.putImageData(preview,0,0);
    mask=map.toBuffer('image/png');
  }
  const layerFiles=book.layers ? await (await import('./layers.mjs')).exportLayers({W,H,clean,page,report,effects,before,png,psd:book.delivery?.formats?.includes("psd"),detailed:book.layerDetail}) : null;
  return {layerFiles,W,H,png,mask,svg,changed,report,original,captions:captions.join('')};
}
