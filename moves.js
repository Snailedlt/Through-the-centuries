// Turns the move data into something a person can read: which buttons, what it does.
import { CAST, DIRS } from './cast.js';
export const LAB = {
  kb1: { u: 'W', d: 'S', f: 'D', b: 'A', lt: 'J', hv: 'K', sk: 'L', blk: 'I', leg: 'U', jump: 'Space', dodge: 'Shift' },
  kb1s: { u: 'W', d: 'S', f: 'D', b: 'A', lt: 'F', hv: 'G', sk: 'H', blk: 'R', leg: 'T', jump: 'Space', dodge: 'Shift' },
  kb2: { u: '↑', d: '↓', f: '→', b: '←', lt: 'J', hv: 'K', sk: 'L', blk: 'I', leg: 'U', jump: 'N', dodge: 'O' },
  pad: { u: '↑', d: '↓', f: '→', b: '←', lt: 'X', hv: 'Y', sk: 'B', blk: 'LT', leg: 'LB', jump: 'A', dodge: 'RB' },
  touch: { u: '↑', d: '↓', f: '→', b: '←', lt: 'Light', hv: 'Heavy', sk: 'Skill', blk: 'Block', leg: 'Legend', jump: 'Jump', dodge: 'Dodge' },
};
export const cap = (dev, k) => { const l = LAB[dev][k], pad = dev === 'pad' && 'XYBA'.includes(l); return `<kbd class="${['lt', 'hv', 'sk', 'blk'].includes(k) ? k : ''} ${pad ? 'o' : ''}" data-k="${k}">${l}</kbd>`; };
const ACTS = { shell: 'Pistol blast straight ahead', shotUp: 'Pistol blast upwards', shotDown: 'Blast downwards that throws her up', aimed: 'One aimed shot, any range', long: 'One aimed shot, goes through people', bow: 'A full draw of the bow' };
export function describe(m, kind) {
  if (Array.isArray(m)) { const e = m[m.length - 1].hits[0]; return `${m.length} hits, press again for each. The last one ${e.ang > 100 ? 'throws them behind you' : e.ang > 50 ? 'lifts them' : 'knocks them away'}`; }
  if (m.act) return ACTS[m.act]; const h = m.hits[m.hits.length - 1], r = Math.abs(h.x) + h.rx, a = []; const n = m.hits.length;
  if (m.slam) a.push(m.sw ? 'Dives down and shakes the floor' : 'Dives point first'); else if (h.ang > 100) a.push('Hooks them past you'); else if (h.x < -.5) a.push(r > 3.4 ? 'Long hit behind you' : 'Hits behind you'); else if (h.y > 1.85 || h.ang > 80) a.push(h.y > 2.75 ? 'High reach, sends them up' : 'Sends them up'); else if (h.ang < -20) a.push('Spikes them down'); else if (Math.abs(h.x) < .3 && h.rx > 1) a.push(h.y < .7 ? 'Low, both sides at once' : 'All around you'); else if (h.y < .6) a.push(m.hits[0].fx ? 'Pounds the floor' : r > 3 ? 'Long low sweep' : 'Low, trips them'); else a.push(r > 4 ? 'Longest reach' : r > 3.3 ? 'Long reach' : h.fx === 'quake' ? 'Overhead smash' : m.push > 12 ? 'Rushes in' : kind === 'hv' ? 'Big hit in front' : 'Quick hit in front');
  if (n > 1) a.push(n + ' hits'); if (m.push > 12 && a[0] !== 'Rushes in') a.push('rushes in'); if (m.armor) a.push('light hits will not stop it'); if (m.inv) a.push('cannot be hit on the way'); if (m.on && !m.slam) a.push('shakes the floor'); return a.join(', ');
}
const dmg = m => { const l = Array.isArray(m) ? m : [m]; const s = l.reduce((a, q) => a + q.hits.reduce((b, h) => b + h.dmg, 0), 0); return Math.round(s); };
const NAME = { n: 'Standing still', f: 'Forward', u: 'Up', d: 'Down', b: 'Back', an: 'In the air', af: 'Air, forward', au: 'Air, up', ad: 'Air, down', ab: 'Air, back' };
export function moveList(id) { // [{ sec, sub, rows: [{ t, keys, name, txt, p, demo }] }]
  const f = CAST[id], out = [], K = (btn, d) => { const a = d[0] === 'a' && d.length === 2, q = a ? d[1] : d; return [...(a ? ['jump', '>'] : []), ...(q === 'n' ? [] : [q, '+']), btn]; };
  const sk = (d, s) => ({ keys: K('sk', d), name: s[0], txt: s[1], p: s[2] >= 1 ? s[2] + ' s' : '', demo: ['sk', d], chg: s[3].chg });
  out.push({ sec: 'Skills', sub: `Work on the ground and in the air. The seconds are how long until it is ready again.${Object.values(f.S).some(s => s[3].chg) ? ' Those marked “hold” can be charged.' : ''}`, rows: ['n', 'f', 'u', 'd', 'b'].map(d => sk(d, f.S[d])) });
  out.push({ sec: 'Legend', sub: 'Once the gold bar on your card is full.', rows: [{ keys: ['leg'], name: f.leg[0], txt: f.leg[1], p: '', demo: ['leg'] }] });
  for (const [k, T, sec, sub] of [['lt', f.L, 'Light', 'Fast, cannot be charged. The number is damage.'], ['hv', f.H, 'Heavy', 'Hold to charge for up to 70 percent more damage.']]) out.push({ sec, sub, rows: Object.keys(NAME).map(d => ({ keys: K(k, d), name: NAME[d], txt: describe(T[d], k), p: T[d].act ? '' : dmg(T[d]), demo: [k, d], chg: k === 'hv' })) });
  const u = { my: 1 }, d = { my: -1 }, L = { lt: 1 }, H = { hv: 1 }, J = { jump: 1 }, c = (keys, name, txt, seq, i) => ({ keys, name, txt, seq, demo: ['c', i] });
  out.push({ sec: 'Combos to try', sub: 'Press the next button as the last hit lands.', rows: [c(['lt', '>', 'lt', '>', 'u', '+', 'hv'], 'Sky high', 'Two lights into an up heavy', [L, L, { ...u, ...H }], 0), c(['d', '+', 'lt', '>', 'u', '+', 'lt', '>', 'jump', '>', 'u', '+', 'lt'], 'Up the stairs', 'Trip, launch, jump after them, launch again', [{ ...d, ...L }, { ...u, ...L }, J, { ...u, ...L, w: .1 }], 1), c(['lt', '>', 'd', '+', 'lt', '>', 'f', '+', 'hv'], 'Off you go', 'Hit, trip, big finish', [L, { ...d, ...L }, { ...H, mx: 1 }], 2), c(['u', '+', 'lt', '>', 'jump', '>', 'lt', '>', 'f', '+', 'hv'], 'Out of the frame', 'Launch, one in the air, send them off', [{ ...u, ...L }, J, { ...L, w: .12 }, { ...H, mx: 1 }], 3)] });
  out.push({ sec: 'Staying alive', sub: 'The same for everybody.', rows: [{ keys: ['blk'], name: 'Block', txt: 'Hold it. Takes hits from the front until your guard runs out. Grabs go through', demo: ['d', 'block'] }, { keys: ['blk'], name: 'Parry', txt: 'Block the moment before the hit lands. They stagger, you strike', demo: ['d', 'parry'] }, { keys: ['dodge'], name: 'Dodge', txt: 'Cannot be hit for a moment. At the very last moment, time slows for everybody else', demo: ['d', 'dodge'] }, { keys: ['dodge'], name: 'Break free', txt: 'While you are being hit. Needs the full red dial', demo: ['d', 'burst'] }] });
  return out;
}
