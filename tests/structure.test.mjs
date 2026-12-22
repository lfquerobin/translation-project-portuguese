import {test} from 'node:test';
import assert from 'node:assert/strict';
import {structuralInk,edgeTangents,continuation,speedStrokes,referencePatch,uncertainty} from '../tools/structure.mjs';
import {trace} from '../tools/revision.mjs';

const W=33,H=29,at=(x,y)=>y*W+x;
function fixture(){
  const p=new Uint8ClampedArray(W*H*4).fill(255),mask=new Set(),guard=new Uint8Array(W*H);
  for(let y=9;y<20;y++)for(let x=11;x<22;x++)mask.add(at(x,y));
  const ink=(x,y)=>p.fill(0,4*at(x,y),4*at(x,y)+3);
  return {p,mask,guard,ink,args:[p,W,H,mask,guard]};
}

test('structure / crossing art, isolated spots, guards and reverse polarity',()=>{
  const {args,guard,p,ink}=fixture();
  for(let x=2;x<30;x++)ink(x,12);
  ink(14,16);ink(15,17);ink(20,16);guard[at(20,16)]=2;
  const m=structuralInk(...args);
  assert.equal(m.crossing.size,11);
  assert.deepEqual(m.isolated,new Set([at(14,16),at(15,17)]));
  assert.deepEqual([...m.protectedPixels],[at(20,16)]);
  for(let i=0;i<p.length;i++)if(i%4!==3)p[i]=255-p[i];
  assert.deepEqual(structuralInk(...args,{inverse:true}),m);
});

test('structure / exterior tangent reconstruction across a diagonal, clipped by trace',()=>{
  const {args,ink,p,mask}=fixture();
  for(let x=3;x<30;x++)if(!mask.has(at(x,x-2)))ink(x,x-2);
  const ends=edgeTangents(...args);
  assert.equal(ends.length,2);
  assert.ok(ends.every(a=>a.coherence>.99&&!a.review));
  assert.ok(Math.abs(ends[0].tangent[0]-Math.SQRT1_2)<1e-6);
  const before=p.slice();
  trace(p,W,H,mask,[continuation(...ends)]);
  assert.equal(p[4*at(16,14)],0);
  for(let i=0;i<p.length;i++)if(!mask.has(i>>2)||i%4===3)assert.equal(p[i],before[i]);
  assert.throws(()=>continuation(ends[0],{...ends[1],tangent:[1,1]}),/orientation/);
});

test('structure / ambiguous or protected terminals cannot supply an inferred join',()=>{
  const {args,ink,guard}=fixture();
  ink(10,14);ink(22,14);
  const ends=edgeTangents(...args);
  assert.ok(ends[0].review);
  assert.throws(()=>continuation(...ends),/ambiguous/);
  guard[at(22,14)]=1;
  assert.equal(edgeTangents(...args).length,1);
});

test('structure / parallel and radial strokes respect focus and length',()=>{
  const starts=[[4,5],[5,9]];
  const lines=speedStrokes(starts,{direction:[3,4],length:10});
  assert.deepEqual(lines.map(l=>l.points[3]),[[10,13],[11,17]]);
  const rays=speedStrokes(starts,{focus:[14,5],length:10});
  assert.deepEqual(rays.map(l=>l.points[3]),[[14,5],[14,5]]);
  assert.throws(()=>speedStrokes(starts,{direction:[1,0],focus:[2,2],length:2}));
  assert.throws(()=>speedStrokes(starts,{direction:[0,0],length:2}));
});

function reference(){
  const data=new Uint8ClampedArray(15*15*4).fill(255);
  for(let x=0;x<15;x++)for(let y=0;y<15;y++)data.set([x*10,y*10,15],4*(y*15+x));
  return {data,width:15,height:15,box:[2,2,11,11],from:[[7,7],[9,7]],to:[[16,14],[16,18]]};
}

test('structure / rotated, scaled panel with bilinear interpolation and protected destination',()=>{
  const {args,guard,p}=fixture(),r=reference();
  guard[at(16,14)]=1;p[4*at(17,15)+3]=57;
  const z=referencePatch(...args,r);
  assert.equal(z.angle,90);assert.equal(z.scale,2);assert.equal(z.pixels,120);
  assert.deepEqual([...z.p.slice(4*at(17,15),4*at(17,15)+4)],[75,65,15,57]);
  assert.equal(z.p[4*at(16,14)],255);assert.equal(z.p[4*at(22,14)],255);
  assert.equal(p[4*at(17,15)],255);
});

test('structure / reject unapproved samples, missing anchors and clipped reference',()=>{
  const {args}=fixture(),r=reference();
  assert.throws(()=>referencePatch(...args,{...r,to:undefined}),/anchors/);
  assert.throws(()=>referencePatch(...args,{...r,from:[[7,7],[7,7]]}),/direction/);
  assert.throws(()=>referencePatch(...args,{...r,box:[6,6,4,4]}),/sample/);
  r.sourceGuard=new Uint8Array(225);r.sourceGuard[7*15+7]=1;
  assert.throws(()=>referencePatch(...args,r),/sample/);
});

test('structure / risk confined to mask and sensitive to depth, contrast and guards',()=>{
  const {args,guard,mask,ink}=fixture(),center=at(16,14),edge=at(11,14);
  const risk=uncertainty(...args);
  assert.ok(risk instanceof Uint8Array&&risk.length===W*H);
  assert.ok(risk[center]>risk[edge]);
  for(let k=0;k<risk.length;k++)if(!mask.has(k))assert.equal(risk[k],0);
  ink(10,14);
  assert.ok(uncertainty(...args)[edge]>risk[edge]);
  guard[at(10,14)]=1;guard[center]=3;
  const protectedRisk=uncertainty(...args);
  assert.ok(protectedRisk[edge]>=200);assert.equal(protectedRisk[center],255);
});

test('structure / page edges do not wrap rows, unsupported selection has maximal risk',()=>{
  const {p,guard}=fixture();
  const k=at(0,10);guard[k-1]=1;
  assert.equal(uncertainty(p,W,H,new Set([k]),guard)[k],180);
  guard.fill(1);guard[k]=0;
  assert.equal(uncertainty(p,W,H,new Set([k]),guard)[k],255);
  assert.ok(uncertainty(p,W,H,new Set(),guard).every(x=>!x));
  assert.throws(()=>uncertainty(p,W,H,new Set([-1]),guard),/index/);
});
