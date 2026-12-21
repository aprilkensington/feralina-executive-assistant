// Local test server for the FERALINA browser suites (see tests/mock/package.json). Run: node tests/mock/server.mjs <repo dir> [port]. Nothing leaves this machine.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const ROOT = process.argv[2]; const PORT = +(process.argv[3] || 8790);
Object.assign(process.env, { MAIL_ALLOW_CODES: '1', MAIL_SYNC_GAP_MS: '0', SESSION_SECRET: 's'.repeat(40), OPENAI_API_KEY: 'sk-test', RESEND_API_KEY: 're-test', MEMBER_CODES: 'TEST,CODEA,CODEB', ALLOW_MEMBER_CODES: '1', AI_DAILY_LIMIT: '500' });
// A local Postgres (PGlite, in memory) stands in for Neon, answering the Neon HTTP protocol, so storage-backed APIs work as on the old test server.
process.env.DATABASE_URL = 'postgresql://test:test@db.local.test/feralina?sslmode=require'; delete process.env.POSTGRES_URL;
const { PGlite } = await import('@electric-sql/pglite'); const pg = new PGlite();
const RAW = {}; for (const oid of [16, 17, 18, 19, 20, 21, 23, 25, 26, 114, 142, 700, 701, 1042, 1043, 1082, 1083, 1114, 1184, 1186, 1266, 1560, 1700, 2950, 3802, 1000, 1005, 1007, 1009, 1015, 1016, 1115, 1182, 1185, 1231, 3807, 199, 2951]) RAW[oid] = x => x;
async function neonQuery(q) { const r = await pg.query(q.query, q.params || [], { rowMode: 'array', parsers: RAW });
  const text = v => v == null ? null : v instanceof Uint8Array ? '\\x' + Buffer.from(v).toString('hex') : typeof v === 'object' ? JSON.stringify(v) : String(v);
  return { fields: (r.fields || []).map(f => ({ name: f.name, dataTypeID: f.dataTypeID })), rows: (r.rows || []).map(row => row.map(text)), command: (q.query.trim().split(/\s+/)[0] || '').toUpperCase(), rowCount: r.affectedRows ?? (r.rows || []).length, rowAsArray: true }; }
