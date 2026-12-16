// Reminders with push (api/remind.js). node tests/remind.test.mjs
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
process.env.SESSION_SECRET = 's'.repeat(40); process.env.OPENAI_API_KEY = 'sk';
process.env.MEMBER_CODES = 'CODEA,CODEB'; process.env.ALLOW_MEMBER_CODES = '1';
delete process.env.DATABASE_URL; delete process.env.POSTGRES_URL; delete process.env.QSTASH_TOKEN; delete process.env.VAPID_PUBLIC_KEY;
const qcalls = []; let pushes = [], goneEndpoint = '';
global.fetch = async (url, opts = {}) => { url = String(url);
  if (url.includes('qstash')) { qcalls.push({ url, opts }); return { ok: true, status: 200, json: async () => ({ messageId: 'msg_' + qcalls.length }) }; }
  throw new Error('unexpected fetch ' + url); };
const here = fileURLToPath(new URL('.', import.meta.url));
const mod = await import(here + '../api/remind.js'); const handler = mod.default;
mod._setPush({ sendNotification: async (sub, payload) => { if (sub.endpoint === goneEndpoint) { const e = new Error('gone'); e.statusCode = 410; throw e; } pushes.push({ sub, payload: JSON.parse(payload) }); } });
let passed = 0, failed = 0; const ok = (c, n) => { if (c) { passed++; console.log('ok   ', n); } else { failed++; console.log('FAIL ', n); } };
const call = async (body, headers = {}, method = 'POST', url = '/api/remind', raw) => { let status = 0, json = null; const res = { status(c) { status = c; return res; }, json(j) { json = j; return res; } };
  await handler({ method, body: raw ?? JSON.stringify(body), headers, url }, res); return { status, json }; };
const A = { 'x-member-code': 'CODEA' }, B = { 'x-member-code': 'CODEB' };
const SUB = { endpoint: 'https://web.push.apple.com/abc123defghijk', keys: { p256dh: 'B'.repeat(87), auth: 'a'.repeat(22) } };
const soon = new Date(Date.now() + 3600e3).toISOString();

let r = await call({ task: 'list' }, A);
ok(r.status === 503, 'without a database it says so');
process.env.INBOX_MEMORY = '1';
r = await call({ task: 'list' });
ok(r.status === 401, 'only a member can set reminders');
r = await call({ task: 'key' }, A);
ok(r.status === 200 && r.json.key === '' && r.json.scheduled === false, 'says when push is not switched on yet');
r = await call({ task: 'subscribe', sub: SUB }, A);
ok(r.status === 503, 'a phone cannot register until push is switched on');
process.env.VAPID_PUBLIC_KEY = 'BPUB'; process.env.VAPID_PRIVATE_KEY = 'priv';
r = await call({ task: 'subscribe', sub: { endpoint: 'http://evil', keys: {} } }, A);
ok(r.status === 400, 'a malformed subscription is refused');
r = await call({ task: 'subscribe', sub: { ...SUB, endpoint: 'https://evil.example.com/push/abc123' } }, A);
ok(r.status === 400, 'only real push services (Apple, Google, Mozilla, Microsoft) are accepted');
r = await call({ task: 'subscribe', sub: SUB }, A);
ok(r.status === 200, 'her phone registers for reminders');
await call({ task: 'subscribe', sub: SUB }, B);
r = await call({ task: 'test' }, B);
ok(r.json.sent === 0, 'another member cannot take over her phone');
r = await call({ task: 'test' }, A);
ok(r.json.sent === 1 && pushes[0].payload.body.includes('reminders will look'), 'a test notification reaches her phone');

r = await call({ task: 'add', t: 'Call the pediatrician', at: soon }, A);
const id = r.json.id;
ok(r.status === 200 && id && r.json.scheduled === false, 'a reminder is saved (no exact-time service yet)');
r = await call({ task: 'add', t: 'x', at: '2001-01-01T00:00:00Z' }, A);
ok(r.status === 400 && r.json.error === 'bad_time', 'a time in the past is refused');
r = await call({ task: 'list' }, B);
ok(r.json.items.length === 0, 'one member never sees another\'s reminders');
r = await call({ task: 'remove', id }, B);
r = await call({ task: 'list' }, A);
ok(r.json.items.length === 1, 'another member cannot remove her reminder');

