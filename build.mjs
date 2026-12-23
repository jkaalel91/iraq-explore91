// يبني index.html من template.html وملفات البيانات، ويوقف البناء عند أي خلل في المحتوى.
// الاستعمال: node build.mjs [مسار الإخراج] [--reviewed-only]
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const reviewedOnly = args.includes('--reviewed-only');
const out = args.find(a => !a.startsWith('--')) || join(here, 'index.html');
const load = f => { try { return JSON.parse(readFileSync(join(here, f), 'utf8')); } catch (e) { fail([`${f}: ${e.message}`]); } };
function fail(list) { console.error('فشل البناء:\n- ' + list.join('\n- ')); process.exit(1); }

const provinces = load('provinces.json');
const bankFile = load('questions.json');
const situations = load('situations.json');
const ministerial = load('ministerial.json');
let bank = bankFile.questions ?? bankFile;
const errors = [];
const norm = s => String(s).replace(/[\u064B-\u0652\u0640]/g, '').replace(/[أإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
const range = p => String(p).split('–').map(Number);

// المحافظات
if (provinces.length !== 18) errors.push(`عدد المحافظات ${provinces.length} والمطلوب 18`);
const ranges = { 'مجتمعنا العراقي': [99, 113] };
for (const p of provinces) {
  const [lo, hi] = range(p.pages);
  if (!(lo <= hi)) errors.push(`${p.name}: نطاق صفحات غير صالح «${p.pages}»`);
  ranges[p.name] = [lo, hi];
  if (!p.intro || !p.find || !p.riddle) errors.push(`${p.name}: حقل ناقص (intro/find/riddle)`);
  if (p.points?.length !== 4 || p.points.some(x => !x.title || !x.text)) errors.push(`${p.name}: يجب أن تكون النقاط أربعاً كاملة`);
  if (!(Number.isInteger(p.art) && p.art >= 0 && p.art <= 7)) errors.push(`${p.name}: رقم الرسم خارج 0–7`);
  if (p.riddle.includes(p.name)) errors.push(`${p.name}: اللغز يذكر اسم المحافظة`);
  for (const s of p.lesson?.steps ?? []) {
    if (s.type === 'choice' && s.options.filter(o => o.ok).length !== 1) errors.push(`${p.name}: خطوة «${s.label}» تحتاج إجابة صحيحة واحدة`);
    if (s.type === 'choice' && s.options.some(o => !o.fb)) errors.push(`${p.name}: خطوة «${s.label}» فيها خيار بلا ردّ`);
    if (s.page < lo || s.page > hi) errors.push(`${p.name}: صفحة الخطوة «${s.label}» خارج نطاق الدرس`);
  }
}

// الأسئلة والمواقف
const ids = new Set(), stems = new Map();
function check(item, where, lo, hi) {
  for (const f of ['id', 'stem', 'answer', 'why', 'page']) if (!item[f]) errors.push(`${where}: الحقل ${f} ناقص`);
  if (ids.has(item.id)) errors.push(`${where}: معرّف مكرر`);
  ids.add(item.id);
  if (!Array.isArray(item.distractors) || item.distractors.length !== 2) errors.push(`${where}: المطلوب مشتتان`);
  else if (new Set([item.answer, ...item.distractors].map(norm)).size !== 3) errors.push(`${where}: الإجابة مكررة ضمن الخيارات`);
  if (item.page < lo || item.page > hi) errors.push(`${where}: الصفحة ${item.page} خارج النطاق ${lo}–${hi}`);
  const key = norm(item.stem);
  if (stems.has(key)) errors.push(`${where}: نص السؤال مكرر مع ${stems.get(key)}`);
  stems.set(key, item.id);
}
const facts = new Map();
for (const b of bank) {
  const r = ranges[b.province];
  if (!r) { errors.push(`${b.id}: محافظة غير معروفة «${b.province}»`); continue; }
  check(b, b.id, r[0], r[1]);
  const fact = b.province + '|' + norm(b.answer);
  if (facts.has(fact)) errors.push(`${b.id}: يختبر المعلومة نفسها التي يختبرها ${facts.get(fact)}`);
  facts.set(fact, b.id);
}
for (const s of situations) { check(s, s.id, 99, 113); if (!s.icon) errors.push(`${s.id}: الرمز ناقص`); }
// الأسئلة الوزارية
const minTypes = ['تعريف', 'فراغ', 'صح/خطأ', 'اختيار', 'علل / اذكر السبب', 'مقالي (تكلم/اذكر/عدد)', 'انسب', 'رسم خريطة'];
const minTopics = new Set([...provinces.map(p => p.name), 'مجتمعنا العراقي', 'وطننا العراق (المدخل)', 'خريطة العراق']);
ministerial.forEach((m, n) => {
  const where = `ministerial.json[${n}] (${m.year} ${m.round} ${m.question})`;
  for (const f of ['year', 'round', 'type', 'topic', 'text', 'answer', 'page', 'answer_source']) if (!m[f]) errors.push(`${where}: الحقل ${f} ناقص`);
  if (!minTopics.has(m.topic)) errors.push(`${where}: موضوع غير معروف «${m.topic}»`);
  if (!minTypes.includes(m.type)) errors.push(`${where}: نوع غير معروف «${m.type}»`);
  if (m.type === 'صح/خطأ' && !/^(صح|خطأ)/.test(m.answer)) errors.push(`${where}: جواب صح/خطأ يجب أن يبدأ بـ«صح» أو «خطأ»`);
  if (m.type === 'اختيار') {
    const g = String(m.text).match(/\(([^()]*،[^()]*)\)[^()]*$/);
    const opts = g ? g[1].split('،').map(o => norm(o)) : [];
    if (opts.length < 2 || !opts.includes(norm(m.answer))) errors.push(`${where}: الجواب ليس ضمن الخيارات بين القوسين`);
  }
});
if (errors.length) fail(errors);

const drafts = bank.filter(b => b.status !== 'reviewed').length;
if (reviewedOnly) bank = bank.filter(b => b.status === 'reviewed');
const geo = bank.filter(b => b.unit === 'provinces');
if (new Set(geo.map(b => b.province)).size < 7) fail(['الاختبار الشامل يحتاج أسئلة من 7 محافظات على الأقل' + (reviewedOnly ? ' بحالة reviewed' : '')]);

// الحقن: يمنع </script> داخل البيانات
const js = v => JSON.stringify(v).replace(/</g, '\\u003c');
const slim = bank.map(({ status, reviewer, skill, ...keep }) => keep);
const minSlim = ministerial.map(({ year, round, type, topic, text, answer, page }) => ({ year: Number(year), round, type, topic, text, answer, page }));
let html = readFileSync(join(here, 'template.html'), 'utf8');
for (const [mark, value] of [['/*__PROVINCES__*/[]', provinces], ['/*__QUESTIONS__*/[]', slim], ['/*__SITUATIONS__*/[]', situations], ['/*__MINISTERIAL__*/[]', minSlim]]) {
  if (!html.includes(mark)) fail([`العلامة ${mark} غير موجودة في template.html`]);
  html = html.replace(mark, () => js(value));
}
for (const must of ['/api/visits', 'name="students"', 'إعداد الطالب أحمد جعفر خليل - مدرسة نور الرحمة - كربلاء المقدسة']) {
  if (!html.includes(must)) fail([`عنصر ثابت مفقود من القالب: ${must}`]);
}
writeFileSync(out, html);
console.log(`تم البناء: ${out}\nالمحافظات ${provinces.length} | أسئلة البنك ${bank.length} (مسودة: ${drafts}) | المواقف ${situations.length} | الوزارية ${ministerial.length} | الحجم ${(Buffer.byteLength(html) / 1024).toFixed(1)}KB`);
