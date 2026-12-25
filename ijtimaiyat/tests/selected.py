# اختبار «امتحان محافظات أختارها». يحتاج خادماً محلياً على المنفذ 8765 من داخل public.
import asyncio, os, sys
from playwright.async_api import async_playwright
SHOTS=os.environ.get('SHOTS',''); R=[]
def ok(n,c,x=''): R.append((bool(c),n)); print(('PASS ' if c else 'FAIL ')+n+('' if c else ' '+str(x)[:200]))
NOX="document.documentElement.scrollWidth<=innerWidth"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for (w,h) in [(360,640),(390,844)]:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,has_touch=True,is_mobile=True)
      pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
      async def shot(n):
        if SHOTS and w==360: await pg.screenshot(path=f'{SHOTS}/{n}.png',full_page=True)
      await pg.goto('http://localhost:8765/ijtimaiyat/index.html'); await pg.fill('#alias','نجم'); await pg.click('#join')
      await pg.click('.tabs button:nth-child(4)'); await pg.click('.hub button:nth-child(8)')
      ok(f'{w}: 18 provinces offered, none chosen',await pg.evaluate("document.querySelectorAll('.provsel button').length===18&&!document.querySelector('.provsel [aria-pressed=true]')"))
      ok(f'{w}: start disabled until a province is chosen',await pg.evaluate("pvgo.disabled&&!document.getElementById('pvmin')"))
      ok(f'{w}: chips at least 44px, no overflow',await pg.evaluate("[...document.querySelectorAll('.provsel button')].every(e=>e.getBoundingClientRect().height>=44&&e.scrollWidth<=e.clientWidth+1)&&"+NOX))
      for name in ['بغداد','بابل','كربلاء المقدسة']: await pg.click(f'.provsel button:text-is("{name}")')
      ok(f'{w}: three chosen',await pg.evaluate("document.querySelectorAll('.provsel [aria-pressed=true]').length===3&&pvgo.textContent.includes('١٠')"))
      await shot('s1-select')
      await pg.click('.provsel button:text-is("بابل")'); await pg.click('.provsel button:text-is("بابل")')
      ok(f'{w}: toggle off and on',await pg.evaluate("pv.sel.size===3"))
      await pg.click('#pvgo')
      ok(f'{w}: 10 questions, only from chosen provinces',await pg.evaluate("round.length===10&&round.every(x=>['بغداد','بابل','كربلاء المقدسة'].includes(x.province))&&new Set(round.map(x=>x.id)).size===10"))
      ok(f'{w}: spread evenly (3 or 4 each)',await pg.evaluate("['بغداد','بابل','كربلاء المقدسة'].every(n=>{const c=round.filter(x=>x.province===n).length;return c===3||c===4})"))
      ok(f'{w}: title names the exam',await pg.evaluate("document.querySelector('#task > b').textContent.startsWith('امتحان ٣ محافظات · ١ من ١٠')")); await shot('s2-question')
      for q in range(10):
        await pg.click('[data-opt="1"]' if q%3 else '[data-opt="0"]'); await pg.click('#why button')
      ok(f'{w}: result 60 of 100 with review pages',await pg.evaluate("document.querySelector('#task h2').textContent.includes('٦٠')&&errors.length===4")); await shot('s3-result')
      await pg.click('#task button.on')
      ok(f'{w}: new round keeps the same provinces',await pg.evaluate("round.length===10&&round.every(x=>pv.sel.has(x.province))&&pos===0"))
      for q in range(10): await pg.click('[data-opt="1"]'); await pg.click('#why button')
      await pg.click('#task button:text-is("غيّر المحافظات")')
      ok(f'{w}: back to selection, choice kept',await pg.evaluate("document.querySelectorAll('.provsel [aria-pressed=true]').length===3"))
      await pg.click('.sizes button:nth-child(3)'); await pg.click('#pvgo')
      ok(f'{w}: «الكل» gives every question of the 3 provinces',await pg.evaluate("round.length===GEO.filter(x=>pv.sel.has(x.province)).length&&round.length>=18&&round.every(x=>pv.sel.has(x.province))"))
      await pg.evaluate("provExam()"); await pg.click('#pvmin')
      ok(f'{w}: ministerial list limited to chosen provinces',await pg.evaluate("minList.length>0&&minList.every(x=>['بغداد','بابل','كربلاء المقدسة'].includes(x.topic))&&document.querySelectorAll('.mq').length===minList.length"))
      ok(f'{w}: type filter keeps the province set',await pg.evaluate("(()=>{document.querySelectorAll('.filters button')[1].click();return minList.length>0&&minList.every(x=>pv.sel.has(x.topic))&&new Set(minList.map(x=>x.type)).size===1})()")); await shot('s4-ministerial')
      await pg.click('#task button:has-text("ارجع إلى اختيار المحافظات")')
      await pg.click('#task button:text-is("امسح الاختيار")'); ok(f'{w}: clear',await pg.evaluate("pv.sel.size===0&&pvgo.disabled"))
      await pg.click('#task button:text-is("اختر الكل")'); await pg.click('.sizes button:nth-child(2)'); await pg.click('#pvgo')
      ok(f'{w}: all provinces, 20 questions, at most 2 each',await pg.evaluate("round.length===20&&P.every(p=>round.filter(x=>x.province===p.name).length<=2)&&document.querySelector('#task > b').textContent.startsWith('امتحان كل المحافظات')"))
      await pg.click('.tabs button:nth-child(3)'); await pg.wait_for_timeout(100)
      ok(f'{w}: comprehensive test unchanged and links to the picker',await pg.evaluate("round.length===10&&document.querySelector('#task > b').textContent.startsWith('اختبار الوحدتين')&&!!document.querySelector('#task .min-btn')"))
      await pg.click('#task .min-btn'); ok(f'{w}: shortcut opens the picker',await pg.evaluate("document.querySelectorAll('.provsel button').length===18&&tabId===3"))
      ok(f'{w}: no JS errors',not errs,errs); await ctx.close()
    await b.close()
asyncio.run(main()); bad=[n for c,n in R if not c]; print(f'{len(R)-len(bad)} passed, {len(bad)} failed'); sys.exit(1 if bad else 0)
