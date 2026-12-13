// FERALINA Executive Assistant: membership through Stripe.
// Her 14 free days start in the app with her name and email, no card (task 'trial' in /api/ai). When they end,
// the paywall sends her here: Stripe's own checkout takes her card for the monthly membership and sends her back
// signed in, with everything she added still in place.
// Stripe tells us about every change (trial, paid, cancelled, card failed) through the webhook below.
//
// POST /api/billing {task:'checkout', email?}      → {url}  (Stripe Checkout)
// POST /api/billing {task:'claim', session}         → {session, email}  (back from Checkout: signed in)
// POST /api/billing {task:'portal'}  as a member    → {url}  (Stripe's page to cancel or change card)
// POST /api/billing?hook=1                          ← Stripe webhook (signed)

import crypto from 'node:crypto';
import { neon } from '@neondatabase/serverless';
import { APP, dbUrl, safeEq, makeToken, normEmail, memberFrom, billingTable } from './ai.js';

export const config = { maxDuration: 30, api: { bodyParser: false } };

const SESSION_DAYS = 365;
const on = () => !!(process.env.STRIPE_SECRET_KEY && process.env.STRIPE_PRICE_ID);

/* ---------- Stripe REST, no SDK ---------- */
let stripeFetch = (...a) => fetch(...a);
export const _setFetch = f => { stripeFetch = f; }; // tests only
const form = (obj, pre = '', out = new URLSearchParams()) => {
  for (const [k, v] of Object.entries(obj)) {
    if (v === undefined || v === null) continue;
    const key = pre ? `${pre}[${k}]` : k;
    if (typeof v === 'object') form(v, key, out); else out.append(key, String(v));
  }
  return out;
};
async function stripe(method, path, body) {
  const r = await stripeFetch(`https://api.stripe.com/v1/${path}`, {
    method, headers: { Authorization: `Bearer ${process.env.STRIPE_SECRET_KEY}`, 'Content-Type': 'application/x-www-form-urlencoded', 'Stripe-Version': '2024-06-20' },
    body: body ? form(body).toString() : undefined, signal: AbortSignal.timeout(15000)
  });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error('stripe ' + (j.error && j.error.message || r.status)); e.status = r.status; throw e; }
  return j;
}

/* ---------- who has a membership ---------- */
const MEM = new Map(); // INBOX_MEMORY=1 (local tests only)
async function db() { const url = dbUrl(); if (!url) return null; const sql = neon(url); await billingTable(sql); return sql; }
async function saveMember(m) {
  const sql = await db();
  if (sql) await sql.query('INSERT INTO billing_members (email, status, customer, subscription, trial_end, updated, source) VALUES ($1,$2,$3,$4,$5, now(), \'stripe\') ON CONFLICT (email) DO UPDATE SET status = $2, customer = coalesce($3, billing_members.customer), subscription = coalesce($4, billing_members.subscription), trial_end = $5, updated = now()',
    [m.email, m.status, m.customer || null, m.subscription || null, m.trial_end ? new Date(m.trial_end * 1000).toISOString() : null]);
  else MEM.set(m.email, { ...(MEM.get(m.email) || {}), ...Object.fromEntries(Object.entries(m).filter(([, v]) => v != null)) });
}
async function customerOf(email) {
  const sql = await db();
  if (sql) { const r = await sql.query('SELECT customer FROM billing_members WHERE email = $1', [email]); return r[0] && r[0].customer; }
  return (MEM.get(email) || {}).customer;
}
export const _mem = MEM; // tests only

// From a subscription: her email (from the customer) and where her membership stands.
async function fromSubscription(sub) {
  let email = normEmail(sub.metadata && sub.metadata.email);
  if (!email && sub.customer) { const c = typeof sub.customer === 'object' ? sub.customer : await stripe('GET', `customers/${sub.customer}`); email = normEmail(c.email); }
  if (!email) return null;
  return { email, status: String(sub.status || ''), customer: typeof sub.customer === 'object' ? sub.customer.id : sub.customer, subscription: sub.id, trial_end: sub.trial_end || null };
}

/* ---------- Stripe's signed webhook ---------- */
function signatureOk(raw, header, secret) {
  const parts = Object.fromEntries(String(header || '').split(',').map(p => p.split('=')).filter(p => p.length === 2).map(([k, v]) => [k.trim(), v]));
  const sigs = String(header || '').split(',').filter(p => p.startsWith('v1=')).map(p => p.slice(3));
  const t = +parts.t; if (!t || !sigs.length || Math.abs(Date.now() / 1000 - t) > 300) return false;
  const want = crypto.createHmac('sha256', secret).update(`${t}.${raw}`).digest('hex');
  return sigs.some(s => safeEq(s, want));
}
// Stripe's signature covers the exact bytes it sent, so read the stream before anything parses it.
// (On Vercel, touching req.body parses and consumes the stream; it's only a fallback for tests.)
const rawBody = req => new Promise((resolve, reject) => {
  if (req.readable && !req.readableEnded && typeof req.on === 'function') {
    const chunks = []; let n = 0;
    req.on('data', c => { n += c.length; if (n > 1e6) { req.destroy(); return reject(new Error('too big')); } chunks.push(Buffer.from(c)); });
    req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8'))); req.on('error', reject);
    return;
  }
  const b = req.body;
  resolve(typeof b === 'string' ? b : Buffer.isBuffer(b) ? b.toString('utf8') : b ? JSON.stringify(b) : '');
});
const qs = req => { try { return new URL(req.url || '', 'https://x').searchParams; } catch (e) { return new URLSearchParams(); } };

