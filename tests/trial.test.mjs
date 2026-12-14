// The no-card free trial on the server: the app's form, the Stan hook (Zapier), the welcome email and the day-15 gate.
// node tests/trial.test.mjs
import { fileURLToPath } from 'node:url';
process.env.SESSION_SECRET = 'x'.repeat(40); process.env.RESEND_API_KEY = 're_test'; process.env.ADMIN_EMAILS = 'april@example.com';
process.env.DATABASE_URL = 'postgresql://u:p@db.example.test/neondb';
process.env.STAN_HOOK_SECRET = 'stan-test-secret';

// A tiny stand-in for the database, answering only the queries the trial uses.
const members = new Map(); const usage = new Map(); let mails = [];
const now = () => Date.now();
const out = (rows, names) => ({ ok: true, status: 200, json: async () => ({ command: 'SELECT', fields: names.map(n => ({ name: n, dataTypeID: 25 })), rows: rows.map(r => names.map(n => r[n] == null ? null : String(r[n]))), rowCount: rows.length }), text: async () => '' });
const live = m => m && (['trialing', 'active', 'past_due'].includes(m.status) || (m.status === 'free_trial' && m.trial_end > now()));
function db(q, p) {
  if (/^(CREATE|ALTER)/.test(q)) return out([], []);
  if (q.startsWith('INSERT INTO ai_usage')) { const k = p[0] + p[1]; usage.set(k, (usage.get(k) || 0) + 1); return out([{ n: usage.get(k) }], ['n']); }
  if (q.includes('FROM lda_members') && q.includes('UNION ALL')) return out(live(members.get(p[0])) ? [{ '?column?': 1 }] : [], ['?column?']);
  if (q.startsWith('SELECT status FROM billing_members')) { const m = members.get(p[0]); return out(m ? [{ status: m.status }] : [], ['status']); }
  if (q.startsWith('UPDATE billing_members SET optin')) { const m = members.get(p[0]); if (m) m.optin = true; return out([], []); }
  if (q.startsWith('INSERT INTO billing_members')) { if (members.has(p[0])) return out([], ['email']); members.set(p[0], { status: 'free_trial', trial_end: now() + p[1] * 864e5, name: p[2], source: p[3], optin: p[4], created: now() }); return out([{ email: p[0] }], ['email']); }
  if (q.startsWith('SELECT name FROM billing_members')) { const m = members.get(p[0]); return out(m ? [{ name: m.name }] : [], ['name']); }
  if (q.startsWith('SELECT trial_end, status')) { const m = members.get(p[0]); return out(m ? [{ trial_end: new Date(m.trial_end).toISOString(), status: m.status }] : [], ['trial_end', 'status']); }
  if (q.startsWith('SELECT status, trial_end')) { const m = members.get(p[0]); return out(m ? [{ status: m.status, trial_end: new Date(m.trial_end).toISOString() }] : [], ['status', 'trial_end']); }
  if (q.startsWith("SELECT 1 FROM billing_members WHERE email = $1 AND status = 'free_trial' AND created")) { const m = members.get(p[0]); return out(m && m.status === 'free_trial' && now() - m.created < 3 * 3600e3 ? [{ '?column?': 1 }] : [], ['?column?']); }
  if (q.startsWith("UPDATE billing_members SET source = 'stan'")) { const m = members.get(p[0]); if (m) { m.source = 'stan'; m.optin = true; m.name = m.name || p[1]; } return out([], []); }
  throw new Error('unexpected query: ' + q.slice(0, 80));
}
global.fetch = async (url, opts = {}) => {
  if (String(url).includes('resend')) { mails.push(JSON.parse(opts.body)); return { ok: true, status: 200, json: async () => ({}), text: async () => '' }; }
  if (String(url).includes('example.test/sql')) { const b = JSON.parse(opts.body); return db(b.query, b.params || []); }
  throw new Error('unexpected ' + url);
};
const here = fileURLToPath(new URL('.', import.meta.url));
const { default: handler } = await import(here + '../api/ai.js');
let passed = 0, failed = 0; const ok = (c, n) => { if (c) { passed++; console.log('ok   ', n); } else { failed++; console.log('FAIL ', n); } };
const call = async (body, headers = {}) => { let status = 0, json = null; const res = { status(c) { status = c; return res; }, json(j) { json = j; return res; }, setHeader() {} }; await handler({ method: 'POST', body: JSON.stringify(body), headers }, res); return { status, json }; };

