import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { prepareEffect } from '../tools/effects.mjs';

const {GlobalFonts}=createRequire(import.meta.url)('@napi-rs/canvas');
const font=['DejaVu Sans','Liberation Sans','Arial','Noto Sans'].find(name=>GlobalFonts.families.some(f=>f.family===name));
assert.ok(font);
const width=280,height=220;
function render(style={},selection={},protect=[]) {
  const data=new Uint8ClampedArray(width*height*4);
  for(let i=3;i<data.length;i+=4) data[i]=255;
  for(let y=10;y<15;y++) data.fill(255,(y*width+10)*4,(y*width+15)*4);
  const part={text:'BUM!',font,frame:[50,40,180,140],fill:'#ffffff',edge:'#000000',...style};
  const group={inverse:true,seeds:[[12,12]],limit:25,grow:0,...selection};
  const region={role:'effect',text:part.text,effect:{area:[0,0,width,height],ink:[group],parts:[part],protect}};
  const mask=()=>new Uint8Array(width*height);
  const owner=mask();
  const fx=prepareEffect(region,{}, {width,height,data},data.slice(),mask(),owner,1,b=>b,null,mask());
  return {...fx,owner,data};
}

test('Mantém a proporção e o contorno em pixels da página',()=>{
  const {svg,report,owner}=render({italic:true,weight:700,outline:5});
  const style=report.lettering[0];
  assert.equal(style.fit,'contain');
  assert.equal(style.scale[0],style.scale[1]);
  assert.match(svg,/font-weight="700" font-style="italic"/);
  assert.ok(Math.abs(Number(svg.match(/stroke-width="([^"]+)"/)[1])*style.scale[0]-10)<1e-6);
  const ys=[];
  for(let k=0;k<owner.length;k++) if(owner[k]&2) ys.push(Math.floor(k/width));
  assert.ok(ys.length>0 && Math.min(...ys)>45 && Math.max(...ys)<175);
  const stretched=render({fit:'stretch'}).report.lettering[0];
  assert.notEqual(stretched.scale[0],stretched.scale[1]);
});

test('Seleciona tinta clara sem apagar o fundo nem invadir áreas protegidas',()=>{
  const {data,report,owner}=render({angle:-18});
  assert.equal(report.erased,25);
  assert.equal(owner[12*width+12],1);
  assert.equal(data[(12*width+12)*4],0);
  assert.equal(owner[12*width+9],0);
  assert.throws(()=>render({}, {limit:24}));
  assert.throws(()=>render({}, {seeds:[[16,12]]}));
  assert.throws(()=>render({}, {}, [[11,11,1,1]]));
  assert.throws(()=>render({}, {}, [[50,50,180,120]]));
});

test('Recusa estilos inválidos e efeitos cortados pela rotação',()=>{
  for(const style of [{weight:750},{italic:'yes'},{fit:'cover'},{outline:70},
    {frame:[50,0,180,70],angle:45}]) assert.throws(()=>render(style));
  assert.throws(()=>render({}, {inverse:'yes'}));
});
