import {createRequire} from 'node:module';
import {readFileSync} from 'node:fs';
import {dirname,resolve} from 'node:path';
import {createHash} from 'node:crypto';
const {GlobalFonts}=createRequire(import.meta.url)('@napi-rs/canvas');

export const profiles={
  manga:[true,true,.07], comic:[true,false,.06], novel:[false,false,.06],
  info:[false,false,.04], facsimile:[false,false,.03]
};
export const roles={
  dialogue:[1,600],thought:[1,400,true],shout:[1.35,900],
  whisper:[.83,400],narration:[.95,400],effect:[1.2,900,true],
  hesitation:[.94,400],aside:[.85,400,true],caption:[.95,500],
  radio:[1,600,true],sign:[1.08,700],chant:[1.06,700]
};
const object=x=>x!==null && typeof x==='object' && !Array.isArray(x);
function check(ok,key) { if(!ok) throw Error('typography.'+key); }
function validateStyles(styles) {
  check(object(styles),'roles');
  for(const [name,style] of Object.entries(styles)) {
    check(Object.hasOwn(roles,name) && object(style),'roles.'+name);
    for(const [key,v] of Object.entries(style)) {
      const valid={
        font:typeof v==='string' && v.trim() && !/["\\\n\r]/u.test(v),
        scale:Number.isFinite(v) && v>=.5 && v<=2,
        weight:Number.isInteger(v) && v>=100 && v<=900,
        leading:Number.isFinite(v) && v>=.9 && v<=2,
        padding:Number.isFinite(v) && v>=0 && v<.5,
        italic:typeof v==='boolean',caps:typeof v==='boolean'
      };
      check(Object.hasOwn(valid,key) && valid[key],name+'.'+key);
    }
  }
}
function register(entry,base) {
  const {family,license,file,sha256}=entry;
  check(typeof family==='string' && family.trim() && !/["\\]/.test(family),'manifest.family');
  check(typeof license==='string' && license.trim(),'manifest.license');
  if(file!==undefined) {
    check(typeof file==='string' && /\.(otf|ttf)$/iu.test(file),'manifest.file');
    const data=readFileSync(resolve(base,file));
    check(typeof sha256==='string' && createHash('sha256').update(data).digest('hex')===sha256.toLowerCase(),'manifest.sha256');
    check(GlobalFonts.register(data,family),'manifest.register');
  }
  check(GlobalFonts.families.some(f=>f.family===family),'manifest.'+family);
  return {family,license,...(file?{sourceSha256:sha256}:entry.sourceSha256?{sourceSha256:entry.sourceSha256}:{})};
}

export function configureTypography(book,base,save) {
  const path=typeof book.typography==='string'?resolve(base,book.typography):null;
  const source=path ? JSON.parse(readFileSync(path,'utf8').replace(/^\uFEFF/,'')) : (book.typography??{});
  check(object(source) && (source.version??1)===1,'version');
  check(!source.work || !book.work || source.work===book.work,'work');
  const speakers=source.speakers??{}, styles=source.roles??{};
  validateStyles(styles);
  check(object(speakers),'speakers');
  const approved=Object.create(null);
  for(const [id,speaker] of Object.entries(speakers)) {
    if(speaker?.approved!==true) continue;
    validateStyles(speaker.roles);
    approved[id]={approved:true,roles:speaker.roles};
  }
  check(Array.isArray(source.manifest??[]),'manifest');
  const manifest=(source.manifest??[]).map(entry=>register(entry,path?dirname(path):base));
  const size=book.size??source.size,min=book.min??source.min;
  for(const value of [size,min]) check(value===undefined || Number.isInteger(value) && value>=6 && value<=512,'size');
  if(size!==undefined) book.size=size;
  if(min!==undefined) book.min=min;
  const defaults=Object.fromEntries(Object.entries(roles).map(([role,[scale,weight,italic=false]])=>
    [role,{scale,weight,italic,...styles[role],font:book.fonts?.[role]??book.font??styles[role]?.font}]));
  book.typography={version:1,work:book.work??source.work,size,min,roles:defaults,speakers:approved,manifest};
  save('typography.json',JSON.stringify(book.typography,null,2));
}

export function typography(r,book) {
  const role=r.role??'dialogue';
  check(Object.hasOwn(roles,role),'role.'+role);
  const [scale,weight,italic=false]=roles[role];
  const t=book.typography, speaker=r.speaker && t?.speakers?.[r.speaker];
  const style={scale,weight,italic,...t?.roles?.[role],...speaker?.approved===true?speaker.roles[role]:{}};
  const families=GlobalFonts.families.map(f=>f.family);
  const preferred=role==='shout'||role==='effect' ? ['Bangers','Impact'] :
    ['narration','caption','sign'].includes(role)||!profiles[book.profile??'manga'][0] ?
      ['Signika','Noto Sans','Arial'] : ['Anime Ace 2.0 BB','Comic Sans MS','Comic Neue'];
  const requested=r.font??style.font??book.fonts?.[role]??book.font;
  const family=requested??[...preferred,...(t?.manifest??[]).map(m=>m.family),'DejaVu Sans','Arial',...families]
    .find(f=>families.includes(f));
  check(families.includes(family) && !/["\\]/.test(family),'font.'+family);
  return {...style,family,role};
}
export function fontAt(plan) {
  return (plan.italic?'italic ':'')+plan.weight+' '+plan.size+'px "'+plan.family+'"';
}
