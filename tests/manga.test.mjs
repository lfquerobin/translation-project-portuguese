import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync, rmSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const {createCanvas,loadImage}=require('@napi-rs/canvas');
const Zip=require('jszip');
const script=fileURLToPath(new URL('../tools/manga.mjs',import.meta.url));
test('verifica memória, proteção, sobreposição e edições',async t=>{
  const {cwd,book,page,region,run}=fixture(t);
  Object.assign(book,{smart:true,pdf:true,epub:true,variation:1,speakers:{A:{voice:'calm'}}});
  Object.assign(region,{speaker:'A',source:'海（うみ）',masks:[[80,98,30,22],[80,117,30,29]]});
  run('chapter');
  const get=name=>readFileSync(join(cwd,'chapter',name));
  const memory=JSON.parse(get('memory.json'));
  assert.equal(memory.terms[0].ruby,'うみ');
  assert.equal(memory.sequence[0].voice,'calm');
  assert.equal(JSON.parse(get('layout.json'))[0].report[0].audit.residual,0);
  const zip=await Zip.loadAsync(get('localized.epub'));
  assert.equal(await zip.file('mimetype').async('string'),'application/epub+zip');
  assert.match(await zip.file('book.opf').async('string'),/pre-paginated/);
  assert.deepEqual(await zip.file('0001.png').async('nodebuffer'),get('0001.png'));
  const pdf=await require('pdf-lib').PDFDocument.load(get('localized.pdf'));
  assert.equal(pdf.getPageCount(),1);
  page.protect=[[20,20,160,240]];
  run('protected',false);
});

test('isola a moldura e mede a retícula',async()=>{
  const {frames,texture}=await import('../tools/art.mjs');
  const data=new Uint8Array(100*100*4).fill(255);
  data.fill(0,400,800);
  const guard=frames(data,100,100);
  assert.equal(guard[112],1);
  assert.equal(guard[212],0);
  for(let i=300;i<10000;i++) if((i%100+Math.floor(i/100))%4===0) data.fill(0,i*4,i*4+3);
  const tone=texture(data,100,[12,12,24,24],[40,40,16,16],new Set([1616]));
  assert.equal(tone.phase.error,0);
  assert.ok(tone.samples>0);
});

function fixture(t) {
  const cwd=mkdtempSync(join(tmpdir(),'manga-'));
  t.after(()=>rmSync(cwd,{recursive:true,force:true}));
  const c=createCanvas(200,280), ctx=c.getContext('2d');
  ctx.fillRect(0,0,200,280);
  ctx.fillStyle='white';ctx.fillRect(20,20,160,240);
  ctx.fillStyle='black';ctx.fillRect(85,100,20,40);
  writeFileSync(join(cwd,'page.png'),c.toBuffer('image/png'));
  const region={box:[20,20,160,240],masks:[[80,98,30,48]],text:'Quê? Não é só você!'};
  const page={image:'page.png',regions:[region]};
  const book={title:'01 <&',pages:[page],size:32};
  function run(name,ok=true,detect=false) {
    writeFileSync(join(cwd,'book.json'),JSON.stringify(book));
    const p=spawnSync(process.execPath,[script,...(detect?['detect','page.png']:['build','book.json']),name],{cwd});
    assert.equal(p.status===0,ok,p.stderr.toString());
  }
  return {cwd,book,page,region,run};
}

const styleNotes={context:'Resposta surpresa da personagem.',assessment:'O peso da fonte destaca a surpresa sem transformar a fala em grito.',approved:true};

function delivery(t, mode='localized', formats=['png','cbz']) {
  const f=fixture(t);
  f.book.delivery={mode,method:'local',formats};
  const file=name=>join(f.cwd,'proof',name);
  const review=join(f.cwd,'review.json');
  const step=(action,ok=true)=>{
    const p=spawnSync(process.execPath,[join(script,'..','delivery.mjs'),action,
      'book.json','proof','review.json'],{cwd:f.cwd});
    assert.equal(p.status===0,ok,p.stderr.toString());
    return ok && JSON.parse(p.stdout);
  };
  const prepare=()=>{
    f.run('proof');
    const pending=step('prepare');
    const sheet=JSON.parse(readFileSync(review));
    assert.equal(pending.status,'pending');
    assert.equal(pending.styleChecks,sheet.styleReview?.length ?? 0);
    return sheet;
  };
  const record=data=>writeFileSync(review,JSON.stringify(data));
  return {...f,file,step,prepare,record};
}

