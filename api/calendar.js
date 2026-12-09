// FERALINA Executive Assistant: read a member's own calendar from its private iCal link.
// Google Calendar ("Secret address in iCal format") and Apple iCloud ("Public Calendar" share link) both publish one.
// The link is sent with each request and never stored here. Only the next 14 days of events come back.

const ALLOWED_HOSTS = [/^calendar\.google\.com$/, /^p\d+-caldav\.icloud\.com$/, /^p\d+-calendars\.icloud\.com$/, /^outlook\.office365\.com$/, /^outlook\.live\.com$/];
const DAY = 86400000;

// Accepts https:// or webcal:// links on known calendar hosts only, so this can't be used to fetch arbitrary URLs.
export function cleanCalUrl(raw) {
  let s = String(raw || '').trim();
  if (!s || s.length > 1000) return '';
  s = s.replace(/^webcals?:\/\//i, 'https://');
  let u; try { u = new URL(s); } catch (e) { return ''; }
  if (u.protocol !== 'https:' || u.username || u.password || (u.port && u.port !== '443')) return '';
  if (!ALLOWED_HOSTS.some(rx => rx.test(u.hostname))) return '';
  return u.toString();
}

// Wall-clock time in a named zone to a UTC Date.
function zoned(y, mo, d, h, mi, s, tz) {
  const guess = Date.UTC(y, mo - 1, d, h, mi, s);
  if (!tz) return new Date(guess);
  try {
    const f = new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' });
    const p = Object.fromEntries(f.formatToParts(new Date(guess)).map(x => [x.type, x.value]));
    const asIf = Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour % 24, +p.minute, +p.second);
    return new Date(guess - (asIf - guess));
  } catch (e) { return new Date(guess); }
}

function parseWhen(prop) {
  if (!prop) return null;
  const tz = (prop.params.TZID || '').replace(/^"|"$/g, '');
  const v = prop.value.trim();
  let m = v.match(/^(\d{4})(\d{2})(\d{2})$/);
  if (m) return { date: new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])), allDay: true };
  m = v.match(/^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})(Z?)$/);
  if (!m) return null;
  const parts = [+m[1], +m[2], +m[3], +m[4], +m[5], +m[6]];
  return { date: m[7] ? new Date(Date.UTC(parts[0], parts[1] - 1, parts[2], parts[3], parts[4], parts[5])) : zoned(...parts, tz), allDay: false, tz };
}

const unescapeText = s => String(s || '').replace(/\\n/gi, ' ').replace(/\\([,;\\])/g, '$1').trim();

export function parseICS(text) {
  const lines = String(text || '').replace(/\r\n/g, '\n').replace(/\n[ \t]/g, '').split('\n');
  const events = []; let cur = null;
  for (const line of lines) {
    if (line === 'BEGIN:VEVENT') { cur = { props: {}, exdates: [] }; continue; }
    if (line === 'END:VEVENT') { if (cur) events.push(cur); cur = null; continue; }
    if (!cur) continue;
    const i = line.indexOf(':'); if (i < 0) continue;
    const [name, ...ps] = line.slice(0, i).split(';');
    const params = Object.fromEntries(ps.map(p => p.split('=')).map(([k, v]) => [k.toUpperCase(), v || '']));
    const prop = { params, value: line.slice(i + 1) };
    const key = name.toUpperCase();
    if (key === 'EXDATE') cur.exdates.push(...prop.value.split(',').map(v => parseWhen({ params, value: v })).filter(Boolean).map(x => x.date.getTime()));
    else cur.props[key] = prop;
  }
  return events;
}

