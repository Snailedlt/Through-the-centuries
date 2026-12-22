// Opens a page of the game in headless Chrome, for baking art and for tests. Needs: npm i playwright && npx playwright install chromium
import { chromium } from 'playwright'; import http from 'http'; import fs from 'fs'; import path from 'path';
const TYPE = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.html': 'text/html', '.json': 'application/json' };
export async function open(url, size = { width: 1280, height: 720 }, o = {}) {
  const srv = http.createServer((q, r) => { const f = '.' + decodeURIComponent(q.url.split('?')[0]); try { const d = fs.readFileSync(f); r.writeHead(200, { 'content-type': TYPE[path.extname(f)] || 'application/octet-stream' }); r.end(d); } catch { r.writeHead(404); r.end(); } }).listen(0, '127.0.0.1');
  const b = await chromium.launch(), p = await b.newPage({ viewport: size, ...o }); p.on('console', m => m.type() === 'error' && console.log(m.text())); p.on('pageerror', e => console.log(e.message)); await p.goto(`http://localhost:${srv.address().port}/${url}`); return { p, done: async () => { await b.close(); srv.close(); } };
}
