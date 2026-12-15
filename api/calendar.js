// FERALINA Executive Assistant: read a member's own calendar from its private iCal link.
// Google Calendar ("Secret address in iCal format") and Apple iCloud ("Public Calendar" share link) both publish one.
// The link is sent with each request and never stored here. Only the next 14 days of events come back.

const ALLOWED_HOSTS = [/^calendar\.google\.com$/, /^p\d+-caldav\.icloud\.com$/, /^p\d+-calendars\.icloud\.com$/];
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

// Wall-clock time in a named zone to a UTC Date (checked twice so clock changes land right).
function zoned(y, mo, d, h, mi, s, tz) {
  const guess = Date.UTC(y, mo - 1, d, h, mi, s);
  if (!tz) return new Date(guess);
  try {
    const f = new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' });
    const off = t => { const p = Object.fromEntries(f.formatToParts(new Date(t)).map(x => [x.type, x.value])); return Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour % 24, +p.minute, +p.second) - t; };
    let t = guess - off(guess); t = guess - off(t);
    return new Date(t);
  } catch (e) { return new Date(guess); }
}
const validTz = tz => { if (!tz) return ''; try { new Intl.DateTimeFormat('en-US', { timeZone: tz }); return tz; } catch (e) { return ''; } };

// A date-time value as its wall-clock parts plus zone. Times ending in Z are read in the calendar's own zone for repeats.
function parseWhen(prop, calTz) {
  if (!prop) return null;
  const tz = validTz((prop.params.TZID || '').replace(/^"|"$/g, ''));
  const v = prop.value.trim();
  let m = v.match(/^(\d{4})(\d{2})(\d{2})$/);
  if (m) return { allDay: true, y: +m[1], mo: +m[2], d: +m[3], h: 0, mi: 0, s: 0, tz: '', date: new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])) };
  m = v.match(/^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})(Z?)$/);
  if (!m) return null;
  const P = [+m[1], +m[2], +m[3], +m[4], +m[5], +m[6]];
  if (m[7]) { // UTC: re-express in the calendar's zone so weekly days and clock changes follow her local time
    const date = new Date(Date.UTC(P[0], P[1] - 1, P[2], P[3], P[4], P[5]));
    const z = validTz(calTz);
    if (!z) return { allDay: false, y: P[0], mo: P[1], d: P[2], h: P[3], mi: P[4], s: P[5], tz: 'UTC', date };
    const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: z, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' }).formatToParts(date).map(x => [x.type, x.value]));
    return { allDay: false, y: +p.year, mo: +p.month, d: +p.day, h: +p.hour % 24, mi: +p.minute, s: +p.second, tz: z, date };
  }
  return { allDay: false, y: P[0], mo: P[1], d: P[2], h: P[3], mi: P[4], s: P[5], tz, date: zoned(...P, tz) };
}

const unescapeText = s => String(s || '').replace(/\\n/gi, ' ').replace(/\\([,;\\])/g, '$1').trim();

export function parseICS(text) {
  const lines = String(text || '').replace(/\r\n/g, '\n').replace(/\n[ \t]/g, '').split('\n');
  const events = []; let cur = null, calTz = '';
  for (const line of lines) {
    if (!cur && /^X-WR-TIMEZONE:/i.test(line)) calTz = line.slice(line.indexOf(':') + 1).trim();
    if (line === 'BEGIN:VEVENT') { cur = { props: {}, exdates: [] }; continue; }
    if (line === 'END:VEVENT') { if (cur) events.push(cur); cur = null; continue; }
    if (!cur) continue;
    const i = line.indexOf(':'); if (i < 0) continue;
    const [name, ...ps] = line.slice(0, i).split(';');
    const params = Object.fromEntries(ps.map(p => p.split('=')).map(([k, v]) => [k.toUpperCase(), v || '']));
    const prop = { params, value: line.slice(i + 1) };
    const key = name.toUpperCase();
    if (key === 'EXDATE') cur.exdates.push(...prop.value.split(',').map(v => ({ params, value: v })));
    else cur.props[key] = prop;
  }
  events.calTz = calTz;
  return events;
}

