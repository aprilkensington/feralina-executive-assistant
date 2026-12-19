// Opt-in account backup, stage 1 (api/backup.js). Synthetic data only. node tests/backup.test.mjs
import crypto from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
process.env.SESSION_SECRET = 's'.repeat(40);
process.env.ADMIN_EMAILS = 'ada@example.com,bea@example.com'; // stands in for two current members
process.env.MEMBER_CODES = 'CODEA'; process.env.ALLOW_MEMBER_CODES = '1';
delete process.env.DATABASE_URL; delete process.env.POSTGRES_URL; delete process.env.VERCEL_ENV;
const root = fileURLToPath(new URL('..', import.meta.url));
const ai = await import(root + 'api/ai.js'), mod = await import(root + 'api/backup.js'), handler = mod.default;
let passed = 0, failed = 0; const ok = (c, n) => { if (c) { passed++; console.log('ok   ', n); } else { failed++; console.log('FAIL ', n); } };
const sess = e => ({ 'x-member-session': ai.makeToken('sess', e, 3600e3) });
const A = sess('ada@example.com'), B = sess('bea@example.com'), ENDED = sess('cleo@example.com');
const call = async (body, headers = {}, method = 'POST') => { let status = 0, json = null; const res = { setHeader() {}, status(c) { status = c; return res; }, json(j) { json = j; return res; } };
  await handler({ method, body: JSON.stringify(body), headers, url: '/api/backup' }, res); return { status, json }; };
const quiet = async f => { const e = console.error; console.error = () => {}; try { return await f(); } finally { console.error = e; } };
const doc = (items, order) => ({ items, order: order || Object.keys(items).filter(k => !items[k].d) });
const T = Date.now() - 3600e3;

/* off until switched on */
let r = await call({ task: 'status' }, A);
ok(r.status === 503 && r.json.error === 'backup_unavailable', 'no key and no storage: unavailable, and it says so');
process.env.BACKUP_MEMORY = '1';
r = await call({ task: 'status' }, A);
ok(r.status === 503, 'storage without a key: still unavailable');
const K1 = mod.newKeyEntry('k1'), K2 = mod.newKeyEntry('k2');
process.env.BACKUP_KEY = 'k1:tooshort'; ok(mod.keyring() === null, 'a key that is not 32 bytes is refused');
process.env.BACKUP_KEY = K1 + ',' + K1; ok(mod.keyring() === null, 'two keys with the same id are refused');
process.env.BACKUP_KEY = K1;
ok(Buffer.from(K1.split(':')[1], 'base64').length === 32 && K1 !== mod.newKeyEntry('k1'), 'key generation: 32 random bytes, different every time');

/* who may use it */
r = await call({ task: 'status' }); ok(r.status === 401, 'not signed in: refused');
r = await call({ task: 'status' }, { 'x-member-code': 'CODEA' }); ok(r.status === 403 && r.json.error === 'email_required', 'an access code without an email has no account to save to');
r = await call({ task: 'status' }, { 'x-member-session': A['x-member-session'].slice(0, -2) + 'xx' }); ok(r.status === 401, 'a forged session is refused');
r = await call({ task: 'status' }, { 'x-member-session': ai.makeToken('sess', 'ada@example.com', -1000) }); ok(r.status === 401, 'an expired session is refused');
r = await call({ task: 'load', email: 'bea@example.com', account: 'x' }, A); ok(r.status === 200 && Object.keys(r.json.docs).length === 0, 'the page cannot name an account: extra fields are ignored');

/* consent */
r = await call({ task: 'status' }, A); ok(r.json.on === false && mod._mem.accounts.size === 0, 'off by default, and asking creates nothing');
r = await call({ task: 'save', kind: 'tasks', doc: doc({ a: { v: { t: 'Call the vet' }, m: T } }) }, A);
ok(r.status === 403 && r.json.error === 'no_consent' && mod._mem.docs.size === 0, 'no consent: nothing is saved');
r = await call({ task: 'consent', kinds: { tasks: true, shopping: true } }, A);
ok(r.status === 200 && r.json.on && r.json.consent.tasks && !r.json.consent.northstar, 'consent is per kind; personal free text is not switched on with the rest');
r = await call({ task: 'save', kind: 'northstar', doc: doc({ n: { v: 'private words', m: T } }) }, A);
ok(r.status === 403 && r.json.error === 'no_consent', 'North Star needs its own consent');
r = await call({ task: 'save', kind: 'galaxy', doc: doc({}) }, A); ok(r.status === 400, 'a kind outside Phase 1 (My Galaxy, wellbeing, receipts) cannot be saved at all');
r = await call({ task: 'consent', kinds: { tasks: true } }, ENDED); ok(r.status === 403 && r.json.error === 'membership_required', 'an ended membership cannot switch backup on');

