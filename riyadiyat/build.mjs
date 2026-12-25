// يبني public/index.html من template.html وبيانات الفصول. الاستعمال: node build.mjs [ملف الإخراج]
// يحسب أجوبة العمليات من تعابيرها، فلا يُكتب جواب عملية باليد في ملفات البيانات.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import ch1 from './data/chapter1.mjs';
const here = dirname(fileURLToPath(import.meta.url));
const out = process.argv[2] ?? join(here, 'public', 'index.html');
const errors = [];
const fail = list => { console.error('فشل البناء:\n- ' + list.join('\n- ')); process.exit(1); };
const site = JSON.parse(readFileSync(join(here, 'site.json'), 'utf8'));

// فهرس الكتاب (ص 4–5): عنوان كل فصل وعدد دروسه وصفحاته
const TOC = [['الأعداد الصحيحة', 7, 'num', '6–31'], ['العبارات الجبرية والمعادلات', 6, 'alg', '32–53'], ['العمليات على الكسور الاعتيادية والأعداد الكسرية', 5, 'frac', '54–71'], ['العمليات على الكسور العشرية', 7, 'dec', '72–97'], ['النسبة والتناسب', 6, 'ratio', '98–119'], ['الإحصاء', 4, 'stat', '120–135'], ['المستقيمات المتوازية والدائرة', 6, 'ang', '136–158'], ['الأشكال الهندسية', 5, 'shape', '159–177'], ['القياس', 6, 'meas', '178–199']];

const evalExpr = e => {
  const js = e.replace(/×/g, '*').replace(/÷/g, '/');
  if (!/^[\d\s+\-*/()]+$/.test(js)) { errors.push(`تعبير غير صالح: ${e}`); return 0; }
  const v = Function('"use strict";return (' + js + ')')();
  if (!Number.isInteger(v)) errors.push(`ناتج غير صحيح (كسري) للتعبير: ${e}`);
  return v;
};
function prep(x, where, range) {
  if (!(x.p >= range[0] && x.p <= range[1])) errors.push(`${where}: صفحة ${x.p} خارج نطاق ${range.join('–')}`);
  if (x.t === 'calc') x.a = evalExpr(x.e);
  else if (x.t === 'divr') { if (x.b === 0) errors.push(`${where}: قسمة على صفر`); x.qv = Math.trunc(x.a / x.b); x.rv = x.a % x.b; if (x.qv * x.b + x.rv !== x.a) errors.push(`${where}: باقٍ غير متسق`); }
  else if (x.t === 'cmp') x.ans = x.a > x.b ? '>' : x.a < x.b ? '<' : '=';
  else if (x.t === 'order') { x.ans = [...x.nums].sort((m, n) => x.dir === 'asc' ? m - n : n - m); if (new Set(x.nums).size !== x.nums.length) errors.push(`${where}: أعداد مكررة في الترتيب`); }
  else if (x.t === 'line') { if (x.nums.some(n => Math.abs(n) > 10)) errors.push(`${where}: عدد خارج مستقيم الأعداد`); }
  else if (x.t === 'mcq') { if (!x.opts.includes(x.a)) errors.push(`${where}: الجواب ليس ضمن الخيارات`); }
  else if (x.t === 'int') { if (!Number.isInteger(x.a)) errors.push(`${where}: جواب غير صحيح`); }
  else if (x.t === 'open') { if (!x.q || !x.a) errors.push(`${where}: سؤال مفتوح ناقص`); }
  else errors.push(`${where}: نوع غير معروف ${x.t}`);
  return x;
}
const chapters = TOC.map(([title, n, icon, pages], i) => ({ id: i + 1, title, n, icon, pages }));
for (const ch of [ch1]) {
  const range = ch.pages.split('–').map(Number), slot = chapters[ch.id - 1], ids = new Set();
  if (ch.lessons.length !== slot.n) errors.push(`الفصل ${ch.id}: عدد الدروس ${ch.lessons.length} لا يطابق الفهرس (${slot.n})`);
  ch.lessons.forEach((l, li) => {
    if (l.n !== li + 1 || !l.title || !l.rule || !l.examples?.length) errors.push(`الفصل ${ch.id} الدرس ${li + 1}: بيانات ناقصة`);
    for (const st of ['check', 'solve', 'think']) l[st].forEach((x, j) => { x.id = `${ch.id}.${l.n}.${st[0]}.${j + 1}`; ids.add(x.id); prep(x, x.id, range); });
    l.examples.forEach(ex => { if (!(ex.p >= range[0] && ex.p <= range[1]) || !ex.steps.length) errors.push(`الفصل ${ch.id} الدرس ${l.n}: مثال ناقص`); });
  });
  ch.review.forEach((x, j) => { x.id = `${ch.id}.r.${j + 1}`; prep(x, x.id, range); });
  ch.test.forEach((x, j) => { x.id = `${ch.id}.t.${j + 1}`; prep(x, x.id, range); });
  Object.assign(slot, { lessons: ch.lessons, review: ch.review, test: ch.test });
}
let html = readFileSync(join(here, 'template.html'), 'utf8');
for (const must of ['/*__DATA__*/[]', '/*__FONT__*/', '/*__SITE__*/{}', 'name="students"']) if (!html.includes(must)) errors.push(`template.html ينقصه: ${must}`);
if (errors.length) fail(errors);
const font = readFileSync(join(here, '..', 'fonts', 'baloo-bhaijaan-2-arabic-wght-normal.woff2')).toString('base64');
html = html.replace('/*__FONT__*/', font).replace('/*__DATA__*/[]', JSON.stringify(chapters).replace(/</g, '\\u003c')).replace('/*__SITE__*/{}', JSON.stringify(site));
mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, html);
const count = l => l.check.length + l.solve.length + l.think.length;
console.log(`تم البناء: ${out}\nالفصول الجاهزة 1 من 9 | دروس الفصل الأول ${ch1.lessons.length} | تمارين الدروس ${ch1.lessons.reduce((s, l) => s + count(l), 0)} | المراجعة ${ch1.review.length} | الاختبار ${ch1.test.length} | الحجم ${(Buffer.byteLength(html) / 1024).toFixed(1)}KB`);