export default async function handler(req, res) {
  if (req.method !== 'POST') return res.status(405).json({ error: 'POST only' });
  const raw = await rawBody(req);

  if (qs(req).get('hook') === '1') {
    const secret = process.env.STRIPE_WEBHOOK_SECRET;
    if (!secret || !signatureOk(raw, (req.headers || {})['stripe-signature'], secret)) return res.status(400).json({ error: 'bad signature' });
    let ev; try { ev = JSON.parse(raw); } catch (e) { return res.status(400).json({ error: 'bad body' }); }
    try {
      const o = ev.data && ev.data.object || {};
      if (ev.type === 'checkout.session.completed' && o.mode === 'subscription' && o.subscription) {
        const m = await fromSubscription(await stripe('GET', `subscriptions/${o.subscription}?expand[]=customer`));
        if (m) await saveMember(m);
      } else if (/^customer\.subscription\.(created|updated|deleted|paused|resumed)$/.test(ev.type)) {
        const m = await fromSubscription(o);
        if (m) await saveMember(ev.type === 'customer.subscription.deleted' ? { ...m, status: 'canceled' } : m);
      }
      return res.status(200).json({ received: true });
    } catch (e) { console.error('billing: hook', ev.type, e.message); return res.status(500).json({ error: 'try again' }); } // Stripe retries
  }

  let body = {}; try { body = JSON.parse(raw || '{}'); } catch (e) { body = {}; }
  if (!on()) return res.status(503).json({ error: 'billing_off' });

  if (body.task === 'checkout') {
    const email = normEmail(body.email);
    try {
      const s = await stripe('POST', 'checkout/sessions', {
        mode: 'subscription', line_items: { 0: { price: process.env.STRIPE_PRICE_ID, quantity: 1 } },
        payment_method_collection: 'always', allow_promotion_codes: 'true', billing_address_collection: 'auto',
        customer_email: email || undefined,
        // Her free days already happened in the app (name and email, no card), so checkout starts the paid membership.
        subscription_data: { metadata: { app: 'feralina', email: email || undefined } },
        custom_text: { submit: { message: 'Your membership starts today. Cancel anytime, and the 30-day mental load guarantee still applies.' } },
        success_url: `${APP}/?joined={CHECKOUT_SESSION_ID}`, cancel_url: `${APP}/?join=later`
      });
      return res.status(200).json({ url: s.url, id: s.id });
    } catch (e) { console.error('billing: checkout', e.message); return res.status(502).json({ error: 'stripe_unavailable' }); }
  }

  // Back from Checkout: she is signed in on this phone straight away (no email link needed).
  if (body.task === 'claim') {
    const id = String(body.session || '');
    if (!/^cs_(live|test)_[A-Za-z0-9]{10,200}$/.test(id)) return res.status(400).json({ error: 'bad session' });
    try {
      const s = await stripe('GET', `checkout/sessions/${id}?expand[]=subscription&expand[]=customer`);
      if (s.status !== 'complete' || !s.subscription || Date.now() / 1000 - s.created > 24 * 3600) return res.status(400).json({ error: 'not_complete' });
      const m = await fromSubscription({ ...s.subscription, customer: s.customer });
      if (!m || !['trialing', 'active'].includes(m.status)) return res.status(400).json({ error: 'not_active' });
      await saveMember(m);
      return res.status(200).json({ ok: true, email: m.email, status: m.status, trial_end: m.trial_end, session: makeToken('sess', m.email, SESSION_DAYS * 864e5) });
    } catch (e) { console.error('billing: claim', e.message); return res.status(502).json({ error: 'stripe_unavailable' }); }
  }

  if (body.task === 'portal') {
    const member = await memberFrom(req);
    if (!member || member.startsWith('code:')) return res.status(401).json({ error: 'not a member' });
    const customer = await customerOf(member);
    if (!customer) return res.status(404).json({ error: 'no_stripe_membership' }); // a Stan member manages it in Stan
    try {
      const p = await stripe('POST', 'billing_portal/sessions', { customer, return_url: `${APP}/`, configuration: process.env.STRIPE_PORTAL_CONFIG || undefined });
      return res.status(200).json({ url: p.url });
    } catch (e) { console.error('billing: portal', e.message); return res.status(502).json({ error: 'stripe_unavailable' }); }
  }
  return res.status(400).json({ error: 'unknown task' });
}
