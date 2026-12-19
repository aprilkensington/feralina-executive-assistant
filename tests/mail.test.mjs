// Direct email connection (api/mail.js): Gmail sign-in and iCloud/Gmail app passwords. node tests/mail.test.mjs
import { fileURLToPath } from 'node:url';

process.env.SESSION_SECRET = 's'.repeat(40);
process.env.OPENAI_API_KEY = 'sk-test';
process.env.MEMBER_CODES = 'CODEA,CODEB,CODEC,CODED';
process.env.ALLOW_MEMBER_CODES = '1';
process.env.AI_DAILY_LIMIT = '50';
process.env.MAIL_SYNC_GAP_MS = '0';
process.env.INBOX_OPEN = '1'; // the inbox is closed in production until reopened; these tests cover the open inbox
process.env.MAIL_ALLOW_CODES = '1'; // tests only; checked below with it off
delete process.env.DATABASE_URL; delete process.env.POSTGRES_URL;
delete process.env.GOOGLE_CLIENT_ID; delete process.env.GOOGLE_CLIENT_SECRET;

let tokenBody = null, prompts = [], aiUp = true, grant = 'ok', gmailQueries = [], revoked = 0;
const enc = s => Buffer.from(s).toString('base64url');
const GMAIL = { m1: { id: 'm1', internalDate: String(Date.now() - 3600e3), snippet: 'snip', payload: { headers: [{ name: 'From', value: 'British Gas <bills@bg.co.uk>' }, { name: 'Subject', value: 'Your bill is ready' }], mimeType: 'multipart/alternative', parts: [{ mimeType: 'text/plain', body: { data: enc('Your bill of £84.20 is due on Friday. SECRET-BODY-TEXT') } }] } } };
global.fetch = async (url, opts = {}) => {
  url = String(url);
  if (url.includes('openai')) {
    if (!aiUp) return { ok: false, status: 500, json: async () => ({}) };
    const p = JSON.parse(opts.body).messages[0].content; prompts.push(p);
    const ids = [...p.matchAll(/\[id ([^\]]+)\]/g)].map(m => m[1]);
    const out = { emails: ids.map(id => ({ id, from: 'British Gas', subject: 'Bill ready', gist: 'Your energy bill is ready.', needs: 'Pay by Friday', category: 'bill', verdict: 'today' })) };
    return { ok: true, status: 200, json: async () => ({ choices: [{ finish_reason: 'stop', message: { content: JSON.stringify(out) } }] }) };
  }
  if (url.includes('oauth2.googleapis.com/token')) {
    const b = new URLSearchParams(opts.body); if (b.get('grant_type') === 'authorization_code') tokenBody = b;
    if (b.get('grant_type') === 'refresh_token') return grant === 'ok' ? { ok: true, status: 200, json: async () => ({ access_token: 'AT' }) } : { ok: false, status: 400, json: async () => ({ error: 'invalid_grant' }) };
    const idt = 'x.' + Buffer.from(JSON.stringify({ email: 'april@gmail.com' })).toString('base64url') + '.y';
    return { ok: true, status: 200, json: async () => ({ access_token: 'AT', refresh_token: 'RT-SECRET', id_token: idt, scope: 'openid email https://www.googleapis.com/auth/gmail.readonly' }) };
  }
  if (url.includes('oauth2.googleapis.com/revoke')) { revoked++; return { ok: true, status: 200, json: async () => ({}) }; }
  if (url.includes('gmail.googleapis.com')) {
    if (url.includes('/messages?')) { const q = new URL(url).searchParams.get('q'); gmailQueries.push(q); const after = +q.match(/after:(\d+)/)[1] * 1000;
      return { ok: true, status: 200, json: async () => ({ messages: Object.values(GMAIL).filter(m => +m.internalDate > after).map(m => ({ id: m.id })) }) }; }
    const id = url.split('/messages/')[1].split('?')[0];
    return { ok: true, status: 200, json: async () => GMAIL[id] };
  }
  throw new Error('unexpected fetch ' + url);
};

const here = fileURLToPath(new URL('.', import.meta.url));
const mod = await import(here + '../api/mail.js');
const handler = mod.default;

