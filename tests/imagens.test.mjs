import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync, readdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const script = fileURLToPath(new URL('../tools/imagens.mjs', import.meta.url));
const png = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=';

test('preserva a fonte e rejeita composição vazia ou inválida antes da gravação', t => {
  const root = mkdtempSync(join(tmpdir(), 'layout-'));
  t.after(() => rmSync(root, {recursive:true, force:true}));
  const image = join(root, 'source.png');
  const sheet = join(root, 'sheet.json');
  const region = {lines:['A & <B>']};
  writeFileSync(image, Buffer.from(png, 'base64'));
  function run(mode, folder, extra, success) {
    writeFileSync(sheet, JSON.stringify({title:'"<&', regions:[{...region, ...extra}]}));
    const result = spawnSync(process.execPath, [script, mode, image, sheet, join(root, folder)]);
    assert.equal(result.status === 0, success, result.stderr.toString());
  }
  run('original', 'one', {}, true);
  const html = readFileSync(join(root, 'one', 'original.html'), 'utf8');
  assert.ok(html.includes(png) && html.includes('A &amp; &lt;B&gt;'));
  run('original', 'one', {}, false);
  run('both', 'bad', {lines:[]}, false);
  run('localized', 'bad', {box:[0,0,2,3], size:1}, false);
  assert.ok(!readdirSync(root).includes('bad'));
  assert.equal(readFileSync(image).toString('base64'), png);
});

test('mantém o texto nos dois modos e valida cada máscara', t => {
  const root = mkdtempSync(join(tmpdir(), 'layout-'));
  t.after(() => rmSync(root, {recursive:true, force:true}));
  const image = join(root, 'source.png');
  const sheet = join(root, 'sheet.json');
  const out = join(root, 'out');
  writeFileSync(image, Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAFoAAABGCAIAAADD3hS1AAAACXBIWXMAAAPoAAAD6AG1e1JrAAAAlElEQVR4nO3QoQEAAAiAMP9/Wqv8sDUqszzzAzvCjrAj7Ag7wo6wI+wIO8KOsCPsCDvCjrAj7Ag7wo6wI+wIO8KOsCPsCDvCjrAj7Ag7wo6wI+wIO8KOsCPsCDvCjrAj7Ag7wo6wI+wIO8KOsCPsCDvCjrAj7Ag7wo6wI+wIO8KOsCPsCDvCjrAj7Ag7wo6wI+zY7wBaQo50V60i1AAAAABJRU5ErkJggg==','base64'));
  const region = {lines:['Um','dois'], box:[0,0,80,60], size:16, masks:[[1,1,20,30],[40,1,20,30]]};
  function run(mode, folder, success) {
    writeFileSync(sheet, JSON.stringify({title:'01', regions:[region]}));
    const result = spawnSync(process.execPath, [script, mode, image, sheet, folder]);
    assert.equal(result.status === 0, success, result.stderr.toString());
  }
  run('both', out, true);
  const svg = readFileSync(join(out, 'localized.svg'), 'utf8');
  assert.equal(svg.match(/<rect /g).length, 2);
  assert.match(svg, />Um<\/text>[\s\S]+>dois<\/text>/);
  assert.match(readFileSync(join(out, 'original.html'), 'utf8'), /Um dois/);
  run('localized', join(root,'single'), true);
  assert.deepEqual(readdirSync(join(root,'single')), ['localized.svg']);
  region.masks[1][0] = 85;
  run('both', join(root,'bad'), false);
});
