import {createRequire} from 'node:module';
import {fontAt} from './typography.mjs';
const {createCanvas}=createRequire(import.meta.url)('@napi-rs/canvas');
const round=n=>Math.round(n*1000)/1000;

export function critique(plan,p,W,r) {
  const [x,y,w,h]=r.box;
  const {size,max,lines,margin}=plan;
  const left=Math.floor(Math.min(...lines.map(l=>l.bounds[0])))-2;
  const top=Math.floor(Math.min(...lines.map(l=>l.bounds[1])))-2;
  const right=Math.ceil(Math.max(...lines.map(l=>l.bounds[0]+l.bounds[2])))+2;
  const bottom=Math.ceil(Math.max(...lines.map(l=>l.bounds[1]+l.bounds[3])))+2;
  const width=right-left,height=bottom-top;
  if(width*height>32000000) throw Error('critic.area');
  const ctx=createCanvas(width,height).getContext('2d');
  ctx.font=fontAt(plan);
  ctx.translate(x+w/2-left,y+h/2-top);
  ctx.rotate((r.angle??0)*Math.PI/180);
  ctx.translate(-x-w/2,-y-h/2);
  for(const line of lines) ctx.fillText(line.str,line.x,line.y);
  const pixels=ctx.getImageData(0,0,width,height).data;
  let ink=0,weak=0,mass=0,sx=0,sy=0,clearance=Infinity;
  for(let j=0;j<height;j++) for(let i=0;i<width;i++) {
    const alpha=pixels[4*(j*width+i)+3];
    if(alpha<16) continue;
    const X=left+i,Y=top+j;
    ink++;
    mass+=alpha;
    sx+=alpha*(X+.5);
    sy+=alpha*(Y+.5);
    clearance=Math.min(clearance,X-x,Y-y,x+w-X-1,y+h-Y-1);
    if(p) {
      const k=4*(Y*W+X);
      const light=(p[k]*3+p[k+1]*6+p[k+2])/10;
      if(r.inverse?light>130:light<125) weak++;
    }
  }
  const warnings=[];
  if(!ink) warnings.push('empty');
  if(clearance<0) warnings.push('overflow');
  else if(clearance+1<margin) warnings.push('margin');
  const offCenter=mass?Math.hypot((sx/mass-x)/w-.5,(sy/mass-y)/h-.5):0;
  const lowContrast=weak/Math.max(ink,1);
  if(lowContrast>.02) warnings.push('contrast');
  if(offCenter>.14 && !r.angle) warnings.push('balance');
  if(size<max*.8) warnings.push('size');
  const density=mass/(255*w*h);
  if(density>.29) warnings.push('density');
  const quality=100-32*(1-size/max)-45*lowContrast-30*offCenter-
    8*Math.max(0,plan.score)/lines.length-8*Math.max(0,margin-clearance-1)/margin;
  const safe=ink>0 && clearance>=0;
  return {safe,score:safe?round(Math.max(0,Math.min(100,quality))):0,warnings,
    metrics:{ink,clearance:ink?clearance:null,offCenter:round(offCenter),
      density:round(density),lowContrast:p?round(lowContrast):null}};
}