test('vincula revisão visual e final à prova, à ficha, às fontes e às edições',t=>{
  const {book,step,prepare,record,file,cwd}=delivery(t,'both',['html','png','cbz','pdf','epub']);
  Object.assign(book,{pdf:true,epub:true});
  const sheet=prepare();
  step('prepare',false);
  step('verify',false);
  sheet.finalReview=true;
  sheet.evidence='Conferi o balão da página um em duas escalas.';
  record(sheet);
  step('verify',false);
  sheet.visualReview=true;
  assert.equal(sheet.styleReview.length,1);
  const [entry]=sheet.styleReview;
  assert.equal(entry.role,'dialogue');
  assert.ok(entry.style.family && entry.style.size>0);
  assert.equal(entry.approved,false);
  record(sheet);
  step('verify',false);
  Object.assign(entry,styleNotes);
  record(sheet);
  assert.deepEqual(step('verify').artifacts,
    ['original.html','0001.png','localized.cbz','localized.pdf','localized.epub']);
  for(const name of ['0001.png','localized.cbz','localized.pdf','localized.epub','original.html',
      'layout.json','compare.html','delivery.json','memory.json']) {
    const original=readFileSync(file(name));
    rmSync(file(name));
    step('verify',false);
    writeFileSync(file(name),name.endsWith('.png')?readFileSync(join(cwd,'page.png')):'{}');
    step('verify',false);
    writeFileSync(file(name),original);
  }
  const source=join(cwd,'page.png');
  const original=readFileSync(source);
  writeFileSync(source,createCanvas(100,100).toBuffer('image/png'));
  step('verify',false);
  writeFileSync(source,original);
  step('verify');
  book.pages[0].regions[0].text='?';
  writeFileSync(join(cwd,'book.json'),JSON.stringify(book));
  step('verify',false);
});

test('preserva a arte com tradução somente abaixo',t=>{
  const {step,record,prepare,region}=delivery(t,'original',['html']);
  delete region.box;
  delete region.masks;
  const sheet=prepare();
  assert.equal(sheet.styleReview,undefined);
  record({...sheet,finalReview:true,visualReview:true,evidence:'Conferi o balão da página um em duas escalas.'});
  assert.deepEqual(step('verify').artifacts,['original.html']);
});

test('mantém alertas de limpeza abertos até a justificativa individual',t=>{
  const {step,record,prepare,region,page}=delivery(t);
  page.protect=[[10,10,2,2]];
  region.masks.push(page.protect[0]);
  const sheet=prepare();
  Object.assign(sheet,{finalReview:true,visualReview:true,evidence:'Conferi o balão da página um em duas escalas.'});
  assert.equal(sheet.alerts.length,1);
  Object.assign(sheet.styleReview[0],styleNotes);
  assert.equal(sheet.alerts[0].residual,4);
  record(sheet);
  step('verify',false);
  const alerts=sheet.alerts;
  record({...sheet,alerts:[]});
  step('verify',false);
  alerts[0].resolution='Quatro pixels pretos da moldura protegida em 10,10.';
  record(sheet);
  step('verify');
});

test('bloqueia planos conflitantes, provas sem ficha, pixels protegidos e sobreposições',t=>{
  const {run,book,step,page,region}=delivery(t);
  const valid=book.delivery;
  for (const [i,patch] of [{method:'generate'},{formats:[]},{formats:['pdf']},{formats:['html']},
     {mode:'both'},{mode:'original'},{mode:'auto'},{formats:['png','png']}].entries()) {
    book.delivery={...valid,...patch};
    run('invalid'+i,false);
  }
  delete book.delivery;
  run('proof');
  step('prepare',false);
  book.delivery=valid;
  page.protect=[[85,100,20,40]];
  run('protected',false);
  delete page.protect;
  page.regions.push({...region});
  run('overlap',false);
});

