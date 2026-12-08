// FERALINA Executive Assistant: member sign-in by email link, and AI sorting for members.
// Env vars (Vercel > Settings > Environment Variables):
//   OPENAI_API_KEY   your OpenAI key
//   DATABASE_URL     added by connecting the Life Designer's Neon database to this project
//   RESEND_API_KEY   from resend.com, sends the sign-in emails
//   SESSION_SECRET   a long random string, private to this app
//   EMAIL_FROM       optional, defaults to "Feralina <hello@aprilkensington.com>"
//   ADMIN_EMAILS     optional, always allowed in, defaults to hello@aprilkensington.com
//   MEMBER_CODES     optional backup codes, comma-separated
//   OPENAI_MODEL     optional, defaults to gpt-4o-mini
//   APP_URL          optional, defaults to https://assistant.aprilkensington.com
import crypto from 'node:crypto';
import { neon } from '@neondatabase/serverless';

const APP = process.env.APP_URL || 'https://assistant.aprilkensington.com';
const LINK_MIN = 30, SESSION_DAYS = 90;

const normEmail = e => { const s = String(e || '').trim().toLowerCase(); return /^[^\s@]{1,64}@[^\s@]{1,190}\.[a-z]{2,}$/.test(s) ? s : ''; };
const admins = () => (process.env.ADMIN_EMAILS || 'hello@aprilkensington.com').split(',').map(normEmail).filter(Boolean);
const b64 = s => Buffer.from(s).toString('base64url');
const unb64 = s => Buffer.from(String(s), 'base64url').toString();
const sign = s => crypto.createHmac('sha256', process.env.SESSION_SECRET || '').update(s).digest('base64url');
const safeEq = (a, b) => { const x = Buffer.from(String(a)), y = Buffer.from(String(b)); return x.length === y.length && crypto.timingSafeEqual(x, y); };

// token = base64url(kind|email|expires) . signature
function makeToken(kind, email, ms) { const p = b64(`${kind}|${email}|${Date.now() + ms}`); return `${p}.${sign(p)}`; }
function readToken(kind, tok) {
  if (!process.env.SESSION_SECRET) return '';
  const [p, s] = String(tok || '').split('.');
  if (!p || !s || !safeEq(sign(p), s)) return '';
  const [k, email, exp] = unb64(p).split('|');
  return k === kind && Number(exp) > Date.now() ? normEmail(email) : '';
}

// Same member list as the Life Designer (Stan turns members on and off there).
async function isMember(email) {
  if (!email) return false;
  if (admins().includes(email)) return true;
  const url = process.env.DATABASE_URL || process.env.POSTGRES_URL;
  if (!url) return false;
  try {
    const rows = await neon(url).query("SELECT status FROM lda_members WHERE email = $1 LIMIT 1", [email]);
    return !!rows[0] && String(rows[0].status || '').toLowerCase() === 'active';
  } catch (e) { console.error('member check', e.message); return false; }
}

