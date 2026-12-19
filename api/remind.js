// FERALINA Executive Assistant: reminders with a push notification on her phone.
// She sets "remind me to call the pediatrician at 3". Her phone registers for push once (on iPhone, from the Home
// Screen app). At the time, Upstash QStash calls /api/remind?deliver=<id> and a push goes to each phone she allowed.
// Without QStash set up, a daily check (Vercel Cron) sends anything that's due, and the app shows due reminders when open.
//
// POST /api/remind {task:'key'|'subscribe'|'unsubscribe'|'add'|'remove'|'clear'|'list'|'test', ...}   as a signed-in member
// POST /api/remind?deliver=<id>    from QStash (signed)
// GET  /api/remind?sweep=1         from Vercel Cron (CRON_SECRET)

import crypto from 'node:crypto';
import { neon } from '@neondatabase/serverless';
import { memberFrom, safeEq, dbUrl, memberStatus, countUse, APP, denied, trialNotes } from './ai.js';

export const config = { maxDuration: 30 };

const clip = (s, n) => String(s ?? '').replace(/[\u0000-\u001F]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
const MAX_REMINDERS = 100, MAX_SUBS = 6, MAX_AHEAD = 400 * 864e5, QSTASH_AHEAD = 6.9 * 864e5, ADDS_A_DAY = 60, TESTS_AN_HOUR = 5;
// only real push services: Apple, Google (Chrome, Android), Mozilla, Microsoft
const PUSH_HOSTS = /^https:\/\/(web\.push\.apple\.com|fcm\.googleapis\.com|updates\.push\.services\.mozilla\.com|[a-z0-9-]+\.notify\.windows\.com)\//;
const pushOn = () => !!(process.env.VAPID_PUBLIC_KEY && process.env.VAPID_PRIVATE_KEY);
const qstashOn = () => !!process.env.QSTASH_TOKEN;

/* ---------- storage ---------- */
const MEM = { subs: new Map(), rem: new Map() }; // INBOX_MEMORY=1 (local tests only)
const memOn = () => process.env.INBOX_MEMORY === '1';
const storageOk = () => !!dbUrl() || memOn();
let ready = false;
async function db() {
  const url = dbUrl(); if (!url) return null;
  const sql = neon(url);
  if (!ready) {
    await sql.query('CREATE TABLE IF NOT EXISTS push_subs (endpoint text PRIMARY KEY, member text NOT NULL, keys text NOT NULL, added timestamptz DEFAULT now())');
    await sql.query('CREATE TABLE IF NOT EXISTS reminders (id text PRIMARY KEY, member text NOT NULL, t text NOT NULL, at timestamptz NOT NULL, sent boolean DEFAULT false, msg text)');
    ready = true;
  }
  return sql;
}
async function subsOf(member) {
  const sql = await db();
  if (sql) return (await sql.query('SELECT endpoint, keys FROM push_subs WHERE member = $1', [member])).map(r => ({ endpoint: r.endpoint, keys: JSON.parse(r.keys) }));
  return [...MEM.subs.values()].filter(s => s.member === member);
}
async function addSub(member, sub) {
  const sql = await db();
  if (sql) {
    await sql.query('INSERT INTO push_subs (endpoint, member, keys) VALUES ($1,$2,$3) ON CONFLICT (endpoint) DO UPDATE SET keys = $3, added = now() WHERE push_subs.member = $2', [sub.endpoint, member, JSON.stringify(sub.keys)]);
    await sql.query('DELETE FROM push_subs WHERE member = $1 AND endpoint NOT IN (SELECT endpoint FROM push_subs WHERE member = $1 ORDER BY added DESC LIMIT $2)', [member, MAX_SUBS]);
  } else { const o = MEM.subs.get(sub.endpoint); if (!o || o.member === member) MEM.subs.set(sub.endpoint, { ...sub, member }); }
}
async function dropSub(endpoint, member) {
  const sql = await db();
  if (sql) await sql.query(member ? 'DELETE FROM push_subs WHERE endpoint = $1 AND member = $2' : 'DELETE FROM push_subs WHERE endpoint = $1', member ? [endpoint, member] : [endpoint]);
  else { const s = MEM.subs.get(endpoint); if (s && (!member || s.member === member)) MEM.subs.delete(endpoint); }
}
async function listRem(member) {
  const sql = await db();
  if (sql) return (await sql.query('SELECT id, t, at, sent FROM reminders WHERE member = $1 ORDER BY at', [member])).map(r => ({ id: r.id, t: r.t, at: new Date(r.at).toISOString(), sent: r.sent }));
  return [...MEM.rem.values()].filter(r => r.member === member).sort((a, b) => a.at.localeCompare(b.at)).map(({ id, t, at, sent }) => ({ id, t, at, sent }));
}
async function getRem(id) {
  const sql = await db();
  if (sql) { const r = await sql.query('SELECT id, member, t, at, sent, msg FROM reminders WHERE id = $1', [id]); return r[0] ? { ...r[0], at: new Date(r[0].at).toISOString() } : null; }
  return MEM.rem.get(id) || null;
}
async function putRem(r) {
  const sql = await db();
  if (sql) await sql.query('INSERT INTO reminders (id, member, t, at, sent, msg) VALUES ($1,$2,$3,$4,$5,$6) ON CONFLICT (id) DO UPDATE SET t = $3, at = $4, sent = $5, msg = $6', [r.id, r.member, r.t, r.at, !!r.sent, r.msg || '']);
  else MEM.rem.set(r.id, { ...r });
}
async function delRem(id, member) {
  const sql = await db();
  if (sql) await sql.query('DELETE FROM reminders WHERE id = $1 AND member = $2', [id, member]);
  else { const r = MEM.rem.get(id); if (r && r.member === member) MEM.rem.delete(id); }
}
async function claim(id) {
  const sql = await db();
  if (sql) return (await sql.query('UPDATE reminders SET sent = true WHERE id = $1 AND sent = false RETURNING id', [id])).length > 0;
  const r = MEM.rem.get(id); if (!r || r.sent) return false; r.sent = true; return true;
}
async function unscheduled() {
  const sql = await db();
  if (sql) return (await sql.query("SELECT id, member, t, at FROM reminders WHERE sent = false AND coalesce(msg, '') = '' AND at > now() + interval '1 minute' AND at < now() + interval '6 days 20 hours' LIMIT 500"));
  return [...MEM.rem.values()].filter(r => !r.sent && !r.msg && Date.parse(r.at) > Date.now() + 60e3 && Date.parse(r.at) < Date.now() + QSTASH_AHEAD);
}
async function dueRem() {
  const sql = await db();
  if (sql) return (await sql.query("SELECT id, member, t, at FROM reminders WHERE sent = false AND at <= now() + interval '1 minute' ORDER BY at LIMIT 200"));
  return [...MEM.rem.values()].filter(r => !r.sent && Date.parse(r.at) <= Date.now() + 60e3);
}
async function tidy() {
  const sql = await db();
  if (sql) await sql.query("DELETE FROM reminders WHERE sent = true AND at < now() - interval '7 days'");
}
async function membersWithData() {
  const sql = await db();
  if (sql) return (await sql.query('SELECT member FROM reminders UNION SELECT member FROM push_subs')).map(r => r.member);
  return [...new Set([...MEM.rem.values(), ...MEM.subs.values()].map(x => x.member))];
}
async function dropMember(m) {
  const sql = await db();
  if (sql) { await sql.query('DELETE FROM reminders WHERE member = $1', [m]); await sql.query('DELETE FROM push_subs WHERE member = $1', [m]); }
  else { for (const [k, v] of MEM.rem) if (v.member === m) MEM.rem.delete(k); for (const [k, v] of MEM.subs) if (v.member === m) MEM.subs.delete(k); }
}

/* ---------- push ---------- */
let pushLib = null;
export const _setPush = f => { pushLib = f; }; // tests only
async function push() {
  // web-push 4 is ESM with named exports only; older versions put them on .default
  if (!pushLib) { const m = await import('web-push'); const w = typeof m.setVapidDetails === 'function' ? m : m.default; w.setVapidDetails(process.env.VAPID_SUBJECT || 'mailto:hello@aprilkensington.com', process.env.VAPID_PUBLIC_KEY, process.env.VAPID_PRIVATE_KEY); pushLib = w; }
  return pushLib;
}
async function notify(member, payload) {
  const subs = await subsOf(member); let sent = 0;
  const w = await push();
  for (const s of subs) {
    try { await w.sendNotification({ endpoint: s.endpoint, keys: s.keys }, JSON.stringify(payload), { TTL: 6 * 3600, urgency: 'high' }); sent++; }
    catch (e) { if (e.statusCode === 404 || e.statusCode === 410) await dropSub(s.endpoint); else console.error('remind: push', e.statusCode || e.message); }
  }
  return sent;
}
async function deliver(r) {
  if (!r || r.sent) return 0;
  const st = await memberStatus(r.member);
  if (st === false) { await dropMember(r.member); return 0; }
  if (st === null) return 0; // can't tell right now: the next check sends it
  if (!(await claim(r.id))) return 0;
  return notify(r.member, { title: 'Feralina', body: r.t, tag: 'r-' + r.id, url: '/?remind=' + r.id });
}

/* ---------- QStash: calls us back at the reminder's time ---------- */
async function schedule(r) {
  if (!qstashOn() || Date.parse(r.at) > Date.now() + QSTASH_AHEAD) return '';
  try {
    const dest = `${APP}/api/remind?deliver=${encodeURIComponent(r.id)}`;
    const q = await fetch(`${process.env.QSTASH_URL || 'https://qstash.upstash.io'}/v2/publish/${dest}`, {
      method: 'POST', headers: { Authorization: `Bearer ${process.env.QSTASH_TOKEN}`, 'Content-Type': 'application/json', 'Upstash-Not-Before': String(Math.floor(Date.parse(r.at) / 1000)), 'Upstash-Retries': '2' },
      body: JSON.stringify({ id: r.id }), signal: AbortSignal.timeout(8000)
    });
    if (!q.ok) { console.error('remind: qstash', q.status); return ''; }
    return (await q.json()).messageId || '';
  } catch (e) { console.error('remind: qstash', e.message); return ''; }
}
async function unschedule(msg) {
  if (!msg || !qstashOn()) return;
  try { await fetch(`${process.env.QSTASH_URL || 'https://qstash.upstash.io'}/v2/messages/${encodeURIComponent(msg)}`, { method: 'DELETE', headers: { Authorization: `Bearer ${process.env.QSTASH_TOKEN}` }, signal: AbortSignal.timeout(5000) }); } catch (e) { /* it will find the reminder gone */ }
}
// Upstash-Signature is a JWT (HS256) over the request: issuer Upstash, subject our URL, body hash, still in date.
export function qstashOk(sig, rawBody, url) {
  const keys = [process.env.QSTASH_CURRENT_SIGNING_KEY, process.env.QSTASH_NEXT_SIGNING_KEY].filter(Boolean);
  const [h, p, s] = String(sig || '').split('.');
  if (!keys.length || !h || !p || !s) return false;
  if (!keys.some(k => safeEq(crypto.createHmac('sha256', k).update(`${h}.${p}`).digest('base64url'), s))) return false;
  let c; try { c = JSON.parse(Buffer.from(p, 'base64url').toString()); } catch (e) { return false; }
  const now = Date.now() / 1000;
  if (c.iss !== 'Upstash' || !(c.exp > now) || (c.nbf && c.nbf > now + 60)) return false;
  if (!url || c.sub !== url) return false;
  const bh = crypto.createHash('sha256').update(rawBody || '').digest('base64url');
  return String(c.body || '').replace(/=+$/, '') === bh;
}

const parse = req => { try { return typeof req.body === 'string' ? JSON.parse(req.body || '{}') : (req.body || {}); } catch (e) { return {}; } };
const qs = req => { try { return new URL(req.url || '', 'https://x').searchParams; } catch (e) { return new URLSearchParams(); } };
const okSub = s => s && typeof s === 'object' && /^https:\/\/[^\s]{10,900}$/.test(String(s.endpoint || '')) && PUSH_HOSTS.test(String(s.endpoint)) && s.keys && /^[A-Za-z0-9_-]{40,200}$/.test(String(s.keys.p256dh || '')) && /^[A-Za-z0-9_-]{10,100}$/.test(String(s.keys.auth || ''));

export default async function handler(req, res) {
  const q = qs(req);
  if (!storageOk()) return res.status(503).json({ error: 'storage_unavailable' });

  // Daily: anything due that QStash didn't deliver, and members who have left.
  if (req.method === 'GET' && q.get('sweep') === '1') {
    if (!process.env.CRON_SECRET || !safeEq(String((req.headers || {}).authorization || ''), `Bearer ${process.env.CRON_SECRET}`)) return res.status(401).json({ error: 'no' });
    let sent = 0, removed = 0;
    if (pushOn()) for (const r of await dueRem()) sent += await deliver(r);
    let booked = 0; for (const r of await unscheduled()) { const msg = await schedule(r); if (msg) { await putRem({ ...r, sent: false, msg }); booked++; } }
    for (const m of await membersWithData()) if ((await memberStatus(m)) === false) { await dropMember(m); removed++; }
    await tidy();
    let notes = 0; try { notes = await trialNotes(); } catch (e) { console.error('trial notes', e.message); }
    return res.status(200).json({ ok: true, sent, removed, booked, notes });
  }

  // QStash, at the reminder's time.
  if (req.method === 'POST' && q.get('deliver')) {
    const sig = (req.headers || {})['upstash-signature'];
    const did = String(q.get('deliver')).slice(0, 40);
    // the body we sent is exactly {"id":"…"}; hashing that (not the re-parsed body) keeps the check exact
    if (!qstashOk(sig, JSON.stringify({ id: did }), `${APP}/api/remind?deliver=${encodeURIComponent(did)}`)) return res.status(401).json({ error: 'bad signature' });
    if (!pushOn()) return res.status(200).json({ ok: false });
    const r = await getRem(did);
    if (r && Date.parse(r.at) > Date.now() + 120e3) return res.status(200).json({ ok: true, early: true }); // a moved reminder has its own callback
    return res.status(200).json({ ok: true, sent: await deliver(r) });
  }

  if (req.method !== 'POST') return res.status(405).json({ error: 'POST only' });
  const body = parse(req);
  const member = await memberFrom(req);
  if (!member) return denied(req, res);

  if (body.task === 'key') return res.status(200).json({ key: pushOn() ? process.env.VAPID_PUBLIC_KEY : '', scheduled: qstashOn() });
  if (body.task === 'subscribe') {
    if (!pushOn()) return res.status(503).json({ error: 'push_off' });
    if (!okSub(body.sub)) return res.status(400).json({ error: 'bad subscription' });
    await addSub(member, { endpoint: body.sub.endpoint, keys: { p256dh: body.sub.keys.p256dh, auth: body.sub.keys.auth } });
    return res.status(200).json({ ok: true });
  }
  if (body.task === 'unsubscribe') { if (body.endpoint) await dropSub(String(body.endpoint).slice(0, 1000), member); return res.status(200).json({ ok: true }); }
  if (body.task === 'test') {
    if (!pushOn()) return res.status(503).json({ error: 'push_off' });
    if (await countUse(`pushtest:${member}:${Math.floor(Date.now() / 3600e3)}`) > TESTS_AN_HOUR) return res.status(429).json({ error: 'slow down' });
    const n = await notify(member, { title: 'Feralina', body: 'This is how your reminders will look.', tag: 'test', url: '/' });
    return res.status(200).json({ ok: true, sent: n });
  }
  if (body.task === 'list') return res.status(200).json({ items: await listRem(member) });
  if (body.task === 'add') {
    const t = clip(body.t, 140), at = Date.parse(String(body.at || ''));
    if (!t || !Number.isFinite(at)) return res.status(400).json({ error: 'missing' });
    if (at < Date.now() - 60e3 || at > Date.now() + MAX_AHEAD) return res.status(400).json({ error: 'bad_time' });
    if (await countUse('remadd:' + member) > ADDS_A_DAY) return res.status(429).json({ error: 'slow down' });
    const mine = await listRem(member);
    const id = /^[A-Za-z0-9_-]{6,40}$/.test(String(body.id || '')) ? String(body.id) : crypto.randomBytes(9).toString('base64url');
    const old = await getRem(id);
    if (old && old.member !== member) return res.status(403).json({ error: 'no' });
    if (!old && mine.filter(r => !r.sent).length >= MAX_REMINDERS) return res.status(429).json({ error: 'too_many' });
    if (old) await unschedule(old.msg);
    const r = { id, member, t, at: new Date(at).toISOString(), sent: false };
    r.msg = await schedule(r);
    await putRem(r);
    return res.status(200).json({ ok: true, id, at: r.at, scheduled: !!r.msg });
  }
  if (body.task === 'clear') { // every reminder of hers that has not gone out yet: used by Start fresh and by Clear this device
    let n = 0;
    for (const it of await listRem(member)) { if (it.sent) continue; const r = await getRem(it.id); if (r && r.member === member) { await unschedule(r.msg); await delRem(r.id, member); n++; } }
    return res.status(200).json({ ok: true, cleared: n });
  }
  if (body.task === 'remove') {
    const r = await getRem(String(body.id || '').slice(0, 40));
    if (r && r.member === member) { await unschedule(r.msg); await delRem(r.id, member); }
    return res.status(200).json({ ok: true });
  }
  return res.status(400).json({ error: 'unknown task' });
}
