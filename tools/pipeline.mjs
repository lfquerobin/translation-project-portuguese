import {profiles,configureTypography} from './typography.mjs';
import {analyze} from './vision.mjs';
import { rank } from './art.mjs';
import { configure,download,reader } from './studio.mjs';
import { editions } from './editions.mjs';
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { join, resolve, dirname } from 'node:path';

const require = createRequire(import.meta.url);
const { GlobalFonts } = require('@napi-rs/canvas');
import {compose,openPage,detect,esc,check} from './renderer.mjs';
export async function main([mode,file,out,models,direction]) {
  if(["freeze","proof","restore"].includes(mode)) return (await import("./revision.mjs")).run(mode,file,out,models);
  if(mode==='pack' && file) return download(file);
  check(['detect','build','vision'].includes(mode) && file && out, 'Uso: node manga.mjs detect IMAGEM NOVO.json | build LIVRO.json PASTA_NOVA');
  if(mode==='detect'||mode==='vision') {
    const {W,H,raw,canvas}=await openPage(file);
    if(mode==='vision') {
      const result=await analyze(raw.data,W,H,{canvas,models,rtl:direction!=='ltr'});
      writeFileSync(out,JSON.stringify(result,null,2),{flag:'wx'});
      return;
    }
    const candidates=rank(detect(raw.data,W,H),W,H,direction!=='ltr');
    if(models && models!=='-') {
      const ocr=await reader({ocr:{dir:models,horizontal:direction==='ltr'}},process.cwd());
      try {
        for(const r of candidates) r.ocr=await ocr.read(canvas,r.masks[0]);
      } finally { await ocr.stop(); }
    }
    writeFileSync(out,JSON.stringify(candidates,null,2),{flag:'wx'});
    return;
  }
  const started=performance.now(), timings=[];
  const sheet=readFileSync(file);
  const book=JSON.parse(sheet.toString('utf8').replace(/^\uFEFF/,''));
  const receipt=book.delivery===undefined?null:(await import('./delivery.mjs')).begin(file,sheet,book);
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
  function save(name,data){
    writeFileSync(join(out,name),data,{flag:'wx'});
    receipt?.record(name,data);
  }
  configure(book,dirname(resolve(file)),GlobalFonts,save);
  configureTypography(book,dirname(resolve(file)),save);
  const ocr=await reader(book,dirname(resolve(file))), pages=[];
  book.read=ocr.read;
  try {
  for(const [i,page] of book.pages.entries()) {
    const id=String(i+1).padStart(4,'0');
    const pageStart=performance.now();
    let result;
    try { result=await compose(page,book,dirname(resolve(file))); }
    catch(e){ throw Error(id+' — '+e.message); }
    const {png,svg,report,captions}=result;
    if(book.pdf || book.epub) pages.push({id,png,W:result.W,H:result.H,alt:page.regions.map(r=>esc(r.text)).join(' ')});
    let picture=result.original;
    if(book.compact && !book.delivery) {
      picture=id+'.source.'+(picture.startsWith('data:image/jpeg')?'jpg':'png');
      save(picture,Buffer.from(result.original.split(',')[1],'base64'));
    }
    const src='<img alt="'+id+'" loading="lazy" src="'+picture+'">';
    let adjacent=captions;
    if(page.retainedArt?.length && book.delivery?.mode==='both') {
      const texts=page.regions.map(r=>r.text);
      for(const {index,region} of page.retainedArt) {
        check(Number.isInteger(index)&&index>0&&index<=texts.length+1,'retainedArt');
        texts.splice(index-1,0,region.text);
      }
      adjacent=texts.map(t=>'<li>'+esc(t)+'</li>').join('');
    }
    const label='<h2>'+id+'</h2>', list='<ol>'+adjacent+'</ol>';
    original+='<article>'+label+src+list+'</article>';
    proof+=label+'<section>'+src+'<img alt="'+id+'" src="'+id+'.png"></section>'+(book.inArt && book.delivery?.mode!=='original'?'':list);
    audit.push({id,changedPixels:result.changed,outsideRegions:0,report});
    for(const [suffix,data] of Object.entries(result.layerFiles??{})) save(id+'.'+suffix,data);
    if(result.mask) save(id+'.effects.png',result.mask);
    save(id+'.png',png); save(id+'.svg',svg);
    zip.file(id+'.png',png);
    timings.push({id,ms:Math.round(performance.now()-pageStart),bytes:png.length,
      regions:report.length,adjacent:report.filter(r=>r.keep).length,
      alerts:report.filter(r=>r.audit?.review||r.optimization?.review).length});
  }
   } finally { await ocr.stop?.(); }
  await editions(book,title,pages,save);
  save('layout.json',JSON.stringify(audit,null,2));
  save('original.html',original);
  save('compare.html',proof);
  save('localized.cbz',await zip.generateAsync({type:'nodebuffer'}));
  save('build-stats.json',JSON.stringify({node:process.version,ms:Math.round(performance.now()-started),
    peakKiB:process.resourceUsage().maxRSS,pages:timings},null,2));
  receipt?.finish(save);
}
