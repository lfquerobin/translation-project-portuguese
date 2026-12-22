import test from 'node:test';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {readFileSync,mkdtempSync,mkdirSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {benchmark} from '../tools/benchmark.mjs';
const {createCanvas}=createRequire(import.meta.url)('@napi-rs/canvas');
function fixture(t) {
  const temp=mkdtempSync(join(tmpdir(),'bench-'));
  t.after(()=>rmSync(temp,{recursive:true,force:true}));
  const before=join(temp,'a'),after=join(temp,'b'),out=join(temp,'result'),sheet=join(temp,'sheet.json');
  mkdirSync(before);mkdirSync(after);
  function save(dir,id='0001',w=12,marks=[]) {
    const canvas=createCanvas(w,12),ctx=canvas.getContext('2d');
    ctx.fillStyle='white';ctx.fillRect(0,0,w,12);
    ctx.fillStyle='black';
    for(const [x,y] of marks) ctx.fillRect(x,y,1,1);
    writeFileSync(join(dir,id+'.png'),canvas.toBuffer('image/png'));
  }
  function layout(dir,pages=[{id:'0001',report:[]}]) {writeFileSync(join(dir,'layout.json'),JSON.stringify(pages));}
  layout(before);layout(after);save(before);save(after);
  return {before,after,out,sheet,save,layout};
}

test('Conta mudanças em áreas protegidas e incorpora imagens sem recursos remotos',async t=>{
  const {before,after,out,sheet,save,layout}=fixture(t);
  save(after,'0001',12,[[0,0],[3,3],[4,4],[11,11]]);
  writeFileSync(sheet,JSON.stringify({pages:[{regions:[{box:[1,1,6,6],masks:[[11,11,1,1]]}],protect:[[4,4,1,1]]}]}));
  layout(after,[{id:'0001',report:[{index:1,size:12,optimization:{warnings:['<script>'],score:82},audit:{review:true,residual:2}}]}]);
  const summary=await benchmark(before,after,out,sheet);
  const [p]=summary.pages;
  assert.equal(p.changed,4);
  assert.equal(p.outside,1);
  assert.equal(p.protectedPixels,1);
  assert.equal(p.after.meanLayoutScore,82);
  assert.equal(summary.warningPages,1);
  assert.ok(p.flags.includes('residual'));
  assert.notEqual(p.beforeSHA256,p.afterSHA256);
  const html=readFileSync(join(out,'index.html'),'utf8');
  assert.equal(html.match(/data:image\/png;base64,/g).length,3);
  assert.doesNotMatch(html,/<script>|https?:\/\//);
  assert.deepEqual(JSON.parse(readFileSync(join(out,'summary.json'))),summary);
  await assert.rejects(benchmark(before,after,out));
});

test('Distingue escopo não conferido, arquivos ausentes e dimensões incompatíveis',async t=>{
  const {before,after,out,save,layout}=fixture(t);
  layout(after,['0001','0002','0003'].map(id=>({id,report:[]})));
  save(before,'0003',6);save(after,'0003');
  const summary=await benchmark(before,after,out);
  assert.equal(summary.compared,1);
  assert.equal(summary.annotated,0);
  assert.equal(summary.pages[0].outside,null);
  assert.equal(summary.pages[0].changed,0);
  assert.ok(summary.pages[1].flags.includes('missing-png'));
  assert.ok(summary.pages[2].flags.includes('dimensions'));
});

test('Sinaliza regiões ausentes e mudanças de texto até em imagens idênticas',async t=>{
  const {before,after,out,layout}=fixture(t);
  layout(before,[{id:'0001',report:[{index:1,lines:[{str:'A'}]},{index:2,keep:true}]}]);
  layout(after,[{id:'0001',report:[{index:1,lines:[{str:'B'}]}]}]);
  const [page]=(await benchmark(before,after,out)).pages;
  assert.ok(page.flags.includes('missing-region'));
  assert.ok(page.flags.includes('changed-text'));
  assert.equal(page.changed,0);
});

test('Recusa IDs inseguros e anotações inválidas',async t=>{
  const {before,after,out,sheet,layout}=fixture(t);
  layout(after,[{id:'../escape',report:[]}]);
  await assert.rejects(benchmark(before,after,out));
  layout(after);
  writeFileSync(sheet,JSON.stringify({pages:[{protect:[[11,11,2,2]]}]}));
  await assert.rejects(benchmark(before,after,out,sheet));
});
