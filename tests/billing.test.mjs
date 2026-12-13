// Stripe membership: the paid checkout after the no-card free days, sign-in on return, webhook, Manage my membership.
// node tests/billing.test.mjs   (Stripe is faked; nothing leaves this machine)
import crypto from 'node:crypto';
import { Readable } from 'node:stream';
import { fileURLToPath } from 'node:url';
process.env.SESSION_SECRET = 'x'.repeat(40); process.env.ADMIN_EMAILS = 'april@example.com';
process.env.STRIPE_SECRET_KEY = 'sk_test_fake'; process.env.STRIPE_PRICE_ID = 'price_test_29'; process.env.STRIPE_WEBHOOK_SECRET = 'whsec_test';
delete process.env.DATABASE_URL; delete process.env.POSTGRES_URL;
const here = fileURLToPath(new URL('.', import.meta.url));
const B = await import(here + '../api/billing.js');
let passed = 0, failed = 0; const ok = (c, n) => { if (c) { passed++; console.log('ok   ', n); } else { failed++; console.log('FAIL ', n); } };

const sent = [];
const SUB = { id: 'sub_1', status: 'trialing', trial_end: 1800000000, customer: 'cus_1', metadata: {} };
B._setFetch(async (url, o = {}) => {
  sent.push({ url: String(url), method: o.method, body: o.body ? new URLSearchParams(o.body) : null, auth: o.headers.Authorization });
  const j = (x, s = 200) => ({ ok: s < 400, status: s, json: async () => x });
  if (url.endsWith('/checkout/sessions')) return j({ id: 'cs_test_abcdefghijklmnop', url: 'https://checkout.stripe.com/c/pay/cs_test_x' });
  if (url.includes('/checkout/sessions/cs_test_abcdefghijklmnop')) return j({ id: 'cs_test_abcdefghijklmnop', status: 'complete', created: Math.floor(Date.now() / 1000) - 60, subscription: SUB, customer: { id: 'cus_1', email: 'New@Member.com' } });
  if (url.includes('/checkout/sessions/cs_test_unpaidunpaidunpaid')) return j({ id: 'cs_test_unpaidunpaidunpaid', status: 'open', created: Math.floor(Date.now() / 1000), subscription: null });
  if (url.includes('/subscriptions/sub_1')) return j({ ...SUB, customer: { id: 'cus_1', email: 'new@member.com' } });
  if (url.includes('/customers/cus_1')) return j({ id: 'cus_1', email: 'new@member.com' });
  if (url.includes('/customers/cus_2')) return j({ id: 'cus_2', email: 'april@example.com' });
  if (url.endsWith('/billing_portal/sessions')) return j({ url: 'https://billing.stripe.com/p/session/x' });
  return j({ error: { message: 'unexpected ' + url } }, 404);
});

const call = async (body, { headers = {}, query = '', raw } = {}) => {
  let status = 0, json = null; const res = { status(c) { status = c; return res; }, json(x) { json = x; return res; }, setHeader() {} };
  const req = Readable.from([Buffer.from(raw !== undefined ? raw : JSON.stringify(body))]);
  Object.assign(req, { method: 'POST', url: '/api/billing' + query, headers });
  await B.default(req, res); return { status, json };
};
const signed = (ev, secret = 'whsec_test', t = Math.floor(Date.now() / 1000)) => { const raw = JSON.stringify(ev); return { raw, sig: `t=${t},v1=${crypto.createHmac('sha256', secret).update(`${t}.${raw}`).digest('hex')}` }; };

// Checkout
let r = await call({ task: 'checkout', email: 'New@Member.com' });
const ck = sent.find(s => s.url.endsWith('/checkout/sessions'));
ok(r.status === 200 && r.json.url.startsWith('https://checkout.stripe.com') && r.json.id, 'Start 14 days free opens Stripe checkout and returns its id');
ok(ck.body.get('mode') === 'subscription' && ck.body.get('line_items[0][price]') === 'price_test_29', 'it is a monthly subscription at the FERALINA price');
ok(!ck.body.get('subscription_data[trial_period_days]') && ck.body.get('payment_method_collection') === 'always', 'after the free days, checkout starts the paid membership (no second trial)');
ok(ck.body.get('customer_email') === 'new@member.com', 'her email is filled in for her');
ok(ck.body.get('success_url').endsWith('/?joined={CHECKOUT_SESSION_ID}') && ck.body.get('cancel_url').endsWith('/?join=later'), 'Stripe sends her back into the app');
ok(ck.auth === 'Bearer sk_test_fake', 'calls Stripe with the server key only');

