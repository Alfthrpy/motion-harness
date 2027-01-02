import test from 'node:test';
import assert from 'node:assert/strict';
import { balanceOf, whiten } from '../../engine/post.js';

test('no grade leaves every channel untouched', () => assert.deepEqual(balanceOf(), [1, 1, 1]));
test('whiten removes a yellow cast but keeps a blue night', () => {
  const m = whiten([0.71, 0.64, 0.51], 1); assert.ok(Math.max(...m) - Math.min(...m) < 1e-9);
  assert.deepEqual(whiten([0.3, 0.36, 0.6], 1), [0.3, 0.36, 0.6]); assert.deepEqual(whiten([0.7, 0.6, 0.5], 0), [0.7, 0.6, 0.5]);
});
test('warmth moves red and blue in opposite directions at equal brightness', () => {
  const g = balanceOf({ warmth: -0.5 }); assert.ok(g[0] < 1 && g[2] > 1); assert.ok(Math.abs(g[0] * 0.2126 + g[1] * 0.7152 + g[2] * 0.0722 - 1) < 1e-9);
});
