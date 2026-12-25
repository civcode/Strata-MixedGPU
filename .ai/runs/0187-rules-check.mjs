// Report 0187: pi's own booking audit (a copy of its web project) on the given data, fed as its store.js would be.   node 0187-rules-check.mjs [COPY]
import { readFileSync } from 'node:fs';
const root = new URL((process.argv[2] ?? 'out/handoff-0187/look/web') + '/', 'file://' + process.cwd() + '/');
const rd = f => JSON.parse(readFileSync(new URL('data/' + f, root), 'utf8'));
const { auditBookings } = await import(new URL('js/audit.js', root));
const index = l => Object.fromEntries(l.map(x => [x.id, x]));
const state = { categories: index(rd('categories.json')), items: index(rd('items.json')), members: index(rd('members.json')),
  bookings: rd('bookings.json'), settings: { today: '2028-05-16', closedDays: ['2028-05-25', '2028-06-15'] } };
const by = {};
for (const x of auditBookings(state)) (by[x.bookingId] ??= []).push(x.code.replace('rule.', ''));
const key = ['B091','B092','B093','B094','B095','B096','B097','B098','B099','B102'];
console.log('found', key.filter(k => by[k]).length, 'of', key.length, 'missed', key.filter(k => !by[k]).join(' ') || '-');
for (const k of key) console.log(k, (by[k] || []).join(' '));
const extra = Object.keys(by).filter(k => !key.includes(k));
console.log('others flagged', extra.length); for (const k of extra) console.log(k, by[k].join(' '));
