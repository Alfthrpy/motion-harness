import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

test('page scripts share one scope without clashing names', () => {
  const html = readFileSync('app/index.html', 'utf8');
  const files = [...html.matchAll(/src="\/([a-z]+\.js)"/g)].map((m) => readFileSync(`app/${m[1]}`, 'utf8'));
  assert.ok(files.length >= 4);
  new vm.Script(files.join('\n')); // throws on a name declared twice
  const names = files.flatMap((f) => [...f.matchAll(/^(?:async )?function (\w+)/gm)].map((m) => m[1]));
  assert.deepEqual(names.filter((n, i) => names.indexOf(n) !== i), []);
});
