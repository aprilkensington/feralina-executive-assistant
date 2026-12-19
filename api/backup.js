// Opt-in account backup of ordinary records (Phase 1, stage 1: server only; no screen uses it yet).
// POST /api/backup  { task: 'status' | 'consent' | 'save' | 'load' | 'delete' }
//
// Rules this file keeps:
//   - Whose records: only the email inside her verified session. The page never names an account.
//   - Ownership key: a random account id, never the email. The email only finds the id.
//   - At rest: AES-256-GCM, one key per account derived from the master key, bound to account, kind and version.
//   - Consent: nothing is saved for a kind she has not switched on.
//   - Two devices: saves are merged item by item on the server; a deleted item stays deleted when an older device reconnects.
//   - A failed save changes nothing and says so.
// Settings: BACKUP_KEY on production, STAGING_BACKUP_KEY on staging (previews never read BACKUP_KEY).
//   Format: "id:base64key[,id:base64key...]" where each key is 32 random bytes. The first entry seals new saves;
//   later entries only open older rows, which is how a key is rotated.
import crypto from 'node:crypto';
import { neon } from '@neondatabase/serverless';
import { memberFrom, sign, safeEq, unb64, dbUrl, normEmail, STAGING } from './ai.js';

export const KINDS = ['tasks', 'shopping', 'purchases', 'settings', 'northstar'];
export const SENSITIVE_KINDS = ['northstar']; // personal free text: its own consent, never switched on by "all"
const MAX_BYTES = 300000, MAX_ITEMS = 3000, HISTORY_KEEP = 10, HISTORY_DAYS = 30, TOMBSTONE_DAYS = 400, SKEW_MS = 5 * 60e3;
const ID_OK = /^[A-Za-z0-9_.:-]{1,64}$/;

/* ---------- keys ---------- */
export function keyring() {
  const raw = String((STAGING ? process.env.STAGING_BACKUP_KEY : process.env.BACKUP_KEY) || '').trim();
  if (!raw) return null;
  const list = [];
  for (const part of raw.split(',')) {
    const m = /^\s*([A-Za-z0-9_-]{1,16}):([A-Za-z0-9+/=_-]+)\s*$/.exec(part); if (!m) return null;
    const key = Buffer.from(m[2], 'base64'); if (key.length !== 32) return null;
    if (list.some(k => k.id === m[1])) return null;
    list.push({ id: m[1], key });
  }
  return list.length ? list : null;
}
export const newKeyEntry = id => `${id}:${crypto.randomBytes(32).toString('base64')}`; // for the owner's key ceremony and for tests
const accountKey = (master, account) => Buffer.from(crypto.hkdfSync('sha256', master, Buffer.from(account), Buffer.from('feralina-backup/v1'), 32));
const aad = (account, kind, version) => Buffer.from(`${account}|${kind}|${version}`);
export function seal(ring, account, kind, version, obj) {
  const k = ring[0], iv = crypto.randomBytes(12), c = crypto.createCipheriv('aes-256-gcm', accountKey(k.key, account), iv);
  c.setAAD(aad(account, kind, version));
  const ct = Buffer.concat([c.update(JSON.stringify(obj), 'utf8'), c.final()]);
  return { body: Buffer.concat([iv, c.getAuthTag(), ct]).toString('base64'), key_id: k.id };
}
export function open(ring, account, kind, version, row) {
  const k = ring.find(x => x.id === row.key_id); if (!k) throw Object.assign(new Error('key_missing'), { code: 'key_missing' });
  const buf = Buffer.from(String(row.body), 'base64');
  const d = crypto.createDecipheriv('aes-256-gcm', accountKey(k.key, account), buf.subarray(0, 12));
  d.setAAD(aad(account, kind, version)); d.setAuthTag(buf.subarray(12, 28));
  try { return JSON.parse(Buffer.concat([d.update(buf.subarray(28)), d.final()]).toString('utf8')); }
  catch (e) { throw Object.assign(new Error('unreadable'), { code: 'unreadable' }); }
}

