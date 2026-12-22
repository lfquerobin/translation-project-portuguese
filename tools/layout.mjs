import {profiles,typography} from './typography.mjs';
const light=(p,i)=>(p[4*i]*3+p[4*i+1]*6+p[4*i+2])/10;
function check(ok,msg) { if(!ok) throw Error(msg); }

export function span(p,W,r,top,bottom,margin) {
  const [x,,w]=r.box, center=Math.floor(x+w/2);
  let a=x,b=x+w;
  if (!r.repair && r.contour!==false) {
    for (let y=Math.floor(top);y<Math.ceil(bottom);y++) {
      const free=i=>r.inverse ? light(p,y*W+i)<65 : light(p,y*W+i)>205;
      let l=center, h=center;
      while(l>=a && free(l)) l--;
      while(h<b && free(h)) h++;
      a=Math.max(a,l+1); b=Math.min(b,h);
    }
  }
  return [a+margin,b-margin];
}

export function fit(ctx,p,W,r,book) {
  const [x,y,w,h]=r.box;
  const [oval,caps,pad]=profiles[book.profile??'manga'];
  const style=typography(r,book);
  const {family,role,scale,weight,italic}=style;
  check(r.text.length<=2000 && (r.padding===undefined ||
        (Number.isFinite(r.padding) && r.padding>=0 && r.padding<.5)), 'Tamanho inválido');
  const target=(r.caps??style.caps??caps) ? r.text.toUpperCase() : r.text;
  const words=target.trim().split(/ +/u);
  if(r.lines) check(r.lines.join(' ')===r.text,'lines');
  const breaks=r.lines?.slice(0,-1).map((_,i)=>r.lines.slice(0,i+1).join(' ').split(/ +/).length);
  const angle=r.angle??0;
  check(Number.isFinite(angle) && Math.abs(angle)<=90,'Ângulo inválido');
  const rad=angle*Math.PI/180, cos=Math.cos(rad), sin=Math.sin(rad);
  const margin=Math.max(2,Math.round(Math.min(w,h)*(r.padding??style.padding??pad)));
  const max=r.size??Math.round((book.size??W*.018)*scale), min=r.min??book.min??12;
  check(Number.isInteger(max)&&max<=512 && Number.isInteger(min)&&min>=6 && min<=max &&
        words.length<=150 && Number.isFinite(margin), 'Tamanho inválido');
  const bubble=(r.oval??oval) && !angle && role!=='effect' && role!=='narration';
  const pt=/^pt(?:-|$)/iu.test(book.lang??'pt');
  const fontAt=size=>(italic?'italic ':'')+weight+' '+size+'px "'+family+'"';
  const candidates=[];
  let chosen;
  for(let size=max;size>=min;size--) {
    ctx.font=fontAt(size);
    const cache=new Map();
    function metrics(s) {
      if (!cache.has(s)) {
        const m=ctx.measureText(s);
        cache.set(s,{width:Math.max(m.width,m.actualBoundingBoxLeft+m.actualBoundingBoxRight),
          asc:m.actualBoundingBoxAscent,desc:m.actualBoundingBoxDescent,
          dx:(m.actualBoundingBoxLeft-m.actualBoundingBoxRight)/2});
      }
      return cache.get(s);
    }
    const glyphs=words.map(metrics);
    const leading=style.leading??(role==='hesitation'?1.34:bubble?1.10:1.17);
    let step=Math.ceil(Math.max(size*leading,...glyphs.map(m=>m.asc+m.desc+1)));
    if(breaks?.length && !angle && role!=='effect') {
      // Nas quebras fixas, o acento mais alto e a maior descendente podem estar em linhas distintas.
      // Reserve uma linha de base comum antes de medir o contorno.
      const edges=[0,...breaks,words.length];
      const rows=edges.slice(1).map((end,i)=>metrics(words.slice(edges[i],end).join(' ')));
      const asc=Math.max(...rows.map(m=>m.asc)), desc=Math.max(...rows.map(m=>m.desc));
      if(asc-step/2>step/2-desc) step=Math.ceil(asc)+Math.ceil(desc);
    }
    const balance=bubble && !breaks && words.length>1;
    const full=balance ? metrics(words.join(' ')).width : 0;
    const gap=balance ? metrics(' ').width : 0;
    let best;
    for (let n=1;n<=Math.min(words.length,Math.floor((h-2*margin)/step));n++) {
      if (best && n>best.lines.length+1) break;
      if(breaks && n!==breaks.length+1) continue;
      // Estime a largura de cada linha com pontas mais curtas e centro largo.
      const shape=j=>1-.34*((2*j+1-n)/n)**2;
      const units=n-.34*(n*n-1)/(3*n);
      const mean=(full-gap*(n-1))/units;
      const bands=[];
      let states=new Map([[0,{score:0,lines:[]}]]);
      for(let j=0;j<n && states.size;j++) {
        const mid=y+h/2+(j-(n-1)/2)*step;
        const [l,u]=span(p,W,r,mid-step/2,mid+step/2,margin);
        bands.push([l,u]);
        const limit=u-l, next=new Map();
        const ideal=balance ? Math.min(limit,mean*shape(j)) : limit*((r.oval??oval) ? 1-.26*((2*j+1-n)/n)**2 : 1);
        for(const [start,state] of states) {
          for(let end=start+1;end<=words.length-(n-j-1);end++) {
            if(breaks && end!==(breaks[j]??words.length)) continue;
            const str=words.slice(start,end).join(' '), m=metrics(str);
            if(m.width>limit && !(angle && n===1 && end===words.length)) {
              if(angle && n===1) continue;
              break;
            }
            if(m.asc+m.desc>step || (j===n-1 && end!==words.length)) continue;
            const cx=angle && n===1 ? x+w/2 : (l+u)/2;
            const loss=angle && n===1 ? 0 : ((ideal-m.width)/limit)**2;
            let score=state.score+(balance ? .22 : .13)+(balance?2.3:1)*loss;
            if(balance && n>1 && end<words.length) {
              if(/^[,.;:!?،؟。！？、)\]}»”]/u.test(words[end]) || /[(\[{«“]$/u.test(str)) score+=1.4;
              if(pt && /^(das|dos|os|as|uns|umas|ao|aos|à|às|no|na|nos|nas|para|pelo|pela|sem)$/iu.test(words[end-1])) score+=.48;
            }
            if(pt && end<words.length && /^(de|da|do|o|a|um|uma|pra|que|e|em|com|por)$/iu.test(words[end-1])) score+=.45;
            if(end===start+1 && n>1 && str.length<=3 && !/[!?…]/.test(str)) score+=.4;
            if(/[.!?…]$/.test(str)) score-=.07;
            if(book.smart && end<words.length) {
              const pair=words.slice(end-1,end+1).join(' ');
              if(pt && /^(o que|por que|se eu|vai fazer|a gente|não sei|de novo|pra mim)$/iu.test(pair)) score+=1;
              if(/[,!?…:]$/.test(str)) score-=balance ? .16 : .52;
              if(pt && /^(mas|então|ou|porque)$/iu.test(words[end])) score-=.18;
            }
            if(next.has(end) && next.get(end).score<=score) continue;
            const line={str,x:cx+m.dx,y:mid+(m.asc-m.desc)/2,
              bounds:[cx-m.width/2,mid-step/2,m.width,step]};
            next.set(end,{score,lines:[...state.lines,line]});
          }
        }
        states=next;
      }
      const plan=states.get(words.length);
      if(plan && !angle && n>1 && role!=='effect') {
        // Mantenha cada glifo na faixa já conferida contra o contorno.
        const ink=plan.lines.map(line=>metrics(line.str));
        const low=Math.max(...ink.map(m=>m.asc))-step/2;
        const high=step/2-Math.max(...ink.map(m=>m.desc));
        const offset=Math.min(high,Math.max(low,(ink[0].asc-ink.at(-1).desc)/2));
        const spans=plan.lines.map(({bounds:[,,width]},i)=>{
          const [left,right]=bands[i];
          return [left+width/2,right-width/2];
        });
        const left=Math.max(...spans.map(s=>s[0]));
        const right=Math.min(...spans.map(s=>s[1]));
        const center=left<=right ? Math.max(left,Math.min(right,x+w/2)) : (left+right)/2;
        plan.lines.forEach((line,i)=>{
          const [lo,hi]=spans[i], axis=Math.max(lo,Math.min(hi,center));
          line.x=axis+ink[i].dx;
          line.bounds[0]=axis-line.bounds[2]/2;
          if(low<=high) line.y=line.bounds[1]+step/2+offset;
        });
      }
      if(plan && angle) {
        for (const line of plan.lines) {
          const [a,b,c,d]=line.bounds;
          const rotate=(X,Y)=>[x+w/2+(X-x-w/2)*cos-(Y-y-h/2)*sin,
                               y+h/2+(X-x-w/2)*sin+(Y-y-h/2)*cos];
          const [cx,cy]=rotate(a+c/2,b+d/2);
          const rw=c*cos+d*Math.abs(sin), rh=d*cos+c*Math.abs(sin);
          if(cx-rw/2<x+margin || cx+rw/2>x+w-margin ||
             cy-rh/2<y+margin || cy+rh/2>y+h-margin) {plan.score=Infinity;break;}
          const [lo,hi]=span(p,W,r,cy-rh/2,cy+rh/2,margin);
          if(cx-rw/2<lo || cx+rw/2>hi) {plan.score=Infinity;break;}
          line.bounds=[cx-rw/2,cy-rh/2,rw,rh];
        }
      }
      if(plan && Number.isFinite(plan.score)) {
        if(!best || plan.score<best.score) best=plan;
        const score=plan.score+(book.smart?9:5)*(max-size)/max;
        candidates.push({max,family,weight,italic,size,lines:plan.lines,score,margin});
        candidates.sort((a,b)=>a.score-b.score);
        if(candidates.length>8) candidates.pop();
      }
    }
    if(best) {
      const score=best.score+(book.smart?9:5)*(max-size)/max;
      if(!chosen || score<chosen.score) chosen={max,family,weight,italic,size,lines:best.lines,score};
    }
    if(chosen && size<chosen.size*.86) break;
  }
  if(chosen) {
    // O último tamanho medido pode diferir daquele registrado no SVG.
    const eligible=candidates.filter(c=>!book.smart || r.exception || c.size>=max*(1-(book.variation??.15)));
    const pool=eligible.length ? eligible : candidates;
    const [winner,...rest]=pool;
    const different=rest.find(c=>c.lines.length!==winner.lines.length ||
      c.lines.some((l,i)=>l.str!==winner.lines[i].str));
    const alternatives=[...new Set([different,...rest].filter(Boolean))].slice(0,2);
    ctx.font=fontAt(winner.size);
    return {...winner,alternatives};
  }
  throw Error('Texto não cabe: '+r.text);
}