const dbLock = { p: Promise.resolve() }; const serial = f => (dbLock.p = dbLock.p.then(f, f));
const realFetch = global.fetch;
global.fetch = async (url, opts = {}) => {
  const u = String(url);
  if (u.includes('local.test/sql')) { const body = JSON.parse(opts.body || '{}');
    try { const out = await serial(async () => { if (Array.isArray(body.queries)) { await pg.query('BEGIN'); try { const results = []; for (const q of body.queries) results.push(await neonQuery(q)); await pg.query('COMMIT'); return { results }; } catch (e) { await pg.query('ROLLBACK').catch(() => {}); throw e; } } return neonQuery(body); });
      return new Response(JSON.stringify(out), { status: 200, headers: { 'content-type': 'application/json' } }); }
    catch (e) { return new Response(JSON.stringify({ message: e.message, code: e.code || '42000' }), { status: 400, headers: { 'content-type': 'application/json' } }); } }
  if (u.includes('resend')) return new Response(JSON.stringify({ id: 'stub' }), { status: 200 });
  if (u.includes('openai')) { const body = JSON.parse(opts.body || '{}'); const txt = (body.messages || []).map(m => typeof m.content === 'string' ? m.content : (m.content || []).map(x => x.text || '').join(' ')).join('\n');
    return new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify(mockAI(txt)) } }] }), { status: 200, headers: { 'content-type': 'application/json' } }); }
  if (/calendar\.google\.com|icloud\.com/.test(u)) { const p = n => String(n).padStart(2, '0'), d = k => { const x = new Date(Date.now() + k * 864e5); return x.getUTCFullYear() + p(x.getUTCMonth() + 1) + p(x.getUTCDate()); };
    const ics = ['BEGIN:VCALENDAR', 'BEGIN:VEVENT', 'UID:1', 'SUMMARY:Pelvic floor physio', `DTSTART:${d(1)}T150000Z`, `DTEND:${d(1)}T160000Z`, 'END:VEVENT', 'BEGIN:VEVENT', 'UID:2', 'SUMMARY:Mum visiting', `DTSTART;VALUE=DATE:${d(2)}`, `DTEND;VALUE=DATE:${d(3)}`, 'END:VEVENT', 'END:VCALENDAR'].join('\r\n');
    return new Response(ics, { status: 200, headers: { 'content-type': 'text/calendar' } }); }
  if (u.startsWith('http://localhost')) return realFetch(url, opts);
  console.log('mock: refused fetch', u.slice(0, 80));
  return new Response('{}', { status: 503 });
};
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.webp': 'image/webp', '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.txt': 'text/plain', '.xml': 'application/xml', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.woff2': 'font/woff2' };
const mods = {};
http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x'); let p = decodeURIComponent(url.pathname);
  if (p.startsWith('/api/')) {
    const name = p.slice(5).replace(/\/.*$/, ''); const f = path.join(ROOT, 'api', name + '.js');
    if (!fs.existsSync(f)) { res.writeHead(404); return res.end('{}'); }
    let body = ''; for await (const c of req) body += c;
    const mod = mods[name] || (mods[name] = await import(f));
    let status = 200; const headers = {};
    const r = { status(c) { status = c; return r; }, setHeader(k, v) { headers[k] = v; return r; }, json(j) { res.writeHead(status, { 'content-type': 'application/json', ...headers }); res.end(JSON.stringify(j)); return r; }, send(s) { res.writeHead(status, headers); res.end(s); return r; }, end(s) { res.writeHead(status, headers); res.end(s); return r; }, redirect(c, l) { res.writeHead(typeof c === 'number' ? c : 302, { Location: typeof c === 'number' ? l : c }); res.end(); } };
    try { await mod.default({ method: req.method, url: req.url, query: Object.fromEntries(url.searchParams), headers: { ...req.headers, 'x-forwarded-for': '127.0.0.1' }, body }, r); } catch (e) { console.error(e); if (!res.headersSent) { res.writeHead(500); res.end('{}'); } }
    return;
  }
  if (p.endsWith('/')) p += 'index.html';
  let f = path.join(ROOT, p); if (!fs.existsSync(f) && fs.existsSync(f + '.html')) f += '.html';
  if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); return res.end('not found'); }
  res.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(res);
}).listen(PORT, () => console.log('mock on', PORT));
// a pretend iCloud IMAP server (the same one tests/mail.test.mjs uses): app password abcd-efgh-ijkl-mnop
{ const f = path.join(ROOT, 'api', 'mail.js'); if (fs.existsSync(f)) { const mod = mods.mail = await import(f); const pass = 'abcdefghijklmnop';
  const D = new Date().toUTCString(), mails = [{ uid: 41, src: 'From: Mum <mum@icloud.com>\r\nSubject: Sunday lunch\r\nDate: ' + D + '\r\n\r\nBody 1. Are you coming Sunday? Let me know by tomorrow.\r\n' },
    { uid: 42, src: 'From: Duke Energy <billing@duke-energy.com>\r\nSubject: Your bill is ready\r\nDate: ' + D + '\r\n\r\nBody 2. Your bill of $84.20 is due Friday.\r\n' },
    { uid: 43, src: 'From: Anthropologie <news@anthropologie.com>\r\nSubject: New arrivals\r\nDate: ' + D + '\r\n\r\nBody 3. Shop the new collection.\r\n' }];
  mod._setImap && mod._setImap(async (o) => ({ mailbox: { uidValidity: 7n },
    async connect() { if (String(o.auth.pass).replace(/-/g, '') !== pass) { const e = new Error('Authentication failed'); e.authenticationFailed = true; throw e; } },
    async logout() {}, async getMailboxLock() { return { release() {} }; },
    async search(q) { const from = q && q.uid ? +String(q.uid).split(':')[0] : 0; return mails.map(m => m.uid).filter(u => u >= from); },
    async fetchOne(uid) { const m = mails.find(x => String(x.uid) === String(uid)); return m ? { source: Buffer.from(m.src) } : null; } })); } }