test('detecta tinta e preserva o exterior do balão',async t=>{
  const {cwd,page,book,run}=fixture(t);
  run('found',true,true);
  assert.deepEqual(JSON.parse(readFileSync(join(cwd,'found')))[0].masks,[[83,98,24,44]]);
  book.pages.push({...page,regions:[{keep:true,text:'Som'}]});
  run('out');run('out',false);
  const get=name=>readFileSync(join(cwd,'out',name));
  const report=JSON.parse(get('layout.json'));
  assert.ok(report[0].report[0].lines.length>1);
  assert.ok(report[1].report[0].keep);
  assert.ok(report[0].changedPixels>0);
  assert.equal(report[0].outsideRegions,0);
  assert.equal(report[1].changedPixels,0);
  assert.match(get('0001.svg').toString(),/<text /);
  assert.match(get('compare.html').toString(),/01 &lt;&amp;/);
  const zip=await Zip.loadAsync(get('localized.cbz'));
  assert.deepEqual(Object.keys(zip.files),['0001.png','0002.png']);
  assert.deepEqual(await zip.file('0001.png').async('nodebuffer'),get('0001.png'));
  const ctx=createCanvas(200,280).getContext('2d');
  ctx.drawImage(await loadImage(get('0001.png')),0,0);
  const pixels=ctx.getImageData(0,0,200,280).data;
  for(let y=0;y<280;y++) for(let x=0;x<200;x++)
    if(x<20||x>=180||y<20||y>=260) assert.equal(pixels[(y*200+x)*4],0);
});

