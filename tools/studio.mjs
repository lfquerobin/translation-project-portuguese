import { readFileSync,writeFileSync,mkdirSync } from 'node:fs';
import { join,resolve } from 'node:path';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';

const require=createRequire(import.meta.url);
const assets=[
  [
    "bangers-Bangers-Regular.ttf",
    "4160A7311DE9342674CCE9160CDE9FCBB30F48190397D86FF1B70B455AF65824"
  ],
  [
    "comicneue-ComicNeue-Bold.ttf",
    "3E7E5FCCFD7E0788F317B43312151C1BD5CF058C9697A8D83EAC3939050BD61E"
  ],
  [
    "comicneue-ComicNeue-Italic.ttf",
    "E06BFD1552F5C9464C5665733FFD69239B0593885DBB9E059688A5900F78CF98"
  ],
  [
    "comicneue-ComicNeue-Regular.ttf",
    "A0EE5A37C8B27C4DB0700137D928598B1E23B0089E1546A8961909176B779360"
  ],
  [
    "bangers-OFL.txt",
    "630DD5A307C0657B094D324E069B390EDF90182FE5003639E06C02A0E5769AF7"
  ],
  [
    "comicneue-OFL.txt",
    "7C38A22E5878E60FE423360553E63DD7BE23D29F1F60336034935DBFC96E8320"
  ],
  [
    "jpn_vert.traineddata",
    "BF1E2640954691797E2DC14F38533E601B59EE37958698AE0F0B81DC6F09C71B"
  ],
  [
    "jpn.traineddata",
    "1F5DE9236D2E85F5FDF4B3C500F2D4926F8D9449F28F5394472D9E8D83B91B4D"
  ]
];
function check(name,data) {
  if(createHash('sha256').update(data).digest('hex').toUpperCase()!==assets.find(a=>a[0]===name)[1])
    throw Error('SHA256 '+name);
  return data;
}

export async function download(dir) {
  mkdirSync(dir);
  for(const [name] of assets) {
    const url=name.endsWith('.traineddata')?'tesseract-ocr/tessdata_fast/main/'+name:
      'google/fonts/main/ofl/'+name.replace('-','/');
    const response=await fetch('https://raw.githubusercontent.com/'+url);
    if(!response.ok) throw Error(String(response.status));
    writeFileSync(join(dir,name),check(name,Buffer.from(await response.arrayBuffer())),{flag:'wx'});
  }
}