async function sendLink(email, link) {
  const html = `<div style="background:#F1ECE3;padding:32px 20px;font-family:Georgia,serif;color:#2B2722">
  <div style="max-width:460px;margin:0 auto;background:#FBF8F2;border-radius:18px;padding:30px 26px;border:1px solid #E4DACA">
    <p style="font-style:italic;font-size:22px;letter-spacing:2px;color:#6B1420;margin:0 0 4px">FERALINA AI</p>
    <p style="font-family:Arial,sans-serif;font-size:11px;letter-spacing:2px;color:#7A6E60;margin:0 0 22px">EXECUTIVE ASSISTANT</p>
    <p style="font-size:17px;line-height:1.5;margin:0 0 22px">Here is your private way in. Tap below and she's yours. No password, ever.</p>
    <p style="margin:0 0 22px"><a href="${link}" style="display:inline-block;background:#6B1420;color:#FBF8F2;text-decoration:none;font-family:Arial,sans-serif;font-weight:bold;padding:14px 26px;border-radius:999px">Step inside</a></p>
    <p style="font-family:Arial,sans-serif;font-size:13px;line-height:1.5;color:#7A6E60;margin:0">This link works for ${LINK_MIN} minutes. If you didn't ask for it, you can ignore this email.</p>
  </div></div>`;
  const r = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${process.env.RESEND_API_KEY}` },
    body: JSON.stringify({ from: process.env.EMAIL_FROM || 'Feralina <hello@aprilkensington.com>', to: [email],
      subject: 'Your way into Feralina', html, text: `Your private sign-in link for FERALINA AI Executive Assistant (works for ${LINK_MIN} minutes):\n${link}` })
  });
  if (!r.ok) console.error('resend', r.status, await r.text());
  return r.ok;
}

// A gentle limit for the free Life Design: 30 calls an hour per visitor (per server instance).
const HITS = new Map();
function rateOk(req) {
  const ip = String(req.headers['x-forwarded-for'] || '').split(',')[0].trim() || 'anon';
  const now = Date.now(), list = (HITS.get(ip) || []).filter(t => now - t < 3600e3);
  if (list.length >= 30) return false;
  list.push(now); HITS.set(ip, list); if (HITS.size > 5000) HITS.clear(); return true;
}
// Emails are limited more tightly: 6 an hour per visitor, 3 a day to any one address (per server instance).
const MAILS = new Map();
function mailOk(req, email) {
  const ip = 'ip:' + (String(req.headers['x-forwarded-for'] || '').split(',')[0].trim() || 'anon'), now = Date.now(); if (MAILS.size > 5000) MAILS.clear();
  const live = (k, ms) => (MAILS.get(k) || []).filter(t => now - t < ms), a = live(ip, 3600e3), b = live(email, 864e5);
  if (a.length >= 6 || b.length >= 3) return false;
  MAILS.set(ip, [...a, now]); MAILS.set(email, [...b, now]); return true;
}
const tidy = (t, n) => String(t || '').replace(/\u2014|\u2013/g, ', ').slice(0, n);
const sealOf = (paras, north) => sign('letter|' + JSON.stringify([paras, north || '']));
const h = t => String(t || '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
async function sendMail(m) {
  try {
    const r = await fetch('https://api.resend.com/emails', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${process.env.RESEND_API_KEY}` },
      body: JSON.stringify({ from: process.env.EMAIL_FROM || 'Feralina <hello@aprilkensington.com>', ...m }) });
    if (!r.ok) console.error('resend', r.status, await r.text());
    return r.ok;
  } catch (e) { console.error('resend', e.message); return false; }
}
function sendDesign(email, { name, paras, north, code }) {
  const link = code ? `${APP}/#galaxy=${encodeURIComponent(code)}` : `${APP}/design/`, label = code ? 'Open my Galaxy in FERALINA AI' : 'Open my Life Design';
  const body = paras.map(p => `<p style="font-size:18px;line-height:1.6;margin:0 0 16px">${h(p)}</p>`).join('');
  const html = `<!doctype html><html lang="en" dir="ltr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Your Life Design</title></head><body style="margin:0;background:#F7E8DB">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#F7E8DB"><tr><td align="center" style="padding:36px 18px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:540px;background:#FBF1E8;border:1px solid #D8BFA6;border-radius:14px"><tr><td style="padding:34px 30px;font-family:Georgia,'Times New Roman',serif;color:#3D0A11">
<p style="text-align:center;font-size:15px;letter-spacing:4px;margin:0">FERALINA AI</p><p style="text-align:center;font-size:11px;letter-spacing:3px;margin:4px 0 26px">LIFE DESIGN</p>
<h1 style="font-size:27px;line-height:1.25;font-weight:normal;margin:0 0 18px">${name ? h(name) + ', your' : 'Your'} world does revolve around you.</h1>
${north ? `<p style="font-size:19px;line-height:1.45;font-style:italic;color:#6A1A2B;margin:0 0 20px">&ldquo;${h(north)}&rdquo;</p>` : ''}${body}
<p style="margin:28px 0 12px;text-align:center"><a href="${link}" style="display:inline-block;background:#4A0F1C;color:#FFF5E7;text-decoration:none;font-size:18px;font-style:italic;padding:14px 28px;border-radius:999px">${label}</a></p>
${code ? '<p style="font-size:14px;line-height:1.5;color:#5c3a33;text-align:center;margin:0 0 4px">Open this on the phone or computer where you use FERALINA AI, and everything you shared comes with you. Keep this email private, because the button holds your Life Design.</p>' : ''}
</td></tr></table><p style="font-family:Georgia,serif;font-size:13px;color:#5c3a33;margin:18px 0 0">You asked for this copy at assistant.aprilkensington.com/design.</p></td></tr></table></body></html>`;
  return sendMail({ to: [email], reply_to: admins()[0], subject: 'Your Life Design', html, text: `${name ? name + ', your' : 'Your'} world does revolve around you.\n\n${paras.join('\n\n')}\n\n${label}: ${link}` });
}
async function ask(content) {
  const r = await fetch('https://api.openai.com/v1/chat/completions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${process.env.OPENAI_API_KEY}` },
    body: JSON.stringify({ model: process.env.OPENAI_MODEL || 'gpt-4o-mini', response_format: { type: 'json_object' }, temperature: 0.7, max_tokens: 900,
      messages: [{ role: 'user', content }] })
  });
  if (!r.ok) throw new Error('ai ' + r.status);
  const j = await r.json();
  return JSON.parse(j.choices[0].message.content);
}