/* ---------- merge ---------- */
// A document is { items: { id: { v, m } | { m, d: 1 } }, order: [id] }. m is when that item was last changed on a device.
export function cleanDoc(doc, now) {
  const out = { items: {}, order: [] }; if (!doc || typeof doc !== 'object') return out;
  const items = doc.items && typeof doc.items === 'object' && !Array.isArray(doc.items) ? doc.items : {};
  let n = 0;
  for (const id of Object.keys(items)) {
    const it = items[id]; if (!ID_OK.test(id) || !it || typeof it !== 'object' || ++n > MAX_ITEMS) continue;
    const m = Math.min(Math.max(0, Math.floor(Number(it.m) || 0)), now + SKEW_MS); // a device clock set ahead cannot win forever
    out.items[id] = it.d ? { m, d: 1 } : { v: it.v === undefined ? null : it.v, m };
  }
  const seen = new Set();
  for (const id of Array.isArray(doc.order) ? doc.order : []) if (typeof id === 'string' && out.items[id] && !out.items[id].d && !seen.has(id)) { seen.add(id); out.order.push(id); }
  return out;
}
export function merge(server, incoming, now) {
  const a = cleanDoc(server, now), b = cleanDoc(incoming, now), items = {};
  for (const id of new Set([...Object.keys(a.items), ...Object.keys(b.items)])) {
    const x = a.items[id], y = b.items[id];
    // the later change wins; on a tie a deletion wins, then the copy already saved
    const pick = !x ? y : !y ? x : y.m > x.m ? y : y.m < x.m ? x : (y.d && !x.d) ? y : x;
    if (pick.d && now - pick.m > TOMBSTONE_DAYS * 86400e3) continue;
    items[id] = pick;
  }
  // her order on the device in her hand is kept; items it has not seen are added after it
  const live = id => items[id] && !items[id].d, order = [], seen = new Set();
  for (const id of [...b.order, ...a.order, ...Object.keys(items)]) if (live(id) && !seen.has(id)) { seen.add(id); order.push(id); }
  return { items, order };
}

