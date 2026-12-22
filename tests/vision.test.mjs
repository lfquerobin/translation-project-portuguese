import test from 'node:test';
import assert from 'node:assert/strict';
import {analyze} from '../tools/vision.mjs';
import {restore} from '../tools/restoration.mjs';

const W=160,H=96;
const page=()=>new Uint8ClampedArray(W*H*4).fill(255);
function fill(p,[x,y,w,h],value) {
  for(let j=y;j<y+h;j++) for(let i=x;i<x+w;i++) p.fill(value,(j*W+i)*4,(j*W+i)*4+3);
}

test('Ordena quadros e encontra a legenda invertida',async()=>{
  const p=page();
  fill(p,[10,10,56,72],0);fill(p,[15,15,46,62],255);
  fill(p,[99,10,48,72],0);fill(p,[112,33,19,16],255);
  const old=p.slice();
  const {panels,regions,protect}=await analyze(p,W,H);
  assert.equal(panels.length,2);
  assert.ok(panels[0].box[0]>panels[1].box[0]);
  const caption=regions.find(r=>r.inverse);
  assert.equal(caption.type,'caption');
  assert.equal(caption.panel,1);
  assert.ok(caption.flags.includes('ocr-missing'));
  assert.ok(protect.length);
  assert.deepEqual(old,p);
});

test('Protege rabichos e sinaliza furigana e leituras de baixa confiança',async()=>{
  const p=page();
  fill(p,[12,12,70,70],0);fill(p,[12,12,70,55],255);fill(p,[42,67,8,15],255);
  for(const y of [21,35,49]) {fill(p,[31,y,10,10],0);fill(p,[45,y,4,4],0);}
  const box=[12,12,70,70],masks=[[28,18,24,44]];
  const {regions,protect}=await analyze(p,W,H,{adapters:{
    panels:()=>[[0,0,W,H]],detect:()=>[{box,masks}],ocr:({box})=>({text:box[2]===4?'よみ':'文字',confidence:42})
  }});
  const [r]=regions;
  assert.deepEqual(r.tail,[42,67,8,15]);
  assert.deepEqual(r.body,[12,12,70,55]);
  assert.deepEqual(r.ruby,[45,21,4,32]);
  assert.ok(protect.includes(r.tail));
  assert.equal(r.ocr.ruby.text,'よみ');
  assert.equal(r.inkMasks.length,6);
  assert.ok(r.flags.includes('ocr-uncertain'));
  assert.ok(r.review);
});

test('Recusa retângulos fora da página e sinaliza tinta protegida',async()=>{
  const p=page();
  await assert.rejects(analyze(p,W,H,{adapters:{detect:()=>[{box:[0,0,W+1,3]}]}}));
  fill(p,[30,33,6,8],0);
  const {regions}=await analyze(p,W,H,{candidates:[{box:[10,10,56,56],masks:[[26,26,24,24]]}],protect:[[32,33,3,3]]});
  assert.ok(regions[0].flags.includes('protected'));
  assert.equal(regions[0].inkMasks.length,0);
});

test('Une pontas opostas sem alterar pixels protegidos ou alfa',()=>{
  const p=page(),guard=new Uint8Array(W*H);
  fill(p,[10,28,60,2],0);fill(p,[26,22,12,16],98);
  guard[28*W+29]=2;p[(28*W+29)*4+3]=144;
  const report=restore(p,W,H,[26,22,12,16],{method:'lines'},guard);
  assert.equal(report.bridges,1);
  assert.equal(p[(28*W+31)*4],0);
  assert.equal(p[(28*W+29)*4],98);
  assert.equal(p[(28*W+29)*4+3],144);
  assert.equal(p[(25*W+31)*4],255);
  assert.throws(()=>restore(p,W,H,[100,10,18,20],{method:'lines'}));
});

test('Encontra amostra compatível e restaura só a tinta selecionada',()=>{
  const p=page(),box=[23,20,6,6];
  for(let j=0;j<H;j++) for(let i=0;i<W;i++) fill(p,[i,j,1,1],(i%5)*30+(j%4)*8);
  const src=p.slice();fill(p,box,1);
  const k=22*W+25;
  const result=restore(p,W,H,box,{method:'patch',radius:12},undefined,new Set([k]));
  assert.equal(result.error,0);
  assert.equal(result.pixels,1);
  assert.equal(p[k*4],src[k*4]);
  assert.equal(p[(k+1)*4],1);
  assert.throws(()=>restore(p,W,H,box,{method:'patch',radius:3}));
  assert.throws(()=>restore(p,W,H,box,{method:'tone',tile:box}));
  const tone=restore(p,W,H,box,{method:'tone',tile:[81,10,15,12]});
  assert.equal(tone.tone.phase.error,0);
  assert.deepEqual(p,src);
});

test('Restaura fundos lisos e degradês e recusa dados inválidos',()=>{
  const p=page(),box=[30,10,20,20];
  restore(p,W,H,box,{method:'solid',color:[84,80,90]});
  assert.deepEqual([...p.slice((10*W+30)*4,(10*W+30)*4+4)],[84,80,90,255]);
  restore(p,W,H,box,{method:'gradient'});
  assert.deepEqual(p,page());
  assert.throws(()=>restore(p,W,H,box,{method:'solid',color:[300,20,10]}));
  assert.throws(()=>restore(p,W,H,box,{method:'unknown'}));
});
