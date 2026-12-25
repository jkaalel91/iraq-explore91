# اختبار البوابة والتنقل بين المواد. يحتاج خادماً محلياً على public/ :  cd public && python3 -m http.server 8765
import asyncio, os, sys
from playwright.async_api import async_playwright
B='http://localhost:8765/'; SHOTS=os.environ.get('SHOTS'); SIG='إعداد الطالب أحمد جعفر خليل - مدرسة نور الرحمة - كربلاء المقدسة'
res=[]
def ok(n,c): res.append((n,bool(c))); print(('PASS ' if c else 'FAIL ')+n)
NOX="document.documentElement.scrollWidth<=innerWidth"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for w,h in [(360,640),(390,844)]:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
      pg=await ctx.new_page(); errs=[]; ext=[]
      pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('request',lambda r:ext.append(r.url) if not r.url.startswith((B,'data:')) else None)
      async def shot(n):
        if SHOTS and w==360: await pg.screenshot(path=f'{SHOTS}/{n}.png')
      await pg.goto(B); await pg.wait_for_timeout(300)
      ok(f'{w}: cover first, grid hidden',await pg.evaluate("!cover.hidden&&app.hidden"))
      ok(f'{w}: site name',await pg.evaluate("document.querySelector('#cover h1').textContent==='وحدة السادس'&&document.title.startsWith('وحدة السادس')"))
      ok(f'{w}: signature',await pg.evaluate(f"sig.textContent==='{SIG}'"))
      ok(f'{w}: students form kept',await pg.evaluate("!!document.forms.students&&document.forms.students.getAttribute('data-netlify')==='true'"))
      await shot('p1-cover')
      for bad in ['a1','ا','أحمد 07701234567']:
        await pg.fill('#alias',bad); await pg.click('#join')
      ok(f'{w}: bad names rejected',await pg.evaluate("!cover.hidden&&notice.textContent.length>0"))
      await pg.fill('#alias','نجم'); await pg.check('#keep'); await pg.click('#join')
      ok(f'{w}: grid shown with greeting',await pg.evaluate("cover.hidden&&!app.hidden&&document.getElementById('who').textContent==='أهلاً، نجم!'"))
      ok(f'{w}: six subjects, two open',await pg.evaluate("document.querySelectorAll('#grid li').length===6&&document.querySelectorAll('#grid a.c').length===2&&document.querySelectorAll('#grid div.c[aria-disabled]').length===4"))
      ok(f'{w}: portal no horizontal scroll',await pg.evaluate(NOX))
      ok(f'{w}: cards at least 44px',await pg.evaluate("[...document.querySelectorAll('#grid .c,#switch')].every(e=>e.getBoundingClientRect().height>=44)"))
      await shot('p2-grid')
      await pg.click('#grid a[href="ijtimaiyat/"]'); await pg.wait_for_timeout(500)
      ok(f'{w}: social opens without asking name',await pg.evaluate("location.pathname==='/ijtimaiyat/'&&cover.hidden&&!app.hidden&&document.getElementById('who').textContent.includes('نجم')"))
      ok(f'{w}: social header: subjects shown, switch hidden',await pg.evaluate("subjects.offsetWidth>0&&document.getElementById('switch').offsetWidth===0"))
      ok(f'{w}: social no horizontal scroll',await pg.evaluate(NOX)); await shot('p3-social')
      await pg.click('#subjects'); await pg.wait_for_timeout(400)
      ok(f'{w}: back to grid, still signed in',await pg.evaluate("location.pathname==='/'&&cover.hidden&&document.getElementById('who').textContent==='أهلاً، نجم!'"))
      await pg.click('#grid a[href="riyadiyat/"]'); await pg.wait_for_timeout(500)
      ok(f'{w}: maths opens without asking name',await pg.evaluate("location.pathname==='/riyadiyat/'&&cover.hidden&&!app.hidden&&document.getElementById('who').textContent.includes('نجم')"))
      ok(f'{w}: maths header ok',await pg.evaluate("subjects.offsetWidth>0&&document.getElementById('switch').offsetWidth===0&&"+NOX)); await shot('p4-maths')
      ok(f'{w}: progress kept per subject',await pg.evaluate("!!JSON.parse(localStorage.iraqProfiles)['نجم']&&!!JSON.parse(localStorage.mathProfiles)['نجم']"))
      await pg.click('#subjects'); await pg.wait_for_timeout(400); await pg.click('#switch')
      ok(f'{w}: switch student shows cover with saved name',await pg.evaluate("!cover.hidden&&[...document.querySelectorAll('#savedList button')].map(e=>e.textContent).join()==='نجم'"))
      await pg.goto(B+'ijtimaiyat/'); await pg.wait_for_timeout(400)
      ok(f'{w}: direct subject link after sign-out asks name',await pg.evaluate("!cover.hidden&&app.hidden"))
      await pg.fill('#alias','سارة'); await pg.click('#join'); await pg.wait_for_timeout(200)
      ok(f'{w}: standalone header fits (both buttons)',await pg.evaluate("subjects.offsetWidth>0&&document.getElementById('switch').offsetWidth>0&&document.querySelector('header').getBoundingClientRect().height<70&&"+NOX)); await shot('p5-standalone')
      await pg.click('#subjects'); await pg.wait_for_timeout(400)
      ok(f'{w}: name typed inside subject carries to portal',await pg.evaluate("cover.hidden&&document.getElementById('who').textContent==='أهلاً، سارة!'"))
      ok(f'{w}: no JS errors',not errs); ok(f'{w}: no requests to other hosts',not ext)
      if errs or ext: print(errs,ext)
      await ctx.close()
    await b.close()
asyncio.run(main())
bad=[n for n,c in res if not c]; print(f'{len(res)-len(bad)} passed, {len(bad)} failed'); sys.exit(1 if bad else 0)
