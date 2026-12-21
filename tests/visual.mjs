import { readFileSync,writeFileSync,mkdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { join,dirname,resolve } from 'node:path';
import assert from 'node:assert/strict';

const {createCanvas,loadImage}=createRequire(import.meta.url)('@napi-rs/canvas');
const [config,out]=process.argv.slice(2);
const path=p=>resolve(dirname(config),p);
const json=p=>JSON.parse(readFileSync(p,'utf8').replace(/^\uFEFF/,''));
const data=json(config);
const hash=b=>createHash('sha256').update(b).digest('hex');
const weights=[25,20,15,15,10,10,5];
assert.equal(data.chapters.length,2);
const results=[],baseline=[];
let html='<!doctype html><meta charset="utf-8"><title>Liberta</title><style>body{background:#222;color:white}img{width:50%;vertical-align:top}img:active{width:100%}</style>';
for(const [c,chapter] of data.chapters.entries()) {
  const {before,after,sheet}=chapter;
  const book=json(path(sheet));
  assert.equal(book.pages.length,4);
  let fx=0;
  for(const [i,page] of book.pages.entries()) {
    const id=String(i+1).padStart(4,'0');
    const src=readFileSync(resolve(dirname(path(sheet)),page.image));
    const versions=[];
    const total=page.regions.filter(r=>r.effect).length;
    for(const dir of [before,after]) {
      const layout=json(join(path(dir),'layout.json'));
      assert.equal(layout.length,4);
      const item=layout[i];
      assert.equal(item.id,id);
      assert.equal(item.outsideRegions,0);
      assert.equal(item.report.length,page.regions.length);
      assert.equal(item.report.filter(r=>r.erased>0 && r.printed>0).length,total);
      const png=readFileSync(join(path(dir),id+'.png'));
      const image=await loadImage(png);
      const {width:w,height:h}=image;
      const ctx=createCanvas(w,h).getContext('2d');
      ctx.drawImage(image,0,0);
      const pixels=ctx.getImageData(0,0,w,h).data;
      versions.push({w,h,pixels:new Uint32Array(pixels.buffer,pixels.byteOffset,w*h),png});
    }
    fx+=total;
    const [a,b]=versions;
    assert.equal(a.w,b.w); assert.equal(a.h,b.h);
    let delta=0;
    for(let k=0;k<a.pixels.length;k++) if(a.pixels[k]!==b.pixels[k]) delta++;
    const key=(c+1)+'/'+id;
    baseline.push({key,source:hash(src),reference:hash(a.png),
      content:hash(JSON.stringify(page.regions.map(r=>[r.source,r.text])))});
    results.push({key,delta,total,candidate:hash(b.png)});
    html+='<h2>'+key+' · Δ '+delta+'</h2>'+versions.map(v=>'<img src="data:image/png;base64,'+v.png.toString('base64')+'">').join('');
  }
  assert.equal(fx,8);
}
if(data.lock) assert.deepEqual(baseline,json(path(data.lock)));
const scores=data.scores?.map(pair=>{
  assert.equal(pair.length,2);
  return pair.map(notes=>{
    assert.equal(notes.length,7);
    assert(notes.every(n=>Number.isFinite(n) && n>=0 && n<=10));
    return notes.reduce((s,n,i)=>s+n*weights[i],0)/100;
  });
});
if(scores) assert.equal(scores.length,2);
mkdirSync(out);
for(const [name,value] of Object.entries({'baseline.json':baseline,'results.json':{weights,results,scores}}))
  writeFileSync(join(out,name),JSON.stringify(value,null,2),{flag:'wx'});
writeFileSync(join(out,'review.html'),html,{flag:'wx'});
