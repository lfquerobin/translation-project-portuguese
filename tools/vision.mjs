import {checkBox,intersects,splitPanels,proposals,contour,segmentInk,luma} from './segmentation.mjs';
import {recognize} from './ocr.mjs';

function bounds(boxes) {
  const x=Math.min(...boxes.map(b=>b[0])),y=Math.min(...boxes.map(b=>b[1]));
  return [x,y,Math.max(...boxes.map(b=>b[0]+b[2]))-x,Math.max(...boxes.map(b=>b[1]+b[3]))-y];
}

function frameEdges(p,W,panels) {
  const protect=[];
  for(const {box:[x,y,w,h]} of panels) for(const vertical of [true,false]) {
    const depth=vertical?w:h,n=vertical?h:w;
    for(const end of [false,true]) {
      for(let d=0;d<Math.min(32,depth*.1);d++) {
        const q=end?depth-d-1:d;
        let dark=0;
        for(let a=0;a<n;a++) if(luma(p,(y+(vertical?a:q))*W+x+(vertical?q:a))<75) dark++;
        if(dark<n*.75) continue;
        protect.push(vertical?[x+q,y,1,h]:[x,y+q,w,1]);
        break;
      }
    }
  }
  return protect;
}

function furigana(pieces,vertical) {
  if(pieces.length<4) return null;
  const sizes=pieces.map(b=>Math.max(b[2],b[3])).sort((a,b)=>b-a);
  const reference=sizes[Math.floor(sizes.length/4)];
  const main=pieces.filter(b=>Math.max(b[2],b[3])>=reference*.75);
  if(main.length<2) return null;
  const [x,y,w,h]=bounds(main);
  const small=pieces.filter(([a,b,u,v])=>Math.max(u,v)<reference*.65 &&
    (vertical?a>=x+w&&a<x+w+reference&&b+v>=y&&b<y+h:b+v<=y&&b+v>y-reference&&a+u>=x&&a<x+w));
  return small.length>=2?bounds(small):null;
}

// Separe as sugestões das instruções aprovadas de limpeza e diagramação.
export async function analyze(p,W,H,options={}) {
  if(!Number.isInteger(W)||!Number.isInteger(H)||W<=0||H<=0||p.length!==4*W*H) throw Error('Dados de pixels inválidos');
  const {rtl=true,adapters={}}=options;
  const input={data:p,width:W,height:H,rtl};
  const panels=adapters.panels?(await adapters.panels(input)).map((b,i)=>({id:i+1,box:checkBox(b,W,H),review:true})):splitPanels(p,W,H,rtl);
  if(!panels.length) throw Error('Faltam quadros');
  const protect=(options.protect??[]).map(b=>checkBox(b,W,H));
  protect.push(...frameEdges(p,W,panels));
  const candidates=adapters.detect?await adapters.detect(input):[
    ...(options.candidates??proposals(p,W,H)),...proposals(p,W,H,true)
  ];
  const regions=[];
  for(const candidate of candidates) {
    const box=checkBox(candidate.box,W,H),inverse=!!candidate.inverse;
    const [x,y,w,h]=box;
    if(!adapters.detect && w*h>W*H*.8) continue;
    const masks=(candidate.masks??[box]).map(b=>checkBox(b,W,H));
    if(!masks.length) throw Error('Faltam máscaras');
    const textBox=bounds(masks),[tx,ty,tw,th]=textBox;
    const panel=panels.find(({box:[l,t,u,v]})=>tx+tw/2>=l && tx+tw/2<l+u && ty+th/2>=t && ty+th/2<t+v);
    const {shape,coverage,tail,body}=contour(p,W,box,inverse);
    const flags=[],pieces=[];
    if(!panel) flags.push('gutter');
    if(tail) {protect.push(tail);flags.push('tail');}
    if(masks.some(m=>protect.some(q=>intersects(m,q)))) flags.push('protected');
    for(const mask of masks) {
      const result=segmentInk(p,W,H,mask,inverse,protect);
      if(result.touches && !flags.includes('boundary')) flags.push('boundary');
      pieces.push(...result.pieces);
    }
    if(!pieces.length) flags.push('no-isolated-ink');
    const vertical=candidate.orientation?candidate.orientation==='vertical':th>tw*1.15||rtl&&th>.85*tw;
    const orientation=vertical?'vertical':'horizontal';
    const ruby=furigana(pieces,vertical);
    if(ruby) flags.push('furigana');
    const type=candidate.type??(tail?'dialogue':coverage>.94?'caption':coverage<.55?'effect':'dialogue');
    if(!['dialogue','caption','effect','thought','shout','whisper','title','narration'].includes(type)) throw Error('Tipo de texto inválido');
    const confidence=Math.max(.05,Math.min(.99,(Number.isFinite(candidate.confidence)?candidate.confidence:.83)-flags.length*.12));
    regions.push({box,body,masks,textBox,inkMasks:pieces,tail,shape,type,orientation,ruby,inverse,
      panel:panel?.id??null,confidence:+confidence.toFixed(2),flags,review:true});
  }
  // Agrupe as fileiras antes de ordenar pelo sentido de leitura.
  const sorted=[];
  for(const id of [...panels.map(q=>q.id),null]) {
    let rest=regions.filter(r=>r.panel===id).sort((a,b)=>a.box[1]-b.box[1]);
    while(rest.length) {
      const [,y,,h]=rest[0].box;
      const row=rest.filter(r=>r.box[1]<y+h*.4);
      rest=rest.filter(r=>r.box[1]>=y+h*.4);
      row.sort((a,b)=>(rtl?-1:1)*(a.box[0]-b.box[0]));
      sorted.push(...row);
    }
  }
  sorted.forEach((r,i)=>{r.order=i+1;});
  await recognize(sorted,options);
  return {panels,regions:sorted,protect,review:true};
}
