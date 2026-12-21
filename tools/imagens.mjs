// Montagem local a partir da tradução e da ordem de leitura definidas na revisão.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';

function check(ok, message) {
  if (!ok) throw new Error(message);
}

function dimensions(data) {
  if (data.subarray(0, 8).toString('hex') === '89504e470d0a1a0a' &&
      data.toString('ascii', 12, 16) === 'IHDR')
    return ['png', data.readUInt32BE(16), data.readUInt32BE(20)];
  if (data.readUInt16BE(0) === 0xffd8) {
    let i = 2;
    while (data[i] === 255) {
      while (data[i] === 255) i++;
      const marker = data[i++];
      if ([192, 193, 194].includes(marker))
        return ['jpeg', data.readUInt16BE(i + 5), data.readUInt16BE(i + 3)];
      const length = data.readUInt16BE(i);
      if (length < 2 || marker === 218 || marker === 217) break;
      i += length;
    }
  }
  throw new Error('Use PNG ou JPEG');
}

function escapeText(value) {
  check(typeof value === 'string' && value.trim() && !/[\x00-\x1f]/.test(value), 'Texto inválido');
  return value.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
}

function compose(mode, image, sheet, out) {
  check(['original', 'localized', 'both'].includes(mode) && out,
        'Uso: node imagens.mjs original|localized|both IMAGEM PAGINA.json PASTA_NOVA');
  const data = readFileSync(image);
  const [format, width, height] = dimensions(data);
  const {regions, title} = JSON.parse(readFileSync(sheet, 'utf8').replace(/^\uFEFF/, ''));
  const label = escapeText(title);
  check(width && height && Array.isArray(regions) && regions.length, 'Página inválida');
  const uri = 'data:image/' + format + ';base64,' + data.toString('base64');
  const captions = [], layers = [];
  for (const [index, region] of regions.entries()) {
    const {lines, box, size, background = '#ffffff', color = '#000000'} = region;
    const error = 'Região inválida ' + (index + 1);
    check(Array.isArray(lines) && lines.length, error);
    const text = lines.map(escapeText);
    captions.push('<li dir="auto">' + text.join(' ') + '</li>');
    if (mode === 'original') continue;
    check(Array.isArray(box) && box.length === 4 && box.every(Number.isInteger) &&
          Number.isInteger(size) && size > 0 &&
          [background, color].every(c => typeof c === 'string' && /^#[a-f0-9]{6}$/i.test(c)) &&
          background.toLowerCase() !== color.toLowerCase(), error);
    const [x, y, w, h] = box;
    const step = size * 1.16;
    check(x >= 0 && y >= 0 && w > 0 && h >= step * text.length &&
          x + w <= width && y + h <= height, error);
    const masks = region.masks ?? [box];
    check(Array.isArray(masks) && masks.length, error);
    for (const mask of masks) {
      check(Array.isArray(mask) && mask.length === 4 && mask.every(Number.isInteger), error);
      const [left, top, mw, mh] = mask;
      check(left >= 0 && top >= 0 && mw > 0 && mh > 0 &&
            left + mw <= width && top + mh <= height, error);
      layers.push('<rect x="' + left + '" y="' + top + '" width="' + mw + '" height="' + mh +
                  '" fill="' + background + '"/>');
    }
    text.forEach((line, i) => {
      const baseline = y + h / 2 + (i - (text.length - 1) / 2) * step + size * 0.34;
      layers.push('<text x="' + (x + w / 2) + '" y="' + baseline.toFixed(2) +
                  '" font-size="' + size + '" fill="' + color + '">' + line + '</text>');
    });
  }

  mkdirSync(out);
  if (mode !== 'localized') {
    const html = '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">' +
      '<title>' + label + '</title><style>body{max-width:48rem;margin:auto;padding:1rem;' +
      'font:1.2rem/1.5 system-ui}img{width:100%}li{margin:.6em 0}</style>' +
      '<img alt="' + label.replaceAll('"', '&quot;') + '" src="' + uri + '"><ol>' +
      captions.join('\n') + '</ol>';
    writeFileSync(join(out, 'original.html'), html, {flag:'wx'});
  }
  if (mode !== 'original') {
    const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + width + ' ' + height +
      '"><title>' + label + '</title><image width="' + width + '" height="' + height +
      '" href="' + uri + '"/><g text-anchor="middle" font-family="Arial, sans-serif" font-weight="bold">\n' +
      layers.join('\n') + '\n</g></svg>';
    writeFileSync(join(out, 'localized.svg'), svg, {flag:'wx'});
  }
}

try {
  compose(...process.argv.slice(2));
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
