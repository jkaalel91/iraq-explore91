# اختبار موقع الرياضيات. يحتاج خادماً محلياً على المنفذ 8770 من داخل public. لحفظ لقطات: SHOTS=مجلد
import asyncio, os, sys
from playwright.async_api import async_playwright
SHOTS=os.environ.get('SHOTS',''); R=[]
def ok(n,c,x=''): R.append(('PASS' if c else 'FAIL',n,str(x)[:300]))
# يحل الفقرة الجارية حلاً صحيحاً (أو خاطئاً عمداً) عبر واجهة الصفحة نفسها
SOLVE="""async (wrong)=>{const x=R.list[R.i],typ=v=>{for(const c of String(Math.abs(v)))key(+c);if(v<0)key('s')};
 if(x.t==='int'||x.t==='calc'){typ(wrong?x.a+1:x.a);check()}
 else if(x.t==='divr'){typ(x.qv);R.s.act=1;drawQ();typ(wrong?x.rv+1:x.rv);check()}
 else if(x.t==='cmp'){const c=wrong?(x.ans==='='?'>':'='):x.ans;document.querySelector('[data-c="'+c+'"]').click()}
 else if(x.t==='order'){(wrong?[...x.ans].reverse():x.ans).forEach(v=>ord(v))}
 else if(x.t==='line'){for(const v of x.nums){R.s.sel=v;drawQ();if(wrong){place(v+1);wrong=false}place(v)}}
 else if(x.t==='mcq'){[...document.querySelectorAll('[data-o]')].find(b=>(b.dataset.o===x.a)!==!!wrong).click()}
 else if(x.t==='open'){reveal();selfMark(wrong?0:1);return 'open'}
 return x.t}"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for (w,h) in [(360,640),(390,844)]:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,has_touch=True,is_mobile=True)
      pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto('http://localhost:8765/riyadiyat/index.html'); await pg.wait_for_timeout(300)
      flow=lambda: pg.evaluate("document.documentElement.scrollWidth<=innerWidth")
      if SHOTS and w==360: await pg.screenshot(path=f'{SHOTS}/01-cover.png')
      await pg.fill('#alias','a1'); await pg.click('#join'); ok(f'{w}: name with digits refused',await pg.evaluate("!cover.hidden && notice.textContent.length>5"))
      await pg.fill('#alias','نجم'); await pg.check('#keep'); await pg.click('#join')
      ok(f'{w}: enters app',await pg.evaluate("cover.hidden && !app.hidden && who.textContent.includes('نجم')"))
      ok(f'{w}: 9 chapters, only chapter 1 open',await pg.evaluate("document.querySelectorAll('.hub button').length===9 && document.querySelectorAll('.hub button:not([disabled])').length===1"))
      ok(f'{w}: tabs in one row, labels fit',await pg.evaluate("new Set([...document.querySelectorAll('.tabs button')].map(b=>b.offsetTop)).size===1 && [...document.querySelectorAll('.tabs button')].every(b=>b.scrollWidth<=b.clientWidth+1)"))
      ok(f'{w}: home no overflow',await flow())
      if SHOTS and w==360: await pg.screenshot(path=f'{SHOTS}/02-home.png')
      await pg.click('.hub button:not([disabled])'); ok(f'{w}: chapter lists 7 lessons',await pg.evaluate("document.querySelectorAll('.lessons button').length===7"))
      if SHOTS and w==360: await pg.screenshot(path=f'{SHOTS}/03-chapter.png')
      # كل درس: أتعلّم + الرسم التفاعلي + الأمثلة + حل كل الفقرات
      total=0
      for k in range(7):
        await pg.evaluate(f"lesson(0,{k})")
        ok(f'{w} L{k+1}: learn stage has widget, rule and page',await pg.evaluate("!!document.querySelector('#widget').innerHTML && /ص /.test(document.querySelector('#task .box small').textContent)"))
        before=await pg.evaluate("document.querySelector('#widget').textContent")
        await pg.evaluate("[...document.querySelectorAll('#widget .ctrl')].pop().querySelector('button:last-child').click()"); after=await pg.evaluate("document.querySelector('#widget').textContent")
        ok(f'{w} L{k+1}: widget reacts to stepper',before!=after)
        ok(f'{w} L{k+1}: stepper buttons >=44px',await pg.evaluate("Math.min(...[...document.querySelectorAll('#widget .ctrl button')].map(b=>Math.min(b.offsetWidth,b.offsetHeight)))")>=44)
        for _ in range(25): await pg.click('#widget .ctrl button:last-child')
        for _ in range(60): await pg.click('#widget .ctrl button:nth-of-type(1)')
        ok(f'{w} L{k+1}: widget stays in bounds, no overflow',await flow() and not errs,errs)
        if SHOTS and w==360 and k in (0,2,4): await pg.evaluate(f"lesson(0,{k})"); await pg.wait_for_timeout(250); await pg.screenshot(path=f'{SHOTS}/1{k}-learn.png')
        await pg.evaluate(f"lesson(0,{k},'examples')")
        n=await pg.evaluate(f"CH[0].lessons[{k}].examples.reduce((s,e)=>s+e.steps.length-1,0)")
        for _ in range(n): await pg.click('#task .box button')
        ok(f'{w} L{k+1}: all example steps revealed',await pg.evaluate(f"document.querySelectorAll('.steps div').length===CH[0].lessons[{k}].examples.reduce((s,e)=>s+e.steps.length,0)"))
        for st in ['check','solve','think']:
          cnt=await pg.evaluate(f"CH[0].lessons[{k}].{st}.length")
          if not cnt: continue
          await pg.evaluate(f"lesson(0,{k},'{st}')")
          for j in range(cnt):
            if j==0 and st=='check': ok(f'{w} L{k+1}: keypad / option targets >=44px',await pg.evaluate("Math.min(...[...document.querySelectorAll('#q button')].map(b=>b.offsetHeight))")>=44)
            t=await pg.evaluate(SOLVE,False); total+=1
            if t!='open':
              if not await pg.evaluate("R.res[R.i]===true"): ok(f'{w} L{k+1} {st}#{j+1}: correct answer accepted',False,await pg.evaluate("JSON.stringify(R.list[R.i])"))
              await pg.click('#why button.on')
          ok(f'{w} L{k+1} {st}: all {cnt} correct',await pg.evaluate(f"R.ok==={cnt} && R.i==={cnt}"),await pg.evaluate("[R.ok,R.i]"))
          ok(f'{w} L{k+1} {st}: no overflow',await flow())
      ok(f'{w}: solved every lesson item ({total})',total==await pg.evaluate("CH[0].lessons.reduce((s,l)=>s+itemsOf(l).length,0)") and await pg.evaluate("Object.keys(user.done).length")==total)
      await pg.evaluate("tab(0)"); ok(f'{w}: home shows 7 lessons done, saved locally',await pg.evaluate("document.getElementById('score').textContent.includes('٧ من ٥٢')") and await pg.evaluate("Object.keys(JSON.parse(localStorage.mathProfiles)['نجم'].done).length")==total,await pg.evaluate("document.getElementById('score').textContent"))
      # إجابات خاطئة: تُرفض وتظهر الإجابة الصحيحة
      await pg.evaluate("run(CH[0].test,'اختبار','t1',true)"); n=await pg.evaluate("R.list.length"); kinds=set()
      for j in range(n):
        wrong=j%2==0; t=await pg.evaluate(SOLVE,wrong); kinds.add(t)
        if t!='open':
          res=await pg.evaluate("R.res[R.i]")
          if res!=(not wrong): ok(f'{w} test#{j+1}: grading {"wrong" if wrong else "right"} answer',False,await pg.evaluate("JSON.stringify(R.list[R.i])"))
          if wrong and j==0 and SHOTS and w==360: await pg.screenshot(path=f'{SHOTS}/20-wrong.png')
          await pg.click('#why button.on')
      exp=await pg.evaluate("R.list.filter((x,j)=>j%2===1).length")
      ok(f'{w}: test with alternating wrong answers scores exactly the right ones',await pg.evaluate("R.ok")==exp and await pg.evaluate(f"document.querySelector('#task h2').textContent.includes(dig(Math.round(100*{exp}/{n})))"),await pg.evaluate("[R.ok,document.querySelector('#task h2').textContent]"))
      ok(f'{w}: all item kinds exercised',kinds>={'int','calc','divr','cmp','order','open'},kinds)
      # المراجعة كلها صحيحة
      await pg.evaluate("tab(2)"); n=await pg.evaluate("R.list.length")
      for j in range(n):
        t=await pg.evaluate(SOLVE,False)
        if t!='open': await pg.click('#why button.on')
      ok(f'{w}: review all {n} correct',await pg.evaluate(f"R.ok==={n}"))
      # منطق محدد
      ok(f'{w}: division remainder follows the book (-806÷20 = -40 r -6; -158÷-8 = 19 r -6)',await pg.evaluate("(l=>{const a=l.check.find(x=>x.t==='divr'),b=l.solve.find(x=>x.t==='divr');return a.qv===-40&&a.rv===-6&&b.qv===19&&b.rv===-6})(CH[0].lessons[5])"))
      ok(f'{w}: negative shown with sign before digits (book style)',await pg.evaluate("N(-16)==='−١٦' && N(7,true)==='+٧' && N(0)==='٠'"))
      ok(f'{w}: comparison glyph opens toward the larger number',await pg.evaluate("SYM['>'].includes('M18 5L6 12l12 7') && SYM['<'].includes('M6 5l12 7-12 7')"))
      await pg.evaluate("run(CH[0].lessons[0].check,'x','l')"); await pg.evaluate("R.i=0;paint()")
      ok(f'{w}: number-line tick targets >=44px wide',await pg.evaluate("Math.min(...[...document.querySelectorAll('.tick rect')].map(r=>r.getBoundingClientRect().width))")>=44)
      ok(f'{w}: number line scrolls inside its box, page does not',await pg.evaluate("document.getElementById('scroll').scrollWidth>document.getElementById('scroll').clientWidth") and await flow())
      await pg.evaluate("R.s.sel=3;drawQ();place(-3)"); ok(f'{w}: wrong tick gives a hint and counts a miss',await pg.evaluate("R.s.miss===1 && /يمين/.test(document.getElementById('msg').textContent)"))
      if SHOTS and w==360: await pg.evaluate("place(3)"); await pg.wait_for_timeout(200); await pg.screenshot(path=f'{SHOTS}/21-line.png')
      # البطاقات
      await pg.evaluate("tab(1)"); n=await pg.evaluate("FC.n"); ok(f'{w}: flashcards = vocab + one rule per lesson',n==await pg.evaluate("CH[0].lessons.reduce((s,l)=>s+l.vocab.length+1,0)"),n)
      await pg.click('.card'); await pg.click('.pair button:nth-child(1)'); ok(f'{w}: "again" requeues',await pg.evaluate("FC.q.length===FC.n && FC.known===0"))
      # تبديل الطالب والحفظ
      await pg.click('#switch'); ok(f'{w}: saved name offered',await pg.evaluate("[...document.querySelectorAll('#savedList button')].map(b=>b.textContent).join()")=='نجم')
      await pg.fill('#alias','ضيف'); await pg.uncheck('#keep'); await pg.click('#join')
      ok(f'{w}: guest starts at zero and is not stored',await pg.evaluate("Object.keys(user.done).length===0 && !('ضيف' in JSON.parse(localStorage.mathProfiles))"))
      await pg.click('#switch'); await pg.click('#savedList button'); ok(f'{w}: saved progress restored',await pg.evaluate("Object.keys(user.done).length")>=total)
      await pg.click('#forget'); await pg.click('#forget'); ok(f'{w}: forget wipes this student',await pg.evaluate("localStorage.mathProfiles")=='{}')
      reqs=await pg.evaluate("performance.getEntriesByType('resource').map(r=>r.name)")
      ok(f'{w}: no network requests at all off the published host',not [r for r in reqs if 'favicon' not in r],reqs)
      ok(f'{w}: no JS errors',not errs,errs)
      await ctx.close()
    await b.close()
  bad=[r for r in R if r[0]=='FAIL']
  for r in R:
    if r[0]=='FAIL': print(*r)
  print(f'{len(R)-len(bad)} passed, {len(bad)} failed'); sys.exit(1 if bad else 0)
asyncio.run(main())
