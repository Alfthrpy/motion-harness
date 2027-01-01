// Static file server for the headless browser. Listens only on 127.0.0.1 and only serves the project folder.
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = resolve(fileURLToPath(new URL('..', import.meta.url)));
const CONTENT_TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.glb': 'model/gltf-binary', '.woff2': 'font/woff2' };

/** Browser arguments that cut off every network except the local server, including DNS and WebRTC. Used because modules are written by agents. */
export const OFFLINE = ['--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1', '--proxy-server=127.0.0.1:9', '--proxy-bypass-list=127.0.0.1', '--force-webrtc-ip-handling-policy=disable_non_proxied_udp', '--disable-background-networking'];

export async function serve(extraRoots = {}) {
  const server = createServer(async (request, response) => {
    const pathname = decodeURIComponent(new URL(request.url, 'http://x').pathname);
    const [prefix, root] = Object.entries(extraRoots).find(([d]) => pathname.startsWith(d)) ?? ['/', ROOT];
    const path = resolve(root, '.' + sep + pathname.slice(prefix.length));
    const secret = path.slice(root.length).split(sep).some((x) => x.startsWith('.env') || x === '.git');
    try {
      if (secret || !(path === root || path.startsWith(root + sep))) throw new Error('di luar proyek');
      const body = await readFile(path);
      response.writeHead(200, { 'content-type': CONTENT_TYPES[extname(path)] ?? 'application/octet-stream', 'cache-control': 'no-store', 'content-security-policy': "default-src 'self' 'unsafe-inline' data: blob:; connect-src 'self' data: blob:; form-action 'none'" });
      response.end(body);
    } catch { response.writeHead(404); response.end('tidak ada: ' + pathname); }
  });
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  return { url: `http://127.0.0.1:${server.address().port}`, close: () => server.close() };
}