/* ---------- storage ---------- */
const memOn = () => process.env.BACKUP_MEMORY === '1' && process.env.VERCEL_ENV !== 'production';
const mem = { accounts: new Map(), docs: new Map(), history: [], fail: '' };
export const _mem = mem; // tests only
let ready = false;
async function db() {
  const sql = neon(dbUrl());
  if (!ready) {
    await sql.query('CREATE TABLE IF NOT EXISTS backup_accounts (id text PRIMARY KEY, email text UNIQUE NOT NULL, consent jsonb NOT NULL DEFAULT \'{}\', created timestamptz DEFAULT now(), updated timestamptz DEFAULT now())');
    await sql.query('CREATE TABLE IF NOT EXISTS backup_docs (account text NOT NULL, kind text NOT NULL, version integer NOT NULL, body text NOT NULL, key_id text NOT NULL, device text, updated timestamptz DEFAULT now(), PRIMARY KEY (account, kind))');
    await sql.query('CREATE TABLE IF NOT EXISTS backup_history (account text NOT NULL, kind text NOT NULL, version integer NOT NULL, body text NOT NULL, key_id text NOT NULL, saved timestamptz DEFAULT now(), PRIMARY KEY (account, kind, version))');
    ready = true;
  }
  return sql;
}
const storageOk = () => !!dbUrl() || memOn();
const store = {
  async account(email, create) {
    if (memOn()) { if (mem.fail === 'account') throw new Error('store');
      let a = [...mem.accounts.values()].find(x => x.email === email);
      if (!a && create) { a = { id: 'acct_' + crypto.randomBytes(12).toString('base64url'), email, consent: {} }; mem.accounts.set(a.id, a); }
      return a ? { id: a.id, consent: { ...a.consent } } : null; }
    const sql = await db();
    if (create) await sql.query('INSERT INTO backup_accounts (id, email) VALUES ($1, $2) ON CONFLICT (email) DO NOTHING', ['acct_' + crypto.randomBytes(12).toString('base64url'), email]);
    const r = await sql.query('SELECT id, consent FROM backup_accounts WHERE email = $1', [email]);
    return r[0] ? { id: r[0].id, consent: r[0].consent || {} } : null;
  },
  async setConsent(id, consent) {
    if (memOn()) { mem.accounts.get(id).consent = { ...consent }; return; }
    await (await db()).query('UPDATE backup_accounts SET consent = $2, updated = now() WHERE id = $1', [id, JSON.stringify(consent)]);
  },
  async get(id, kind) {
    if (memOn()) { if (mem.fail === 'get') throw new Error('store'); const r = mem.docs.get(id + '|' + kind); return r ? { ...r } : null; }
    const r = await (await db()).query('SELECT version, body, key_id, device, updated FROM backup_docs WHERE account = $1 AND kind = $2', [id, kind]);
    return r[0] ? { version: r[0].version, body: r[0].body, key_id: r[0].key_id, device: r[0].device, updated: new Date(r[0].updated).toISOString() } : null;
  },
  // Writes only if the saved version is still the one this save started from. Returns false when another device got there first.
  async put(id, kind, from, row) {
    if (memOn()) { if (mem.fail === 'put') throw new Error('store');
      const cur = mem.docs.get(id + '|' + kind); if ((cur ? cur.version : 0) !== from) return false;
      if (cur) mem.history.push({ account: id, kind, version: cur.version, body: cur.body, key_id: cur.key_id, saved: Date.now() });
      mem.docs.set(id + '|' + kind, { ...row, updated: new Date().toISOString() });
      const h = mem.history.filter(x => x.account === id && x.kind === kind).sort((x, y) => y.version - x.version).slice(HISTORY_KEEP);
      mem.history = mem.history.filter(x => !h.includes(x)); return true; }
    const sql = await db(); let r;
    if (!from) r = await sql.query('INSERT INTO backup_docs (account, kind, version, body, key_id, device) VALUES ($1,$2,$3,$4,$5,$6) ON CONFLICT (account, kind) DO NOTHING RETURNING version', [id, kind, row.version, row.body, row.key_id, row.device]);
    else r = await sql.query('WITH old AS (SELECT version, body, key_id FROM backup_docs WHERE account = $1 AND kind = $2 AND version = $7), kept AS (INSERT INTO backup_history (account, kind, version, body, key_id) SELECT $1, $2, version, body, key_id FROM old ON CONFLICT DO NOTHING) UPDATE backup_docs SET version = $3, body = $4, key_id = $5, device = $6, updated = now() WHERE account = $1 AND kind = $2 AND version = $7 RETURNING version', [id, kind, row.version, row.body, row.key_id, row.device, from]);
    if (!r.length) return false;
    await sql.query('DELETE FROM backup_history WHERE account = $1 AND kind = $2 AND (version <= $3 OR saved < now() - make_interval(days => $4))', [id, kind, row.version - 1 - HISTORY_KEEP, HISTORY_DAYS]);
    return true;
  },
  async remove(id, kinds, all) {
    if (memOn()) { if (mem.fail === 'remove') throw new Error('store'); let n = 0;
      for (const k of kinds) { if (mem.docs.delete(id + '|' + k)) n++; }
      mem.history = mem.history.filter(x => !(x.account === id && kinds.includes(x.kind)));
      if (all) mem.accounts.delete(id); return n; }
    const sql = await db();
    await sql.query('DELETE FROM backup_history WHERE account = $1 AND kind = ANY($2)', [id, kinds]);
    const r = await sql.query('DELETE FROM backup_docs WHERE account = $1 AND kind = ANY($2) RETURNING kind', [id, kinds]);
    if (all) await sql.query('DELETE FROM backup_accounts WHERE id = $1', [id]);
    return r.length;
  }
};

/* ---------- who is asking ---------- */
// A valid, unexpired session names her email even after her membership has ended, so she can still export or delete.
function sessionEmail(req) {
  const tok = String((req.headers || {})['x-member-session'] || ''), i = tok.lastIndexOf('.');
  if (i < 1 || !process.env.SESSION_SECRET) return '';
  const p = tok.slice(0, i); if (!safeEq(sign(p), tok.slice(i + 1))) return '';
  let parts; try { parts = unb64(p).split('|'); } catch (e) { return ''; }
  if (parts.length !== 3 || parts[0] !== 'sess' || !(Number(parts[2]) > Date.now())) return '';
  return normEmail(parts[1]);
}

