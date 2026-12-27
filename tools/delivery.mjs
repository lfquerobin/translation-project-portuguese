import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { isDeepStrictEqual } from 'node:util';
import { resolve, dirname, join } from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const json = bytes => JSON.parse(bytes.toString('utf8').replace(/^\uFEFF/, ''));
const check = (ok, message) => { if (!ok) throw Error(message); };

function plan(book) {
  const {mode, method, formats} = book.delivery ?? {};
  check(['original','localized','both'].includes(mode) && method === 'local' &&
    Array.isArray(formats) && formats.length && new Set(formats).size === formats.length &&
    formats.every(f => ['png','cbz','pdf','epub','html','ora','svg','psd'].includes(f)) &&
    formats.includes('html') === (mode !== 'localized') &&
    formats.some(f => f !== 'html') === (mode !== 'original') &&
    ['pdf','epub'].every(f => formats.includes(f) === Boolean(book[f])), 'Modo, método ou formatos de entrega local inválidos');
  const layered=['ora','svg','psd'];
  check(!formats.some(f=>layered.includes(f)) || book.layers===true,'Enable layers');
  const ids = book.pages.map((_,i) => String(i+1).padStart(4,'0'));
  return formats.flatMap(f => layered.includes(f) ? ids.map(id=>id+'.layers.'+f) :
    f === 'png' ? ids.map(id => id+'.png') :
    f === 'html' ? 'original.html' : 'localized.'+f);
}

function inputs(file, sheet, book) {
  const base = dirname(resolve(file));
  const digest = name => hash(readFileSync(resolve(base,name)));
  return {
    sheet: hash(sheet),
    ...(book.typography ? {typography:typeof book.typography==='string'?digest(book.typography):null} : {}),
    sources: book.pages.map(p => digest(p.image)),
    plates: book.pages.map(p => p.plate ? digest(p.plate) : null),
    memory: book.memory ? digest(book.memory) : null
  };
}

function proofs(book) {
  return [...new Set([...plan(book), 'typography.json',
    ...(book.layers ? book.pages.flatMap((_,i)=>['layers.ora','layers.svg','layers.json','clean.png','dialogue.png','effects-layer.png','cleanup.png']
      .map(suffix=>String(i+1).padStart(4,'0')+'.'+suffix)) : []), 'original.html', 'layout.json', 'compare.html', 'memory.json',
    ...book.pages.map((_,i) => String(i+1).padStart(4,'0')+'.png')])];
}

// Vincule a revisão à composição e aos formatos solicitados.
export function begin(file, sheet, book) {
  const names = proofs(book);
  const receipt = {inputs:inputs(file,sheet,book), outputs:{}};
  if (book.delivery.mode === 'original') {
    for (const page of book.pages) {
      page.regions = page.regions.map(r => ({text:r.text,source:r.source,keep:true}));
    }
  }
  return {
    record(name, data) {
      if (names.includes(name)) receipt.outputs[name] = hash(data);
    },
    finish(save) {
      check(names.every(name => receipt.outputs[name]), 'Prova incompleta');
      save('delivery.json', JSON.stringify(receipt,null,2));
    }
  };
}

function pending(file,out) {
  const sheet = readFileSync(file), book = json(sheet);
  const artifacts = plan(book);
  const read = name => readFileSync(join(out,name));
  const expected = {
    inputs:inputs(file,sheet,book),
    outputs:Object.fromEntries(proofs(book).map(name => [name,hash(read(name))]))
  };
  check(isDeepStrictEqual(json(read('delivery.json')),expected), 'Prova, insumos ou revisão alterados');
  const layout = json(read('layout.json'));
  check(layout.length === book.pages.length, 'Prova incompleta');
  const alerts = [], styleReview = [];
  for (const [i,page] of layout.entries()) {
    const regions = book.pages[i].regions;
    check(page.outsideRegions === 0 && page.report.length === regions.length, 'Prova incompleta');
    if (book.delivery.mode === 'original') continue;
    check(page.changedPixels > 0 || regions.every(r => r.keep || r.unchanged), 'Página sem localização');
    for (const item of page.report) {
      if (!item.keep && !item.unchanged) {
        const region = regions[item.index-1];
        const {family,weight,italic,size,angle,lettering} = item;
        styleReview.push({
          page:page.id, region:item.index, role:item.role, speaker:region.speaker ?? null,
          source:region.source ?? null, text:region.text,
          style:lettering ? {parts:lettering} : {family,weight,italic,size,angle},
          context:'', assessment:'', approved:false
        });
      }
      if (item.keep || item.optimization?.review || item.audit?.review || item.audit?.clean?.japanese) {
        alerts.push({page:page.id,region:item.index,keep:!!item.keep,
          ...(item.mode==='inline'?{inline:true,reason:item.reason}:{}),
          ...(item.optimization?.review ? {warnings:item.optimization.warnings} : {}),
          ...(item.audit?.toneReview ? {toneReview:true} : {}),
          residual:item.audit?.residual ?? null,ocr:item.audit?.clean?.text ?? '',resolution:''});
      }
    }
  }
  return {build:hash(read('delivery.json')),mode:book.delivery.mode,artifacts,
          finalReview:false,visualReview:false,evidence:'',alerts,
          ...(styleReview.length ? {styleReview} : {})};
}

function main([action,file,out,path,...extra]) {
  check(['prepare','verify'].includes(action) && file && out && path && !extra.length,
        'node delivery.mjs prepare|verify book.json out review.json');
  const review = pending(file,out);
  if (action === 'prepare') {
    writeFileSync(path,JSON.stringify(review,null,2),{flag:'wx'});
    console.log(JSON.stringify({status:'pending',alerts:review.alerts.length,styleChecks:review.styleReview?.length ?? 0}));
    return;
  }
  if(json(readFileSync(file)).mangaProof) {
    const inspector=fileURLToPath(new URL('../src/translation_project/manga.py',import.meta.url));
    const proof=join(out,'manga-evidence.json');
    const args=['-IBS',inspector,'--sheet',file,'--layout',join(out,'layout.json')];
    if(existsSync(proof)) args.push('--evidence',proof);
    const result=spawnSync(process.env.PYTHON || (process.platform==='win32'?'python':'python3'),args,{encoding:'utf8'});
    check(result.status===0,result.error?.message || result.stderr || result.stdout || 'manga proof');
  }
  const actual = json(readFileSync(path));
  const detailed = s => typeof s === 'string' && s.trim().length >= 12;
  check(actual.finalReview === true && actual.visualReview === true && detailed(actual.evidence),
        'Registre as duas revisões e a evidência');
  review.finalReview = review.visualReview = true;
  review.evidence = actual.evidence;
  for (const [i,item] of (review.styleReview ?? []).entries()) {
    const entry = actual.styleReview?.[i];
    check(entry?.approved === true && detailed(entry.context) && detailed(entry.assessment) &&
          entry.context.trim() !== entry.assessment.trim(),
          `Revise a tipografia no contexto da cena (${item.page} / ${item.region})`);
    item.approved = true;
    item.context = entry.context;
    item.assessment = entry.assessment;
  }
  for (const [i,item] of review.alerts.entries()) {
    const note = actual.alerts?.[i]?.resolution;
    check(detailed(note), 'Justifique cada alerta visual');
    item.resolution = note;
  }
  check(isDeepStrictEqual(review,actual), 'Prova, insumos ou revisão alterados');
  console.log(JSON.stringify({status:'verified',artifacts:review.artifacts,build:review.build}));
}

if (process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url) {
  try { main(process.argv.slice(2)); }
  catch (e) { console.error(e.message); process.exitCode=1; }
}