// Occurrences of one event that start inside [from, to), stepping day by day in her own wall-clock time.
function occurrences(ev, from, to, calTz, skip) {
  const st = parseWhen(ev.props.DTSTART, calTz); if (!st) return [];
  if ((ev.props.STATUS || {}).value === 'CANCELLED') return [];
  const en = parseWhen(ev.props.DTEND, calTz);
  const dur = en ? Math.max(0, en.date - st.date) : (st.allDay ? DAY : 0);
  const ex = new Set(ev.exdates.map(x => parseWhen(x, calTz)).filter(Boolean).map(x => x.date.getTime()));
  const out = [];
  const push = d => { const t = d.getTime(); if (ex.has(t) || (skip && skip.has(t))) return; if (t < to.getTime() && t + Math.max(dur, 1) > from.getTime()) out.push({ start: d, end: new Date(t + dur), allDay: st.allDay }); };
  const rrule = ev.props.RRULE ? Object.fromEntries(ev.props.RRULE.value.split(';').map(x => x.split('='))) : null;
  if (!rrule) { push(st.date); return out; }
  const freq = rrule.FREQ, interval = Math.max(1, +rrule.INTERVAL || 1);
  const until = rrule.UNTIL ? (parseWhen({ params: {}, value: rrule.UNTIL }, calTz) || {}).date : null;
  const count = +rrule.COUNT || Infinity;
  const days = rrule.BYDAY ? rrule.BYDAY.split(',').map(x => ['SU', 'MO', 'TU', 'WE', 'TH', 'FR', 'SA'].indexOf(x.slice(-2))).filter(x => x >= 0) : null;
  const base = Date.UTC(st.y, st.mo - 1, st.d); let n = 0;
  const wkOff = (new Date(base).getUTCDay() + 6) % 7; // days since the Monday on or before the first date
  for (let k = 0; k < 3700 && n < count; k++) {
    const ld = new Date(base + k * DAY); // her local calendar date
    const y = ld.getUTCFullYear(), mo = ld.getUTCMonth() + 1, d = ld.getUTCDate(), wd = ld.getUTCDay();
    const inst = st.allDay ? new Date(Date.UTC(y, mo - 1, d)) : (st.tz === 'UTC' ? new Date(Date.UTC(y, mo - 1, d, st.h, st.mi, st.s)) : zoned(y, mo, d, st.h, st.mi, st.s, st.tz));
    if (until && inst > until) break;
    if (inst >= to) break;
    let hit = false;
    if (freq === 'DAILY') hit = k % interval === 0;
    else if (freq === 'WEEKLY') hit = Math.floor((k + wkOff) / 7) % interval === 0 && (days ? days.includes(wd) : k % 7 === 0); // weeks run Monday to Sunday, as calendars count them
    else if (freq === 'MONTHLY') hit = ((y - st.y) * 12 + mo - st.mo) % interval === 0 && d === st.d;
    else if (freq === 'YEARLY') hit = mo === st.mo && d === st.d && (y - st.y) % interval === 0;
    else hit = k === 0;
    if (hit) { n++; push(inst); }
    if (!['DAILY', 'WEEKLY', 'MONTHLY', 'YEARLY'].includes(freq)) break;
  }
  return out;
}

export function upcoming(text, now = new Date(), days = 14) {
  const from = new Date(now.getTime() - 12 * 3600000), to = new Date(now.getTime() + days * DAY);
  const evs = parseICS(text), calTz = evs.calTz;
  // A moved or cancelled single occurrence comes as its own event with RECURRENCE-ID: it replaces that slot in the series.
  const moved = new Map();
  for (const ev of evs) if (ev.props['RECURRENCE-ID'] && ev.props.UID) { const w = parseWhen(ev.props['RECURRENCE-ID'], calTz); if (!w) continue; const u = ev.props.UID.value; if (!moved.has(u)) moved.set(u, new Set()); moved.get(u).add(w.date.getTime()); }
  const list = [];
  for (const ev of evs) {
    const skip = !ev.props['RECURRENCE-ID'] && ev.props.UID ? moved.get(ev.props.UID.value) : null;
    for (const o of occurrences(ev, from, to, calTz, skip)) {
      if (o.end < now && !o.allDay) continue;
      list.push({ title: unescapeText((ev.props.SUMMARY || {}).value).slice(0, 120) || 'Busy', where: unescapeText((ev.props.LOCATION || {}).value).slice(0, 120), start: o.start.toISOString(), end: o.end.toISOString(), allDay: o.allDay });
    }
  }
  list.sort((a, b) => a.start.localeCompare(b.start));
  return list.slice(0, 60);
}

