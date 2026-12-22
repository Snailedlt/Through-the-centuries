// Loads the painted atlases and hands out single parts. Each part has a coloured picture (c) and a dark outline picture (i).
export let AT = null; const SH = new Map(), img = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; });
const cv = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, w); c.height = Math.max(1, h); return c; };
export async function loadIndex(base = 'assets/') { loadIndex.base = base; AT = await (await fetch(base + 'atlas.json')).json(); }
export function sheet(name, half = 1) { // half = 1 keeps full size, .5 is for the fight
  const id = name + '@' + half; let p = SH.get(id); if (!p) { p = (async () => { const im = await img(loadIndex.base + name + '.webp'), c = cv(im.width * half, im.height * half), g = c.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(im, 0, 0, c.width, c.height); const tint = col => { const t = cv(c.width, c.height), q = t.getContext('2d'); q.drawImage(c, 0, 0); q.globalCompositeOperation = 'source-in'; q.fillStyle = col; q.fillRect(0, 0, t.width, t.height); return t; }; const s = { c, w: tint('#fff6e2'), d: tint('#141018'), half, name }; s.ready = 1; SH.set(id, s); return s; })(); SH.set(id, p); } return p; }
export function drop(keep) { for (const id of SH.keys()) if (id.endsWith('@0.5') && !keep.some(k => id.startsWith(k + '@'))) SH.delete(id); }
const PC = new Map();
export function part(name, key, half = .5) { const id = name + '|' + key + half; let p = PC.get(id); const s = SH.get(name + '@' + half); if (!s?.ready) return null; if (p && p.s === s) return p; const m = AT[name], q = m?.[key + ':c'], e = m?.[key + ':i']; if (!q) return null; const f = a => ({ sx: a[0] * half, sy: a[1] * half, sw: a[2] * half, sh: a[3] * half, x: a[4], y: a[5], w: a[2] / a[6], h: a[3] / a[6] }); p = { s, c: f(q), i: f(e) }; PC.set(id, p); return p; }
const put = (g, sh, a) => g.drawImage(sh, a.sx, a.sy, a.sw, a.sh, a.x, a.y, a.w, a.h);
export function stamp(g, l, mode) { // l: groups of [part, matrix]; outline first, colour on top, group by group
  if (mode === 'ghost') { for (const q of l) for (const [p, m] of q) { g.setTransform(...m); put(g, p.s.w, p.c); } return; }
  for (const q of l) { for (const [p, m] of q) { g.setTransform(...m); put(g, mode === 'sil' ? p.s.d : p.s.c, p.i); } if (mode === 'sil') continue; for (const [p, m] of q) { g.setTransform(...m); put(g, mode === 'white' ? p.s.w : p.s.c, p.c); } }
}