process.env.QSTASH_TOKEN = 'qt'; process.env.QSTASH_CURRENT_SIGNING_KEY = 'sigkey'; process.env.QSTASH_NEXT_SIGNING_KEY = 'next';
r = await call({ task: 'add', t: 'Take the cake out', at: soon }, A);
const id2 = r.json.id, qc = qcalls[0];
const far = await call({ task: 'add', t: 'Renew passport', at: new Date(Date.now() + 30 * 864e5).toISOString() }, A);
ok(far.json.scheduled === false, 'more than a week ahead waits for the daily check to book it (QStash free plan: 7 days)');
ok(r.json.scheduled && qc.url.includes('/v2/publish/https://assistant.aprilkensington.com/api/remind?deliver=' + id2) && +qc.opts.headers['Upstash-Not-Before'] === Math.floor(Date.parse(soon) / 1000), 'with QStash, it is booked for the exact minute');

const jwt = (claims, key = 'sigkey') => { const h = Buffer.from(JSON.stringify({ alg: 'HS256', typ: 'JWT' })).toString('base64url'), p = Buffer.from(JSON.stringify(claims)).toString('base64url'); return `${h}.${p}.${crypto.createHmac('sha256', key).update(`${h}.${p}`).digest('base64url')}`; };
const raw = JSON.stringify({ id: id2 }), bh = crypto.createHash('sha256').update(raw).digest('base64url'), url = 'https://assistant.aprilkensington.com/api/remind?deliver=' + id2;
const claims = { iss: 'Upstash', sub: url, exp: Date.now() / 1000 + 300, nbf: Date.now() / 1000 - 5, body: bh };
pushes = [];
r = await call(null, { 'upstash-signature': jwt(claims, 'wrong') }, 'POST', '/api/remind?deliver=' + id2, raw);
ok(r.status === 401 && pushes.length === 0, 'a forged callback sends nothing');
r = await call(null, { 'upstash-signature': jwt(claims) }, 'POST', '/api/remind?deliver=' + id2, raw);
ok(r.status === 200 && r.json.early === true && pushes.length === 0, 'an early callback (a moved reminder) waits for its time');
await call({ task: 'add', id: id2, t: 'Take the cake out', at: new Date(Date.now() + 1000).toISOString() }, A);
ok(qcalls.some(c => c.opts.method === 'DELETE'), 'moving a reminder cancels its old booking');
r = await call(null, { 'upstash-signature': jwt(claims, 'next') }, 'POST', '/api/remind?deliver=' + id2, raw);
ok(r.status === 200 && pushes.length === 1 && pushes[0].payload.body === 'Take the cake out' && pushes[0].payload.url.includes(id2), 'at the time, the push arrives with her words (next signing key accepted)');
r = await call(null, { 'upstash-signature': jwt(claims) }, 'POST', '/api/remind?deliver=' + id2, raw);
ok(pushes.length === 1, 'a repeated callback never sends twice');

goneEndpoint = SUB.endpoint;
await call({ task: 'add', t: 'Ring Mum', at: new Date(Date.now() + 1000).toISOString() }, A);
process.env.CRON_SECRET = 'cs';
r = await call(null, {}, 'GET', '/api/remind?sweep=1');
ok(r.status === 401, 'the daily check only runs for Vercel Cron');
await new Promise(t => setTimeout(t, 1100));
r = await call(null, { authorization: 'Bearer cs' }, 'GET', '/api/remind?sweep=1');
r = await call({ task: 'test' }, A);
ok(r.json.sent === 0, 'a phone that unsubscribed is forgotten');
await call({ task: 'subscribe', sub: { ...SUB, endpoint: SUB.endpoint + 'x' } }, A);
process.env.MEMBER_CODES = 'CODEB';
r = await call(null, { authorization: 'Bearer cs' }, 'GET', '/api/remind?sweep=1');
ok(r.json.removed >= 1, 'when membership ends, her reminders and phones are deleted');
process.env.MEMBER_CODES = 'CODEA,CODEB'; await call({ task: 'subscribe', sub: { ...SUB, endpoint: SUB.endpoint + 'y' } }, A);
let lim = 0; for (let i = 0; i < 6; i++) { const t = await call({ task: 'test' }, A); if (t.status === 429) lim++; }
ok(lim >= 1, 'test notifications are limited, so nobody can spam a phone');

// the real web-push library must load the way api/remind.js loads it (v4 has no default export)
{ const m = await import('web-push'); const w = typeof m.setVapidDetails === 'function' ? m : m.default; let good = false;
  try { const k = w.generateVAPIDKeys(); w.setVapidDetails('mailto:test@example.com', k.publicKey, k.privateKey); good = true; } catch {}
  ok(good, 'the real push library loads and accepts keys'); }
console.log(`\n${passed} passed, ${failed} failed`); process.exit(failed ? 1 : 0);
