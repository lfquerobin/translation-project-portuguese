import { createRequire } from 'node:module';
import { createHash } from 'node:crypto';
const require=createRequire(import.meta.url);
const {createCanvas,loadImage}=require('@napi-rs/canvas');
const Zip=require('jszip');

const escape=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const digest=b=>createHash('sha256').update(b).digest('hex');
const asPNG=c=>c.toBuffer('image/png');

function dialogues(ctx,report,page) {
  const svg=[];
  for(const item of report) {
    if(!item.lines) continue;
    const {index,family,size,weight,italic,lines,angle=0}=item;
    const region=page.regions[index-1];
    const [x,y,w,h]=region.box, cx=x+w/2, cy=y+h/2;
    const fill=region.inverse?'#ffffff':'#000000';
    ctx.save();
    ctx.font=(italic?'italic ':'')+weight+' '+size+'px "'+family+'"';
    ctx.fillStyle=fill;
    ctx.translate(cx,cy); ctx.rotate(angle*Math.PI/180); ctx.translate(-cx,-cy);
    svg.push('<g id="region-'+index+'" font-size="'+size+'" font-family="'+escape(family)+
      '" font-style="'+(italic?'italic':'normal')+'" font-weight="'+weight+'" fill="'+fill+
      '" transform="rotate('+angle+' '+cx+' '+cy+')">');
    for(const line of lines) {
      ctx.fillText(line.str,line.x,line.y);
      svg.push('<text x="'+line.x+'" y="'+line.y+'">'+escape(line.str)+'</text>');
    }
    svg.push('</g>');
    ctx.restore();
  }
  return svg.join('');
}