// Occurrences of one event that start inside [from, to).
function occurrences(ev, from, to) {
  const st = parseWhen(ev.props.DTSTART); if (!st) return [];
  const en = parseWhen(ev.props.DTEND);
  const dur = en ? Math.max(0, en.date - st.date) : (st.allDay ? DAY : 0);
  if ((ev.props.STATUS || {}).value === 'CANCELLED') return [];
  const rrule = ev.props.RRULE ? Object.fromEntries(ev.props.RRULE.value.split(';').map(x => x.split('='))) : null;
  const out = [];
  const push = d => { if (d >= from && d < to && !ev.exdates.includes(d.getTime())) out.push({ start: d, end: new Date(d.getTime() + dur), allDay: st.allDay }); };
  if (!rrule) { push(st.date); if (!out.length && st.date < from && st.date.getTime() + dur > from.getTime()) out.push({ start: st.date, end: new Date(st.date.getTime() + dur), allDay: st.allDay }); return out; }
  const freq = rrule.FREQ, interval = Math.max(1, +rrule.INTERVAL || 1);
  const until = rrule.UNTIL ? (parseWhen({ params: {}, value: rrule.UNTIL }) || {}).date : null;
  const count = +rrule.COUNT || Infinity;
  const days = rrule.BYDAY ? rrule.BYDAY.split(',').map(x => ['SU', 'MO', 'TU', 'WE', 'TH', 'FR', 'SA'].indexOf(x.slice(-2))).filter(x => x >= 0) : null;
  let n = 0;
  // Step in whole days from the first start, which keeps wall-clock times for zoned events close enough for a two-week view.
  for (let k = 0; k < 3700 && n < count; k++) {
    const d = new Date(st.date.getTime() + k * DAY);
    if (until && d > until) break;
    if (d >= to) break;
    const dd = Math.round((d - st.date) / DAY);
    let hit = false;
    if (freq === 'DAILY') hit = dd % interval === 0;
    else if (freq === 'WEEKLY') { const wk = Math.floor(dd / 7); hit = wk % interval === 0 && (days ? days.includes(d.getUTCDay()) : dd % 7 === 0); }
    else if (freq === 'MONTHLY') { const mo = (d.getUTCFullYear() - st.date.getUTCFullYear()) * 12 + d.getUTCMonth() - st.date.getUTCMonth(); hit = mo % interval === 0 && d.getUTCDate() === st.date.getUTCDate(); }
    else if (freq === 'YEARLY') hit = d.getUTCMonth() === st.date.getUTCMonth() && d.getUTCDate() === st.date.getUTCDate() && (d.getUTCFullYear() - st.date.getUTCFullYear()) % interval === 0;
    else { if (k === 0) hit = true; else break; }
    if (hit) { n++; push(d); }
  }
  return out;
}

export function upcoming(text, now = new Date(), days = 14) {
  const from = new Date(now.getTime() - 12 * 3600000), to = new Date(now.getTime() + days * DAY);
  const list = [];
  for (const ev of parseICS(text)) for (const o of occurrences(ev, from, to)) {
    if (o.end < now && !o.allDay) continue;
    list.push({
      title: unescapeText((ev.props.SUMMARY || {}).value).slice(0, 120) || 'Busy',
      where: unescapeText((ev.props.LOCATION || {}).value).slice(0, 120),
      start: o.start.toISOString(), end: o.end.toISOString(), allDay: o.allDay
    });
  }
  list.sort((a, b) => a.start.localeCompare(b.start));
  return list.slice(0, 60);
}

export default async function handler(req, res) {
  if (req.method !== 'POST') return res.status(405).json({ error: 'POST only' });
  const body = typeof req.body === 'string' ? (() => { try { return JSON.parse(req.body); } catch (e) { return {}; } })() : (req.body || {});
  const { memberFrom } = await import('./ai.js');
  const member = await memberFrom(req);
  if (!member) return res.status(401).json({ error: 'not a member' });
  const url = cleanCalUrl(body.url);
  if (!url) return res.status(400).json({ error: 'bad_link' });
  try {
    const ac = new AbortController(); const tm = setTimeout(() => ac.abort(), 10000);
    const get = u => fetch(u, { signal: ac.signal, redirect: 'manual', headers: { 'User-Agent': 'FeralinaAI/1.0 (+https://assistant.aprilkensington.com)' } });
    let r = await get(url);
    // follow at most one redirect, and only to another calendar host
    if (r.status >= 300 && r.status < 400) { const next = cleanCalUrl(new URL(r.headers.get('location') || '', url).toString()); if (!next) { clearTimeout(tm); return res.status(502).json({ error: 'calendar_unavailable' }); } r = await get(next); }
    clearTimeout(tm);
    if (!r.ok) return res.status(502).json({ error: r.status === 404 || r.status === 403 ? 'link_not_found' : 'calendar_unavailable' });
    const text = (await r.text()).slice(0, 3000000);
    if (!/BEGIN:VCALENDAR/.test(text)) return res.status(502).json({ error: 'not_a_calendar' });
    return res.status(200).json({ events: upcoming(text) });
  } catch (e) {
    return res.status(502).json({ error: 'calendar_unavailable' });
  }
}