test('gira e recusa estouro, colisões e fontes ausentes',t=>{
  const {cwd,region,page,run}=fixture(t);
  region.angle=-72;region.text='Nããão!';region.role='shout';
  run('tilt');
  assert.match(readFileSync(join(cwd,'tilt/0001.svg'),'utf8'),/rotate\(-72 /);
  region.font='Missing-test-family-123';run('font',false);delete region.font;
  region.text='W'.repeat(120);run('overflow',false);
  region.text='Oi';page.regions.push({...region,masks:[[32,44,4,5]]});
  run('collision',false);
  assert.equal(existsSync(join(cwd,'collision/localized.cbz')),false);
});

test('localiza somente pixels da tinta selecionada e das letras novas', async t=>{
  const {cwd,page,run}=fixture(t);
  const ink=[{seeds:[[92,110]],limit:800,grow:0}];
  const parts=[{text:'V',path:'M 65 180 L 100 220 L 135 180',stroke:7,outline:3}];
  const effect={area:[10,10,180,245],ink,parts};
  page.regions=[{role:'effect',text:'V',effect}];
  run('effect');
  const file=name=>readFileSync(join(cwd,'effect',name));
  const report=JSON.parse(file('layout.json'))[0].report[0];
  assert.equal(report.erased,800);
  assert.ok(report.printed>0);
  assert.match(file('0001.svg').toString(),/<path d="M 65/);
  const ctx=createCanvas(200,280).getContext('2d');
  const pixels=async name=>{
    ctx.clearRect(0,0,200,280);
    ctx.drawImage(await loadImage(file(name)),0,0);
    return ctx.getImageData(0,0,200,280).data;
  };
  const result=await pixels('0001.png'), mask=await pixels('0001.effects.png');
  assert.equal(result[(110*200+92)*4],255);
  assert.equal(result[(219*200+100)*4],0);
  assert.equal(mask[(110*200+92)*4+3],255);
  assert.equal(mask[(120*200+56)*4+3],0);
  const zip=await Zip.loadAsync(file('localized.cbz'));
  assert.deepEqual(Object.keys(zip.files),['0001.png']);
  effect.protect=[[95,105,10,20]];run('protected',false);
  delete effect.protect;
  ink[0].limit=700;run('limit',false);
  ink[0].limit=800;effect.area=[10,10,180,150];run('bounds',false);
  effect.area=[10,10,180,245];parts[0].text='R';run('wrong',false);
  parts[0].text='V';page.regions.push(page.regions[0]);run('overlap',false);
});

test('restaura com fundo, amostra de textura e fonte instalada',t=>{
  const {cwd,page,run}=fixture(t);
  const {GlobalFonts}=require('@napi-rs/canvas');
  const families=GlobalFonts.families.map(f=>f.family);
  const font=['DejaVu Sans','Liberation Sans','Arial','Noto Sans'].find(f=>families.includes(f));
  assert.ok(font, families.join(', '));
  const part={text:'BUM',font,frame:[49,161,100,52],angle:-8};
  const effect={area:[20,20,160,240],ink:[{seeds:[[95,115]],limit:900,plate:true}],
    parts:[part],patches:[{box:[80,95,40,50],tile:[30,30,12,12]}]};
  page.regions=[{role:'effect',text:'BUM',effect}];
  run('missing',false);
  page.plate='page.png';
  run('restored');
  assert.match(readFileSync(join(cwd,'restored/0001.svg'),'utf8'),/rotate\(-8\)/);
  effect.ink[0]={seeds:[[95,115]],limit:900,sample:[40,0]};
  delete effect.patches;
  run('offset');
});

test("Alinha falas com acentos e contorno assimétrico",t=>{
  const {cwd,region,run}=fixture(t);
  const c=createCanvas(200,280), ctx=c.getContext('2d');
  ctx.fillStyle='white'; ctx.fillRect(0,0,200,280);
  ctx.fillStyle='black'; ctx.fillRect(20,80,38,42); ctx.fillRect(85,100,20,40);
  writeFileSync(join(cwd,'page.png'),c.toBuffer('image/png'));
  const lines=['É…','VOCÊ','AQUI?'];
  Object.assign(region,{text:lines.join(' '),lines,size:24,min:24});
  run('axis');
  const result=JSON.parse(readFileSync(join(cwd,'axis','layout.json')))[0].report[0].lines;
  assert.deepEqual(result.map(l=>l.str),lines);
  const [a,b,d]=result;
  assert.ok(Math.abs((b.y-a.y)-(d.y-b.y))<1e-6);
  for(const {bounds:[x,,w]} of result) assert.ok(Math.abs(x+w/2-100)<1e-6);
  assert.ok(a.bounds[0]>=58);
});

test("Exige revisão de uma retícula incompatível mesmo sem OCR",t=>{
  const {page,prepare,step,record}=delivery(t);
  const ink=[{seeds:[[92,110]],limit:800,grow:0}];
  const parts=[{text:'V',path:'M 65 180 L 100 220 L 135 180',stroke:7,outline:3}];
  const patches=[{box:[85,100,20,40],tile:[2,2,10,10],align:true}];
  page.regions=[{role:'effect',text:'V',effect:{area:[10,10,180,245],ink,parts,patches}}];
  const sheet=prepare();
  assert.equal(sheet.alerts.length,1);
  assert.equal(sheet.alerts[0].toneReview,true);
  assert.equal(sheet.styleReview[0].style.parts[0].fit,'path');
  Object.assign(sheet.styleReview[0],{approved:true,context:'Movimento breve e seco.',assessment:'Os dois traços angulosos acentuam o golpe.'});
  sheet.finalReview=sheet.visualReview=true;
  sheet.evidence='Retícula examinada com ampliação.';
  record(sheet);
  step('verify',false);
});

test('Exige contexto e análise da tipografia de cada região na prova',t=>{
  const {region,book,page,prepare,step,record}=delivery(t);
  Object.assign(region,{role:'thought',speaker:'A'});
  book.pages.push({...page,regions:[{...region,role:'shout'}]});
  page.regions.push({keep:true,text:'A'},{source:'!?',text:'!?',unchanged:true});
  const sheet=prepare();
  assert.deepEqual(sheet.styleReview.map(x=>[x.page,x.region,x.role,x.speaker]),
    [['0001',1,'thought','A'],['0002',1,'shout','A']]);
  Object.assign(sheet,{finalReview:true,visualReview:true,evidence:styleNotes.assessment});
  for(const a of sheet.alerts) a.resolution=styleNotes.assessment;
  Object.assign(sheet.styleReview[0],styleNotes);
  const entry=sheet.styleReview[1];
  for(const change of [{approved:false},{context:''},{assessment:'OK'},
    {assessment:styleNotes.context},{style:{family:'Other'}}]){
    record({...sheet,styleReview:[sheet.styleReview[0],{...entry,...styleNotes,...change}]});
    step('verify',false);
  }
  record({...sheet,styleReview:sheet.styleReview.slice(0,1)});
  step('verify',false);
  Object.assign(entry,{approved:true,context:'Grito para alertar os demais.',assessment:'O traço pesado diferencia o alerta do pensamento anterior.'});
  record(sheet);
  step('verify');
});
