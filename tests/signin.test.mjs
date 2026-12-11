// Sign in with a code typed in the app, and staying signed in. node tests/signin.test.mjs
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
process.env.SESSION_SECRET = 'x'.repeat(40); process.env.RESEND_API_KEY = 're_test'; process.env.ADMIN_EMAILS = 'april@example.com';
delete process.env.DATABASE_URL; delete process.env.POSTGRES_URL;
let mails = [];
global.fetch = async (url, opts = {}) => { if (String(url).includes('resend')) { mails.push(JSON.parse(opts.body)); return { ok: true, status: 200, json: async () => ({}), text: async () => '' }; } throw new Error('unexpected ' + url); };
const here = fileURLToPath(new URL('.', import.meta.url));
const { default: handler } = await import(here + '../api/ai.js');
let passed = 0, failed = 0; const ok = (c, n) => { if (c) { passed++; console.log('ok   ', n); } else { failed++; console.log('FAIL ', n); } };
const call = async (body, headers = {}) => { let status = 0, json = null; const res = { status(c) { status = c; return res; }, json(j) { json = j; return res; }, setHeader() {} }; await handler({ method: 'POST', body: JSON.stringify(body), headers }, res); return { status, json }; };

let r = await call({ task: 'signin', email: 'April@Example.com' });
const m = mails[0], code = (m && m.subject.match(/(\d{6})/) || [])[1];
ok(r.status === 200 && code && m.html.includes(code) && m.text.includes(code), 'the email carries a 6-digit code as well as the link');
r = await call({ task: 'code', email: 'april@example.com', code: '000000' === code ? '111111' : '000000' });
ok(r.status === 401, 'a wrong code is refused');
r = await call({ task: 'code', email: 'april@example.com', code: code.slice(0, 3) + ' ' + code.slice(3) });
ok(r.status === 200 && r.json.session, 'the right code signs her in, right inside the app (spaces allowed)');
const sess = r.json.session;
const exp = +Buffer.from(sess.split('.')[0], 'base64url').toString().split('|')[2];
ok(exp - Date.now() > 360 * 864e5, 'a sign-in lasts a year');
r = await call({ task: 'code', email: 'someone@else.com', code });
ok(r.status === 401, 'the code only works for the email it was sent to');
r = await call({ task: 'renew' }, { 'x-member-session': sess });
ok(r.status === 200 && r.json.session, 'while she keeps using it, her session renews');
r = await call({ task: 'renew' }, { 'x-member-session': 'forged.token' });
ok(r.status === 401, 'a forged session cannot renew');
console.log(`\n${passed} passed, ${failed} failed`); process.exit(failed ? 1 : 0);
