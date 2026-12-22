import test from 'node:test';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {writeFileSync,mkdtempSync,rmSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {configureTypography,typography,fontAt} from '../tools/typography.mjs';
import {fit as layout} from '../tools/layout.mjs';
import {fit} from '../tools/optimizer.mjs';
import {critique} from '../tools/critic.mjs';
const {createCanvas,GlobalFonts}=createRequire(import.meta.url)('@napi-rs/canvas');

test('Reutiliza apenas estilos aprovados e verifica o manifesto',t=>{
  const dir=mkdtempSync(join(tmpdir(),'typography-'));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const family=GlobalFonts.families[0].family;
  const book={size:28,work:'series',typography:{
    roles:{dialogue:{weight:500}},manifest:[{family,license:'test'}],
    speakers:{
      a:{approved:true,roles:{dialogue:{font:family,weight:700}}},
      b:{approved:false,roles:{dialogue:{weight:900}}}
    }
  }};
  configureTypography(book,dir,(name,data)=>writeFileSync(join(dir,name),data));
  const next={work:'series',typography:'typography.json'};
  configureTypography(next,dir,()=>{});
  assert.equal(next.size,28);
  assert.equal(typography({speaker:'a'},next).weight,700);
  assert.equal(typography({speaker:'a'},next).family,family);
  assert.equal(typography({speaker:'b'},next).weight,500);
  assert.ok(!Object.hasOwn(next.typography.speakers,'b'));
  assert.equal(typography({role:'aside'},next).italic,true);
  assert.throws(()=>configureTypography({work:'other',typography:'typography.json'},dir,()=>{}),/work/);
  assert.throws(()=>configureTypography({typography:{manifest:[{family}]}},dir,()=>{}),/license/);
  writeFileSync(join(dir,'bad.ttf'),'x');
  assert.throws(()=>configureTypography({typography:{manifest:[{family,license:'test',file:'bad.ttf',sha256:'0'}]}},dir,()=>{}),/sha256/);
  assert.throws(()=>configureTypography({typography:{roles:{thought:{leading:-1}}}},dir,()=>{}),/leading/);
});

test('Compara o contraste da tinta renderizada em até três provas',()=>{
  const W=340,H=210,ctx=createCanvas(W,H).getContext('2d');
  const r={box:[0,0,W,H],text:'NÃO… VOLTE!',lines:['NÃO…','VOLTE!'],contour:false};
  const book={profile:'manga',size:44,min:32};
  const initial=layout(ctx,null,W,r,book);
  ctx.fillStyle='white';ctx.fillRect(0,0,W,H);
  ctx.fillStyle='black';
  for(const l of initial.lines) ctx.fillText(l.str,l.x,l.y);
  const p=ctx.getImageData(0,0,W,H).data;
  const copy=p.slice();
  const plan=fit(ctx,p,W,r,book),o=plan.optimization;
  assert.ok(o.attempts<=3 && o.attempts>1);
  assert.ok(o.corrected);
  assert.ok(o.score>o.alternatives[0].score);
  assert.ok(o.manualReview.includes('meaning'));
  assert.ok(o.alternatives[0].warnings.includes('contrast'));
  assert.equal(ctx.font,fontAt(plan));
  for(const a of o.alternatives) {
    assert.deepEqual(a.lines,r.lines);
    assert.ok(a.size>=book.min && a.size<=book.size);
  }
  assert.deepEqual(copy,p);
  assert.deepEqual(fit(ctx,p,W,r,book),plan);
  const inverse=critique(plan,new Uint8Array(p.length),W,{...r,inverse:true});
  assert.equal(inverse.metrics.lowContrast,0);
});

test('Mantém o tamanho fixado e recusa estouro',()=>{
  const ctx=createCanvas(320,240).getContext('2d');
  const r={box:[0,0,320,240],text:'Toda vez…',contour:false,role:'whisper',caps:false};
  const plan=fit(ctx,null,320,r,{size:36,smart:true,variation:0});
  assert.equal(plan.size,plan.max);
  assert.equal(plan.lines.map(l=>l.str).join(' '),r.text);
  assert.throws(()=>fit(ctx,null,320,{...r,box:[0,0,8,8]},{size:36,min:24}));
});
