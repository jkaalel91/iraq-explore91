// يبني صفحة البوابة (اختيار المادة) من template.html و subjects.json. الاستعمال: node portal/build.mjs [ملف الإخراج]
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const here = dirname(fileURLToPath(import.meta.url));
const out = process.argv[2] ?? join(here, '..', 'public', 'index.html');
const fail = list => { console.error('فشل بناء البوابة:\n- ' + list.join('\n- ')); process.exit(1); };
let site;
try { site = JSON.parse(readFileSync(join(here, 'subjects.json'), 'utf8')); } catch (e) { fail([`subjects.json: ${e.message}`]); }
const errors = [];
const ICONS = ['map', 'plus', 'flask', 'book', 'ab', 'moon'];
for (const k of ['name', 'tagline', 'host', 'signature']) if (typeof site[k] !== 'string' || !site[k]) errors.push(`الحقل ${k} مفقود`);
if (!Array.isArray(site.subjects) || !site.subjects.length) errors.push('قائمة المواد فارغة');
const ids = new Set();
for (const s of site.subjects ?? []) {
  if (!/^[a-z]+$/.test(s.id ?? '') || ids.has(s.id)) errors.push(`معرّف مادة غير صالح أو مكرر: ${s.id}`);
  ids.add(s.id);
  for (const k of ['title', 'desc', 'status']) if (typeof s[k] !== 'string' || !s[k]) errors.push(`${s.id}: الحقل ${k} مفقود`);
  if (!ICONS.includes(s.icon)) errors.push(`${s.id}: أيقونة غير معروفة ${s.icon}`);
  // المادة الجاهزة يجب أن يكون لها مجلد فيه قالب وبناء
  if (s.ready && !existsSync(join(here, '..', s.id, 'build.mjs'))) errors.push(`${s.id}: مادة جاهزة بلا مجلد ${s.id}/build.mjs`);
}
if (errors.length) fail(errors);
let html = readFileSync(join(here, 'template.html'), 'utf8');
const font = readFileSync(join(here, '..', 'fonts', 'baloo-bhaijaan-2-arabic-wght-normal.woff2')).toString('base64');
for (const [mark, value] of [['/*__FONT__*/', font], ['/*__SITE__*/{}', JSON.stringify(site).replace(/</g, '\\u003c')]]) {
  if (!html.includes(mark)) fail([`علامة مفقودة من القالب: ${mark}`]);
  html = html.replace(mark, () => value);
}
html = html.replaceAll('__NAME__', site.name).replaceAll('__TAGLINE__', site.tagline);
for (const must of ['/api/visits', 'name="students"']) if (!html.includes(must)) fail([`عنصر ثابت مفقود من القالب: ${must}`]);
mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, html);
console.log(`تم بناء البوابة: ${out}\nالمواد ${site.subjects.length} | الجاهزة ${site.subjects.filter(s => s.ready).length} | الحجم ${(Buffer.byteLength(html) / 1024).toFixed(1)}KB`);
