import { createRequire } from 'node:module';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { join, resolve, dirname } from 'node:path';

const require = createRequire(import.meta.url);
const { createCanvas, loadImage, GlobalFonts } = require('@napi-rs/canvas');
const profiles = {
  manga: [true, true, .07], comic: [true, false, .06],
  novel: [false, false, .06], info: [false, false, .04], facsimile: [false, false, .03]
};
const roles = {
  dialogue: [1, 600], thought: [1, 400], shout: [1.35, 900],
  whisper: [.83, 400], narration: [.95, 400], effect: [1.2, 900], hesitation: [.94, 400]
};
function check(ok, msg) { if (!ok) throw Error(msg); }
function esc(s) {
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
function detect(p,W,H) {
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

function paint(p,W,H,mask,r) {
  const [x,y,w,h]=rect(mask,W,H);
  if (r.repair) check(x>0 && y>0 && x+w<W && y+h<H, 'O reparo precisa de borda');
  for (let j=y;j<y+h;j++) for (let i=x;i<x+w;i++) {
    const k=j*W+i;
    if (!r.repair && !r.inverse && light(p,k)>250) continue;
    for (let c=0;c<3;c++) {
      const v=(a,b)=>p[4*(b*W+a)+c];
      const u=(i-x+1)/(w+1), f=(j-y+1)/(h+1);
      p[4*k+c]=r.repair ? ((1-u)*v(x-1,j)+u*v(x+w,j)+(1-f)*v(i,y-1)+f*v(i,y+h))/2
                        : r.inverse ? 0 : 255;
    }
  }
}

// Determina o espaço livre em toda a altura da linha.
function span(p,W,r,top,bottom,margin) {
  const [x,,w]=r.box, center=Math.floor(x+w/2);
  let a=x,b=x+w;
  if (!r.repair && r.contour!==false) {
    for (let y=Math.floor(top);y<Math.ceil(bottom);y++) {
      const free=i=>r.inverse ? light(p,y*W+i)<65 : light(p,y*W+i)>205;
      let l=center, h=center;
      while(l>=a && free(l)) l--;
      while(h<b && free(h)) h++;
      a=Math.max(a,l+1); b=Math.min(b,h);
    }
  }
  return [a+margin,b-margin];
}

function fit(ctx,p,W,r,book) {
  const [x,y,w,h]=r.box;
  const [oval,caps,pad]=profiles[book.profile];
  const role=r.role??'dialogue';
  check(Object.hasOwn(roles,role), 'Papel desconhecido');
  const [scale,weight]=roles[role];
  const families=GlobalFonts.families.map(f=>f.family);
  const preferred = role==='shout'||role==='effect' ? ['Bangers','Impact'] :
    role==='narration'||!oval ? ['Signika','Noto Sans','Arial'] : ['Anime Ace 2.0 BB','Comic Sans MS','Comic Neue'];
  const family=r.font??book.fonts?.[role]??book.font??
    [...preferred,'DejaVu Sans','Arial',...families].find(f=>families.includes(f));
  check(families.includes(family) && !/["\\]/.test(family), 'Fonte indisponível: '+family);
  const italic=role==='thought'||role==='effect';
  check(r.text.length<=2000 && (r.padding===undefined ||
        (Number.isFinite(r.padding) && r.padding>=0 && r.padding<.5)), 'Tamanho inválido');
  const target=(r.caps??caps) ? r.text.toUpperCase() : r.text;
  const words=target.trim().split(/ +/u);
  const angle=r.angle??0;
  check(Number.isFinite(angle) && Math.abs(angle)<=90,'Ângulo inválido');
  const rad=angle*Math.PI/180, cos=Math.cos(rad), sin=Math.sin(rad);
  const margin=Math.max(2,Math.round(Math.min(w,h)*(r.padding??pad)));
  const max=r.size??Math.round((book.size??W*.018)*scale), min=r.min??book.min??12;
  check(Number.isInteger(max)&&max<=512 && Number.isInteger(min)&&min>=6 && min<=max &&
        words.length<=150 && Number.isFinite(margin), 'Tamanho inválido');
  let chosen;
  for(let size=max;size>=min;size--) {
    ctx.font=(italic?'italic ':'')+weight+' '+size+'px "'+family+'"';
    const step=Math.ceil(Math.max(size*(role==='hesitation'?1.34:1.17),
      ...words.map(word=>{
        const m=ctx.measureText(word);
        return m.actualBoundingBoxAscent+m.actualBoundingBoxDescent+1;
      })));
    const cache=new Map();
    function metrics(s) {
      if (!cache.has(s)) {
        const m=ctx.measureText(s);
        cache.set(s,{width:Math.max(m.width,m.actualBoundingBoxLeft+m.actualBoundingBoxRight),
          asc:m.actualBoundingBoxAscent,desc:m.actualBoundingBoxDescent,
          dx:(m.actualBoundingBoxLeft-m.actualBoundingBoxRight)/2});
      }
      return cache.get(s);
    }
    let best;
    for (let n=1;n<=Math.min(words.length,Math.floor((h-2*margin)/step));n++) {
      if (best && n>best.lines.length+1) break;
      let states=new Map([[0,{score:0,lines:[]}]]);
      for(let j=0;j<n && states.size;j++) {
        const mid=y+h/2+(j-(n-1)/2)*step;
        const [l,u]=span(p,W,r,mid-step/2,mid+step/2,margin);
        const limit=u-l, next=new Map();
        const ideal=limit*((r.oval??oval) ? 1-.26*((2*j+1-n)/n)**2 : 1);
        for(const [start,state] of states) {
          for(let end=start+1;end<=words.length-(n-j-1);end++) {
            const str=words.slice(start,end).join(' '), m=metrics(str);
            if(m.width>limit && !(angle && n===1 && end===words.length)) {
              if(angle && n===1) continue;
              break;
            }
            if(m.asc+m.desc>step || (j===n-1 && end!==words.length)) continue;
            const cx=angle && n===1 ? x+w/2 : (l+u)/2;
            let score=state.score+.13+(angle && n===1 ? 0 : ((ideal-m.width)/limit)**2);
            if(end<words.length && /^(de|da|do|o|a|um|uma|pra|que|e|em|com|por)$/iu.test(words[end-1])) score+=.45;
            if(end===start+1 && n>1 && str.length<=3 && !/[!?…]/.test(str)) score+=.4;
            if(/[.!?…]$/.test(str)) score-=.07;
            if(next.has(end) && next.get(end).score<=score) continue;
            const line={str,x:cx+m.dx,y:mid+(m.asc-m.desc)/2,
              bounds:[cx-m.width/2,mid-step/2,m.width,step]};
            next.set(end,{score,lines:[...state.lines,line]});
          }
        }
        states=next;
      }
      const plan=states.get(words.length);
      if(plan && angle) {
        for (const line of plan.lines) {
          const [a,b,c,d]=line.bounds;
          const rotate=(X,Y)=>[x+w/2+(X-x-w/2)*cos-(Y-y-h/2)*sin,
                               y+h/2+(X-x-w/2)*sin+(Y-y-h/2)*cos];
          const [cx,cy]=rotate(a+c/2,b+d/2);
          const rw=c*cos+d*Math.abs(sin), rh=d*cos+c*Math.abs(sin);
          if(cx-rw/2<x+margin || cx+rw/2>x+w-margin ||
             cy-rh/2<y+margin || cy+rh/2>y+h-margin) {plan.score=Infinity;break;}
          const [lo,hi]=span(p,W,r,cy-rh/2,cy+rh/2,margin);
          if(cx-rw/2<lo || cx+rw/2>hi) {plan.score=Infinity;break;}
          line.bounds=[cx-rw/2,cy-rh/2,rw,rh];
        }
      }
      if(plan && Number.isFinite(plan.score) && (!best||plan.score<best.score)) best=plan;
    }
    if(best) {
      const score=best.score+5*(max-size)/max;
      if(!chosen || score<chosen.score) chosen={family,weight,italic,size,lines:best.lines,score};
    }
    if(chosen && size<chosen.size*.86) break;
  }
  if(chosen) return chosen;
  throw Error('Texto não cabe: '+r.text);
}

async function openPage(file) {
  const bytes=readFileSync(file);
  check(bytes.length<64*1024*1024 && ['89504e47','ffd8'].some(s=>bytes.subarray(0,4).toString('hex').startsWith(s)), 'Use PNG ou JPEG');
  const img=await loadImage(bytes);
  const W=img.width,H=img.height;
  check(W*H<=32000000,'Página grande demais');
  const canvas=createCanvas(W,H),ctx=canvas.getContext('2d');
  ctx.drawImage(img,0,0);
  return {canvas,ctx,W,H,raw:ctx.getImageData(0,0,W,H),bytes};
}

async function compose(page,book,base) {
  const {canvas,ctx,W,H,raw,bytes}=await openPage(resolve(base,page.image));
  const p=raw.data, used=[], masks=[], report=[], captions=[], layers=[];
  const before=new Uint32Array(p.buffer,p.byteOffset,W*H).slice();
  const allowed=new Uint8Array(W*H);
  for (const [i,r] of page.regions.entries()) {
    const text=esc(r.text);
    check(r.keep===undefined || typeof r.keep==='boolean','Região inválida');
    captions.push('<li>'+text+'</li>');
    if (r.keep) { report.push({index:i+1,keep:true,text:r.text}); continue; }
    if(r.effect) continue;
    rect(r.box,W,H);
    const [x,y,w,h]=r.box;
    for(let row=y;row<y+h;row++) allowed.fill(1,row*W+x,row*W+x+w);
    check(Array.isArray(r.masks)&&r.masks.length,'Faltam máscaras');
    for (const m of r.masks) {
      rect(m,W,H);
      check(!masks.some(k=>k.i!==i && overlaps(m,k.m)), 'Máscaras sobrepostas');
      masks.push({i,m}); paint(p,W,H,m,r);
      const [left,top,width,height]=m;
      for(let row=top;row<top+height;row++) allowed.fill(1,row*W+left,row*W+left+width);
    }
  }
  const effects=[], owner=new Uint8Array(W*H);
  if(page.regions.some(r=>r.effect)) {
    const {prepareEffect}=await import('./effects.mjs');
    const plate=page.plate ? (await openPage(resolve(base,page.plate))).raw : null;
    for(const [i,r] of page.regions.entries()) {
      if(!r.effect) continue;
      const effect=prepareEffect(r,book,raw,before,allowed,owner,i+1,rect,plate);
      effects.push(effect);
      report.push(effect.report);
    }
  }
  ctx.putImageData(raw,0,0);
  const clean=canvas.toBuffer('image/png').toString('base64');
  for(const [i,r] of page.regions.entries()) {
    if(r.keep || r.effect) continue;
    const {family,weight,italic,size,lines}=fit(ctx,p,W,r,book);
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
    report.push({index:i+1,family,size,angle,role:r.role??'dialogue',lines});
  }
  for(const effect of effects) {
    ctx.drawImage(effect.layer,effect.x,effect.y);
    layers.push(effect.svg);
  }
  const svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+W+' '+H+'"><image width="'+W+
    '" height="'+H+'" href="data:image/png;base64,'+clean+'"/>'+layers.join('\n')+'</svg>';
  const original='data:image/'+(bytes[0]===255?'jpeg':'png')+';base64,'+bytes.toString('base64');
  const rendered=ctx.getImageData(0,0,W,H).data;
  const after=new Uint32Array(rendered.buffer,rendered.byteOffset,W*H);
  let changed=0;
  for(let k=0;k<before.length;k++) {
    if(before[k]===after[k]) continue;
    check(allowed[k] || owner[k], 'Fora da página');
    changed++;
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
  return {png:canvas.toBuffer('image/png'),mask,svg,changed,report,original,captions:captions.join('')};
}

async function main([mode,file,out]) {
  check(['detect','build'].includes(mode) && file && out, 'Uso: node manga.mjs detect IMAGEM NOVO.json | build LIVRO.json PASTA_NOVA');
  if(mode==='detect') {
    const {W,H,raw}=await openPage(file);
    writeFileSync(out,JSON.stringify(detect(raw.data,W,H),null,2),{flag:'wx'});
    return;
  }
  const book=JSON.parse(readFileSync(file,'utf8').replace(/^\uFEFF/,''));
  book.profile??='manga';
  check(Object.hasOwn(profiles,book.profile) && Array.isArray(book.pages) && book.pages.length,'Ficha inválida');
  const title=esc(book.title);
  const Zip=require('jszip'), zip=new Zip();
  const start='<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">'+
    '<title>'+title+'</title><style>body{background:#17181b;color:#eee;font:18px/1.5 system-ui;max-width:1650px;margin:auto;padding:2vw}'+
    'img{width:100%;display:block}section{display:grid;grid-template-columns:1fr 1fr;gap:1vw}ol{columns:2}article{max-width:850px;margin:auto}'+
    '@media(max-width:700px){section{display:block}ol{columns:1}}</style><h1>'+title+'</h1>';
  let proof=start,original=start;
  const audit=[];
  mkdirSync(out);
  function save(name,data){ writeFileSync(join(out,name),data,{flag:'wx'}); }
  for(const [i,page] of book.pages.entries()) {
    const id=String(i+1).padStart(4,'0');
    let result;
    try { result=await compose(page,book,dirname(resolve(file))); }
    catch(e){ throw Error(id+' — '+e.message); }
    const {png,svg,report,captions}=result;
    const src='<img alt="'+id+'" src="'+result.original+'">';
    const label='<h2>'+id+'</h2>', list='<ol>'+captions+'</ol>';
    original+='<article>'+label+src+list+'</article>';
    proof+=label+'<section>'+src+'<img alt="'+id+'" src="'+id+'.png"></section>'+list;
    audit.push({id,changedPixels:result.changed,outsideRegions:0,report});
    if(result.mask) save(id+'.effects.png',result.mask);
    save(id+'.png',png); save(id+'.svg',svg);
    zip.file(id+'.png',png);
  }
  save('layout.json',JSON.stringify(audit,null,2));
  save('original.html',original);
  save('compare.html',proof);
  save('localized.cbz',await zip.generateAsync({type:'nodebuffer'}));
}

main(process.argv.slice(2)).catch(e=>{console.error(e.message);process.exitCode=1;});
