import {test} from 'node:test';
import assert from 'node:assert/strict';
import {prepareEffect,proposeInk} from '../tools/effects.mjs';
import {compose} from '../tools/renderer.mjs';
import {createRequire} from 'node:module';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
const {createCanvas,GlobalFonts}=createRequire(import.meta.url)('@napi-rs/canvas');
const font=['DejaVu Sans','Liberation Sans','Arial','Noto Sans'].find(f=>GlobalFonts.families.some(v=>v.family===f));
const W=240,H=180;
const r={role:'effect',source:'ドン',text:'BUM!',effect:{mode:'inline',reason:'Artwork crosses the strokes',
  area:[60,30,120,110],parts:[{text:'BUM!',frame:[60,30,120,110],fit:'inside',angle:-48,outline:3}]}};
test('proposeInk / isolated components',()=>{
  const p=new Uint8ClampedArray(4*W*H).fill(255);
  for(const x of [0,1,2,60,61,62])p.fill(0,4*(W+x),4*(W+x+1));
  const m=proposeInk(p,W,H,[0,0,W,H]);
  assert.equal(m.edge,3);assert.deepEqual(m.group.seeds,[[60,1]]);assert.equal(m.group.limit,3);
  assert.equal(proposeInk(p,W,H,[80,0,50,50]).group,null);
  assert.throws(()=>proposeInk(p,W,H,[-1,0,5,5]));
});
test('inline / inside / replace',()=>{
  const mask=()=>new Uint8Array(W*H);
  const data=new Uint8ClampedArray(4*W*H).fill(255);
  const run=(region,book={},guard=mask())=>prepareEffect(region,{font,...book},{width:W,height:H,data},data.slice(),mask(),mask(),1,b=>b,null,guard);
  const result=run(r);
  assert.equal(result.report.erased,0);assert.ok(result.report.printed>0);
  assert.throws(()=>run(r,{inArt:'replace'}));
  assert.throws(()=>run(r,{},mask().fill(1)));
  assert.throws(()=>run({...r,effect:{...r.effect,reason:''}}));
  assert.throws(()=>run({...r,effect:{...r.effect,ink:[{}]}}));
});
test('inArt / keep / punctuation / collision',async t=>{
  const path=mkdtempSync(join(tmpdir(),'direct-'));
  t.after(()=>rmSync(path,{recursive:true,force:true}));
  const canvas=createCanvas(W,H),ctx=canvas.getContext('2d');
  ctx.fillStyle='white';ctx.fillRect(0,0,W,H);
  writeFileSync(join(path,'a.png'),canvas.toBuffer('image/png'));
  const run=regions=>compose({image:'a.png',regions},{inArt:true,font,size:24},path);
  await assert.rejects(run([{text:'SFX',keep:true}]),/inArt/);
  await assert.rejects(run([{text:'A',source:'A',unchanged:true}]),/unchanged/);
  const out=await run([r,{source:'……',text:'……',unchanged:true}]);
  assert.ok(out.report[0].audit.review);assert.ok(out.report[1].unchanged);
  await assert.rejects(run([{text:'TEST',box:[40,25,160,120],masks:[[41,26,3,3]]},r]),/effect.dialogue/);
});