// Separe somente os pixels efetivamente alterados, nunca toda a caixa de autorização.
function expandedStack({W,H,canvas,ctx,reset,page,report,patch,pixels,kind,source,bg,translucent,files}) {
  const labels=["Revisão", "Correções", "Onomatopeias", "Narração", "Diálogo", "Máscaras", "Restauração", "Limpeza", "Original"];
  const planes=[];
  function push(id,visible,data=asPNG(canvas)) {
    planes.push({name:labels[planes.length],file:id+'.png',visible,data});
  }
  const review=[];
  for(const item of report) {
    const r=page.regions[item.index-1];
    if(!r) continue;
    const area=r.effect?.area??r.box;
    if(area && (item.keep || item.audit?.review || item.optimization?.review)) review.push(area);
    if(r.keep) continue;
    const boxes=r.effect?.area ? [r.effect.area] : r.repair || r.restoration ? r.masks : [];
    for(const [x,y,w,h] of boxes??[]) {
      for(let j=y;j<y+h;j++) for(let i=x;i<x+w;i++) if(kind[j*W+i]) kind[j*W+i]=2;
    }
  }
  reset();
  ctx.strokeStyle='#ef3849';
  ctx.lineWidth=2;
  for(const box of review) ctx.strokeRect(...box);
  push('review',false);
  reset();
  for(const {box,color} of page.layerCorrections??[]) {
    if(!Array.isArray(box) || box.length!==4 || !box.every(Number.isInteger) ||
      box[0]<0 || box[1]<0 || box[2]<1 || box[3]<1 || box[0]+box[2]>W || box[1]+box[3]>H ||
      typeof color!=='string' || !/^#[0-9a-f]{6}$/i.test(color)) throw Error('layerCorrections');
    ctx.fillStyle=color;
    ctx.fillRect(...box);
  }
  push('corrections',false);
  reset();
  push('effects-layer',true,files['effects-layer.png']);
  const narration=item=>['narration','caption'].includes(item.role??page.regions[item.index-1]?.role);
  dialogues(ctx,report.filter(narration),page);
  push('narration',true);
  reset();
  dialogues(ctx,report.filter(item=>!narration(item)),page);
  push('dialogue',true);
  reset();
  ctx.drawImage(bg,0,0);
  const mask=ctx.getImageData(0,0,W,H);
  const maskPixels=new Uint32Array(mask.data.buffer,mask.data.byteOffset,W*H);
  let restored=0;
  for(let i=0;i<kind.length;i++) {
    pixels[i]=kind[i] || translucent ? maskPixels[i] : 0;
    maskPixels[i]=kind[i] ? 0xffffffff : 0;
    if(kind[i]===2) restored++;
  }
  ctx.putImageData(mask,0,0);
  push('masks',false);
  for(let i=0;i<kind.length;i++) maskPixels[i]=kind[i]===2 ? pixels[i] : 0;
  ctx.putImageData(mask,0,0);
  push('restoration',true);
  for(let i=0;i<kind.length;i++) if(kind[i]===2) pixels[i]=0;
  ctx.putImageData(patch,0,0);
  push('cleanup',true);
  push('original',!translucent,source);
  return {planes,restored,reviewCount:review.length};
}

// Se a limpeza alterar transparências, use o fundo limpo para evitar uma segunda mistura.
export async function exportLayers({W,H,clean,page,report,effects,before,png,psd=false,detailed=false}) {
  const files={'clean.png':Buffer.from(clean,'base64')};
  const zip=new Zip();
  zip.file('mimetype','image/openraster',{compression:'STORE'});
  const canvas=createCanvas(W,H),ctx=canvas.getContext('2d');
  const reset=()=>ctx.clearRect(0,0,W,H);
  const bg=await loadImage(files['clean.png']);
  ctx.drawImage(bg,0,0);
  const patch=ctx.getImageData(0,0,W,H);
  const pixels=new Uint32Array(patch.data.buffer,patch.data.byteOffset,W*H);
  const kind=detailed ? new Uint8Array(W*H) : null;
  let changed=0,translucent=false;
  for(let i=0;i<pixels.length;i++) {
    if(pixels[i]===before[i]) pixels[i]=0;
    else {
      changed++;
      if(kind) kind[i]=1;
      if(patch.data[4*i+3]!==255) translucent=true;
    }
  }
  ctx.putImageData(patch,0,0);
  files['cleanup.png']=asPNG(canvas);
  pixels.set(before);
  ctx.putImageData(patch,0,0);
  const source=asPNG(canvas);
  reset();
  const words=dialogues(ctx,report,page);
  files['dialogue.png']=asPNG(canvas);
  reset();
  for(const effect of effects) ctx.drawImage(effect.layer,effect.x,effect.y);
  files['effects-layer.png']=asPNG(canvas);
  const names=['Onomatopeias','Texto','Fundo limpo','Retoques','Original'];
  const entries=['effects-layer.png','dialogue.png','clean.png','cleanup.png','original.png'];
  const detail=detailed ? expandedStack({W,H,canvas,ctx,reset,page,report,patch,pixels,kind,source,bg,translucent,files}) : null;
  const planes=detail?.planes??entries.map((file,i)=>({file,name:names[i],data:i===4?source:files[file],
    visible:i<2 || (i===2 ? translucent : !translucent)}));
  const stack=planes.map(({name,file,visible,data})=>{
    const src='data/'+file;
    zip.file(src,data);
    return '<layer name="'+name+'" src="'+src+'" opacity="1.0" composite-op="svg:src-over" x="0" y="0" visibility="'+(visible?'visible':'hidden')+'"/>';
  });
  zip.file('stack.xml','<?xml version="1.0" encoding="UTF-8"?><image version="0.0.3" w="'+W+'" h="'+H+'"><stack>'+stack.join('')+'</stack></image>');
  zip.file('mergedimage.png',png);
  const scale=Math.min(1,256/Math.max(W,H));
  const thumb=createCanvas(Math.max(1,Math.round(W*scale)),Math.max(1,Math.round(H*scale)));
  thumb.getContext('2d').drawImage(await loadImage(png),0,0,thumb.width,thumb.height);
  zip.file('Thumbnails/thumbnail.png',asPNG(thumb));
  for(const entry of Object.values(zip.files)) entry.date=new Date('1980-01-01T00:00:00Z');
  files['layers.ora']=await zip.generateAsync({type:'nodebuffer'});
  const group=(id,label,content)=>'<g id="'+id+'" inkscape:groupmode="layer" inkscape:label="'+label+'">'+content+'</g>';
  const art='<image width="'+W+'" height="'+H+'" href="data:image/png;base64,'+clean+'"/>';
  const sounds=effects.map(e=>'<g id="effect-'+e.report.index+'">'+e.svg+'</g>').join('');
  files['layers.svg']='<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="'+W+'" height="'+H+'" viewBox="0 0 '+W+' '+H+'">'+
    group('clean',names[2],art)+group('dialogue',names[1],words)+group('effects',names[0],sounds)+'</svg>';
  if(psd) files['layers.psd']=await (await import('./comics.mjs')).layered({W,H,page,report,files,png,source});
  files['layers.json']=JSON.stringify({version:1,width:W,height:H,cleanupPixels:changed,
    base:detailed ? (translucent?'cleanup+restoration':'original+cleanup+restoration') :
      (translucent?'clean':'original+cleanup'),regions:page.regions,report,
    ...(detailed ? {restoredPixels:detail.restored,reviewCount:detail.reviewCount,
      layerCorrections:page.layerCorrections??[],planes:planes.map(({name,file,visible,data})=>
        ({name,src:'data/'+file,visible,sha256:digest(data)}))} : {}),
    sha256:Object.fromEntries([...Object.entries(files),['original.png',source],['mergedimage.png',png]].map(([name,data])=>[name,digest(data)]))},null,2);
  return files;
}