// The Stan hook only opens for Zapier's secret.
let r = await call({ task: 'stan_trial', name: 'Cara', email: 'cara@example.com' });
ok(r.status === 401 && mails.length === 0 && !members.size, 'Stan hook: no secret, refused, nothing started');
r = await call({ task: 'stan_trial', name: 'Cara', email: 'cara@example.com' }, { 'x-stan-secret': 'wrong' });
ok(r.status === 401 && !members.size, 'Stan hook: a wrong secret is refused');
r = await call({ task: 'stan_trial', name: 'Cara Hobday', email: 'Cara@Example.com' }, { 'x-stan-secret': 'stan-test-secret' });
const cara = members.get('cara@example.com');
ok(r.status === 200 && r.json.ok && cara && cara.status === 'free_trial' && cara.source === 'stan' && String(cara.optin) === 'true', 'Stan hook: her free days start, marked as from Stan and on the list');
ok(Math.abs(r.json.trialEnd - (now() + 14 * 864e5)) < 60e3, 'Stan hook: 14 days from today');
const w = mails[0];
ok(w && /Welcome to Feralina/.test(w.subject) && w.html.includes('Open Feralina') && /\d{6}/.test(w.html) && w.html.includes('Hi Cara Hobday,'), 'a new trial gets the welcome email, with a button and a code');
const link = decodeURIComponent((w.html.match(/signin=([^"&]+)/) || [])[1] || '');
const exp = +Buffer.from(link.split('.')[0], 'base64url').toString().split('|')[2];
ok(exp - now() > 71 * 3600e3 && exp - now() <= 72 * 3600e3 + 60e3, 'the welcome button lasts 3 days, for a Stan sign-up who reads it later');
ok(!/[—!]/.test(w.html.replace(/<!--[\s\S]*?-->/g, '')), 'welcome email: no em dashes or exclamation marks');

// Zapier retries, or she signs up twice: no second trial, just a fresh sign-in code.
mails = [];
r = await call({ task: 'stan_trial', name: 'Cara', email: 'cara@example.com' }, { 'x-stan-secret': 'stan-test-secret' });
ok(r.status === 200 && members.size === 1 && mails.length === 0, 'a Zapier retry soon after: no second trial and no second email');

// The app's own form.
mails = [];
r = await call({ task: 'trial', name: 'Ana', email: 'ana@example.com', optin: false });
const ana = members.get('ana@example.com');
ok(r.status === 200 && ana && ana.source === 'app' && String(ana.optin) === 'false' && /Welcome/.test(mails[0].subject), 'app form: trial starts, no opt-in unless she ticks it');
r = await call({ task: 'trial', name: 'Ana', email: 'not-an-email' });
ok(r.status === 400, 'app form: a bad email is refused');

// Day 15: her trial is over, so a member-only request gets the paywall signal, and a new trial is refused.
ana.trial_end = now() - 1000; mails = [];
r = await call({ task: 'trial', name: 'Ana', email: 'ana@example.com' });
ok(r.status === 200 && r.json.ended === true && mails.length === 0, 'after her free days, the form does not start them again');
r = await call({ task: 'stan_trial', name: 'Ana', email: 'ana@example.com' }, { 'x-stan-secret': 'stan-test-secret' });
ok(r.status === 200 && r.json.ended === true && String(members.get('ana@example.com').optin) === 'true', 'a later Stan sign-up only adds her opt-in');

// One email box on the welcome screen: a new email starts her free days.
mails = [];
r = await call({ task: 'signin', email: 'lu@example.com', start: true });
ok(r.status === 200 && members.get('lu@example.com')?.status === 'free_trial' && members.get('lu@example.com').source === 'app' && /Welcome/.test(mails[0].subject), 'welcome box: a new email starts the trial and gets the welcome');
mails = [];
r = await call({ task: 'signin', email: 'nobody@example.com' });
ok(r.status === 200 && !members.has('nobody@example.com') && mails.length === 0, 'the plain member sign-in never starts a trial or says who is a member');
// She signed in on the app straight from Stan's thank-you page, then Zapier delivers her Stan sign-up.
mails = [];
r = await call({ task: 'stan_trial', name: 'Lu', email: 'lu@example.com' }, { 'x-stan-secret': 'stan-test-secret' });
const lu = members.get('lu@example.com');
ok(r.status === 200 && mails.length === 0 && lu.source === 'stan' && String(lu.optin) === 'true' && lu.name === 'Lu', 'Stan arriving after she signed in: marked as Stan, on the list, no second email');

// Signing in brings her first name from her sign-up, so the greeting says it on any phone.
{ const lw = mails.length ? mails : []; }
mails = [];
await call({ task: 'signin', email: 'cara@example.com' });
const cc = (mails[0] && mails[0].subject.match(/(\d{6})/) || [])[1];
r = await call({ task: 'code', email: 'cara@example.com', code: cc });
ok(r.status === 200 && r.json.session && r.json.name === 'Cara', 'signing in returns her first name from her sign-up');

// Too many tries from one address are slowed down.
let last;
for (let i = 0; i < 9; i++) last = await call({ task: 'trial', name: 'X', email: `x${i}@example.com` });
ok(last.status === 429, 'app form: more than 8 tries a day from one address are refused');

console.log(`\n${passed} passed, ${failed} failed`); process.exit(failed ? 1 : 0);
