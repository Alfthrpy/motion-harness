// Finds a way around furniture. Obstacles: [x, z, heading, width, depth] from set.json.
const CLEARANCE = 0.24, CELL = 0.16;
export const hitsFurniture = (obstacles, x, z, j) => obstacles.some(([hx, hz, h, w, d, y0 = 0]) => { if (y0 > 0.5) return false; const a = (h * Math.PI) / 180, dx = x - hx, dz = z - hz, u = dx * Math.cos(a) - dz * Math.sin(a), v = dx * Math.sin(a) + dz * Math.cos(a); return Math.abs(u) < w / 2 + j && Math.abs(v) < d / 2 + j; });
/** A place to stand to reach the target: clear of furniture and people, as close as possible to where the character is now. */
export function createFoothold(obstacles = [], bounds) {
  return (...a) => find(0.95, ...a) ?? find(0.78, ...a); // personal space first; crowd together only when the place really is narrow
  function find(personalSpace, [x, z], [sx, sz], reach, people = []) {
    if (Math.hypot(x - sx, z - sz) <= reach && !people.some((o) => Math.hypot(o[0] - x, o[1] - z) < personalSpace)) return [x, z];
    let best = null, bestScore = Infinity;
    for (let r = 0.45; r <= reach + 1e-6; r += 0.1) for (let i = 0; i < 24; i++) {
      const a = (i / 24) * 2 * Math.PI, p = sx + Math.sin(a) * r, q = sz + Math.cos(a) * r;
      if (bounds && (p < bounds[0] + 0.25 || p > bounds[1] - 0.25 || q < bounds[2] + 0.25 || q > bounds[3] - 1)) continue;
      if (hitsFurniture(obstacles, p, q, 0.16) || people.some((o) => Math.hypot(o[0] - p, o[1] - q) < personalSpace)) continue;
      const n = Math.hypot(p - x, q - z) + Math.abs(r - 0.7) * 0.5; if (n < bestScore) { bestScore = n; best = [p, q]; }
    }
    return best;
  }
}
export function createRoute(obstacles = [], bounds) {
  const hits = (x, z) => hitsFurniture(obstacles, x, z, CLEARANCE);
  const straight = (a, b, free) => { const n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.06); for (let i = 1; i < n; i++) { const x = a[0] + ((b[0] - a[0]) * i) / n, z = a[1] + ((b[1] - a[1]) * i) / n; if (!free(x, z) && hits(x, z)) return false; } return true; };
  return (from, to) => {
    // a standing point may touch furniture, so the area around the start and end counts as free
    const free = (x, z) => Math.hypot(x - from[0], z - from[1]) < 0.34 || Math.hypot(x - to[0], z - to[1]) < 0.34;
    if (!obstacles.length || straight(from, to, free)) return [from, to];
    const [x0, x1, z0, z1] = bounds ? [bounds[0] + 0.1, bounds[1] - 0.1, bounds[2] + 0.05, bounds[3] - 1] : [-6, 6, -4, 4], W = Math.ceil((x1 - x0) / CELL) + 1, H = Math.ceil((z1 - z0) / CELL) + 1;
    const toCell = ([x, z]) => [Math.max(0, Math.min(W - 1, Math.round((x - x0) / CELL))), Math.max(0, Math.min(H - 1, Math.round((z - z0) / CELL)))], xy = (i, j) => [x0 + i * CELL, z0 + j * CELL];
    const a = toCell(from), b = toCell(to), G = new Float64Array(W * H).fill(Infinity), cameFrom = new Int32Array(W * H).fill(-1), open = [[0, a[0], a[1]]]; G[a[1] * W + a[0]] = 0;
    while (open.length) {
      let m = 0; for (let i = 1; i < open.length; i++) if (open[i][0] < open[m][0]) m = i; const [, i, j] = open.splice(m, 1)[0];
      if (i === b[0] && j === b[1]) break;
      for (let where = -1; where <= 1; where++) for (let dj = -1; dj <= 1; dj++) { const p = i + where, q = j + dj; if ((!where && !dj) || p < 0 || q < 0 || p >= W || q >= H) continue; const [x, z] = xy(p, q); if (!free(x, z) && hits(x, z)) continue;
        const g = G[j * W + i] + Math.hypot(where, dj); if (g < G[q * W + p] - 1e-9) { G[q * W + p] = g; cameFrom[q * W + p] = j * W + i; open.push([g + Math.hypot(p - b[0], q - b[1]), p, q]); } }
    }
    if (!Number.isFinite(G[b[1] * W + b[0]])) return [from, to];
    const J = []; for (let k = b[1] * W + b[0]; k >= 0; k = cameFrom[k]) J.unshift(xy(k % W, Math.floor(k / W))); J[0] = from; J[J.length - 1] = to;
    const result = [J[0]]; for (let i = 0; i < J.length - 1;) { let k = J.length - 1; while (k > i + 1 && !straight(J[i], J[k], free)) k--; result.push(J[k]); i = k; }
    return result;
  };
}
