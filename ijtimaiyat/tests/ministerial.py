import asyncio
from playwright.async_api import async_playwright
R=[]
def ok(n,c,x=''): R.append(('PASS' if c else 'FAIL',n,str(x)))
G="document.getElementById"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for (w,h) in [(360,640),(390,844)]:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,has_touch=True,is_mobile=True)
      pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto('http://localhost:8765/ijtimaiyat/index.html'); await pg.fill('#alias','نجم'); await pg.click('#join')
      counts=await pg.evaluate("P.map(p=>[p.name,MIN.filter(x=>x.topic===p.name).length])")
      ok(f'{w}: every province has ministerial items',all(c>0 for _,c in counts),counts)
      await pg.evaluate("visit(7)")
      ok(f'{w}: province button shows count',await pg.evaluate("document.querySelector('#info .min-btn').textContent==='أسئلة وزارية عن بغداد · '+num(MINU.filter(x=>x.topic==='بغداد').length)"))
      await pg.click('#info .min-btn')
      ok(f'{w}: list shows every unique Baghdad item once',await pg.evaluate("document.querySelectorAll('.mq').length===MINU.filter(x=>x.topic==='بغداد').length && new Set(minList.map(x=>x.type+plain(x.text))).size===minList.length && minList.length<MIN.filter(x=>x.topic==='بغداد').length"))
      ok(f'{w}: repeated item shows its repeat count first',await pg.evaluate("minList[0].seen.length>1 && document.querySelector('.mq .chip.y').textContent.startsWith('تكرر '+num(minList[0].seen.length))"))
      ok(f'{w}: no horizontal overflow',await pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
      # صح/خطأ: إجابة خاطئة ثم صحيحة
      await pg.click('.filters button[data-t="صح/خطأ"]')
      n=await pg.evaluate("minList.length"); res=[]
      for j in range(n):
        ans=await pg.evaluate(f"minList[{j}].answer"); pick='صح' if (ans.startswith('صح'))==(j%2==0) else 'خطأ'
        await pg.click(f'.mq[data-j="{j}"] button:text-is("{pick}")')
        cls=await pg.evaluate(f"document.querySelector('.mq[data-j=\"{j}\"] .ans').className"); res.append((ans.startswith(pick), 'no' not in cls))
      ok(f'{w}: true/false graded correctly',all(a==b_ for a,b_ in res) and len(res)>=2,res)
      # اختيار
      await pg.click('.filters button[data-t="اختيار"]')
      opts=await pg.evaluate("[...document.querySelectorAll('.mq[data-j=\"0\"] button')].map(b=>b.textContent)"); ans=await pg.evaluate("minList[0].answer")
      ok(f'{w}: choice options parsed',len(opts)==3 and ans in opts,opts)
      await pg.click(f'.mq[data-j="0"] button:text-is("{ans}")')
      ok(f'{w}: choice correct accepted',await pg.evaluate("document.querySelector('.mq[data-j=\"0\"] .ans').textContent.startsWith('أحسنت')"))
      # فراغ: في موضوع صلاح الدين (بيجي) بكتابة مختلفة التشكيل
      await pg.select_option('#mintopic','صلاح الدين'); await pg.click('.filters button[data-t="فراغ"]')
      texts=await pg.evaluate("minList.map(x=>x.answer)")
      j=texts.index('بيجي'); await pg.fill(f'.mq[data-j="{j}"] input',' بَيجى '); await pg.click(f'.mq[data-j="{j}"] button')
      ok(f'{w}: blank accepts lenient spelling',await pg.evaluate(f"document.querySelector('.mq[data-j=\"{j}\"] .ans').textContent.startsWith('أحسنت')"))
      j2=texts.index('صلاح الدين'); await pg.fill(f'.mq[data-j="{j2}"] input','ديالى'); await pg.click(f'.mq[data-j="{j2}"] button')
      ok(f'{w}: blank wrong shows answer',await pg.evaluate(f"document.querySelector('.mq[data-j=\"{j2}\"] .ans').textContent.startsWith('الجواب الصحيح: صلاح الدين')"))
      # تعريف: كشف الجواب + الصفحة
      await pg.click('.filters button[data-t="تعريف"]'); await pg.click('.mq[data-j="0"] button')
      ok(f'{w}: reveal shows answer and page',await pg.evaluate("/ص /.test(document.querySelector('.mq[data-j=\"0\"] .ans small').textContent)"))
      if w==360: await pg.evaluate("scrollTo(0,0)"); await pg.screenshot(path='/home/claude/work/shot_min_list.png')
      await pg.click('#task > button.on'); ok(f'{w}: back to provinces',await pg.evaluate("!geo.hidden"))
      # مجتمعنا
      await pg.click('.tabs button >> nth=1'); ok(f'{w}: society button on first question',await pg.evaluate("document.querySelector('#task .min-btn').textContent==='أسئلة وزارية عن مجتمعنا · '+num(minCount(SOCT))"))
      await pg.click('#task .min-btn'); ok(f'{w}: society list complete',await pg.evaluate("document.querySelectorAll('.mq').length===minCount(SOCT) && minCount(SOCT)>21"))
      await pg.click('#task > button.on'); ok(f'{w}: back to society quiz',await pg.evaluate("tabId===1 && !task.hidden"))
      # الزر العام
      await pg.click('#allmin'); tot=await pg.evaluate("[...document.querySelectorAll('#mintopic option')].length")
      ok(f'{w}: all-ministerial lists every topic',tot==21,tot)
      await pg.click('.tabs button >> nth=0'); await pg.evaluate("visit(7)"); await pg.evaluate("scrollTo(0,0)")
      if w==360: await pg.screenshot(path='/home/claude/work/shot_min_province.png',full_page=True)
      ok(f'{w}: no JS errors',not errs,errs)
      await ctx.close()
    await b.close()
asyncio.run(main())
for r in R: print(*r)
print(sum(r[0]=='FAIL' for r in R),'failures of',len(R))