/* saving, encryption, isolation */
r = await call({ task: 'save', kind: 'tasks', device: 'Phone', doc: doc({ a: { v: { t: 'Call the vet for Biscuit' }, m: T }, b: { v: { t: 'Renew passport' }, m: T } }, ['b', 'a']) }, A);
ok(r.status === 200 && r.json.version === 1 && r.json.doc.order.join() === 'b,a', 'first save: version 1, her order kept');
const acctA = [...mod._mem.accounts.values()].find(x => x.email === 'ada@example.com').id, rowA = mod._mem.docs.get(acctA + '|tasks');
ok(/^acct_/.test(acctA) && !acctA.includes('ada') && [...mod._mem.docs.keys()].every(k => !k.includes('@')), 'records are filed under a random account id, never the email');
ok(!rowA.body.includes('vet') && !Buffer.from(rowA.body, 'base64').toString('latin1').includes('Biscuit') && rowA.key_id === 'k1', 'what is stored is unreadable without the key');
await call({ task: 'consent', kinds: { tasks: true } }, B);
r = await call({ task: 'load' }, B); ok(r.status === 200 && Object.keys(r.json.docs).length === 0, 'another member loads none of it');
await call({ task: 'save', kind: 'tasks', doc: doc({ a: { v: { t: 'Bea own task' }, m: T } }) }, B);
r = await call({ task: 'load' }, A); ok(JSON.stringify(r.json).includes('Biscuit') && !JSON.stringify(r.json).includes('Bea own'), 'same item id on two accounts: each sees only her own');
const acctB = [...mod._mem.accounts.values()].find(x => x.email === 'bea@example.com').id;
const keepB = { ...mod._mem.docs.get(acctB + '|tasks') }; mod._mem.docs.set(acctB + '|tasks', { ...rowA });
r = await quiet(() => call({ task: 'load' }, B)); ok(r.status === 500 && r.json.error === 'unreadable' && !JSON.stringify(r.json).includes('Biscuit'), 'a row copied into another account cannot be opened there');
mod._mem.docs.set(acctB + '|tasks', keepB);
const swap = { ...rowA, version: 7 }; mod._mem.docs.set(acctA + '|tasks', swap);
r = await quiet(() => call({ task: 'load' }, A)); ok(r.status === 500, 'a row with a tampered version cannot be opened'); mod._mem.docs.set(acctA + '|tasks', rowA);

