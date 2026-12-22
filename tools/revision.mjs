import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,dirname,join} from 'node:path';
import {isDeepStrictEqual} from 'node:util';
import {frames,texture} from './art.mjs';
import {checkBox,luma} from './segmentation.mjs';
import {restore} from './restoration.mjs';
import {select,lettering} from './effects.mjs';
import {uncertainty,structuralInk,edgeTangents,referencePatch,speedStrokes} from './structure.mjs';
import {openPage} from './renderer.mjs';

const require=createRequire(import.meta.url),Zip=require('jszip');
const json=f=>JSON.parse(readFileSync(f,'utf8').replace(/^\uFEFF/,''));
const hash=b=>createHash('sha256').update(b).digest('hex');
const signature=v=>hash(JSON.stringify(v));
const write=(f,value)=>writeFileSync(f,value,{flag:'wx'});
const check=(condition,key)=>{if(!condition) throw Error(key);};
const inside=(k,W,[x,y,w,h])=>k%W>=x&&k%W<x+w&&k>=y*W&&k<(y+h)*W;
const rgb=s=>{
  check(/^#[a-fA-F0-9]{6}$/.test(s),'color');
  return s.slice(1).match(/../g).map(x=>parseInt(x,16));
};
const idOf=i=>String(i+1).padStart(4,'0');
const view=p=>new Uint32Array(p.buffer,p.byteOffset,p.length/4);

export function freeze(file,base) {
  const sheet=json(file),layout=json(join(base,'layout.json'));
  check(sheet.pages.length===layout.length&&layout.length>0,'baseline.pages');
  const pages=sheet.pages.map((p,i)=>{
    const id=idOf(i),report=layout[i];
    check(report.id===id&&report.outsideRegions===0&&report.report.length===p.regions.length,'baseline.'+id);
    const png=hash(readFileSync(join(base,id+'.png')));
    if(report.revision)check(report.revision.sha256===png&&report.revision.outside===0,'baseline.revision');
    for(const [j,r] of p.regions.entries()) {
      const q=report.report[j];
      check(!r.keep&&!q.keep&&q.index===j+1,'baseline.keep');
      if(r.effect) {
        const locked=r.effect.mode==='inline'&&q.mode==='restored'&&report.revision&&/^[a-f0-9]{64}$/.test(q.revision?.ticket);
        check(q.text===r.text&&(locked||q.mode===(r.effect.mode??'replace')),'baseline.effect');
      }
    }
    return {id,source:hash(readFileSync(resolve(dirname(file),p.image))),png};
  });
  return {schema:1,sheet:hash(readFileSync(file)),layout:signature(layout),pages};
}

// Piecewise cubic strokes are anchored on reviewed control points. Clip to ink.
export function trace(p,W,H,mask,paths) {
  for(const {points,width,color='#000000'} of paths) {
    check(Array.isArray(points)&&points.length===4&&points.every(q=>Array.isArray(q)&&q.length===2&&
      q.every((v,i)=>Number.isFinite(v)&&v>=0&&v<(i?H:W)))&&width>0&&width<=32,'curve');
    const fill=rgb(color),steps=Math.ceil(points.slice(1).reduce((d,[x,y],i)=>
      d+Math.hypot(x-points[i][0],y-points[i][1]),0)*2);
    check(steps>0&&steps<=20000,'curve.length');
    const r=width/2+.5;
    for(let i=0;i<=steps;i++){
      const t=i/steps,u=1-t,weights=[u**3,3*u*u*t,3*u*t*t,t**3];
      const [x,y]=[0,1].map(c=>points.reduce((s,q,j)=>s+weights[j]*q[c],0));
      for(let b=Math.max(0,Math.floor(y-r));b<=Math.min(H-1,y+r);b++)
        for(let a=Math.max(0,Math.floor(x-r));a<=Math.min(W-1,x+r);a++){
          const k=b*W+a;
          if(!mask.has(k)) continue;
          const f=Math.min(1,Math.max(0,r-Math.hypot(a-x,b-y)));
          for(let c=0;c<3;c++)p[4*k+c]=Math.round(fill[c]*f+p[4*k+c]*(1-f));
        }
    }
  }
}

// Compare the boundary of the restored ink with its nearest untouched neighbours.
function seam(p,W,H,mask) {
  let sum=0,n=0;
  for(const k of mask)for(const a of [k%W?k-1:-1,k%W<W-1?k+1:-1,k-W,k+W]){
    if(a<0||a>=W*H||mask.has(a))continue;
    sum+=Math.abs(luma(p,k)-luma(p,a));n++;
  }
  check(n>0,'boundary');
  return +(sum/n).toFixed(3);
}

function paintGroup(p,src,W,H,mask,group,plate) {
  const {inverse,fill,sample}=group;
  check([fill,sample,group.plate].filter(v=>v!==undefined).length<=1,'sample');
  if(group.plate)check(plate?.length===p.length,'plate');
  if(sample)check(sample.length===2&&sample.every(Number.isInteger),'sample');
  const flat=rgb(fill??(inverse?'#000000':'#ffffff'));
  for(const k of mask) {
    const x=k%W+(sample?.[0]??0),y=Math.floor(k/W)+(sample?.[1]??0);
    check(x>=0&&x<W&&y>=0&&y<H,'sample.bounds');
    for(let c=0;c<3;c++)p[4*k+c]=group.plate?plate[4*k+c]:sample?src[4*(y*W+x)+c]:flat[c];
  }
}

// Hand-traced boundaries constrain connected ink on top of illustrated lines.
export function contourMask(W,H,points) {
  check(Array.isArray(points)&&points.length>=3&&points.length<=4096,'polygon');
  for(const q of points)check(Array.isArray(q)&&q.length===2&&q.every((v,i)=>Number.isFinite(v)&&v>=0&&v<=(i?H:W)),'point');
  const canvas=require('@napi-rs/canvas').createCanvas(W,H),ctx=canvas.getContext('2d');
  ctx.beginPath();
  for(const [x,y]of points)ctx.lineTo(x,y);
  ctx.closePath();ctx.fill();
  const a=ctx.getImageData(0,0,W,H).data,out=new Uint8Array(W*H);
  for(let k=0;k<W*H;k++)out[k]=a[4*k+3]?0:1;
  return out;
}

export function propose(src,W,H,guard,spec,plate,raster,reference) {
  const {boxes,ink,level}=spec;
  check(Array.isArray(boxes)&&boxes.length&&Number.isInteger(level)&&level>=1&&level<=6,'level');
  for(const box of boxes)checkBox(box,W,H);
  if(!ink?.length&&!raster)return {status:'held',reason:'no-safe-mask'};
  const mask=new Set(),groups=[],empty=new Uint8Array(W*H);
  for(const zone of spec.protect??[]) {
    const [x,y,w,h]=checkBox(zone,W,H);
    for(let row=y;row<y+h;row++)empty.fill(1,row*W+x,row*W+x+w);
  }
  if(raster){
    check(!ink?.length&&raster.length===4*W*H&&level>=5,'mask.input');
    for(let k=0;k<W*H;k++){
      const v=raster[k*4];
      check((v===0||v===255)&&raster[k*4+1]===v&&raster[k*4+2]===v&&raster[k*4+3]===255,'mask.binary');
      if(!v)continue;
      check(boxes.some(b=>inside(k,W,b))&&!guard[k]&&!empty[k],'mask.blocked '+k%W+','+Math.floor(k/W));
      mask.add(k);
    }
  }
  for(const group of ink??[]){
    const fence=group.polygon?contourMask(W,H,group.polygon):empty;
    if(group.polygon)for(let k=0;k<empty.length;k++)if(empty[k])fence[k]=1;
    const pixels=select(group,[0,0,W,H],src,W,H,fence);
    for(const k of pixels) {
      check(boxes.some(b=>inside(k,W,b)),'outside '+k%W+','+Math.floor(k/W));
      check(!guard[k],'protected '+k%W+','+Math.floor(k/W));
      mask.add(k);
    }
    groups.push(pixels);
  }
  check(mask.size>0,'empty');
  const choices=spec.candidates??[{method:'ink'},{method:'gradient'}];
  check(Array.isArray(choices)&&choices.length>0&&choices.length<=6,'candidates');
  const trials=[];
  let best;
  for(const [i,option] of choices.entries()) {
    try {
      const p=new Uint8ClampedArray(src),method=option.method;
      if(method==='ink') {
        ink.forEach((g,j)=>paintGroup(p,src,W,H,groups[j],g,plate));
        for(const patch of spec.patches??[]){
          const [x,y]=checkBox(patch.box,W,H);
          const tile=patch.tile&&checkBox(patch.tile,W,H);
          const aligned=tile&&patch.align&&texture(src,W,patch.box,tile,mask);
          check(!aligned?.review,'phase');
          const col=rgb(patch.fill??'#ffffff');
          for(const k of mask)if(inside(k,W,patch.box)){
            const a=k%W-x,b=Math.floor(k/W)-y;
            const offset=tile&&(aligned?aligned.offset(a,b):4*((tile[1]+b%tile[3])*W+tile[0]+a%tile[2]));
            for(let c=0;c<3;c++)p[4*k+c]=tile?src[offset+c]:col[c];
          }
        }
      } else if(method==='reference'){
        check(reference&&option.anchors,'reference');
        p.set(referencePatch(src,W,H,mask,guard,{...option.anchors,...reference}).p);
      } else if(method==='plate'){
        check(plate?.length===p.length,'plate');
        for(const k of mask)for(let c=0;c<3;c++)p[4*k+c]=plate[4*k+c];
      } else {
        for(const box of boxes) {
          const audit=restore(p,W,H,box,option,guard,mask);
          check(!audit.tone?.review&&!audit.unmatched,'continuity');
        }
      }
      if(option.speed)trace(p,W,H,mask,speedStrokes(option.speed.starts,option.speed));
      if(option.curves)trace(p,W,H,mask,option.curves);
      const score=seam(p,W,H,mask);
      let changed=0;
      const before=view(src),after=view(p);
      for(const k of mask)if(before[k]!==after[k])changed++;
      check(changed>0,'unchanged');
      check(score<=(option.maxSeam??48),'seam');
      trials.push({i,method,score,changed});
      if((spec.pick===undefined||spec.pick===i)&&(!best||score<best.score))best={i,p,score,method,changed};
    } catch(e) {trials.push({i,error:e.message});}
  }
  if(!best)return {status:'held',reason:'no-valid-candidate',trials};
  return {...best,trials,mask,status:'candidate'};
}

// Only the named effect may move. Reproduce its old raster before removing it.
export function relocate(region,spec,book,W,H,before,src,guard,restored) {
  const {parts}=region.effect;
  const labels=spec.texts??parts.map(part=>part.text);
  check(labels.join('')===region.text&&labels.length===spec.proposedFrames.length,'parts');
  const {createCanvas}=require('@napi-rs/canvas');
  const layer=createCanvas(W,H),ctx=layer.getContext('2d'),style=book.typography?.roles?.effect??{};
  const font=region.font??style.font??book.fonts?.effect??book.font??'Impact';
  const draw=list=>{
    ctx.clearRect(0,0,W,H);
    const {styles}=lettering(list,region.text,layer,font,style);
    return {styles,pixels:ctx.getImageData(0,0,W,H).data};
  };
  const old=draw(parts),revised=labels.map((text,i)=>{
    const part=parts[i]??parts[0];
    const q=spec.proposedFrames[i],frame=checkBox(q.slice(0,4),W,H);
    return {...part,text,frame,angle:q[4]??part.angle,fit:'inside',outline:q[5]??part.outline,fill:q[6]??part.fill,edge:q[7]??part.edge};
  });
  const next=draw(revised),own=new Set(),patch=new Map();
  const base=view(src),clean=view(restored);
  const proof=createCanvas(W,H),pen=proof.getContext('2d');
  const bg=pen.createImageData(W,H);bg.data.set(src);pen.putImageData(bg,0,0);
  const overlay=ctx.createImageData(W,H);overlay.data.set(old.pixels);ctx.putImageData(overlay,0,0);
  pen.drawImage(layer,0,0);
  const ref=view(pen.getImageData(0,0,W,H).data);
  for(let k=0;k<base.length;k++)if(old.pixels[k*4+3]){
    check(before[k]===ref[k],'old-lettering');
    if(before[k]!==base[k]){
      check(guard[k]===3,'old-protection');
      own.add(k);patch.set(k,clean[k]);
    }
  }
  check(own.size,'old.empty');
  bg.data.set(restored);pen.putImageData(bg,0,0);
  overlay.data.set(next.pixels);ctx.putImageData(overlay,0,0);pen.drawImage(layer,0,0);
  const rendered=view(pen.getImageData(0,0,W,H).data);
  let benefit=0;
  for(let k=0;k<base.length;k++)if(next.pixels[4*k+3]){
    check(spec.boxes.some(b=>inside(k,W,b)),'new.bounds');
    check(!guard[k]||own.has(k),'new.protected '+k%W+','+Math.floor(k/W));
    if(spec.risk)benefit+=next.pixels[4*k+3]/255*(spec.risk[k]||-(255-luma(src,k))/2);
    patch.set(k,rendered[k]);
  }
  return {patch,own,benefit,styles:next.styles,frames:revised.map(p=>p.frame)};
}

// Shift all parts as one unit. A failed option can never write to the page.
export function position(region,spec,book,W,H,before,src,guard,p,risk) {
  const offsets=spec.adaptive?[[0,0],[-3,0],[3,0],[0,-3],[0,3]]:[[0,0]];
  const trials=[];
  let best;
  for(const [i,[dx,dy]] of offsets.entries()){
    try {
      const proposedFrames=spec.proposedFrames.map(([x,y,...tail])=>[x+dx,y+dy,...tail]);
      const result=relocate(region,{...spec,proposedFrames,risk},book,W,H,before,src,guard,p);
      const score=Math.round(result.benefit);
      trials.push({i,dx,dy,score});
      if((spec.placementPick===undefined||spec.placementPick===i)&&(!best||score>best.score))best={...result,score,i};
    }catch(e){trials.push({i,error:e.message});}
  }
  check(best,'placement '+JSON.stringify(trials));
  return {...best,trials};
}

export function decide(ticket,approval,level,preview) {
  if(preview)return 'candidate';
  return approval?.ticket===ticket && typeof approval.note==='string' && approval.note.trim().length>=12 &&
    (level<5||approval.artReviewed===true)?'accepted':'held';
}

export async function run(mode,file,out,base) {
  if(mode==='freeze')return write(out,JSON.stringify(freeze(file,base),null,2));
  const cfg=json(file),dir=dirname(resolve(file)),path=name=>resolve(dir,name);
  const sheet=path(cfg.sheet),previous=path(cfg.base),lock=json(path(cfg.lock)),preview=mode==='proof';
  check(isDeepStrictEqual(lock,freeze(sheet,previous)),'baseline.changed');
  const subset=preview&&base ? new Set(base.split(',').map(Number)) : null;
  if(subset)for(const page of subset)check(Number.isInteger(page)&&page>0&&page<=lock.pages.length,'page');
  const book=json(sheet),layout=json(join(previous,'layout.json')),zip=new Zip(),report=[],seen=new Set();
  mkdirSync(out);
  const save=(name,data)=>write(join(out,name),data);
  for(const [i,page] of book.pages.entries()){
    if(subset&&!subset.has(i+1))continue;
    const id=idOf(i),items=layout[i].report;
    if(!items.some(q=>q.mode==='inline')&&!preview){
      const bytes=readFileSync(join(previous,id+'.png'));
      check(hash(bytes)===lock.pages[i].png,'input.changed');
      save(id+'.png',bytes);zip.file(id+'.png',bytes);save(id+'.audit.json','[]');
      continue;
    }
    const old=await openPage(join(previous,id+'.png')),original=await openPage(resolve(dirname(sheet),page.image));
    check(hash(old.bytes)===lock.pages[i].png&&hash(original.bytes)===lock.pages[i].source,'input.changed');
    const {W,H}=old;
    check(W===original.W&&H===original.H,'dimensions');
    const src=original.raw.data,before=view(old.raw.data).slice(),original32=view(src),after=view(old.raw.data);
    const guard=frames(src,W,H,page.protect,checkBox),allowed=new Uint8Array(W*H);
    const protect=box=>{
      const [x,y,w,h]=checkBox(box,W,H);
      for(let row=y;row<y+h;row++)guard.fill(2,row*W+x,row*W+x+w);
    };
    for(let k=0;k<before.length;k++)if(!guard[k]&&before[k]!==original32[k])guard[k]=3;
    const heat=new Uint8Array(W*H);
    for(const [j,r] of page.regions.entries()){
      if(items[j].mode==='restored')for(const b of items[j].frames??[r.effect.area])protect(b);
      for(const b of [...(r.masks??[]),...(r.effect?.protect??[])])protect(b);
      if(r.effect?.mode!=='inline')for(const part of r.effect?.parts??[])if(part.frame)protect(part.frame);
    }
    for(const zone of cfg.protect?.[i+1]??[]) {
      check(['face','hands','objects','text','panel','art'].includes(zone.kind),'protect.kind');
      protect(zone.box);
    }
    for(const [j,r] of page.regions.entries())if(r.effect?.mode==='inline') {
      for(const box of cfg.regions[(i+1)+'.'+(j+1)]?.protect??[])protect(box);
    }
    const clean=original.ctx.createImageData(W,H);clean.data.set(src);
    const clean32=view(clean.data);
    for(const [j,r] of page.regions.entries()){
      if(r.effect?.mode!=='inline'||items[j].mode!=='inline')continue;
      const key=(i+1)+'.'+(j+1),spec=cfg.regions[key];
      check(spec&&spec.note?.trim(),'missing '+key);
      seen.add(key);
      const entry={key,level:spec.level,boxes:spec.boxes,text:r.text,note:spec.note,status:'held'};
      report.push(entry);
      try {
        let plate;
        if(spec.plate) {
          const layer=await openPage(path(spec.plate));
          check(layer.W===W&&layer.H===H,'plate.size');plate=layer.raw.data;
        }
        let raster,reference;
        if(spec.mask){
          const m=await openPage(path(spec.mask));
          check(m.W===W&&m.H===H,'mask.size');raster=m.raw.data;
        }
        if(spec.reference){
          const ref=await openPage(path(spec.reference));
          reference={data:ref.raw.data,width:ref.W,height:ref.H};
        }
        const local=guard.slice();
        if(spec.repairPanel){
          check(raster&&spec.level===6&&spec.plate,'panel.review');
          const crossings=(spec.panelCrossings??[]).map(b=>checkBox(b,W,H));
          for(let k=0;k<local.length;k++)if(local[k]===1&&(raster[k*4]||crossings.some(b=>inside(k,W,b)))&&!allowed[k]&&before[k]===original32[k])local[k]=0;
        }
        const protectedPixels=local.slice();
        if(spec.proposedFrames){
          const [x,y,w,h]=checkBox(r.effect.area,W,H);
          for(let b=y;b<y+h;b++)for(let a=x;a<x+w;a++)
            if(protectedPixels[b*W+a]===3)protectedPixels[b*W+a]=0;
        }
        const result=propose(src,W,H,protectedPixels,spec,plate,raster,reference);
        entry.trials=result.trials;
        if(result.status==='held'){entry.reason=result.reason;continue;}
        const {mask,p,method,score,changed}=result,pixels=view(p);
        const risk=uncertainty(src,W,H,mask,protectedPixels);
        const {isolated,crossing}=structuralInk(src,W,H,mask,protectedPixels);
        let high=0;
        for(const k of mask){
          if(risk[k]>=180)high++;
          heat[k]=Math.max(heat[k],risk[k]);
        }
        entry.structure={isolated:isolated.size,crossing:crossing.size,high};
        if(raster)entry.structure.ends=edgeTangents(src,W,H,mask,protectedPixels).length;
        const moved=spec.proposedFrames ? position(r,spec,book,W,H,before,src,local,p,risk) : null;
        if(moved)entry.placement={selected:moved.i,trials:moved.trials};
        for(const k of mask)check(!local[k]||moved?.own.has(k),'protected.letter');
        const ticket=signature([moved?[...moved.patch]:null,lock.sheet,lock.pages[i],key,spec,cfg.protect?.[i+1],hash(p),signature([...mask])]);
        const status=decide(ticket,cfg.approvals?.[key],spec.level,preview);
        Object.assign(entry,{ticket,method,score,selected:mask.size,changed,status});
        if(status==='held'){entry.reason='review';continue;}
        if(!preview)entry.resolution=cfg.approvals[key].note;
        for(const k of mask)check((!local[k]||moved?.own.has(k))&&!allowed[k]&&src[4*k+3]===p[4*k+3],'overlap');
        if(moved)for(const [k] of moved.patch)check(!allowed[k],'lettering.overlap');
        for(const k of mask){after[k]=clean32[k]=pixels[k];allowed[k]=guard[k]=1;}
        if(moved) {
          entry.frames=moved.frames;
          for(const [k,v] of moved.patch){
            after[k]=v;allowed[k]=moved.own.has(k)?2:1;guard[k]=1;
          }
        }
        if(!preview) {
          const item=layout[i].report[j];
          if(moved){item.lettering=moved.styles;item.frames=moved.frames;}
          item.mode='restored';item.erased=mask.size;item.revision={ticket,method,score,review:cfg.approvals[key].note};
          delete item.reason;
          if(item.audit){item.audit.review=!!(item.audit.clean?.japanese||item.audit.toneReview||item.audit.residual);}
        }
      }catch(e){entry.status='held';entry.reason=e.message;}
    }
    let changed=0;
    for(let k=0;k<before.length;k++)if(before[k]!==after[k]){
      check(guard[k]===1&&(allowed[k]===2||allowed[k]===1&&before[k]===original32[k]),'regression');changed++;
    }
    old.ctx.putImageData(old.raw,0,0);
    const png=changed?old.canvas.toBuffer('image/png'):old.bytes;
    if(preview){
      const proof=old.ctx.createImageData(W,H);
      for(let k=0;k<allowed.length;k++)if(allowed[k])proof.data.set([255,60,35,180],4*k);
      const overlay=require('@napi-rs/canvas').createCanvas(W,H);
      overlay.getContext('2d').putImageData(proof,0,0);
      save(id+'.mask.png',overlay.toBuffer('image/png'));
      proof.data.fill(0);
      for(let k=0;k<heat.length;k++)if(heat[k])proof.data.set([255,255-heat[k],0,210],4*k);
      overlay.getContext('2d').putImageData(proof,0,0);
      save(id+'.risk.png',overlay.toBuffer('image/png'));
      original.ctx.putImageData(clean,0,0);
      save(id+'.clean.png',original.canvas.toBuffer('image/png'));
    }else zip.file(id+'.png',png);
    save(id+'.png',png);
    save(id+'.audit.json',JSON.stringify(report.filter(r=>r.key.startsWith((i+1)+'.'))));
    if(changed){
      const saved=await openPage(join(out,id+'.png')),decoded=view(saved.raw.data);
      check(saved.W===W&&saved.H===H&&decoded.every((v,k)=>v===after[k]),'saved.pixels');
    }
    layout[i].revision={changed,outside:0,sha256:hash(png),mask:hash(allowed)};
    let total=0;
    for(let k=0;k<after.length;k++)if(after[k]!==original32[k])total++;
    layout[i].changedPixels=total;
  }
  check(subset||Object.keys(cfg.regions).every(k=>seen.has(k)),'unknown.region');
  save('review.json',JSON.stringify(report,null,2));
  if(!preview){
    save('layout.json',JSON.stringify(layout,null,2));
    save('localized.cbz',await zip.generateAsync({type:'nodebuffer'}));
  }
}
