// Calendar link checks and iCal parsing for the Appointments section.
import { cleanCalUrl, upcoming, icsFor } from '../api/calendar.js';
const ok=(c,n)=>{console.log((c?'ok   ':'FAIL ')+n); if(!c) process.exitCode=1;};
ok(cleanCalUrl('webcal://p52-caldav.icloud.com/published/2/abc')==='https://p52-caldav.icloud.com/published/2/abc','webcal iCloud link accepted');
ok(cleanCalUrl('https://calendar.google.com/calendar/ical/x%40gmail.com/private-abc/basic.ics').startsWith('https://calendar.google.com/'),'Google secret link accepted');
ok(cleanCalUrl('https://evil.example.com/a.ics')==='','other hosts refused');
ok(cleanCalUrl('http://calendar.google.com/x')==='','plain http refused');
ok(cleanCalUrl('https://calendar.google.com.evil.com/x')==='','look-alike host refused');
const now=new Date('2026-12-09T15:00:00Z');
const ics=`BEGIN:VCALENDAR
BEGIN:VEVENT
SUMMARY:8 week jabs\\, Dr Patel
LOCATION:Chapel Hill Pediatrics
DTSTART;TZID=America/New_York:20261210T093000
DTEND;TZID=America/New_York:20261210T100000
END:VEVENT
BEGIN:VEVENT
SUMMARY:Pelvic floor physio
DTSTART:20261202T190000Z
DTEND:20261202T200000Z
RRULE:FREQ=WEEKLY;BYDAY=WE
EXDATE:20261216T190000Z
END:VEVENT
BEGIN:VEVENT
SUMMARY:Mum visiting
DTSTART;VALUE=DATE:20261212
DTEND;VALUE=DATE:20261214
END:VEVENT
BEGIN:VEVENT
SUMMARY:Old thing
DTSTART:20261101T100000Z
END:VEVENT
END:VCALENDAR`;
const e=upcoming(ics,now);
ok(e[0].title==='Pelvic floor physio'&&e[0].start==='2026-12-09T19:00:00.000Z','weekly repeat lands today');
const jab=e.find(x=>x.title==='8 week jabs, Dr Patel'); ok(jab&&jab.start==='2026-12-10T14:30:00.000Z'&&jab.where==='Chapel Hill Pediatrics','zoned time converted and text unescaped');
ok(!e.some(x=>x.start.startsWith('2026-12-16')),'excluded date skipped');
ok(e.filter(x=>x.title==='Pelvic floor physio').length===1,'only repeats inside the two-week window');
ok(e.some(x=>x.title==='Mum visiting'&&x.allDay),'all-day event kept');
ok(!e.some(x=>x.title==='Old thing'),'past events dropped');