/* two devices */
r = await call({ task: 'save', kind: 'tasks', device: 'Laptop', doc: doc({ a: { v: { t: 'Call the vet at 3' }, m: T + 1000 }, c: { v: { t: 'Book flights' }, m: T + 1000 } }, ['c', 'a']) }, A);
ok(r.json.version === 2 && r.json.doc.items.a.v.t === 'Call the vet at 3' && r.json.doc.items.b && r.json.doc.items.c, 'second device: its edit and its new item are merged, the first device\'s item is kept');
ok(r.json.doc.order.join() === 'c,a,b', 'order: the device in her hand wins, items it has not seen go after');
r = await call({ task: 'save', kind: 'tasks', device: 'Phone', doc: doc({ a: { v: { t: 'Call the vet for Biscuit' }, m: T }, b: { m: T + 2000, d: 1 } }, ['a']) }, A);
ok(r.json.doc.items.a.v.t === 'Call the vet at 3' && r.json.doc.items.b.d === 1 && !r.json.doc.order.includes('b'), 'an older copy of an item never overwrites a newer edit; a deletion is recorded');
r = await call({ task: 'save', kind: 'tasks', device: 'Old tablet', doc: doc({ a: { v: { t: 'Call the vet for Biscuit' }, m: T }, b: { v: { t: 'Renew passport' }, m: T } }, ['b', 'a']) }, A);
ok(r.json.doc.items.b.d === 1 && !r.json.doc.order.includes('b') && r.json.doc.items.c, 'an older device reconnecting does not bring a deleted item back');
r = await call({ task: 'load' }, A); ok(!r.json.docs.tasks.doc.order.includes('b') && r.json.docs.tasks.doc.order.length === 2, 'the deleted item stays deleted for every device that loads');
r = await call({ task: 'save', kind: 'tasks', doc: doc({ z: { v: { t: 'From the future' }, m: Date.now() + 9e9 }, a: { m: Date.now() + 9e9, d: 1 } }) }, A);
const capped = r.json.doc.items.z.m; ok(capped <= Date.now() + 5 * 60e3 + 1000, 'a device clock set far ahead cannot win every later edit');
r = await call({ task: 'save', kind: 'tasks', doc: { items: { 'bad id!': { v: 1, m: 1 }, ok1: 'nope' }, order: 'x' } }, A); ok(r.status === 200 && !r.json.doc.items['bad id!'] && !r.json.doc.items.ok1, 'malformed items are dropped, not stored');
r = await call({ task: 'save', kind: 'tasks', doc: doc({ big: { v: 'x'.repeat(400000), m: T } }) }, A); ok(r.status === 413, 'an oversized save is refused');

/* simultaneous saves: neither is lost */
const before = (await call({ task: 'load' }, A)).json.docs.tasks.version;
const [p, q] = await Promise.all([call({ task: 'save', kind: 'tasks', doc: doc({ p1: { v: { t: 'From phone' }, m: Date.now() } }) }, A), call({ task: 'save', kind: 'tasks', doc: doc({ q1: { v: { t: 'From laptop' }, m: Date.now() } }) }, A)]);
r = await call({ task: 'load' }, A);
ok(p.status === 200 && q.status === 200 && r.json.docs.tasks.doc.items.p1 && r.json.docs.tasks.doc.items.q1 && r.json.docs.tasks.version === before + 2, 'two saves at the same moment: both land, versions do not collide');

/* a failed save changes nothing and says so */
const snap = JSON.stringify([...mod._mem.docs]); mod._mem.fail = 'put';
r = await quiet(() => call({ task: 'save', kind: 'tasks', doc: doc({ f: { v: { t: 'Lost?' }, m: Date.now() } }) }, A));
ok(r.status === 503 && r.json.saved === false && JSON.stringify([...mod._mem.docs]) === snap, 'failed save: reported as not saved, stored copy untouched'); mod._mem.fail = '';

/* key rotation and loss */
process.env.BACKUP_KEY = K2 + ',' + K1;
r = await call({ task: 'load' }, A); ok(r.status === 200 && r.json.docs.tasks.doc.items.c, 'after rotation, rows sealed with the old key still open');
r = await call({ task: 'save', kind: 'tasks', doc: doc({}) }, A); ok(mod._mem.docs.get(acctA + '|tasks').key_id === 'k2', 'the next save reseals with the new key');
process.env.BACKUP_KEY = K2;
r = await call({ task: 'load' }, A); ok(r.status === 200, 'once resealed, the old key can be retired');
r = await quiet(() => call({ task: 'load' }, B)); const rowB = JSON.stringify(mod._mem.docs.get(acctB + '|tasks'));
ok(r.status === 500 && r.json.error === 'key_missing', 'a row whose key was retired too early: reported, not guessed at');
r = await quiet(() => call({ task: 'save', kind: 'tasks', doc: doc({ n: { v: { t: 'new' }, m: Date.now() } }) }, B));
ok(r.status === 500 && r.json.saved === false && JSON.stringify(mod._mem.docs.get(acctB + '|tasks')) === rowB, 'and it is never overwritten while unreadable, so restoring the key recovers it');
process.env.BACKUP_KEY = K2 + ',' + K1; r = await call({ task: 'load' }, B); ok(r.status === 200 && JSON.stringify(r.json).includes('Bea own'), 'key recovery: putting the old key back opens it again');