// A heuristic stand-in for the model: enough structure for the browser suites. Not a real AI answer.
function mockAI(txt) {
  const out = { note: 'Sorted.', feeling: 'none', risk: false, today: [], tomorrow: [], week: [], month: [], waiting: [], ideas: [], worries: [], letgo: [], meals: [], shopping: [], remember: [], remind: [], answers: [], questions: [] };
  if (txt.includes('"first":"one 2-minute action')) return { first: 'Open the bill', steps: [{ t: 'Find the account number', min: 2 }, { t: 'Log in to pay', min: 5 }, { t: 'Save the receipt', min: 2 }] };
  if (txt.includes('{"options":[')) return { options: [{ name: 'Stay', gives: 'Calm', costs: 'Time' }, { name: 'Go', gives: 'Change', costs: 'Money' }], blindspot: 'You may already know.', lean: '', ask: 'What matters most?', next: 'Sleep on it.' };
  if (txt.includes('{"reply":')) return { reply: /Say no kindly/.test(txt) ? 'Thank you so much for thinking of me. I can\'t take this on right now, but I hope it goes beautifully.' : 'Thank you, I will get back to you by Friday.' };
  if (txt.includes('{"emails":[{"id":"the id given"')) { const ids = [...txt.matchAll(/\[id ([^\]]+)\]\nFrom: ([^\n]*)\nSubject: ([^\n]*)/g)]; return { emails: ids.map(m => { const f = m[2].replace(/<.*>/, '').trim();
      if (/Duke/.test(f)) return { id: m[1], from: f, subject: m[3], gist: 'Your electricity bill is ready', needs: 'Pay by Friday', category: 'bill', verdict: 'today', reply: '' };
      if (/Anthropologie/.test(f)) return { id: m[1], from: f, subject: m[3], gist: 'New arrivals', needs: '', category: 'newsletter', verdict: 'read', reply: '' };
      return { id: m[1], from: f, subject: m[3], gist: 'Asking about Sunday lunch', needs: 'Reply by tomorrow', category: 'family', verdict: 'today', reply: 'Yes, I will be there Sunday.' }; }) }; }
  if (txt.includes('{"emails":[{"from":"sender name"')) { const blocks = txt.split(/\n(?=From:)/).filter(b => /^From:/.test(b)); return { emails: blocks.map(b => { const f = (b.match(/^From:\s*([^<\n]*)(?:<([^>]+)>)?/) || []); const sub = (b.match(/\nSubject:\s*([^\n]*)/) || [, ''])[1]; return { from: (f[1] || '').trim(), email: f[2] || '', subject: sub, category: 'work', verdict: 'today', why: 'Asks you to act today', reply: 'Thanks Dana, signing it now.' }; }) }; }
  if (txt.includes('"appts":[{"t":"what it is, with the flight')) { const d = new Date(Date.now() + 10 * 864e5).toLocaleDateString('en-CA'); const r14 = new Date(Date.now() + 14 * 864e5).toLocaleDateString('en-CA');
    return { kind: 'return', title: 'Zara returns slip', summary: 'Return the jacket and catch your flight.', tasks: [{ t: 'Return the Zara jacket', why: 'Return within 14 days', due: r14, area: 'home', steps: ['Find the receipt', 'Print the label', 'Pack the item', 'Drop it off'], find: [] }], appts: [{ t: 'Flight FI 615 to Reykjavik', date: d, time: '08:40', where: 'Terminal 2', details: 'Booking KX7P2Q' }], nothing_yet: false, unreadable: false }; }
  const m = txt.match(/<<<BEGIN BRAIN DUMP>>>\n([\s\S]*?)\n<<<END BRAIN DUMP>>>/); if (!m) return { ok: true };
  const ctxm = txt.match(/<<<BEGIN CONTEXT>>>\n([\s\S]*?)\n<<<END CONTEXT>>>/); let c = {}; try { c = JSON.parse(ctxm[1]); } catch (e) {}
  const now = String(c.now || '').match(/(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})/); const d0 = now ? new Date(now[1] + 'T12:00') : new Date();
  const ymd = d => d.toLocaleDateString('en-CA'); const tom = new Date(d0); tom.setDate(tom.getDate() + 1);
  const text = m[1]; if (/giving my things away|end my life|nobody would notice/i.test(text)) out.risk = true;
  for (let sent of text.split(/(?<=[.!?])\s+|\n+|,\s+(?=[a-z]+ )/)) { sent = sent.trim(); if (!sent) continue; const l = sent.toLowerCase();
    let r;
    if ((r = sent.match(/remind me (?:to )?(.+?) at (\d{1,2})(?::(\d{2}))?\s*(am|pm)/i))) { let h = +r[2]; if (/pm/i.test(r[4] || '') && h < 12) h += 12; out.remind.push({ t: r[1].replace(/^./, x => x.toUpperCase()), at: (/tomorrow/i.test(sent) ? ymd(tom) : ymd(d0)) + 'T' + String(h).padStart(2, '0') + ':' + (r[3] || '00') }); continue; }
    if ((r = sent.match(/^add (.+?) on (\w+day) at (\d{1,2})\s*(am|pm) to my calendar/i))) { const W = ['sunday','monday','tuesday','wednesday','thursday','friday','saturday']; const dd = new Date(d0); const n = (W.indexOf(r[2].toLowerCase()) - dd.getDay() + 7) % 7 || 7; dd.setDate(dd.getDate() + n); let h = +r[3]; if (/pm/i.test(r[4]) && h < 12) h += 12; out.remember.push({ kind: 'appointment', t: r[1].replace(/^./, x => x.toUpperCase()), date: ymd(dd), time: String(h).padStart(2, '0') + ':00' }); continue; }
    if ((r = sent.match(/(\w+)'s birthday is (\d{1,2}) (\w+)/i))) { const mo = ['january','february','march','april','may','june','july','august','september','october','november','december'].indexOf(r[3].toLowerCase()) + 1; out.remember.push({ kind: 'birthday', t: sent, who: r[1], date: String(mo).padStart(2, '0') + '-' + String(r[2]).padStart(2, '0') }); continue; }
    if ((r = sent.match(/(\d{3}[ -]?\d{3}[ -]?\d{4})/))) out.remember.push({ kind: 'contact', t: sent.slice(0, 80), who: (sent.match(/(Dr \w+)/) || [, ''])[1], phone: r[1] });
    if ((r = sent.match(/^(.+?) tomorrow at (\d{1,2}):(\d{2})/i))) { let h = +r[2]; if (h < 8) h += 12; out.remember.push({ kind: 'appointment', t: sent.replace(/\s*tomorrow at \d{1,2}:\d{2}/i, '').replace(/[.]$/, ''), date: ymd(tom), time: String(h).padStart(2, '0') + ':' + r[3] }); continue; }
    if (/\bbuy\b/.test(l)) { for (const it of sent.replace(/.*\bbuy\b/i, '').split(/,|\band\b/)) { const n = it.trim().replace(/[.]$/, ''); if (n) out.shopping.push({ item: n.replace(/^./, x => x.toUpperCase()), q: n }); } const rest = sent.replace(/\s*and buy.*$/i, '').trim(); if (rest && !/^buy/i.test(rest)) out.today.push({ t: rest.replace(/[.]$/, ''), area: 'family', find: [] }); continue; }
    if (/^(also |honestly )/i.test(sent) || /nobody would notice|giving my things/i.test(sent)) { const t = sent.replace(/^(also|honestly)\s+/i, ''); if (/pay|call|vet|bill/i.test(t)) out.today.push({ t: t.replace(/^./, x => x.toUpperCase()), area: 'family', find: [] }); continue; }
    if (sent.split(/\s+/).length >= 2) out[/tomorrow/i.test(sent) ? 'tomorrow' : 'today'].push({ t: sent.replace(/[.]$/, '').replace(/\s+tomorrow$/i, '').replace(/^./, x => x.toUpperCase()), area: 'family', find: [] });
  }
  if (/^pay the electric bill$/i.test(text.trim())) out.tomorrow.push({ t: 'Call the vet', area: 'family', find: [] }); // the old server's canned sort answered this with more than one task
  if (!out.remind.length) delete out.remind;
  return out;
}