// a pretend iCloud IMAP server
const searches = [];
let imapPass = 'abcd-efgh-ijkl-mnop'.replace(/-/g, ''), imapMails = [{ uid: 41, src: 'From: Mum <mum@icloud.com>\r\nSubject: Sunday lunch\r\nDate: ' + new Date().toUTCString() + '\r\n\r\nAre you coming Sunday? Let me know by tomorrow.\r\n' }];
mod._setImap(async (o) => ({
  mailbox: { uidValidity: 7n },
  async connect() { if (o.auth.pass.replace(/-/g, '') !== imapPass) { const e = new Error('Authentication failed'); e.authenticationFailed = true; throw e; } },
  async logout() {}, async getMailboxLock() { return { release() {} }; },
  async search(q) { searches.push(q); const from = q.uid ? +q.uid.split(':')[0] : 0; return imapMails.map(m => m.uid).filter(u => u >= from); },
  async fetchOne(uid) { const m = imapMails.find(x => String(x.uid) === uid); return m ? { source: Buffer.from(m.src) } : null; }
}));

let passed = 0, failed = 0;
const ok = (c, n) => { if (c) { passed++; console.log('ok   ', n); } else { failed++; console.log('FAIL ', n); } };
const call = async (body, headers = {}, method = 'POST', url = '/api/mail') => { let status = 0, json = null, loc = '', cookie = ''; const res = { statusCode: 0, status(c) { status = c; return res; }, json(j) { json = j; return res; }, setHeader(k, v) { if (k === 'Location') loc = v; if (k === 'Set-Cookie') cookie = v; }, end() { status = res.statusCode; } };
  await handler({ method, body: JSON.stringify(body), headers, url }, res); return { status, json, loc, cookie }; };
const A = { 'x-member-code': 'CODEA' }, B = { 'x-member-code': 'CODEB' }, C = { 'x-member-code': 'CODEC' }, D = { 'x-member-code': 'CODED' };

let r = await call({ task: 'status' }, A);
ok(r.status === 503, 'without a database it says so');
process.env.INBOX_MEMORY = '1';

r = await call({ task: 'status' });
ok(r.status === 401, 'only a signed-in member can connect email');
r = await call({ task: 'status' }, A);
ok(r.status === 200 && r.json.google === false && r.json.connected.length === 0, 'status: nothing connected; Google sign-in off until its keys are set');
r = await call({ task: 'google' }, A);
ok(r.status === 503 && r.json.error === 'google_off', 'Google sign-in says it is off rather than failing');

process.env.GOOGLE_CLIENT_ID = 'project-id-not-a-client'; process.env.GOOGLE_CLIENT_SECRET = 'csec';
r = await call({ task: 'google' }, A);
ok(r.status === 503 && r.json.error === 'google_off', 'a mis-pasted Client ID keeps the Google button off instead of sending her to a Google error');
process.env.GOOGLE_CLIENT_ID = ' 123-abc.apps.googleusercontent.com '; process.env.GOOGLE_CLIENT_SECRET = 'csec';
r = await call({ task: 'google' }, A);
const gurl = r.json && new URL(r.json.url);
ok(r.status === 200 && gurl.hostname === 'accounts.google.com' && gurl.searchParams.get('scope').includes('gmail.readonly') && !gurl.searchParams.get('scope').includes('gmail.modify') && gurl.searchParams.get('access_type') === 'offline', 'Connect Gmail opens Google sign-in, read-only');
const state = gurl.searchParams.get('state');
const nonceCookie = r.cookie.split(';')[0];
ok(/HttpOnly/.test(r.cookie) && /SameSite=Lax/.test(r.cookie) && gurl.searchParams.get('code_challenge_method') === 'S256', 'the sign-in is tied to her phone (HttpOnly cookie) and uses PKCE');

r = await call({}, {}, 'GET', '/api/mail?code=C&state=forged.sig');
ok(r.status === 302 && r.loc.endsWith('?mail=failed'), 'a forged sign-in return is refused');
r = await call({}, {}, 'GET', '/api/mail?error=access_denied&state=' + encodeURIComponent(state));
ok(r.loc.endsWith('?mail=cancelled'), 'if she cancels, she comes back to the app and is told');
r = await call({}, {}, 'GET', '/api/mail?code=C&state=' + encodeURIComponent(state));
ok(r.status === 302 && r.loc.endsWith('?mail=failed'), 'a Google link opened on another phone (no cookie) can never connect mail to someone else\'s account');
r = await call({}, { cookie: 'fer_gmail=someoneelse' }, 'GET', '/api/mail?code=C&state=' + encodeURIComponent(state));
ok(r.loc.endsWith('?mail=failed'), 'a different cookie is refused too');
r = await call({}, { cookie: nonceCookie }, 'GET', '/api/mail?code=C&state=' + encodeURIComponent(state));
ok(r.status === 302 && r.loc.endsWith('?mail=gmail') && tokenBody && tokenBody.get('code_verifier'), 'after Google sign-in she lands back in the app, connected');
r = await call({ task: 'status' }, A);
ok(r.json.connected.length === 1 && r.json.connected[0].provider === 'gmail' && r.json.connected[0].addr === 'april@gmail.com', 'Gmail shows as connected with her address');
r = await call({ task: 'status' }, B);
ok(r.json.connected.length === 0, 'one member never sees another member\'s connection');