// From the pre-launch review (2026-12-09): local weekdays, clock changes, moved occurrences.
{
  const ics = d => `BEGIN:VCALENDAR\nX-WR-TIMEZONE:America/New_York\n${d}\nEND:VCALENDAR`;
  let e = upcoming(ics(`BEGIN:VEVENT\nUID:a\nSUMMARY:Book club\nDTSTART;TZID=America/New_York:20261201T200000\nDTEND;TZID=America/New_York:20261201T210000\nRRULE:FREQ=WEEKLY;BYDAY=TU\nEND:VEVENT`), new Date('2026-12-09T15:00:00Z'));
  ok(e.length && e.every(x => x.start.endsWith('T01:00:00.000Z') && new Date(x.start).getUTCDay() === 3), 'an 8pm Tuesday repeat stays on Tuesday evening in New York');
  e = upcoming(ics(`BEGIN:VEVENT\nUID:b\nSUMMARY:Physio\nDTSTART;TZID=America/New_York:20270303T150000\nDTEND;TZID=America/New_York:20270303T160000\nRRULE:FREQ=WEEKLY\nEND:VEVENT`), new Date('2027-03-09T12:00:00Z'));
  ok(e.some(x => x.start === '2027-03-10T20:00:00.000Z') && e.some(x => x.start === '2027-03-17T19:00:00.000Z'), 'a 3pm repeat stays at 3pm after the clocks change');
  e = upcoming(ics(`BEGIN:VEVENT\nUID:c\nSUMMARY:Session\nDTSTART;TZID=America/New_York:20261202T150000\nDTEND;TZID=America/New_York:20261202T160000\nRRULE:FREQ=WEEKLY\nEND:VEVENT\nBEGIN:VEVENT\nUID:c\nRECURRENCE-ID;TZID=America/New_York:20261209T150000\nSUMMARY:Session\nDTSTART;TZID=America/New_York:20261210T090000\nDTEND;TZID=America/New_York:20261210T100000\nEND:VEVENT`), new Date('2026-12-09T12:00:00Z'));
  ok(!e.some(x => x.start === '2026-12-09T20:00:00.000Z') && e.some(x => x.start === '2026-12-10T14:00:00.000Z'), 'a moved occurrence shows once, at its new time');
  e = upcoming(ics(`BEGIN:VEVENT\nUID:d\nSUMMARY:Stand-up\nDTSTART;TZID=America/New_York:20261207T090000\nRRULE:FREQ=DAILY\nEND:VEVENT\nBEGIN:VEVENT\nUID:d\nRECURRENCE-ID;TZID=America/New_York:20261210T090000\nSTATUS:CANCELLED\nDTSTART;TZID=America/New_York:20261210T090000\nEND:VEVENT`), new Date('2026-12-09T12:00:00Z'));
  ok(!e.some(x => x.start.startsWith('2026-12-10')), 'a cancelled single occurrence is gone');
  ok(cleanCalUrl('https://outlook.office365.com/owa/calendar/x/reachcalendar.ics') === '', 'Outlook links are not accepted (only Google and Apple are promised)');
}
{
  const e = upcoming(`BEGIN:VCALENDAR\nBEGIN:VEVENT\nUID:w\nSUMMARY:Coach\nDTSTART;TZID=America/New_York:20270304T100000\nRRULE:FREQ=WEEKLY;INTERVAL=2;BYDAY=TU,TH\nEND:VEVENT\nEND:VCALENDAR`, new Date('2027-03-04T12:00:00Z'));
  ok(e.some(x => x.start.startsWith('2027-03-16')) && !e.some(x => x.start.startsWith('2027-03-09')), 'every-other-week events count weeks Monday to Sunday');
}
{ // "Add to my calendar": one event as a calendar file, in her own time, with alerts
  const f = icsFor({ t: "Ava's party, bring gift", d: '2026-12-13', h: '14:00', w: 'Park; gate 2' });
  ok(f.includes('DTSTART:20261213T140000') && f.includes('DTEND:20261213T150000') && !/DTSTART:[^\r]*Z/.test(f), 'event file: 2pm her local time, an hour long');
  ok(f.includes('TRIGGER:-P1D') && f.includes('TRIGGER:-PT1H'), 'event file: alerts the day before and an hour before');
  ok(f.includes('SUMMARY:Ava\'s party\\, bring gift') && f.includes('LOCATION:Park\\; gate 2'), 'event file: text is escaped');
  const a = icsFor({ t: 'Birthday', d: '2026-12-31' });
  ok(a.includes('DTSTART;VALUE=DATE:20261231') && a.includes('DTEND;VALUE=DATE:20270101') && !a.includes('-PT1H'), 'event file: no time means all day');
  ok(icsFor({ t: 'x', d: 'soon' }) === '' && icsFor({ t: '', d: '2026-12-31' }) === '' && icsFor({ t: 'x', d: '2026-12-31', h: '25:00' }) === '', 'event file: bad input makes nothing');
  ok(!icsFor({ t: 'a\r\nATTENDEE:evil', d: '2026-12-31' }).includes('\r\nATTENDEE'), 'event file: no line can be slipped in');
  const w = icsFor({ t: 'Take out the trash', d: '2026-12-21', h: '19:00', r: 'FREQ=WEEKLY;BYDAY=MO' });
  ok(w.includes('\r\nRRULE:FREQ=WEEKLY;BYDAY=MO\r\n') && !w.includes('-P1D'), 'repeat file: every Monday, one alert at its time, no day-before alert every week');
  ok(icsFor({ t: 'Soccer', d: '2026-12-19', r: 'FREQ=WEEKLY;INTERVAL=2;BYDAY=SA' }).includes('RRULE:FREQ=WEEKLY;INTERVAL=2;BYDAY=SA'), 'repeat file: every other Saturday');
  ok(icsFor({ t: 'Rent', d: '2027-01-01', r: 'FREQ=MONTHLY;BYMONTHDAY=1' }).includes('RRULE:FREQ=MONTHLY;BYMONTHDAY=1'), 'repeat file: monthly on the 1st');
  ok(icsFor({ t: 'x', d: '2026-12-21', r: 'FREQ=SECONDLY' }) === '' && icsFor({ t: 'x', d: '2026-12-21', r: 'FREQ=DAILY\r\nATTENDEE:evil' }) === '', 'repeat file: any other rule makes nothing');
}
