import test from 'node:test';
import assert from 'node:assert/strict';
import {repairField,texture,isolate,background} from '../tools/art.mjs';

const W=64;
function page(value) {
  const p=new Uint8ClampedArray(W*W*4).fill(255);
  for(let k=0;k<W*W;k++) for(let c=0;c<3;c++) p[4*k+c]=value(k%W,k>>6,c);
  return p;
}

test('Restaura degradê curvo sem arrastar traços protegidos ou picos',()=>{
  const value=(x,y,c)=>50+c*10+(x-8)**2+(y-8)**2;
  const p=page(value),guard=new Uint8Array(W*W);
  for(let y=5;y<=11;y++) p.fill(0,4*(W*y+5),4*(W*y+12));
  p.fill(0,4*(W*4+8),4*(W*4+8)+3);
  guard[W*8+4]=2;
  p.fill(0,4*(W*8+4),4*(W*8+4)+3);
  const copy=p.slice(),sample=repairField(p,W,[5,5,7,7],guard);
  for(let y=5;y<=11;y++) for(let x=5;x<=11;x++) for(let c=0;c<3;c++)
    assert.ok(Math.abs(sample(x,y,c)-value(x,y,c))<=1.01);
  assert.deepEqual(p,copy);
  p.fill(240); p.fill(0,4*(W*4+4),4*(W*4+4)+3);
  assert.equal(repairField(p,W,[5,5,7,7],guard)(8,8,1),240);
});

test('Usa bordas opostas restantes e recusa uma borda totalmente protegida',()=>{
  const p=page((x,y)=>x+y),guard=new Uint8Array(W*W);
  guard.fill(2,W*4+4,W*4+13);
  assert.equal(repairField(p,W,[5,5,7,7],guard)(8,8,1),16);
  guard.fill(2);
  assert.throws(()=>repairField(p,W,[5,5,7,7],guard),/bord|border/);
});

test('Alinha a borda externa e descarta ciclos incompletos da retícula',()=>{
  const dot=(x,y)=>(x%4)*40+(y%3)*12;
  const p=page(dot),erased=new Set();
  for(let y=7;y<25;y++) for(let x=9;x<28;x++){
    const k=y*W+x;
    erased.add(k);
    p.fill(0,4*k,4*k+3);
  }
  const tone=texture(p,W,[9,7,19,18],[41,34,11,10],erased);
  assert.deepEqual(tone.tileSize,[8,9]);
  assert.equal(tone.samples,74);
  assert.equal(tone.phase.error,0);
  assert.equal(tone.review,false);
  for(const k of erased) assert.equal(p[tone.offset(k%W-9,(k>>6)-7)],dot(k%W,k>>6));
});

test('Sinaliza estimativa de fase sem vizinhos visíveis',()=>{
  const tone=texture(page(()=>255),W,[3,4,12,12],[25,20,8,8],new Set());
  assert.equal(tone.review,true);
  assert.equal(tone.samples,0);
});

test('Mantém proteção explícita e impede o vazamento da seleção na linha seguinte',()=>{
  const p=page(()=>255),guard=new Uint8Array(W*W);
  guard[20]=2;
  p.fill(0,4*20,4*20+3);
  p.fill(0,4*63,4*63+3);
  const {selected}=isolate(p,W,W,[0,0,W,4],false,guard,new Set());
  assert.equal(guard[20],2);
  assert.ok(selected.has(63) && !selected.has(64));
  assert.deepEqual(background(p,W,selected,false),[255,255,255]);
});

test("Distingue halo de compressão de fundo cinza",()=>{
  for(const inverse of [true,false]) {
    const ink=new Set([10*W+10]), box=[5,5,11,11];
    const flat=inverse?0:255, gray=inverse?6:249;
    const p=page(()=>gray);
    assert.deepEqual(background(p,W,ink,inverse,box),[gray,gray,gray]);
    const q=page((x,y)=>x===5||x===15||y===5||y===15 ? flat : gray);
    assert.deepEqual(background(q,W,ink,inverse,box),[flat,flat,flat]);
  }
});
