// Fresh RGB document. Keep the approved composite and cache one raster per text line.
import {createRequire} from 'node:module';
import {readFileSync, writeFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
const require=createRequire(import.meta.url);
const {createCanvas,loadImage}=require('@napi-rs/canvas');
const check=(v,msg)=>{if(!v) throw Error(msg);};
function photoshop() {
  const psd=require('ag-psd');
  psd.initializeCanvas(createCanvas);
  return psd;
}
function dimensions(w,h) {
  check(w>0 && h>0 && w<=16000 && h<=16000 && w*h<=24000000,'Canvas size');
}
async function canvasFor(data,W,H) {
  const img=await loadImage(data);
  check(img.width===W && img.height===H,'Image size');
  const c=createCanvas(W,H);
  c.getContext('2d').drawImage(img,0,0);
  return c;
}

export async function layered({W,H,page,report,files,png,source}) {
  dimensions(W,H);
  const {readPsd,writePsdBuffer}=photoshop();
  const children=[{name:'Original',hidden:true,canvas:await canvasFor(source,W,H)},
    {name:'Clean',canvas:await canvasFor(files['clean.png'],W,H)}];
  const expected=[];
  const temp=createCanvas(W,H), ctx=temp.getContext('2d');
  let area=0;
  for(const item of report) {
    if(!item.lines) continue;
    const {index,family,size,weight,italic,lines,angle=0}=item;
    const region=page.regions[index-1];
    const [x,y,w,h]=region.box, cx=x+w/2, cy=y+h/2;
    const a=angle*Math.PI/180, c=Math.cos(a), s=Math.sin(a);
    const ink=region.inverse?255:0;
    for(const [i,line] of lines.entries()) {
      ctx.clearRect(0,0,W,H);
      ctx.save();
      ctx.font=(italic?'italic ':'')+weight+' '+size+'px "'+family+'"';
      ctx.fillStyle=ink?'#ffffff':'#000000';
      const tx=c*(line.x-cx)-s*(line.y-cy)+cx, ty=s*(line.x-cx)+c*(line.y-cy)+cy;
      ctx.translate(cx,cy); ctx.rotate(a); ctx.translate(-cx,-cy);
      ctx.fillText(line.str,line.x,line.y);
      ctx.restore();
      const [bx,by,bw,bh]=line.bounds;
      const pad=Math.ceil(size);
      const left=Math.max(0,Math.floor(bx)-pad), top=Math.max(0,Math.floor(by)-pad);
      const width=Math.min(W,Math.ceil(bx+bw)+pad)-left,height=Math.min(H,Math.ceil(by+bh)+pad)-top;
      area+=width*height;
      check(width>0 && height>0 && area<=48000000 && expected.length<500,'Text layer limits');
      const canvas=createCanvas(width,height);
      canvas.getContext('2d').putImageData(ctx.getImageData(left,top,width,height),0,0);
      children.push({name:'Text '+index+'.'+(i+1),left,top,canvas,text:{
        text:line.str,transform:[c,s,-s,c,tx,ty],antiAlias:'smooth',
        style:{font:{name:family},fontSize:size,fauxBold:Number(weight)>=600,fauxItalic:!!italic,
          fillColor:{r:ink,g:ink,b:ink}}}});
      expected.push(line.str);
    }
  }
  children.push({name:'Effects',canvas:await canvasFor(files['effects-layer.png'],W,H)});
  const data=writePsdBuffer({width:W,height:H,children,canvas:await canvasFor(png,W,H)});
  const copy=readPsd(data,{skipCompositeImageData:true,skipLayerImageData:true,skipThumbnail:true});
  const text=copy.children.filter(l=>l.text).map(l=>l.text.text);
  check(copy.width===W && copy.height===H && copy.children.length===children.length &&
    JSON.stringify(text)===JSON.stringify(expected),'PSD verification');
  return data;
}

// Render only a local, prechecked static SVG or the saved RGB composite of a PSD.
async function normalize([kind,input,output]) {
  const raw=readFileSync(input==='-'?0:input);
  let canvas;
  if(kind==='psd') {
    check(raw.toString('ascii',0,4)==='8BPS' && raw.readUInt16BE(4)===1 &&
      raw.readUInt16BE(22)===8 && raw.readUInt16BE(24)===3 && [3,4].includes(raw.readUInt16BE(12)),'RGB PSD');
    dimensions(raw.readUInt32BE(18),raw.readUInt32BE(14));
    const psd=photoshop().readPsd(raw,{skipLayerImageData:true,skipThumbnail:true,skipLinkedFilesData:true});
    canvas=psd.canvas;
    check(canvas,'PSD composite');
  } else {
    check(kind==='svg' && input==='-','Use comics.py for SVG');
    const end=4+raw.readUInt32BE(0);
    const image=await loadImage(raw.subarray(end));
    dimensions(image.width,image.height);
    canvas=createCanvas(image.width,image.height);
    const ctx=canvas.getContext('2d');
    if(end>4) ctx.drawImage(await canvasFor(raw.subarray(4,end),image.width,image.height),0,0);
    ctx.drawImage(image,0,0);
  }
  writeFileSync(output,canvas.toBuffer('image/png'),{flag:'wx'});
}
if(process.argv[1] && pathToFileURL(process.argv[1]).href===import.meta.url)
  normalize(process.argv.slice(2)).catch(e=>{console.error(e.message);process.exitCode=1;});