// One event as a calendar file, so "Add to my calendar" opens Apple Calendar (or Outlook) with the event
// filled in and two alerts set: the day before and an hour before. Times are her own local time.
// GET /api/calendar?ics=1&t=What&d=YYYY-MM-DD&h=HH:MM&w=Where
export function icsFor(q) {
  const clean = (v, n) => String(v || '').replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, n);
  const esc = v => v.replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,');
  const t = clean(q.t, 120), d = String(q.d || ''), h = String(q.h || ''), w = clean(q.w, 160);
  // a repeat, only in the few shapes the app makes: daily, weekdays, every week or every other week on named days, monthly on a date
  const r = String(q.r || ''), DAYS = '(SU|MO|TU|WE|TH|FR|SA)';
  const RRULE_OK = new RegExp(`^(FREQ=DAILY|FREQ=WEEKLY(;INTERVAL=2)?;BYDAY=${DAYS}(,${DAYS}){0,6}|FREQ=MONTHLY;BYMONTHDAY=([1-9]|[12]\\d|3[01]))$`);
  if (r && !RRULE_OK.test(r)) return '';
  if (!t || !/^\d{4}-\d{2}-\d{2}$/.test(d) || (h && !/^([01]\d|2[0-3]):[0-5]\d$/.test(h))) return '';
  const ymd = d.replace(/-/g, ''), pad = n => String(n).padStart(2, '0');
  let start, end;
  if (h) { const [H, M] = h.split(':').map(Number), e = H * 60 + M + 60; start = `DTSTART:${ymd}T${pad(H)}${pad(M)}00`;
    end = e < 1440 ? `DTEND:${ymd}T${pad(Math.floor(e / 60))}${pad(e % 60)}00` : `DTEND:${ymd}T235900`; }
  else { const n = new Date(d + 'T00:00:00Z'); n.setUTCDate(n.getUTCDate() + 1); start = `DTSTART;VALUE=DATE:${ymd}`; end = `DTEND;VALUE=DATE:${n.toISOString().slice(0, 10).replace(/-/g, '')}`; }
  const uid = `${ymd}-${Buffer.from(t).toString('hex').slice(0, 24)}@feralina`;
  const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+/, '');
  const alarm = (trig, what) => ['BEGIN:VALARM', 'ACTION:DISPLAY', `DESCRIPTION:${esc(what)}`, `TRIGGER:${trig}`, 'END:VALARM'];
  // a repeat gets one gentle alert at its time, not a day-before alert every single time
  const alarms = r ? (h ? alarm('PT0M', t) : []) : [...alarm('-P1D', 'Tomorrow: ' + t), ...(h ? alarm('-PT1H', 'In an hour: ' + t) : [])];
  return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//FERALINA AI//EN', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH', 'BEGIN:VEVENT', `UID:${uid}`, `DTSTAMP:${stamp}`, start, end, ...(r ? [`RRULE:${r}`] : []), `SUMMARY:${esc(t)}`,
    ...(w ? [`LOCATION:${esc(w)}`] : []), ...alarms, 'END:VEVENT', 'END:VCALENDAR'].join('\r\n') + '\r\n';
}

export default async function handler(req, res) {
  if (req.method === 'GET') {
    let q = {}; try { q = Object.fromEntries(new URL(req.url || '', 'https://x').searchParams); } catch (e) { q = {}; }
    const ics = q.ics === '1' ? icsFor(q) : '';
    if (!ics) return res.status(400).json({ error: 'bad event' });
    res.setHeader('Content-Type', 'text/calendar; charset=utf-8');
    res.setHeader('Content-Disposition', 'inline; filename="feralina-event.ics"');
    res.setHeader('Cache-Control', 'no-store');
    return res.status(200).send ? res.status(200).send(ics) : res.end(ics);
  }
  if (req.method !== 'POST') return res.status(405).json({ error: 'POST only' });
  const body = typeof req.body === 'string' ? (() => { try { return JSON.parse(req.body); } catch (e) { return {}; } })() : (req.body || {});
  const { memberFrom, denied } = await import('./ai.js');
  const member = await memberFrom(req);
  if (!member) return denied(req, res);
  const url = cleanCalUrl(body.url);
  // Diagnostics name only the host and the HTTP status, never the private link itself.
  const host = (() => { try { return new URL(String(body.url || '').replace(/^webcals?:\/\//i, 'https://')).hostname; } catch (e) { return 'unparseable'; } })();
  if (!url) { console.warn('calendar: refused link host', host); return res.status(400).json({ error: 'bad_link' }); }
  try {
    const ac = new AbortController(); const tm = setTimeout(() => ac.abort(), 10000);
    const get = u => fetch(u, { signal: ac.signal, redirect: 'manual', headers: { 'User-Agent': 'FeralinaAI/1.0 (+https://assistant.aprilkensington.com)' } });
    let r = await get(url);
    // follow at most one redirect, and only to another calendar host
    if (r.status >= 300 && r.status < 400) { const next = cleanCalUrl(new URL(r.headers.get('location') || '', url).toString()); if (!next) { console.warn('calendar: redirect refused', host, (() => { try { return new URL(r.headers.get('location') || '', url).hostname; } catch (e) { return '?'; } })()); clearTimeout(tm); return res.status(502).json({ error: 'calendar_unavailable' }); } r = await get(next); }
    clearTimeout(tm);
    if (!r.ok) { console.warn('calendar: fetch failed', host, r.status); return res.status(502).json({ error: r.status === 404 || r.status === 403 ? 'link_not_found' : 'calendar_unavailable' }); }
    const text = (await r.text()).slice(0, 3000000);
    if (!/BEGIN:VCALENDAR/.test(text)) { console.warn('calendar: not a calendar', host, r.status, text.length); return res.status(502).json({ error: 'not_a_calendar' }); }
    return res.status(200).json({ events: upcoming(text) });
  } catch (e) {
    console.warn('calendar: fetch error', host, e && e.name);
    return res.status(502).json({ error: 'calendar_unavailable' });
  }
}