export function configure(book,base,fonts,save) {
  if(book.pack) {
    for(const [name] of assets) {
      if(name.endsWith('.traineddata')) continue;
      const data=check(name,readFileSync(resolve(base,book.pack,name)));
      if(name.endsWith('.ttf') && !fonts.register(data)) throw Error(name);
      save(name,data);
    }
    book.fonts={dialogue:'Comic Neue',shout:'Bangers',effect:'Bangers',thought:'Comic Neue',
      hesitation:'Comic Neue',whisper:'Comic Neue',narration:'Comic Neue',...book.fonts};
  }
  const history=book.memory?JSON.parse(readFileSync(resolve(base,book.memory),'utf8')):{};
  const effects=history.effects??[], terms=history.terms??[], sequence=[], warnings=[];
  book.speakers={...history.speakers,...book.speakers};
  for(const [i,page] of book.pages.entries()) for(const [j,r] of page.regions.entries()) {
    const at=[book.title,i+1,j+1],source=r.source??'';
    if(r.effect) {
      const e=r.effect;
      if(e.use) {
        const m=effects.find(v=>v.id===e.use);
        if(!m || m.text!==r.text || e.parts) throw Error('effect.use '+e.use);
        const [x,y,w,h]=e.area,[l,t,u,v]=m.area;
        const scale=Math.min(w/u,h/v);
        const coord=(n,i)=>+(i%2? y+(h-v*scale)/2+(n-t)*scale : x+(w-u*scale)/2+(n-l)*scale).toFixed(3);
        e.parts=m.parts.map(p=>{
          let i=0;
          const q={...p,outline:(p.outline??4)*scale,stroke:(p.stroke??0)*scale};
          if(p.path) q.path=p.path.replace(/-?\d*\.?\d+/g,n=>coord(Number(n),i++));
          else q.frame=p.frame.map((n,j)=>Math.round(j<2?coord(n,j):n*scale));
          return q;
        });
      }
      const id=e.id??at.join('/');
      if(effects.some(v=>v.id===id)) throw Error('effect.id '+id);
      if(effects.some(v=>v.source===source && v.text!==r.text)) warnings.push({at,source,review:'effect'});
      effects.push({id,at,source,text:r.text,area:e.area,parts:e.parts,style:e.style,alternatives:e.alternatives,context:r.context,use:e.use});
    }
    const voice=Object.hasOwn(book.speakers,r.speaker)?book.speakers[r.speaker]:null;
    if(r.speaker && !voice) {
      warnings.push({at,speaker:r.speaker});
      Object.defineProperty(book.speakers,r.speaker,{value:{at,review:true},enumerable:true});
    }
    if(voice?.avoid?.some(word=>r.text.toLowerCase().includes(word.toLowerCase())))
      warnings.push({at,speaker:r.speaker,review:'voice'});
    r.role??=r.emotion??voice?.role;
    r.font??=voice?.fonts?.[r.role??'dialogue']??voice?.font;
    for(const match of source.matchAll(/([\p{Script=Han}]+)[（(]([\p{Script=Katakana}\p{Script=Hiragana}ー]+)[）)]/gu)) {
      const [,name,ruby]=match;
      if(!terms.some(t=>t.source===name && t.ruby===ruby)) terms.push({source:name,ruby,at});
    }
    for(const term of r.terms??[]) {
      if(!term.source || !term.text) throw Error('terms');
      const prior=terms.find(t=>t.source===term.source && t.text && t.text!==term.text);
      if(prior) warnings.push({at,term,prior});
      if(!terms.some(t=>t.source===term.source && t.text===term.text)) terms.push({...term,at});
    }
    sequence.push({at,source,text:r.text,speaker:r.speaker,voice:voice?.voice,role:r.role,context:r.context});
  }
  const vocabulary=new Map();
  for(const item of sequence) {
    for(const token of new Set(item.source.match(/[\p{Script=Han}]{2,}|[\p{Script=Katakana}ー]{2,}/gu)??[])) {
      if(!vocabulary.has(token)) vocabulary.set(token,[]);
      vocabulary.get(token).push(item.at);
    }
  }
  const candidates=[...vocabulary].filter(([token,uses])=>uses.length>1 &&
    !terms.some(t=>t.source===token || t.ruby===token)).map(([source,uses])=>({source,uses}));
  for(const t of terms) for(const item of sequence) if(item.source.includes(t.source) && t.text &&
    !item.text.toLowerCase().includes(t.text.toLowerCase())) warnings.push({at:item.at,term:t});
  save('memory.json',JSON.stringify({speakers:book.speakers,terms,candidates,effects,
    previous:history.sequence?.slice(-2),sequence,warnings},null,2));
}

export async function reader(book,base) {
  if(!book.ocr) return {};
  const lang=book.ocr.horizontal?'jpn':'jpn_vert',langPath=resolve(base,book.ocr.dir);
  const name=lang+'.traineddata';
  check(name,readFileSync(join(langPath,name)));
  const worker=await require('tesseract.js').createWorker(lang,1,{langPath,gzip:false,cacheMethod:'none'});
  return {
    stop:()=>worker.terminate(),
    async read(canvas,box) {
      const [x,y,w,h]=box;
      const pixels=canvas.getContext('2d').getImageData(x,y,w,h).data;
      if(!pixels.some((value,i)=>i%4===0 && value<128)) return {blank:true,japanese:false};
      const crop=require('@napi-rs/canvas').createCanvas(w*2,h*2);
      crop.getContext('2d').drawImage(canvas,x,y,w,h,0,0,w*2,h*2);
      const {data:{text,confidence}}=await worker.recognize(crop.toBuffer('image/png'),{tessedit_pageseg_mode:lang==='jpn'?'6':'5'});
      return {text,confidence,japanese:/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}]/u.test(text)};
    }
  };
}