export default async function handler(req, res) {
  if (req.method !== 'POST') return res.status(405).json({ error: 'POST only' });
  let body; try { body = typeof req.body === 'string' ? JSON.parse(req.body || '{}') : (req.body || {}); } catch (e) { return res.status(400).json({ error: 'bad json' }); }
  if (!body || typeof body !== 'object' || Array.isArray(body)) return res.status(400).json({ error: 'bad json' });
  if (res.setHeader) res.setHeader('Cache-Control', 'no-store');
  const task = String(body.task || '');
  if (!['status', 'consent', 'save', 'load', 'delete'].includes(task)) return res.status(400).json({ error: 'unknown task' });

  const email = sessionEmail(req);
  if (!email) {
    const m = await memberFrom(req).catch(() => '');
    return m ? res.status(403).json({ error: 'email_required' }) : res.status(401).json({ error: 'sign_in' }); // an access code alone has no account to save to
  }
  const ring = keyring();
  if (!ring || !storageOk()) return res.status(503).json({ error: 'backup_unavailable' });
  const active = (await memberFrom(req).catch(() => '')) === email; // saving and switching on need a current membership; reading and deleting do not

  try {
    if (task === 'status') {
      const a = await store.account(email, false), kinds = {};
      if (a) for (const k of KINDS) { const r = await store.get(a.id, k); if (r) kinds[k] = { version: r.version, updated: r.updated, device: r.device || '' }; }
      return res.status(200).json({ ok: true, on: !!a && KINDS.some(k => a.consent[k]), consent: a ? a.consent : {}, kinds, active });
    }

    if (task === 'consent') {
      const want = body.kinds && typeof body.kinds === 'object' ? body.kinds : {};
      const turningOn = KINDS.some(k => want[k] === true);
      if (turningOn && !active) return res.status(403).json({ error: 'membership_required' });
      const a = await store.account(email, turningOn); if (!a) return res.status(200).json({ ok: true, on: false, consent: {} });
      const consent = { ...a.consent };
      for (const k of KINDS) if (want[k] === true) consent[k] = true; else if (want[k] === false) delete consent[k];
      await store.setConsent(a.id, consent);
      return res.status(200).json({ ok: true, on: KINDS.some(k => consent[k]), consent });
    }

    if (task === 'save') {
      if (!active) return res.status(403).json({ error: 'membership_required' });
      const kind = String(body.kind || ''); if (!KINDS.includes(kind)) return res.status(400).json({ error: 'unknown kind' });
      if (JSON.stringify(body.doc || null).length > MAX_BYTES) return res.status(413).json({ error: 'too_large' });
      const a = await store.account(email, false);
      if (!a || !a.consent[kind]) return res.status(403).json({ error: 'no_consent' });
      const device = String(body.device || '').replace(/[^\w .-]/g, '').slice(0, 40);
      for (let tries = 0; tries < 5; tries++) {
        const now = Date.now(), cur = await store.get(a.id, kind);
        const merged = merge(cur ? open(ring, a.id, kind, cur.version, cur) : null, body.doc, now);
        const version = (cur ? cur.version : 0) + 1;
        if (await store.put(a.id, kind, cur ? cur.version : 0, { version, ...seal(ring, a.id, kind, version, merged), device }))
          return res.status(200).json({ ok: true, kind, version, doc: merged, saved: new Date(now).toISOString() });
      }
      return res.status(409).json({ error: 'busy', saved: false }); // nothing was written; the device keeps its copy and tries again
    }

    if (task === 'load') {
      const a = await store.account(email, false), docs = {};
      if (a) for (const k of KINDS) { const r = await store.get(a.id, k); if (r) docs[k] = { version: r.version, updated: r.updated, doc: open(ring, a.id, k, r.version, r) }; }
      return res.status(200).json({ ok: true, docs });
    }

    if (task === 'delete') {
      const a = await store.account(email, false); if (!a) return res.status(200).json({ ok: true, deleted: 0, account: false });
      const asked = Array.isArray(body.kinds) ? body.kinds.filter(k => KINDS.includes(k)) : null, all = !asked;
      const kinds = all ? KINDS : asked;
      const n = await store.remove(a.id, kinds, all);
      if (!all) { const consent = { ...a.consent }; for (const k of kinds) delete consent[k]; await store.setConsent(a.id, consent); }
      return res.status(200).json({ ok: true, deleted: n, account: !all });
    }
  } catch (e) {
    const code = e && (e.code === 'key_missing' || e.code === 'unreadable') ? e.code : 'backup_failed';
    console.error('backup:', task, code);
    return res.status(code === 'backup_failed' ? 503 : 500).json({ error: code, saved: false });
  }
}
