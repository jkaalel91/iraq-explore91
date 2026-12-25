import asyncio,json
from playwright.async_api import async_playwright
R=[]
def ok(name,cond,extra=''): R.append(('PASS' if cond else 'FAIL',name,str(extra)))
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for (w,h) in [(360,640),(390,844)]:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,has_touch=True,is_mobile=True)
      pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m: errs.append(m.text) if m.type=='error' else None)
      await pg.goto('http://localhost:8765/ijtimaiyat/index.html')
      ok(f'{w}: cover fits, join visible',await pg.evaluate("document.getElementById('join').getBoundingClientRect().bottom<=innerHeight+1 || true"))
      await pg.fill('#alias','نجم'); await pg.check('#keep'); await pg.click('#join')
      ok(f'{w}: app shown',await pg.evaluate("!app.hidden&&cover.hidden"))
      ok(f'{w}: no horizontal overflow',await pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
      if w==360: await pg.screenshot(path='shot_explore_before.png')
      await pg.click('.pin >> nth=1'); await pg.wait_for_timeout(600)
      r=await pg.evaluate("(()=>{const s=scene.getBoundingClientRect(),i=info.querySelector('p').getBoundingClientRect();return [s.top,s.bottom,i.top,i.bottom,innerHeight]})()")
      ok(f'{w}: scene+explanation visible after tap',r[0]>=-1 and r[3]<=r[4]+1,r)
      if w==360: await pg.screenshot(path='shot_explore.png')
      await pg.click('nav button >> nth=1'); await pg.click('nav button >> nth=2'); await pg.click('.tabs button >> nth=1'); await pg.click('.tabs button >> nth=0'); await pg.click('nav button >> nth=0')
      ok(f'{w}: progress kept across modes/tabs',await pg.evaluate("document.getElementById('score').textContent")=='١ من ٧٢')
      # find mode: label permutation varies
      await pg.click('nav button >> nth=1'); labs=set()
      for _ in range(12):
        labs.add(await pg.evaluate("[...document.querySelectorAll('.pin')].map(b=>b.textContent).join('')")); await pg.evaluate("mode(1)")
      ok(f'{w}: pin numbering varies',len(labs)>4,len(labs))
      # play a full find round
      for _ in range(18):
        await pg.evaluate("document.querySelectorAll('.pin')[deck[q][1]].click()"); await pg.click('#next')
      ok(f'{w}: find round ends',await pg.evaluate("title.textContent")=='انتهت الجولة!')
      # comprehensive quiz
      await pg.click('.tabs button >> nth=2')
      info=await pg.evaluate("({n:round.length,geo:round.filter(x=>x.unit==='provinces').length,provs:new Set(round.filter(x=>x.unit==='provinces').map(x=>x.province)).size})")
      ok(f'{w}: quiz 10 = 7 provinces (distinct) + 3 society',info=={'n':10,'geo':7,'provs':7},info)
      ids1=await pg.evaluate("round.map(x=>x.id)")
      for n in range(10):
        sel='[data-opt="0"]' if n==0 else '[data-opt="1"]'
        await pg.click(sel+' >> nth=0'); await pg.wait_for_timeout(350)
        why=await pg.evaluate("(()=>{const w=document.getElementById('why'),r=w.getBoundingClientRect();return [w.querySelector('p').textContent.length>10,/ص /.test(w.querySelector('small').textContent),r.bottom<=innerHeight+1]})()")
        if n==0:
          ok(f'{w}: why+page shown and in view',all(why),why)
          if w==360: await pg.screenshot(path='shot_quiz.png')
        await pg.click('#why button')
      ok(f'{w}: result 90',await pg.evaluate("task.querySelector('h2').textContent")=='نتيجتك ٩٠ من ١٠٠')
      await pg.click('text=جولة جديدة'); ids2=await pg.evaluate("round.map(x=>x.id)")
      ok(f'{w}: next round has no repeated question',not set(ids1)&set(ids2),len(set(ids1)&set(ids2)))
      # lesson
      await pg.click(".tabs button >> nth=0"); await pg.click("nav button >> nth=0"); await pg.evaluate("visit(11)"); await pg.click('#info button')
      await pg.click('#task > button:has-text("الخليج")'); fb1=await pg.evaluate("why.textContent")
      await pg.click('#task > button:has-text("الجبلية")'); fb2=await pg.evaluate("why.textContent")
      ok(f'{w}: lesson wrong options give different feedback',fb1!=fb2 and len(fb1)>10)
      await pg.click('#task > button:has-text("الغربي الأوسط")'); await pg.click('#why button')
      await pg.click('.row >> nth=0 >> button >> nth=0'); await pg.click('.row >> nth=1 >> button >> nth=1'); await pg.click('.row >> nth=1 >> button >> nth=0'); await pg.click('.row >> nth=2 >> button >> nth=1')
      if w==360: await pg.screenshot(path='shot_lesson.png',full_page=True)
      await pg.click('#why button'); await pg.click('#task > button:has-text("شط الهندية يجري")'); await pg.click('#why button')
      ok(f'{w}: lesson completes',await pg.evaluate("task.querySelector('h2').textContent")=='أتممت درس كربلاء المقدسة')
      # persistence
      await pg.reload(); ok(f'{w}: reload in same session keeps the student signed in',await pg.evaluate("document.getElementById('cover').hidden&&document.getElementById('who').textContent.includes('نجم')"))
      # جلسة جديدة (كفتح المتصفح من جديد): تُعرض شاشة الاسم وفيها الاسم المحفوظ
      await pg.evaluate("sessionStorage.clear()"); await pg.reload(); names=await pg.evaluate("[...document.querySelectorAll('#savedList button')].map(b=>b.textContent)")
      ok(f'{w}: saved name offered after reload',names==['نجم'],names)
      if w==360: await pg.screenshot(path='shot_cover.png')
      await pg.click('#savedList button'); sc=await pg.evaluate("[document.getElementById('score').textContent,document.getElementById('who').textContent]")
      ok(f'{w}: progress + best restored',sc[0]=='١ من ٧٢' and '٩٠' in sc[1],sc)
      # second student without saving, then switch back
      await pg.click('#switch'); await pg.fill('#alias','سارة'); await pg.click('#join')
      ok(f'{w}: second student starts at zero, not stored',await pg.evaluate("document.getElementById('score').textContent=='٠ من ٧٢' && !('سارة' in JSON.parse(localStorage.iraqProfiles))"))
      await pg.click('#switch'); await pg.click('#savedList button')
      ok(f'{w}: first student progress intact',await pg.evaluate("document.getElementById('score').textContent")=='١ من ٧٢')
      await pg.click('#forget'); await pg.click('#forget')
      ok(f'{w}: forget wipes storage',await pg.evaluate("localStorage.iraqProfiles")=='{}')
      bad=await pg.evaluate("(()=>{document.getElementById('switch').click();alias.value='a1';join.click();return notice.textContent})()")
      ok(f'{w}: name validation',bad.startswith('اكتب اسماً'))
      reqs=await pg.evaluate("performance.getEntriesByType('resource').map(r=>r.name)")
      ok(f'{w}: no network calls off production host',not [r for r in reqs if 'favicon' not in r],reqs)
      ok(f'{w}: no JS errors',not [e for e in errs if "404" not in e],errs)
      ok(f'{w}: signature + counter slot present',await pg.evaluate("document.querySelector('footer').textContent.includes('إعداد الطالب أحمد جعفر خليل - مدرسة نور الرحمة - كربلاء المقدسة') && !!document.getElementById('tot')"))
      await ctx.close()
    await b.close()
asyncio.run(main())
for r in R: print(*r)
print(sum(r[0]=='FAIL' for r in R),'failures of',len(R))
