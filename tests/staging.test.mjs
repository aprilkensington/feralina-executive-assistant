// Staging (Vercel preview deployments) must never reach production data, sessions or live payments,
// even when production settings are shared with previews by mistake. node tests/staging.test.mjs
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
const root = fileURLToPath(new URL('..', import.meta.url));

let passed = 0, failed = 0;
const check = (c, n) => { console.log((c ? 'ok    ' : 'FAIL  ') + n); c ? passed++ : failed++; };
const PROD = { DATABASE_URL: 'postgres://u:p@prod-db.example.com/main', POSTGRES_URL: 'postgres://u:p@prod-db.example.com/main', SESSION_SECRET: 'p'.repeat(40), QSTASH_TOKEN: 'prod-q', VAPID_PRIVATE_KEY: 'prod-v', CRON_SECRET: 'prod-c', STAN_HOOK_SECRET: 'prod-s', STRIPE_SECRET_KEY: 'sk_live_abc', STRIPE_WEBHOOK_SECRET: 'whsec_live' };
const run = (env, code) => JSON.parse(execFileSync(process.execPath, ['--input-type=module', '-e', code], { cwd: root, env: { PATH: process.env.PATH, ...env }, encoding: 'utf8' }).trim().split('\n').pop());
const REPORT = "const m = await import('./api/ai.js'); console.log(JSON.stringify({ r: m.envReport(), db: m.dbUrl(), sess: process.env.SESSION_SECRET, q: process.env.QSTASH_TOKEN, v: process.env.VAPID_PRIVATE_KEY, c: process.env.CRON_SECRET, st: process.env.STAN_HOOK_SECRET, sk: process.env.STRIPE_SECRET_KEY, wh: process.env.STRIPE_WEBHOOK_SECRET, app: m.APP }));";

// 1. Production values shared with a preview deployment are ignored
const a = run({ ...PROD, VERCEL_ENV: 'preview', VERCEL_BRANCH_URL: 'app-git-release.vercel.app' }, REPORT);
check(a.db === '' && a.r.database === 'none', 'staging ignores the production database address');
check(a.sess === '' && a.r.sessions === 'none', 'staging ignores the production session secret, so a staging sign-in can never work in production');
check(a.q === '' && a.v === '' && a.c === '' && a.st === '', 'staging ignores the production scheduler, notification, cron and Stan secrets');
check(a.sk === '' && a.wh === '' && a.r.stripe === 'off', 'staging refuses a live Stripe key');
check(a.app === 'https://app-git-release.vercel.app' && !/assistant\.aprilkensington\.com/.test(a.app), 'staging links point at staging, never at the production address');
check(a.r.staging === true && a.r.env === 'preview', 'the report says it is staging');

// 2. Staging uses only its own values
const b = run({ ...PROD, VERCEL_ENV: 'preview', STAGING_DATABASE_URL: 'postgres://u:p@staging-db.example.com/test', STAGING_SESSION_SECRET: 't'.repeat(40), STRIPE_SECRET_KEY: 'sk_test_abc', STRIPE_WEBHOOK_SECRET: 'whsec_test', STAGING_APP_URL: 'https://staging.example.com', OPENAI_API_KEY: 'x', RESEND_API_KEY: 'y' }, REPORT);
check(/staging-db/.test(b.db) && b.sess === 't'.repeat(40), 'staging uses its own database and its own session secret');
check(b.sk === 'sk_test_abc' && b.r.stripe === 'test', 'staging accepts a Stripe test key');
check(b.app === 'https://staging.example.com' && b.r.ai === true && b.r.email === true, 'staging reports its own address and which services are wired');

// 3. Production is unchanged, and the two fingerprints differ
const p = run({ ...PROD, VERCEL_ENV: 'production' }, REPORT);
check(/prod-db/.test(p.db) && p.sess === 'p'.repeat(40) && p.sk === 'sk_live_abc' && p.r.stripe === 'live' && p.r.staging === false, 'production reads its own settings exactly as before');
check(p.app === 'https://assistant.aprilkensington.com', 'production keeps its address');
check(p.r.database !== b.r.database && p.r.database.length === 10 && b.r.sessions === 'staging only' && p.r.sessions === 'set', 'the database fingerprint differs between production and staging, and staging sessions are its own');
check(!JSON.stringify(p.r).includes('prod-db') && !JSON.stringify(p.r).includes('pppp') && !JSON.stringify(p.r).includes('sk_live'), 'the report holds no address, secret or key');

// 4. The wiring report endpoint, and the closed inbox
const EP = "const m = await import('./api/ai.js'); let out; const res = { setHeader(){}, status(c){ return { json(j){ out = { c, j }; } }; } }; await m.default({ method: 'GET', url: '/api/ai?env=1', headers: {} }, res); const g = out; await m.default({ method: 'GET', url: '/api/ai', headers: {} }, res); console.log(JSON.stringify({ g, other: out.c }));";
const e = run({ VERCEL_ENV: 'preview' }, EP);
check(e.g.c === 200 && e.g.j.staging === true && e.other === 405, 'GET /api/ai?env=1 returns the report; any other GET is still refused');
const MAIL = "process.env.SESSION_SECRET='s'.repeat(40); process.env.MEMBER_CODES='CODEA'; process.env.ALLOW_MEMBER_CODES='1'; process.env.MAIL_ALLOW_CODES='1'; const m = await import('./api/mail.js'); let out; const res = { setHeader(){}, status(c){ return { json(j){ out = { c, j }; return res; } }; } }; const logs=[]; console.error=(...a)=>logs.push(a.join(' ')); await m.default({ method: 'POST', headers: { 'x-member-code': 'CODEA' }, body: JSON.stringify({ task: 'sync' }) }, res); console.log(JSON.stringify({ out, logs }));";
const c = run({ INBOX_MEMORY: '1' }, MAIL);
check(c.out && c.out.c === 200 && c.out.j.closed === true && c.logs.length === 0, 'closed inbox: a sync request reads no mail and logs no error');

console.log(`\n${passed} passed, ${failed} failed`); process.exit(failed ? 1 : 0);
