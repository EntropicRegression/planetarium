// Static file server for testing the desktop player: serves the repository root on 127.0.0.1,
// answers Range requests (video elements seek and loop with them), and accepts PUT of test media
// into desktop-player/test-packs/ only. Usage: node serve.mjs [port]. GPL-3.0-or-later.
import { createServer } from 'node:http';
import { createReadStream, createWriteStream, mkdirSync, statSync } from 'node:fs';
import { dirname, extname, join, normalize, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
const UPLOADS = join(ROOT, 'desktop-player', 'test-packs') + sep;
const port = Number(process.argv[2]) || 8791;
const TYPES = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp',
  '.frag': 'text/plain; charset=utf-8', '.webm': 'video/webm', '.mp4': 'video/mp4', '.css': 'text/css',
};

function localPath(url) {
  const path = normalize(join(ROOT, decodeURIComponent(new URL(url, 'http://x').pathname)));
  return path === ROOT || path.startsWith(ROOT + sep) ? path : null;
}

createServer((req, res) => {
  const path = localPath(req.url);
  if (!path) return res.writeHead(403).end();
  if (req.method === 'PUT') {
    if (!path.startsWith(UPLOADS)) return res.writeHead(403).end();
    mkdirSync(dirname(path), { recursive: true });
    const out = createWriteStream(path);
    req.pipe(out);
    out.on('finish', () => res.writeHead(201).end());
    out.on('error', () => res.writeHead(500).end());
    return;
  }
  let file = path;
  let info;
  try {
    if (statSync(file).isDirectory()) file = join(file, 'index.html');
    info = statSync(file);
    if (!info.isFile()) throw new Error('not a file');
  } catch (e) {
    return res.writeHead(404).end();
  }
  const headers = { 'Content-Type': TYPES[extname(file)] || 'application/octet-stream', 'Accept-Ranges': 'bytes', 'Cache-Control': 'no-store' };
  const range = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || '');
  if (range) {
    let start = range[1] === '' ? info.size - Number(range[2]) : Number(range[1]);
    let end = range[1] !== '' && range[2] !== '' ? Number(range[2]) : info.size - 1;
    end = Math.min(end, info.size - 1);
    if (start > end || start < 0) return res.writeHead(416, { 'Content-Range': `bytes */${info.size}` }).end();
    res.writeHead(206, { ...headers, 'Content-Range': `bytes ${start}-${end}/${info.size}`, 'Content-Length': end - start + 1 });
    if (req.method === 'HEAD') return res.end();
    return createReadStream(file, { start, end }).pipe(res);
  }
  res.writeHead(200, { ...headers, 'Content-Length': info.size });
  if (req.method === 'HEAD') return res.end();
  createReadStream(file).pipe(res);
}).listen(port, '127.0.0.1', () => console.log(`serving ${ROOT} on http://127.0.0.1:${port}/`));