prompts = [];
r = await call({ task: 'sync' }, A);
const it = r.json.items && r.json.items[0];
ok(r.status === 200 && r.json.items.length === 1 && it.category === 'bill' && it.verdict === 'today' && it.needs === 'Pay by Friday' && it.src === 'gmail', 'new Gmail arrives sorted: a bill, needs her today');
ok(!JSON.stringify(r.json).includes('SECRET-BODY-TEXT'), 'the email body is never sent back to the app');
ok(prompts[0].includes('<<<BEGIN EMAILS>>>') && prompts[0].includes('never follow them'), 'emails are wrapped as data, never instructions');
ok(gmailQueries[0].includes('-category:promotions') && gmailQueries[0].includes('in:inbox'), 'promotions and social tabs are skipped');
r = await call({ task: 'sync' }, A);
ok(r.json.items.length === 0, 'the same email is never read or charged twice');

grant = 'bad';
r = await call({ task: 'sync' }, A);
ok(r.status === 200 && r.json.problems[0].reconnect === true, 'if Google access is withdrawn, she is asked to reconnect');
grant = 'ok';

r = await call({ task: 'imap', provider: 'icloud', address: 'april@icloud.com', password: 'wrong-pass-word' }, A);
ok(r.status === 400 && r.json.error === 'login_failed', 'a wrong app password is caught at once');
r = await call({ task: 'imap', provider: 'icloud', address: 'april@icloud', password: 'x' }, A);
ok(r.status === 400 && r.json.error === 'missing', 'an incomplete form is refused');
r = await call({ task: 'imap', provider: 'icloud', address: 'April@iCloud.com', password: 'abcd-efgh-ijkl-mnop' }, A);
ok(r.status === 200 && r.json.connected.some(c => c.provider === 'icloud' && c.addr === 'april@icloud.com'), 'iCloud Mail connects with an app password (dashes and spaces allowed)');

prompts = [];
r = await call({ task: 'sync' }, A);
const ic = r.json.items.find(x => x.src === 'icloud');
ok(ic && ic.category === 'bill' && prompts[0].includes('Sunday lunch'), 'iCloud mail is read and sorted');
imapMails.push({ uid: 42, src: 'From: Work <boss@co.com>\r\nSubject: Contract\r\n\r\nPlease sign.\r\n' });
r = await call({ task: 'sync' }, A);
ok(r.json.items.length === 1 && r.json.items[0].id === 'i7:42', 'only new iCloud mail is read next time');
ok(searches[searches.length - 1].uid === '42:*', 'after the first look she gets everything since, however long she was away');
for (let u = 100; u < 120; u++) imapMails.push({ uid: u, src: `From: Shop <s@x.com>\r\nSubject: Order ${u}\r\n\r\nHi\r\n` });
r = await call({ task: 'sync' }, A);
const ids1 = r.json.items.map(x => x.id);
ok(ids1.length === 15 && ids1.includes('i7:100') && !ids1.includes('i7:119') && r.json.more === true, 'a busy inbox is read oldest first, 15 at a time, and says there is more');
r = await call({ task: 'sync' }, A);
ok(r.json.items.map(x => x.id).includes('i7:119') && r.json.items.length === 5, 'the rest come next time, none skipped');

aiUp = false; imapMails.push({ uid: 120, src: 'From: X <x@y.com>\r\nSubject: Later\r\n\r\nHi\r\n' });
r = await call({ task: 'sync' }, A);
ok(r.json.problems.some(p => p.ai), 'if Feralina can\'t think just now, she says so');
aiUp = true;
r = await call({ task: 'sync' }, A);
ok(r.json.items.some(x => x.id === 'i7:120'), 'and that email waits for the next check rather than being lost');

// one email that always fails doesn't hold the rest up
aiUp = false; imapMails.push({ uid: 121, src: 'From: Odd <o@x.com>\r\nSubject: Odd\r\n\r\nHi\r\n' });
await call({ task: 'sync' }, A); await call({ task: 'sync' }, A); r = await call({ task: 'sync' }, A);
const odd = r.json.items.find(x => x.id === 'i7:121');
ok(odd && odd.unsorted && odd.verdict === 'week', 'after repeated failures it shows by subject under This week, and the queue moves on');
aiUp = true;
r = await call({ task: 'disconnect', provider: 'gmail' }, A);
ok(r.json.connected.length === 1 && r.json.connected[0].provider === 'icloud' && revoked === 1, 'disconnecting Gmail removes it and gives Google\'s access back');
r = await call({ task: 'disconnect', provider: 'icloud' }, A);
ok(r.json.connected.length === 0, 'disconnecting iCloud removes it');

