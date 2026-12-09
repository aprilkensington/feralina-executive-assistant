// Every inline <script> in both apps must parse. Plain Node: node tests/syntax.mjs
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
const root = fileURLToPath(new URL('..', import.meta.url));
let fail = 0, n = 0;
for (const f of ['index.html', 'design/index.html']) {
  const html = fs.readFileSync(root + f, 'utf8');
  for (const m of html.matchAll(/<script(?![^>]*\bsrc=)([^>]*)>([\s\S]*?)<\/script>/gi)) {
    if (/type\s*=\s*["'](?!text\/javascript|module)/i.test(m[1])) continue;
    n++;
    try { new Function(m[2]); console.log('ok   ', f, 'script', n); }
    catch (e) { fail++; console.log('FAIL ', f, 'script', n, e.message); }
  }
}
for (const f of ['api/ai.js', 'design/reveal.js', 'design/vision-board.js', 'tests/api.test.mjs']) {
  try { execFileSync(process.execPath, ['--check', root + f], { stdio: 'pipe' }); console.log('ok   ', f); }
  catch (e) { fail++; console.log('FAIL ', f, String(e.stderr || e.message).split('\n').slice(0, 4).join(' ')); }
}
console.log(`\n${n} inline scripts, ${fail} failed`);
process.exit(fail ? 1 : 0);
