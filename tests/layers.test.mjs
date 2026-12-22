import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { prepareEffect } from '../tools/effects.mjs';

import { exportLayers } from '../tools/layers.mjs';
const {createCanvas,loadImage,GlobalFonts}=createRequire(import.meta.url)('@napi-rs/canvas');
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


const Zip=createRequire(import.meta.url)('jszip');
const style={curve:20,perspective:.3,weights:[400,500,700,900],outer:{width:2,color:'#ee4242'},angle:-6};
test('Projeta curvas vetoriais e preserva o contorno externo',()=>{
  const result=render(style);
  assert.match(result.svg,/<path fill-rule="nonzero"/);
  assert.doesNotMatch(result.svg,/<text/);
  assert.match(result.svg,/stroke="#ee4242"/);
  assert.deepEqual(result.report.lettering[0].weights,style.weights);
  const image=s=>render(s).layer.toBuffer('image/png');
  assert.notDeepEqual(image(style),image({...style,curve:0}));
  assert.notDeepEqual(image(style),image({...style,perspective:0}));
  assert.notDeepEqual(image(style),image({...style,weights:[400,400,400,400]}));
  for(const invalid of [{weights:[900]}, {curve:500}, {perspective:1}, {outer:{width:-1}}])
    assert.throws(()=>render(invalid));
});

test('Exporta um arquivo OpenRaster com camadas, fundo e texto editáveis no SVG',async()=>{
  const effect=render(style);
  const c=createCanvas(width,height),ctx=c.getContext('2d');
  ctx.fillStyle='black';ctx.fillRect(0,0,width,height);
  ctx.fillStyle='white';ctx.fillRect(10,10,5,5);
  const before=new Uint32Array(ctx.getImageData(0,0,width,height).data.buffer);
  ctx.fillStyle='black';ctx.fillRect(10,10,5,5);
  const clean=c.toBuffer('image/png').toString('base64');
  const item={index:2,family:font,weight:700,italic:false,size:18,lines:[{x:60,y:200,str:'A & B'}]};
  const page={regions:[{role:'effect'},{box:[40,176,160,44],inverse:true}]};
  ctx.font='700 18px "'+font+'"';ctx.fillStyle='white';ctx.fillText('A & B',60,200);
  ctx.drawImage(effect.layer,0,0);
  const png=c.toBuffer('image/png');
  const result=await exportLayers({W:width,H:height,clean,page,report:[effect.report,item],effects:[effect],before,png});
  const zip=await Zip.loadAsync(result['layers.ora']);
  assert.equal(await zip.file('mimetype').async('string'),'image/openraster');
  assert.deepEqual(await zip.file('mergedimage.png').async('nodebuffer'),png);
  assert.equal(JSON.parse(result['layers.json']).cleanupPixels,25);
  assert.match(result['layers.svg'],/A &amp; B/);
  assert.match(result['layers.svg'],/id="effect-1"/);
  const xml=await zip.file('stack.xml').async('string');
  const visible=Array.from(xml.matchAll(/<layer [^>]*src="([^"]+)"[^>]*visibility="visible"/g),m=>m[1]);
  assert.equal(visible.length,4);
  const merged=createCanvas(width,height).getContext('2d');
  for(const layer of visible.reverse()) merged.drawImage(await loadImage(await zip.file(layer).async('nodebuffer')),0,0);
  assert.deepEqual(merged.getImageData(0,0,width,height).data,ctx.getImageData(0,0,width,height).data);
});

test('Separa nove camadas sem alterar a composição visível',async()=>{
  const c=createCanvas(width,height),ctx=c.getContext('2d');
  ctx.fillStyle='#fff';ctx.fillRect(0,0,width,height);
  ctx.fillStyle='#000';ctx.fillRect(5,5,3,3);ctx.fillRect(104,14,2,4);
  const before=new Uint32Array(ctx.getImageData(0,0,width,height).data.buffer);
  ctx.fillStyle='#fff';ctx.fillRect(5,5,3,3);
  ctx.fillStyle='#ccc';ctx.fillRect(104,14,2,4);
  const clean=c.toBuffer('image/png').toString('base64');
  const report=['dialogue','caption'].map((role,i)=>({role,index:i+1,family:font,weight:700,
    italic:false,size:18,lines:[{x:20,y:60+110*i,str:i?'Brisa':'Oi!'}],audit:{review:!i}}));
  const page={regions:[{box:[0,0,90,100],masks:[[3,3,10,10]]},
    {box:[0,100,200,100],restoration:{method:'gradient'},masks:[[100,10,12,12]]}],
    layerCorrections:[{box:[1,2,3,4],color:'#113355'}]};
  ctx.fillStyle='#000';ctx.font='700 18px "'+font+'"';
  ctx.fillText('Oi!',20,60);ctx.fillText('Brisa',20,170);
  const png=c.toBuffer('image/png');
  const opts={W:width,H:height,clean,page,report,effects:[],before,png,detailed:true};
  const result=await exportLayers(opts);
  const zip=await Zip.loadAsync(result['layers.ora']);
  const info=JSON.parse(result['layers.json']);
  assert.equal(info.planes.length,9);
  assert.equal(info.cleanupPixels,17);
  assert.equal(info.restoredPixels,8);
  assert.equal(info.reviewCount,1);
  const xml=await zip.file('stack.xml').async('string');
  assert.equal(xml.match(/<layer /g).length,9);
  const visible=Array.from(xml.matchAll(/<layer [^>]*src="([^"]+)"[^>]*visibility="visible"/g),m=>m[1]);
  assert.equal(visible.length,6);
  const merged=createCanvas(width,height).getContext('2d');
  const load=async path=>loadImage(await zip.file(path).async('nodebuffer'));
  for(const entry of visible.reverse()) merged.drawImage(await load(entry),0,0);
  assert.deepEqual(merged.getImageData(0,0,width,height).data,ctx.getImageData(0,0,width,height).data);
  async function alpha(id) {
    merged.clearRect(0,0,width,height);
    merged.drawImage(await load('data/'+id+'.png'),0,0);
    const data=merged.getImageData(0,0,width,height).data;
    return data.filter((b,i)=>i%4===3 && b>0).length;
  }
  assert.equal(await alpha('masks'),17);
  assert.equal(await alpha('restoration'),8);
  assert.equal(await alpha('cleanup'),9);
  assert.equal(await alpha('corrections'),12);
  for(const id of ['review','narration','dialogue']) assert.ok(await alpha(id)>0);
  page.layerCorrections[0].box[0]=-1;
  await assert.rejects(exportLayers(opts),/layerCorrections/);
});
