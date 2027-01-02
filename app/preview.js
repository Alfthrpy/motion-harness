// The live picture in the style studio. It runs in its own frame and only talks to the page that holds it.
import { Scene } from '/engine/scene.js';
const canvas = document.getElementById('screen'); let scene = null, style = null, waiting = false, turn = 0;
const tell = (d) => window.parent.postMessage({ from: 'style-preview', ...d }, location.origin);
const draw = () => { if (waiting || !scene) return; waiting = true; requestAnimationFrame(() => { waiting = false; try { scene.restyle(style); scene.draw(1); tell({ drawn: true }); } catch (e) { tell({ error: e.message }); } }); };
async function open({ plan, width, height }) {
  const mine = ++turn;
  try {
    const next = await Scene.create(plan, { width, height, samples: 1, canvas: document.createElement('canvas'), style });
    if (mine !== turn) { next.r.dispose(); next.r.forceContextLoss(); return; }
    if (scene) { scene.r.dispose(); scene.r.forceContextLoss(); }
    scene = next; scene.canvas = canvas; canvas.width = width; canvas.height = height; scene.c = canvas.getContext('2d'); draw();
  } catch (e) { tell({ error: e.message }); }
}
addEventListener('message', (e) => {
  if (e.origin !== location.origin || e.source !== window.parent) return; const d = e.data ?? {};
  if (d.style) style = d.style; if (d.plan) open(d); else if (d.style) draw();
  if (d.picture) { const k = document.createElement('canvas'); k.width = 300; k.height = 400; const s = canvas.width / 300; k.getContext('2d').drawImage(canvas, 0, canvas.height * 0.16, canvas.width, 400 * s, 0, 0, 300, 400); tell({ picture: k.toDataURL('image/jpeg', 0.85) }); }
});
tell({ ready: true });