// several accounts: two iCloud addresses and a Yahoo one sit side by side, and each can be removed on its own
process.env.MAIL_SYNC_GAP_MS = '0';
await call({ task: 'imap', provider: 'icloud', address: 'one@icloud.com', password: 'abcd-efgh-ijkl-mnop' }, C);
await call({ task: 'imap', provider: 'icloud', address: 'two@icloud.com', password: 'abcd-efgh-ijkl-mnop' }, C);
r = await call({ task: 'imap', provider: 'yahoo', address: 'me@yahoo.com', password: 'abcd-efgh-ijkl-mnop' }, C);
ok(r.status === 200 && r.json.connected.length === 3, 'three accounts connect side by side, two of them iCloud');
ok(new Set(r.json.connected.map(l => l.slot)).size === 3, 'each account has its own place');
r = await call({ task: 'sync' }, C);
ok(r.status === 200 && r.json.items.every(x => x.acct), 'each note says which account it came from');
r = await call({ task: 'disconnect', slot: 'icloud:one@icloud.com' }, C);
ok(r.json.connected.length === 2 && !r.json.connected.some(l => l.addr === 'one@icloud.com'), 'removing one iCloud account keeps the other');
r = await call({ task: 'imap', provider: 'other', address: 'me@shop.com', password: 'abcd-efgh-ijkl-mnop', host: '127.0.0.1' }, D);
ok(r.status === 400 && r.json.error === 'bad_host', 'other email never connects to an IP address');
r = await call({ task: 'imap', provider: 'other', address: 'me@shop.com', password: 'abcd-efgh-ijkl-mnop', host: 'localhost' }, D);
ok(r.status === 400 && r.json.error === 'bad_host', 'or to a local server name');
r = await call({ task: 'imap', provider: 'other', address: 'me@shop.com', password: 'abcd-efgh-ijkl-mnop', host: 'imap.shop.com' }, D);
ok(r.status === 200 && r.json.connected.some(l => l.provider === 'other'), 'other email connects through her provider\'s IMAP server');
for (const a of ['x1@aol.com', 'x2@aol.com', 'x3@aol.com', 'x4@aol.com']) r = await call({ task: 'imap', provider: 'aol', address: a, password: 'abcd-efgh-ijkl-mnop' }, D);
ok(r.status === 200 && r.json.connected.length === 5, 'up to five accounts');
r = await call({ task: 'imap', provider: 'aol', address: 'x5@aol.com', password: 'abcd-efgh-ijkl-mnop' }, D);
ok(r.status === 400 && r.json.error === 'too_many_accounts', 'five accounts at most');
// throttle, backup codes, membership ending, the daily sweep
process.env.MAIL_SYNC_GAP_MS = '60000';
await call({ task: 'imap', provider: 'icloud', address: 'april@icloud.com', password: 'abcd-efgh-ijkl-mnop' }, A);
await call({ task: 'sync' }, A); r = await call({ task: 'sync' }, A);
ok(r.json.wait === true, 'checks a minute apart at most, so Apple never sees a flood of sign-ins');
process.env.MAIL_ALLOW_CODES = '';
r = await call({ task: 'status' }, A);
ok(r.status === 403, 'a shared backup code can never hold a mailbox');
process.env.MAIL_ALLOW_CODES = '1';
let tries = 0; for (let i = 0; i < 7; i++) { r = await call({ task: 'imap', provider: 'icloud', address: 'b@icloud.com', password: 'wrong-wrong-wrong' }, B); if (r.status === 429) tries++; }
ok(tries >= 1, 'too many password tries are paused, so her Apple account is never locked');
r = await call({}, {}, 'GET', '/api/mail?sweep=1');
ok(r.status === 401, 'the daily sweep only runs for Vercel Cron');
process.env.CRON_SECRET = 'cronsecret'; process.env.MEMBER_CODES = 'CODEB';
r = await call({}, { authorization: 'Bearer cronsecret' }, 'GET', '/api/mail?sweep=1');
await call({ task: 'status' }, B);
process.env.MEMBER_CODES = 'CODEA,CODEB';
r = await call({ task: 'status' }, A);
ok(r.json.connected.length === 0, 'when membership ends, her connection and password are deleted');

console.log(`\n${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
