// Server file statis untuk peramban headless. Hanya mendengar di 127.0.0.1 dan hanya isi folder proyek.
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

export const AKAR = resolve(fileURLToPath(new URL('..', import.meta.url)));
const JENIS = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.glb': 'model/gltf-binary', '.woff2': 'font/woff2' };

/** Argumen peramban yang memutus semua jaringan selain server lokal, termasuk DNS dan WebRTC. Dipakai karena modul ditulis agen. */
export const TERPUTUS = ['--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1', '--proxy-server=127.0.0.1:9', '--proxy-bypass-list=127.0.0.1', '--force-webrtc-ip-handling-policy=disable_non_proxied_udp', '--disable-background-networking'];

export async function layani(tambahan = {}) {
  const server = createServer(async (minta, jawab) => {
    const nama = decodeURIComponent(new URL(minta.url, 'http://x').pathname);
    const [depan, akar] = Object.entries(tambahan).find(([d]) => nama.startsWith(d)) ?? ['/', AKAR];
    const jalur = resolve(akar, '.' + sep + nama.slice(depan.length));
    const rahasia = jalur.slice(akar.length).split(sep).some((x) => x.startsWith('.env') || x === '.git');
    try {
      if (rahasia || !(jalur === akar || jalur.startsWith(akar + sep))) throw new Error('di luar proyek');
      const isi = await readFile(jalur);
      jawab.writeHead(200, { 'content-type': JENIS[extname(jalur)] ?? 'application/octet-stream', 'cache-control': 'no-store', 'content-security-policy': "default-src 'self' 'unsafe-inline' data: blob:; connect-src 'self' data: blob:; form-action 'none'" });
      jawab.end(isi);
    } catch { jawab.writeHead(404); jawab.end('tidak ada: ' + nama); }
  });
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  return { alamat: `http://127.0.0.1:${server.address().port}`, tutup: () => server.close() };
}
