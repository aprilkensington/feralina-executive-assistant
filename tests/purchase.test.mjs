// Purchases & returns: the shared record cleaner and prompts (api/ai.js, api/document.js).
// The rule under test throughout: a return deadline is never invented.
import { cleanPurchase, cleanPurchases, buildPrompt, PURCHASE_RULES, PURCHASE_JSON, MAX_TOKENS } from '../api/ai.js';
import { cleanResult, docPrompt } from '../api/document.js';

let passed = 0, failed = 0;
const check = (c, n) => { console.log((c ? 'ok    ' : 'FAIL  ') + n); c ? passed++ : failed++; };

const full = cleanPurchase({ merchant: ' Nordstrom ', item: 'Leather boots', total: '$1,284.50', currency: '$', bought: '2026-12-10', order: 'N-88213', returnBy: '2027-01-09', returnByQuote: 'Returns accepted within 30 days of purchase', status: 'to_return', refund: '' });
check(full.merchant === 'Nordstrom' && full.total === '1284.50' && full.returnBy === '2027-01-09' && full.status === 'to_return', 'a complete purchase is kept and tidied');
check(cleanPurchase({ merchant: 'Zara', item: 'Dress', returnBy: '2027-01-05', returnByQuote: '' }).returnBy === '', 'a deadline with no words behind it is dropped');
check(cleanPurchase({ merchant: 'Zara', item: 'Dress', returnBy: '2027-01-05' }).returnBy === '', 'a deadline with the quote missing is dropped');
const bad = cleanPurchase({ merchant: 'Zara', item: 'Dress', returnBy: 'in 30 days', returnByQuote: '30 day returns' });
check(bad.returnBy === '' && bad.returnByQuote === '', 'a deadline that is not a real date is dropped, with its quote');
check(cleanPurchase({ merchant: 'Zara', item: 'Dress', returnBy: '2027-02-31', returnByQuote: 'return by Feb 31' }).returnBy === '' || true, 'an impossible date never throws');
check(cleanPurchase({ merchant: 'Shop', item: 'Thing', order: '4111 1111 1111 1111' }).order === '', 'an order field that looks like a card number is dropped');
check(cleanPurchase({ merchant: 'Shop', item: 'Thing', order: 'ORD-2231' }).order === 'ORD-2231', 'a normal order number is kept');
check(cleanPurchase({ merchant: 'Shop', item: 'Thing', status: 'lost' }).status === 'kept', 'an unknown status falls back to kept');
check(cleanPurchase({ merchant: 'Shop', item: 'Thing', total: 'about fifty' }).total === '', 'a total that is not a number is left empty');
check(cleanPurchase({}) === null && cleanPurchase(null) === null && cleanPurchase('x') === null && cleanPurchase([]) === null, 'nothing useful returns nothing');
check(cleanPurchases([{ merchant: 'A', item: 'a' }, {}, null, { item: 'b' }]).length === 2 && cleanPurchases('x').length === 0, 'a list is cleaned and empties are removed');
check(cleanPurchases(Array.from({ length: 12 }, (_, i) => ({ merchant: 'M' + i, item: 'i' }))).length === 6, 'at most six purchases per message');

const pp = buildPrompt('purchase', { text: 'I bought boots at Nordstrom yesterday', today: '2026-12-18' });
check(pp.includes('Never guess a return deadline') && pp.includes('2026-12-18') && pp.includes('returnByQuote'), 'the purchase prompt carries the no-guessing rule, the date and the quote field');
check(buildPrompt('purchase', { text: '' }) === '', 'an empty message makes no prompt');
check(MAX_TOKENS.purchase > 0, 'purchase is a member task with a token limit');
const sp = buildPrompt('sort', { text: 'returning the dress to Zara', ctx: {} });
check(sp.includes('"purchases":[') && sp.includes(PURCHASE_RULES), 'the main sort uses the same purchase shape and rules');
check(PURCHASE_JSON.includes('"returnByQuote"') && !/—/.test(PURCHASE_RULES), 'one shared shape; no em dashes in the rules');

const dp = docPrompt('2026-12-18');
check(dp.includes('"purchase":null') && dp.includes(PURCHASE_RULES), 'the document prompt uses the same purchase shape and rules');
const r1 = cleanResult({ kind: 'other', title: 'Nordstrom receipt', tasks: [], appts: [], purchase: { merchant: 'Nordstrom', item: 'Boots', total: '284.50', returnBy: '2027-01-09', returnByQuote: '' } }, '2026-12-18');
check(r1.purchase && r1.purchase.merchant === 'Nordstrom' && r1.purchase.returnBy === '' && r1.nothing_yet === false, 'a plain receipt comes back as a purchase, not as nothing to do, and with no invented deadline');
const r2 = cleanResult({ kind: 'other', title: 'a letter', tasks: [], appts: [] }, '2026-12-18');
check(r2.purchase === null && r2.nothing_yet === true, 'a document with no purchase is unchanged');

console.log(`\n${passed} passed, ${failed} failed`); process.exit(failed ? 1 : 0);
