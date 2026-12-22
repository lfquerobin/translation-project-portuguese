import {reader} from './studio.mjs';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);

// Aceite apenas funções fornecidas pelo código e dispense nomes de módulos da ficha.
export async function recognize(regions,{models,canvas,adapters={},base=process.cwd()}) {
  const workers=new Map();
  async function read(region,box,orientation) {
    if(adapters.ocr) return adapters.ocr({canvas,box,inverse:region.inverse,orientation});
    if(!canvas) throw Error('Falta tela para OCR');
    if(!workers.has(orientation))
      workers.set(orientation,await reader({ocr:{dir:models,horizontal:orientation==='horizontal'}},base));
    let image=canvas;
    if(region.inverse) {
      const [x,y,w,h]=box;
      image=require('@napi-rs/canvas').createCanvas(w,h);
      const ctx=image.getContext('2d'),pixels=canvas.getContext('2d').getImageData(x,y,w,h);
      for(let k=0;k<pixels.data.length;k++) if(k%4!==3) pixels.data[k]=255-pixels.data[k];
      ctx.putImageData(pixels,0,0);
      box=[0,0,w,h];
    }
    return workers.get(orientation).read(image,box);
  }
  try {
    for(const region of regions) {
      if(!adapters.ocr && (!models || models==='-')) {region.flags.push('ocr-missing');continue;}
      const result=await read(region,region.textBox,region.orientation);
      if(!result || typeof result!=='object') throw Error('Resultado de OCR inválido');
      const text=String(result.text??'').trim();
      const confidence=Number.isFinite(result.confidence)?Math.max(0,Math.min(100,result.confidence)):null;
      region.ocr={text,confidence,japanese:!!result.japanese};
      if(!text || confidence===null || confidence<75) region.flags.push('ocr-uncertain');
      if(region.ruby) {
        const ruby=await read(region,region.ruby,region.orientation);
        region.ocr.ruby={text:String(ruby?.text??'').trim(),confidence:ruby?.confidence??null};
        region.flags.push('ruby-reading');
      }
    }
  } finally {
    await Promise.all([...workers.values()].map(worker=>worker.stop()));
  }
}
