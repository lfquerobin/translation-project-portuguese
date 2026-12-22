import test from 'node:test';
import assert from 'node:assert/strict';
import {fit} from '../tools/layout.mjs';

const lines=['É…','VOCÊ','AQUI?'];
const region={box:[20,20,160,240],lines,text:lines.join(' '),size:24,min:24};
const pixels=Buffer.alloc(200*280*4,255);
for(let y=80;y<122;y++) pixels.fill(0,4*(y*200+20),4*(y*200+58));

const ctx={
  measureText(text) {
    const [asc,desc,width]=text==='É…' ? [24.625,.125,46] :
      text==='VOCÊ' ? [24.25,.625,73] : [19.25,4.125,76];
    return {width,actualBoundingBoxLeft:0,actualBoundingBoxRight:width,
      actualBoundingBoxAscent:asc,actualBoundingBoxDescent:desc};
  }
};

test('Alinha quebras fixas com métricas fracionárias dentro do contorno',()=>{
  const rows=fit(ctx,pixels,200,region,{}).lines;
  assert.deepEqual(rows.map(row=>row.str),lines);
  const [a,b,c]=rows;
  assert.equal(b.y-a.y,c.y-b.y);
  assert.ok(a.bounds[0]>=58);
  for(const row of rows) {
    const [x,y,w,h]=row.bounds;
    const m=ctx.measureText(row.str);
    assert.equal(x+w/2,100);
    assert.equal(b.y-a.y,h);
    assert.ok(row.y-m.actualBoundingBoxAscent>=y);
    assert.ok(row.y+m.actualBoundingBoxDescent<=y+h);
  }
});

test('Rejeita quebras fixas sem espaço para o alinhamento',()=>{
  const r={...region,box:[20,20,160,86],padding:0};
  assert.throws(()=>fit(ctx,pixels,200,r,{}),/Texto não cabe/);
});
