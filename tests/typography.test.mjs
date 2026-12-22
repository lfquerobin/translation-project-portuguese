import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,readFileSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
import {execFileSync} from 'node:child_process';

const {createCanvas,loadImage}=createRequire(import.meta.url)('@napi-rs/canvas');
const script=fileURLToPath(new URL('../tools/manga.mjs',import.meta.url));

test('Confere corpo real do PNG, margens, espaços inseparáveis e quebras manuais',async t=>{
  const cwd=mkdtempSync(join(tmpdir(),'type-'));
  t.after(()=>rmSync(cwd,{recursive:true,force:true}));
  const regions=[
    {text:'É…'},
    {text:'Eu vou para casa'},
    {text:'Só se for com você.',lines:['Só se','for com','você.']},
    {text:'Encore une\u00a0fois !',caps:false}
  ];
  const w=225,h=300,W=w*regions.length;
  const page=createCanvas(W,h),ctx=page.getContext('2d');
  ctx.fillStyle='white';ctx.fillRect(0,0,W,h);
  regions.forEach((r,i)=>{
    r.box=[w*i,0,w,h];
    r.masks=[[w*i+105,140,15,15]];
  });
  writeFileSync(join(cwd,'in.png'),page.toBuffer('image/png'));
  const book={title:'01',profile:'manga',size:24,min:12,lang:'pt-BR',pages:[{image:'in.png',regions}]};
  writeFileSync(join(cwd,'in.json'),JSON.stringify(book));
  execFileSync(process.execPath,[script,'build','in.json','out'],{cwd});
  const file=name=>join(cwd,'out',name);
  const [{report}]=JSON.parse(readFileSync(file('layout.json')));
  assert.equal(report[0].size,24);
  assert.deepEqual(report[2].lines.map(l=>l.str),['SÓ SE','FOR COM','VOCÊ.']);
  assert.ok(report[3].lines.some(l=>l.str.includes('une\u00a0fois')));
  ctx.fillStyle='black';
  report.forEach(({size,lines,family},i)=>{
    ctx.font='600 '+size+'px "'+family+'"';
    assert.equal(lines.map(l=>l.str).join(' '),i===3?regions[i].text:regions[i].text.toUpperCase());
    for(const line of lines) {
      const [x,y,width,height]=line.bounds;
      assert.ok(x>=i*w+16 && x+width<=(i+1)*w-16);
      assert.ok(y>=16 && y+height<=h-16);
      ctx.fillText(line.str,line.x,line.y);
    }
  });
  const actual=createCanvas(W,h).getContext('2d');
  actual.drawImage(await loadImage(file('0001.png')),0,0);
  const pixels=c=>Buffer.from(c.getImageData(0,0,W,h).data);
  assert.ok(pixels(actual).equals(pixels(ctx)));
});