/* history */
ok(mod._mem.history.filter(h => h.account === acctA && h.kind === 'tasks').length <= 10 && mod._mem.history.some(h => h.account === acctA), 'earlier versions are kept, at most 10 per kind');

/* ended membership: read and delete, not write */
mod._mem.accounts.set('acct_cleo', { id: 'acct_cleo', email: 'cleo@example.com', consent: { tasks: true } });
mod._mem.docs.set('acct_cleo|tasks', { version: 1, ...mod.seal(mod.keyring(), 'acct_cleo', 'tasks', 1, doc({ a: { v: { t: 'Cleo task' }, m: T } })), device: '' });
r = await call({ task: 'load' }, ENDED); ok(r.status === 200 && JSON.stringify(r.json).includes('Cleo task'), 'after a membership ends she can still load her copy to export it');
r = await call({ task: 'save', kind: 'tasks', doc: doc({}) }, ENDED); ok(r.status === 403 && r.json.error === 'membership_required', 'but cannot save to it');
r = await call({ task: 'delete' }, ENDED); ok(r.status === 200 && r.json.deleted === 1 && !mod._mem.accounts.has('acct_cleo') && !mod._mem.docs.has('acct_cleo|tasks'), 'and can delete it at once');

/* deletion */
mod._mem.fail = 'remove'; r = await quiet(() => call({ task: 'delete', kinds: ['tasks'] }, B)); mod._mem.fail = '';
ok(r.status === 503 && mod._mem.docs.has(acctB + '|tasks'), 'failed deletion: reported as failed');
r = await call({ task: 'delete', kinds: ['tasks'] }, B);
ok(r.json.deleted === 1 && !mod._mem.docs.has(acctB + '|tasks') && !mod._mem.history.some(h => h.account === acctB) && mod._mem.docs.has(acctA + '|tasks'), 'delete one kind: rows and history gone, other members untouched');
r = await call({ task: 'save', kind: 'tasks', doc: doc({}) }, B); ok(r.status === 403, 'deleting a kind also withdraws its consent');
r = await call({ task: 'delete' }, A); ok(r.json.deleted >= 1 && ![...mod._mem.docs.keys()].some(k => k.startsWith(acctA)) && !mod._mem.accounts.has(acctA), 'delete everything: records, history and the account id are removed');
r = await call({ task: 'status' }, A); ok(r.json.on === false && Object.keys(r.json.kinds).length === 0, 'afterwards the account reports nothing saved');

/* staging and production never share a key or a store */
const run = (env, code) => JSON.parse(execFileSync(process.execPath, ['--input-type=module', '-e', code], { cwd: root, env: { PATH: process.env.PATH, ...env }, encoding: 'utf8' }).trim().split('\n').pop());
const RING = "const m = await import('./api/backup.js'); const k = m.keyring(); console.log(JSON.stringify({ ids: k ? k.map(x => x.id) : null }));";
ok(run({ VERCEL_ENV: 'preview', BACKUP_KEY: K1 }, RING).ids === null, 'staging ignores the production key');
ok(run({ VERCEL_ENV: 'preview', BACKUP_KEY: K1, STAGING_BACKUP_KEY: mod.newKeyEntry('s1') }, RING).ids.join() === 's1', 'staging uses only its own key');
ok(run({ VERCEL_ENV: 'production', BACKUP_KEY: K1, STAGING_BACKUP_KEY: mod.newKeyEntry('s1') }, RING).ids.join() === 'k1', 'production uses only its own key');
const MEMP = "process.env.SESSION_SECRET='s'.repeat(40); process.env.ADMIN_EMAILS='ada@example.com'; const ai = await import('./api/ai.js'); const m = await import('./api/backup.js'); let out; const res = { setHeader(){}, status(c){ return { json(j){ out = { c, j }; } }; } }; await m.default({ method:'POST', headers:{ 'x-member-session': ai.makeToken('sess','ada@example.com',3600e3) }, body: JSON.stringify({ task:'status' }) }, res); console.log(JSON.stringify(out));";
ok(run({ VERCEL_ENV: 'production', BACKUP_KEY: K1, BACKUP_MEMORY: '1' }, MEMP).c === 503, 'the in-memory test store can never be switched on in production');

console.log(`\n${passed} passed, ${failed} failed`); process.exit(failed ? 1 : 0);