export default async function handler(req, res) {
  if (req.method !== 'POST') return res.status(405).json({ error: 'POST only' });
  const body = typeof req.body === 'string' ? JSON.parse(req.body || '{}') : (req.body || {});

  // 1. She asks for a sign-in link.
  if (body.task === 'signin') {
    const email = normEmail(body.email);
    if (!email) return res.status(400).json({ error: 'email' });
    if (await isMember(email)) await sendLink(email, `${APP}/?signin=${encodeURIComponent(makeToken('link', email, LINK_MIN * 60e3))}`);
    return res.status(200).json({ ok: true }); // same answer either way, so nobody can test which emails are members
  }
  // 2. She taps the link: trade it for a session that lasts 90 days on this phone.
  if (body.task === 'verify') {
    const email = readToken('link', body.token);
    if (!email || !(await isMember(email))) return res.status(401).json({ error: 'expired' });
    return res.status(200).json({ ok: true, email, session: makeToken('sess', email, SESSION_DAYS * 864e5) });
  }

  // 3. The free Life Design: read her inspiration and write her letter. Open to everyone, gently limited.
  if (body.task === 'inspire' || body.task === 'dream') {
    if (!rateOk(req)) return res.status(429).json({ error: 'slow down' });
    try {
      if (body.task === 'inspire') {
        const imgs = (Array.isArray(body.images) ? body.images : []).filter(u => typeof u === 'string' && /^data:image\/(jpeg|png|webp);base64,/.test(u) && u.length < 400000).slice(0, 6);
        if (!imgs.length) return res.status(400).json({ error: 'no images' });
        const v = await ask([{ type: 'text', text: `These are screenshots of a woman's inspiration board. In warm, specific language, describe what lights her up: the places, homes, colors, textures, rituals, style and feelings you see. Mention concrete details (for example linen, a stone villa, horses, a reading nook). Return JSON {"notes": "one paragraph, at most 120 words", "themes": ["up to 8 short themes"]}. Her own words, if any: ${String(body.text || '').slice(0, 800)}` },
          ...imgs.map(u => ({ type: 'image_url', image_url: { url: u, detail: 'low' } }))]);
        return res.status(200).json(v);
      }
      const a = JSON.stringify(body.answers || {}).slice(0, 12000);
      if (body.stage === 'focus') {
        const v = await ask(`You are Feralina, a warm, sharp executive assistant for women. Here is a woman's life design: what inspires her, the money she wants, who and what she wants more of, and her ideal day.\n${a}\n\nPull out 9 to 12 focus areas she clearly wants in her life, using her own details (for example "morning pilates", "a garden with roses", "a chef on weeknights", "weekends in Italy", "time with my daughter", "my design studio"). Each 2 to 4 words, lowercase, positive, no punctuation. Give each an area from: work, money, love, friends, family, body, travel, joy, future. Return JSON {"focuses":[{"name":"...","area":"..."}]}.`);
        return res.status(200).json(v);
      }
      const top = (body.top || []).slice(0, 3), next = (body.next || []).slice(0, 3), rest = (body.rest || []).slice(0, 9);
      const v = await ask(`You are Feralina, a warm, witty, quietly luxurious executive assistant for women. Write a short letter to her about the rich, beautiful life she is building, using her own details.\nHer life design: ${a}\nHer top three focuses (closest to her): ${top.join(', ')}\nNext: ${next.join(', ')}\nStill part of her life, further out: ${rest.join(', ')}\n\nRules: 3 or 4 short paragraphs, second person, speak to her by name if given. Celebrate what lights her up, never what she lacks. Say plainly that her world does revolve around her, because it is her one short life and it should be full of good things. Give one or two small, concrete first steps toward her top three. Never use em dashes or en dashes. No hashtags, no emojis.\nIf she mentions fitness, wellness, home, beauty or hobby items that could be bought (for example a pilates mat, a reading lamp, linen sheets, a journal), include at most 3 products: each "phrase" must appear word for word in your letter, and "query" is a short Amazon search. If nothing fits, use an empty list.\nAlso write a "northStar": one line in her voice, under 16 words, that sums up the life she wants.\nReturn JSON {"paras":["..."],"northStar":"...","products":[{"phrase":"...","query":"..."}]}.`);
      // Seal the letter, so "Email me my Life Design" can only ever send words Feralina wrote.
      if (v && Array.isArray(v.paras)) { v.paras = v.paras.slice(0, 5).map(p => tidy(p, 900)); v.northStar = tidy(v.northStar, 140); v.seal = sealOf(v.paras, v.northStar); }
      return res.status(200).json(v);
    } catch (e) { return res.status(502).json({ error: 'ai unavailable' }); }
  }
  // 4. "Email me my Life Design": her letter, and a way to carry it into the Assistant on any device.
  if (body.task === 'lead') {
    const email = normEmail(body.email);
    if (!email) return res.status(400).json({ error: 'email' });
    if (!mailOk(req, email)) return res.status(429).json({ error: 'slow down' });
    const paras = (Array.isArray(body.paras) ? body.paras : []).slice(0, 5).map(p => String(p)), north = String(body.northStar || '');
    const sealed = !!process.env.SESSION_SECRET && paras.length > 0 && safeEq(String(body.seal || ''), sealOf(paras, north));
    const name = String(body.name || '').replace(/[^\p{L}\p{M}' -]/gu, '').trim().slice(0, 30);
    const code = /^[A-Za-z0-9+/=]{20,9000}$/.test(String(body.galaxy || '')) ? body.galaxy : '';
    const ok = await sendDesign(email, { name, paras: sealed ? paras : [], north: sealed ? north : '', code });
    if (ok && admins()[0]) await sendMail({ to: [admins()[0]], subject: 'A new Life Design', html: `<p>${h(name || 'Someone')} (${h(email)}) asked for a copy of her Life Design.</p>`, text: `${name || 'Someone'} (${email}) asked for a copy of her Life Design.` });
    return ok ? res.status(200).json({ ok: true }) : res.status(502).json({ error: 'not sent' });
  }

  // Everything else needs a signed-in member (or a backup code).
  const codes = (process.env.MEMBER_CODES || '').split(',').map(c => c.trim().toUpperCase()).filter(Boolean);
  const code = String(req.headers['x-member-code'] || '').trim().toUpperCase();
  const sessEmail = readToken('sess', req.headers['x-member-session']);
  const ok = (code && codes.includes(code)) || (sessEmail && await isMember(sessEmail));
  if (!ok) return res.status(401).json({ error: 'not a member' });

  if (body.task === 'check') return res.status(200).json({ ok: true });
  if (!['sort', 'inbox'].includes(body.task)) return res.status(400).json({ error: 'unknown task' });
  const prompt = String(body.prompt || '');
  if (!prompt || prompt.length > 20000) return res.status(400).json({ error: 'bad prompt' });

  try {
    const r = await fetch('https://api.openai.com/v1/chat/completions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${process.env.OPENAI_API_KEY}` },
      body: JSON.stringify({
        model: process.env.OPENAI_MODEL || 'gpt-4o-mini',
        response_format: { type: 'json_object' },
        temperature: 0.4,
        messages: [{ role: 'user', content: prompt }]
      })
    });
    if (!r.ok) return res.status(502).json({ error: 'ai unavailable' });
    const j = await r.json();
    return res.status(200).json(JSON.parse(j.choices[0].message.content));
  } catch (e) {
    return res.status(500).json({ error: 'ai failed' });
  }
}
