import {createRequire} from 'node:module';
import {readFileSync,writeFileSync,appendFileSync,mkdirSync,existsSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
const {createCanvas,loadImage}=createRequire(import.meta.url)('@napi-rs/canvas');
const digest=b=>createHash('sha256').update(b).digest('hex');
const json=file=>JSON.parse(readFileSync(file,'utf8').replace(/^\uFEFF/,''));
const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const round=n=>Math.round(n*10000)/10000;
const valid=id=>typeof id==='string' && /^[A-Za-z0-9_-]{1,100}$/.test(id);
function layout(dir) {
  const list=json(join(dir,'layout.json'));
  const pages=new Map();
  if(!Array.isArray(list)||!list.length) throw Error('Diagramação vazia');
  for(const page of list) {
    if(!valid(page.id)||pages.has(page.id)||!Array.isArray(page.report)) throw Error('ID ou relatório inválido');
    pages.set(page.id,page);
  }
  return pages;
}
function metrics(page,flags) {
  if(!page) return null;
  const sizes=[],scores=[];
  let kept=0,reviews=0,effects=0,residual=0,corrected=0;
  if(page.outsideRegions>0) flags.add('reported-outside');
  for(const region of page.report) {
    if(region.keep) {kept++;flags.add('kept');}
    if(region.role==='effect') effects++;
    if(region.audit?.review || region.optimization?.review) {reviews++;flags.add('manual-review');}
    if(region.audit?.residual>0) {residual+=region.audit.residual;flags.add('residual');}
    if(region.audit?.clean?.japanese) flags.add('ocr-residual');
    if(region.tones?.some(t=>t.review)) flags.add('tone');
    if(region.optimization?.corrected) corrected++;
    if(Number.isFinite(region.size)) sizes.push(region.size);
    if(Number.isFinite(region.optimization?.score)) scores.push(region.optimization.score);
    for(const warning of region.optimization?.warnings??[]) flags.add('layout-'+warning);
  }
  return {regions:page.report.length,kept,reviews,effects,residual,corrected,
    minSize:sizes.length?Math.min(...sizes):null,
    meanLayoutScore:scores.length?round(scores.reduce((s,n)=>s+n,0)/scores.length):null};
}
function checkText(before,after,page,flags) {
  if(!after) return;
  const text=r=>(r?.text??r?.lines?.map(l=>l.str).join(' ')??'').replace(/\s+/gu,'').normalize('NFC');
  const prior=new Map((before?.report??[]).map((r,i)=>[r.index??i+1,r]));
  const current=new Map(after.report.map((r,i)=>[r.index??i+1,r]));
  if(current.size!==after.report.length) flags.add('duplicate-region');
  for(const [i,r] of prior) {
    const next=current.get(i);
    if(!next) {flags.add('missing-region');continue;}
    if(text(r)!==text(next)) flags.add('changed-text');
    if(!r.keep&&next.keep) flags.add('newly-kept');
    if(next.size<r.size*.85) flags.add('smaller-type');
  }
  if(page?.regions) for(const [i,r] of page.regions.entries()) {
    const next=current.get(i+1);
    if(!next) flags.add('missing-region');
    else if(r.text && text(r).toUpperCase()!==text(next).toUpperCase()) flags.add('sheet-text');
  }
}
async function load(dir,id) {
  const file=join(dir,id+'.png');
  if(!existsSync(file)) return null;
  const bytes=readFileSync(file);
  if(bytes.length<24||bytes.subarray(0,8).toString('hex')!=='89504e470d0a1a0a'||
     bytes.readUInt32BE(16)*bytes.readUInt32BE(20)>50000000) throw Error('PNG inválido '+id);
  const image=await loadImage(bytes);
  return {image,hash:digest(bytes),bytes};
}

function scope(page,W,H) {
  if(!page) return null;
  const mask=new Uint8Array(W*H);
  function paint(box,v) {
    if(!Array.isArray(box)||box.length!==4||!box.every(Number.isInteger)) throw Error('Anotação inválida');
    const [x,y,w,h]=box;
    if(x<0||y<0||w<=0||h<=0||x+w>W||y+h>H) throw Error('Anotação fora da página');
    for(let j=y;j<y+h;j++) mask.fill(v,j*W+x,j*W+x+w);
  }
  for(const r of page.regions??[]) if(!r.keep) {
    if(r.effect?.area) paint(r.effect.area,1);
    else {
      if(r.box) paint(r.box,1);
      for(const m of r.masks??[]) paint(m,1);
    }
  }
  for(const b of page.protect??[]) paint(b,2);
  for(const r of page.regions??[]) for(const b of r.effect?.protect??[]) paint(b,2);
  return mask;
}

function compare(a,b,page,flags) {
  const W=a.width,H=a.height;
  if(W!==b.width||H!==b.height) {flags.add('dimensions');return {};}
  const allowed=scope(page,W,H);
  const surface=createCanvas(W,H),ctx=surface.getContext('2d');
  ctx.drawImage(a,0,0);
  const first=ctx.getImageData(0,0,W,H).data;
  ctx.clearRect(0,0,W,H);
  ctx.drawImage(b,0,0);
  const final=ctx.getImageData(0,0,W,H),second=final.data;
  let changed=0,outside=0,protectedPixels=0;
  for(let k=0;k<W*H;k++) {
    const j=4*k;
    if(first[j]===second[j]&&first[j+1]===second[j+1]&&first[j+2]===second[j+2]&&first[j+3]===second[j+3]) {
      const gray=160+Math.round((second[j]*3+second[j+1]*6+second[j+2])*.036);
      second[j]=second[j+1]=second[j+2]=gray;
    } else {
      changed++;
      second[j]=222;second[j+1]=0;second[j+2]=148;
      if(allowed?.[k]===0) {outside++;second[j]=250;second[j+1]=139;second[j+2]=0;}
      if(allowed?.[k]===2) {protectedPixels++;second[j]=235;second[j+2]=0;}
    }
    second[j+3]=255;
  }
  if(outside) flags.add('outside');
  if(protectedPixels) flags.add('protected');
  ctx.putImageData(final,0,0);
  return {diff:surface.toBuffer('image/png'),width:W,height:H,changed,ratio:round(changed/(W*H)),
    outside:allowed?outside:null,protectedPixels:allowed?protectedPixels:null};
}
const intro=`<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<title>Comparação de letreiramento</title>
<style>
body{font:16px/1.5 system-ui;color:#202527;background:#f5f3ec;margin:3vw auto;width:94%}
h1{font:clamp(2rem,4vw,4rem) Georgia;margin:.25em 0}
p{max-width:90ch}details{border-top:1px solid #b8b8b8;padding:1em 0}
summary{cursor:pointer;font-weight:700}small{color:#8b3908}figure{margin:0;min-width:0}
figcaption{padding:.6em 0;font-weight:600}img{display:block;width:100%}
section{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1em}
input:checked~section{display:block;overflow:auto}input:checked~section img{width:auto}
footer{padding:1em 0;color:#34534a}a{color:inherit}
@media(max-width:800px){section{display:block}}
</style><body><h1>Comparação de letreiramento</h1>
<p>Abra uma página para comparar as provas. Magenta marca diferenças, laranja indica alterações fora das áreas anotadas e vermelho sinaliza mudanças em regiões protegidas.</p>
<p>A comparação considera somente as duas provas. As contagens não certificam a qualidade da tradução nem a preservação da arte original. Confira ambas em tamanho de leitura e a 100%.</p>
<a href="#total">Resumo</a>`;
function block(item,a,b,diff) {
  const image=(label,bytes)=>bytes?'<figure><figcaption>'+label+'</figcaption><img loading="lazy" alt="'+label+'" src="data:image/png;base64,'+bytes.toString('base64')+'"></figure>':'';
  return '<details><summary>'+esc(item.id)+' · '+(item.changed??'—')+' px <small>'+esc(item.flags.join(' · '))+'</small></summary>'+
    '<p>Fora das áreas '+(item.outside??'—')+' · Protegidos '+(item.protectedPixels??'—')+'</p>'+
    '<input id="scale-'+item.id+'" type="checkbox"><label for="scale-'+item.id+'">100%</label>'+
    '<section>'+image('Antes',a?.bytes)+image('Depois',b?.bytes)+image('Diferenças',diff)+'</section></details>';
}
export async function benchmark(before,after,out,sheet) {
  const a=layout(before),b=layout(after);
  const ids=[...new Set([...a.keys(),...b.keys()])];
  const labels=new Map();
  if(sheet) {
    const {pages}=json(sheet);
    if(!Array.isArray(pages)) throw Error('Ficha inválida');
    pages.forEach((page,i)=>{
      const id=page.id??ids[i];
      if(!valid(id)||labels.has(id)||!ids.includes(id)) throw Error('ID da ficha sem correspondência');
      labels.set(id,page);
    });
  }
  mkdirSync(out);
  const file=join(out,'index.html');
  writeFileSync(file,intro+(sheet?'':'<p>Sem anotações, as áreas externas e protegidas ficam sem verificação.</p>'),{flag:'wx'});
  const pages=[];
  for(const id of ids) {
    const flags=new Set(),priorFlags=new Set(),page=labels.get(id);
    if(sheet&&!page) flags.add('missing-annotation');
    if(!a.has(id)||!b.has(id)) flags.add('missing-layout');
    const left=await load(before,id),right=await load(after,id);
    if(!left||!right) flags.add('missing-png');
    const prior=metrics(a.get(id),priorFlags),candidate=metrics(b.get(id),flags);
    checkText(a.get(id),b.get(id),page,flags);
    const {diff,...counts}=left&&right?compare(left.image,right.image,page,flags):{};
    const item={id,before:prior,after:candidate,beforeSHA256:left?.hash??null,afterSHA256:right?.hash??null,
      ...counts,beforeFlags:[...priorFlags],flags:[...flags]};
    appendFileSync(file,block(item,left,right,diff));
    pages.push(item);
  }
  const compared=pages.filter(p=>p.changed!=null),warnings=pages.filter(p=>p.flags.length).length;
  const summary={version:1,total:pages.length,compared:compared.length,warningPages:warnings,
    annotated:compared.filter(p=>p.outside!=null).length,changed:compared.reduce((n,p)=>n+p.changed,0),
    manualReview:true,pages};
  appendFileSync(file,'<footer id="total">Comparadas '+compared.length+' / '+pages.length+' · Páginas com alertas '+warnings+' · '+summary.changed+' px</footer></body></html>');
  writeFileSync(join(out,'summary.json'),JSON.stringify(summary,null,2),{flag:'wx'});
  return summary;
}
if(process.argv[1] && import.meta.url===pathToFileURL(resolve(process.argv[1])).href) {
  if(process.argv.length<5||process.argv.length>6) throw Error('node benchmark.mjs ANTES DEPOIS NOVA_PASTA [ficha.json]');
  const {pages,...summary}=await benchmark(...process.argv.slice(2));
  console.log(JSON.stringify(summary));
}
