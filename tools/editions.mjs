import { createRequire } from 'node:module';
import { randomUUID } from 'node:crypto';
const require=createRequire(import.meta.url);

export async function editions(book,title,pages,save) {
  if(book.pdf) {
    const pdf=await require('pdf-lib').PDFDocument.create();
    pdf.setTitle(book.title);
    for(const {png,W,H} of pages) {
      const image=await pdf.embedPng(png);
      pdf.addPage([W,H]).drawImage(image,{x:0,y:0,width:W,height:H});
    }
    save('localized.pdf',await pdf.save());
  }
  if(!book.epub) return;
  const zip=new (require('jszip'))();
  zip.file('mimetype','application/epub+zip',{compression:'STORE'});
  zip.file('META-INF/container.xml','<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>');
  const lang=book.lang??'pt-BR';
  if(!/^[a-zA-Z]+(-[a-zA-Z0-9]+)*$/.test(lang)) throw Error('lang');
  const html='<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="'+lang+'"><head><title>'+title+'</title>';
  let nav='',manifest='',spine='';
  for(const {id,png,W,H,alt} of pages) {
    zip.file(id+'.png',png);
    zip.file(id+'.xhtml',html+'<meta name="viewport" content="width='+W+',height='+H+'"/></head><body style="margin:0"><img src="'+id+'.png" alt="'+alt+'"/></body></html>');
    nav+='<li><a href="'+id+'.xhtml">'+id+'</a></li>';
    manifest+='<item id="p'+id+'" href="'+id+'.xhtml" media-type="application/xhtml+xml"/><item id="i'+id+'" href="'+id+'.png" media-type="image/png"/>';
    spine+='<itemref idref="p'+id+'"/>';
  }
  zip.file('nav.xhtml',html+'</head><body><nav epub:type="toc"><h1>'+title+'</h1><ol>'+nav+'</ol></nav></body></html>');
  zip.file('book.opf','<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">'+
    '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:uuid:'+randomUUID()+'</dc:identifier>'+
    '<dc:title>'+title+'</dc:title><dc:language>'+lang+'</dc:language><meta property="dcterms:modified">'+new Date().toISOString().slice(0,19)+'Z</meta>'+
    '<meta property="rendition:layout">pre-paginated</meta><meta property="rendition:spread">none</meta></metadata>'+
    '<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'+manifest+'</manifest>'+
    '<spine page-progression-direction="'+(book.rtl??book.profile==='manga'?'rtl':'ltr')+'">'+spine+'</spine></package>');
  save('localized.epub',await zip.generateAsync({type:'nodebuffer'}));
}