// Back from checkout
r = await call({ task: 'claim', session: 'cs_test_abcdefghijklmnop' });
ok(r.status === 200 && r.json.session && r.json.email === 'new@member.com' && r.json.status === 'trialing', 'back from checkout she is signed in straight away, on a trial');
ok(B._mem.get('new@member.com').status === 'trialing' && B._mem.get('new@member.com').customer === 'cus_1', 'her trial is recorded as a membership');
r = await call({ task: 'claim', session: 'cs_test_unpaidunpaidunpaid' });
ok(r.status === 400 && !r.json.session, 'an unfinished checkout signs no one in');
r = await call({ task: 'claim', session: 'not-a-session' });
ok(r.status === 400, 'a made-up checkout id is refused');

// Webhook
let w = signed({ type: 'customer.subscription.updated', data: { object: { ...SUB, status: 'active' } } });
r = await call(null, { query: '?hook=1', raw: w.raw, headers: { 'stripe-signature': w.sig } });
ok(r.status === 200 && B._mem.get('new@member.com').status === 'active', 'day 15: Stripe says paid, she stays a member');
w = signed({ type: 'customer.subscription.deleted', data: { object: { ...SUB, status: 'canceled' } } });
r = await call(null, { query: '?hook=1', raw: w.raw, headers: { 'stripe-signature': w.sig } });
ok(r.status === 200 && B._mem.get('new@member.com').status === 'canceled', 'when she cancels, the membership ends');
w = signed({ type: 'customer.subscription.updated', data: { object: { ...SUB, status: 'active' } } }, 'whsec_wrong');
B._mem.get('new@member.com').status = 'canceled';
r = await call(null, { query: '?hook=1', raw: w.raw, headers: { 'stripe-signature': w.sig } });
ok(r.status === 400 && B._mem.get('new@member.com').status === 'canceled', 'a forged webhook changes nothing');
w = signed({ type: 'customer.subscription.updated', data: { object: { ...SUB, status: 'active' } } }, 'whsec_test', Math.floor(Date.now() / 1000) - 3600);
r = await call(null, { query: '?hook=1', raw: w.raw, headers: { 'stripe-signature': w.sig } });
ok(r.status === 400, 'an old replayed webhook is refused');
w = signed({ type: 'customer.subscription.created', data: { object: { id: 'sub_2', status: 'trialing', customer: 'cus_2', metadata: {} } } });
r = await call(null, { query: '?hook=1', raw: w.raw, headers: { 'stripe-signature': w.sig } });
ok(r.status === 200 && B._mem.get('april@example.com').customer === 'cus_2', 'a webhook finds her email from the Stripe customer');

// Manage my membership
const sess = (await import(here + '../api/ai.js')).makeToken('sess', 'april@example.com', 864e5);
r = await call({ task: 'portal' }, { headers: { 'x-member-session': sess } });
ok(r.status === 200 && r.json.url.startsWith('https://billing.stripe.com'), 'Manage my membership opens Stripe to cancel or change card');
const ps = sent.find(s => s.url.endsWith('/billing_portal/sessions'));
ok(ps.body.get('customer') === 'cus_2', 'it opens her own billing, no one else’s');
r = await call({ task: 'portal' });
ok(r.status === 401, 'not signed in: no billing page');

// Switched off
delete process.env.STRIPE_SECRET_KEY;
r = await call({ task: 'checkout' });
ok(r.status === 503 && r.json.error === 'billing_off', 'without Stripe keys the app falls back to the Stan page');

console.log(`\n${passed} passed, ${failed} failed`); process.exit(failed ? 1 : 0);
