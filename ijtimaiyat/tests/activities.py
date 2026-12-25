# اختبار الأنشطة والرسوم التفاعلية (الإصدار 1.2). يحتاج خادماً محلياً على المنفذ 8765 من داخل public.
import asyncio, os, sys
from playwright.async_api import async_playwright
SHOTS=os.environ.get('SHOTS','')
R=[]
def ok(n,c,x=''): R.append(('PASS' if c else 'FAIL',n,str(x)[:300]))
async def shot(pg,name):
  if SHOTS: await pg.evaluate("scrollTo(0,0)"); await pg.screenshot(path=f'{SHOTS}/{name}.png',full_page=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for (w,h) in [(360,640),(390,844)]:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,has_touch=True,is_mobile=True)
      pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto('http://localhost:8765/ijtimaiyat/index.html'); await pg.fill('#alias','نجم'); await pg.click('#join')
      flow=lambda: pg.evaluate("document.documentElement.scrollWidth<=innerWidth")
      # المحور
      await pg.click('.tabs button:nth-child(4)')
      ok(f'{w}: hub lists 7 activities',await pg.evaluate("document.querySelectorAll('.hub button').length")==7)
      ok(f'{w}: hub no overflow',await flow())
      ok(f'{w}: tabs fit one row',await pg.evaluate("new Set([...document.querySelectorAll('.tabs button')].map(b=>b.offsetTop)).size")==1)
      ok(f'{w}: tab labels not clipped',await pg.evaluate("[...document.querySelectorAll('.tabs button')].every(b=>b.scrollWidth<=b.clientWidth+1)"))
      if w==360: await shot(pg,'01-hub')
      # 1) الخريطة: أين تقع؟
      await pg.click('.hub button:nth-child(1)')
      ok(f'{w}: map has 18 tiles',await pg.evaluate("document.querySelectorAll('.tile').length")==18)
      ok(f'{w}: map names hidden at start',await pg.evaluate("[...document.querySelectorAll('.tile text')].every(t=>t.textContent==='؟')"))
      ok(f'{w}: tile tap target >=44px',await pg.evaluate("Math.min(...[...document.querySelectorAll('.tile rect')].map(r=>Math.min(r.getBoundingClientRect().width,r.getBoundingClientRect().height)))")>=44)
      t=await pg.evaluate("mp.deck[0]"); wrong=(t+1)%18
      await pg.evaluate(f"mapTap({wrong})"); ok(f'{w}: wrong tile gives hint, no point',await pg.evaluate("mp.pts===0 && /تلميح/.test(document.getElementById('mapmsg').textContent)"))
      await pg.evaluate(f"mapTap({t})"); ok(f'{w}: right tile after miss scores 0 and reveals name',await pg.evaluate(f"mp.pts===0 && mp.show.has({t}) && mp.q===1"))
      for _ in range(8): await pg.evaluate("mapTap(mp.deck[mp.q])")
      ok(f'{w}: map round ends 8/9',await pg.evaluate("mp.over && mp.pts===8"))
      if w==360: await shot(pg,'02-map-where')
      # حدّد خمساً
      await pg.evaluate("mapAct(1)")
      for n in range(5):
        j=await pg.evaluate("TN.findIndex((_,j)=>!mp.show.has(j))"); await pg.evaluate(f"mapTap({j})")
        opts=await pg.evaluate("mp.opts"); ok(f'{w}: naming offers 3 options incl. answer #{n}',len(opts)==3 and j in opts) if n==0 else None
        if n==0:
          bad=[o for o in opts if o!=j][0]; await pg.click(f'.opts button:text-is("{await pg.evaluate(f"TN[{bad}]")}")')
          ok(f'{w}: wrong name rejected',await pg.evaluate(f"!mp.show.has({j})"))
          if w==360: await shot(pg,'03-map-name')
        await pg.click(f'.opts button:text-is("{await pg.evaluate(f"TN[{j}]")}")')
      ok(f'{w}: five named ends',await pg.evaluate("mp.over && mp.show.size===5"))
      # رحلة
      await pg.evaluate("mapAct(2)")
      ok(f'{w}: journey endpoints >=3 hops apart',await pg.evaluate("mp.best>=3 && mp.best<99"))
      far=await pg.evaluate("TN.findIndex((_,j)=>j!==mp.a && !near(mp.a,j))"); await pg.evaluate(f"mapTap({far})")
      ok(f'{w}: non-neighbour refused',await pg.evaluate("mp.path.length===1 && /لا تجاور/.test(document.getElementById('mapmsg').textContent)"))
      path=await pg.evaluate("(()=>{const prev={[mp.a]:-1},q=[mp.a];while(q.length){const x=q.shift();if(x===mp.b)break;TN.forEach((_,y)=>{if(!(y in prev)&&near(x,y)){prev[y]=x;q.push(y)}})}const out=[];for(let x=mp.b;x!==mp.a;x=prev[x])out.unshift(x);return out})()")
      await pg.evaluate(f"mapTap({path[0]})"); await pg.evaluate("mapTap(mp.a)")
      ok(f'{w}: tapping earlier stop undoes',await pg.evaluate("mp.path.length===1"))
      if w==360: await pg.evaluate(f"mapTap({path[0]})"); await shot(pg,'04-map-journey'); await pg.evaluate("mapTap(mp.a)")
      for j in path: await pg.evaluate(f"mapTap({j})")
      ok(f'{w}: journey completes on shortest path',await pg.evaluate("mp.over && mp.path.length-1===mp.best"))
      ok(f'{w}: map no overflow',await flow())
      # 2) البطاقات
      await pg.evaluate("tab(3)"); await pg.click('.hub button:nth-child(2)')
      n=await pg.evaluate("DEFS.length"); ok(f'{w}: flashcards deduped',n==await pg.evaluate("new Set(MIN.filter(x=>x.type==='تعريف').map(x=>plain(x.text))).size") and n<await pg.evaluate("MIN.filter(x=>x.type==='تعريف').length"),n)
      ok(f'{w}: most repeated definition comes first',await pg.evaluate("DEFS[fc.q[0]].seen.length===Math.max(...DEFS.map(d=>d.seen.length))"))
      ok(f'{w}: card front hides answer',await pg.evaluate("!document.querySelector('.card').textContent.includes(DEFS[fc.q[0]].answer)"))
      if w==360: await shot(pg,'05-card-front')
      await pg.click('.card'); ok(f'{w}: flip shows answer and page',await pg.evaluate("document.querySelector('.card').textContent.includes(DEFS[fc.q[0]].answer) && /ص /.test(document.querySelector('.card small').textContent)"))
      if w==360: await shot(pg,'06-card-back')
      first=await pg.evaluate("fc.q[0]"); await pg.click('.pair button:nth-child(1)')
      ok(f'{w}: "again" requeues card at end',await pg.evaluate(f"fc.q[fc.q.length-1]==={first} && fc.known===0 && fc.q.length===DEFS.length"))
      for _ in range(n): await pg.click('.card'); await pg.click('.pair button.on')
      ok(f'{w}: all known ends deck',await pg.evaluate("fc.q.length===0 && fc.known===DEFS.length"))
      # 3) ورقة الامتحان
      await pg.evaluate("tab(3)"); await pg.click('.hub button:nth-child(3)')
      labels=await pg.evaluate("[...document.querySelectorAll('#task > button')].map(b=>b.textContent).filter(t=>/فقرة/.test(t))")
      ok(f'{w}: 21 exam papers, newest first',len(labels)==21 and labels[0].startswith('٢٠٢٦') and labels[-1].startswith('٢٠١٧'),labels)
      ok(f'{w}: every ministerial item has a book page inside its topic',await pg.evaluate("MIN.every(x=>x.page&&x.text&&x.answer)") and await pg.evaluate("MIN.length")==515)
      await pg.evaluate("exam(0)")
      ok(f'{w}: paper shows 6 questions and all its items',await pg.evaluate("document.querySelectorAll('#task details').length===6 && document.querySelectorAll('#task details[open]').length===1 && document.querySelectorAll('.mq').length===EXAMS[0].items.length"))
      if w==360: await shot(pg,'07-exam')
      # حلّ كل الفروع صحيحاً: المصحَّح آلياً بالجواب، والباقي بتقييم ذاتي
      await pg.evaluate("document.querySelectorAll('#task details').forEach(d=>d.open=true)")
      total=await pg.evaluate("minList.length")
      for j in range(total):
        typ=await pg.evaluate(f"minList[{j}].type"); ans=await pg.evaluate(f"minList[{j}].answer"); row=f'.mq[data-j="{j}"]'
        if typ=='اختيار': await pg.click(f'{row} button:text-is("{ans}")')
        elif typ=='صح/خطأ': await pg.click(f'{row} button:text-is("{"صح" if ans.startswith("صح") else "خطأ"}")')
        elif typ=='فراغ': await pg.fill(f'{row} input',ans); await pg.click(f'{row} > button')
        else: await pg.click(f'{row} > button'); await pg.click(f'{row} .pair button:nth-child(1)')
      await pg.click('#task > button.on')
      ok(f'{w}: all-correct paper scores 100 (best five)',await pg.evaluate("/١٠٠ من ١٠٠/.test(document.getElementById('exres').textContent) && document.getElementById('score').textContent.includes('١٠٠ من ١٠٠')"),await pg.evaluate("document.getElementById('exres').textContent"))
      await pg.evaluate("exam(1);document.querySelectorAll('#task details').forEach(d=>d.open=true)"); row='.mq[data-j="0"]'
      await pg.click(f'{row} > button:last-of-type') if await pg.evaluate("!['اختيار','صح/خطأ','فراغ'].includes(minList[0].type)") else None
      q1=await pg.evaluate("minList.filter(x=>x.question===minList[0].question).length")
      if await pg.evaluate("!!document.querySelector('.mq[data-j=\"0\"] .pair')"):
        await pg.click(f'{row} .pair button:nth-child(2)'); ok(f'{w}: self-marked miss counts as tried, 0 marks',await pg.evaluate("ex.res[0]===0 && document.getElementById('exq'+ex.qs.indexOf(minList[0].question)).textContent.startsWith('✓ ٠ من')"))
      ok(f'{w}: exam no overflow',await flow())
      await pg.evaluate("ministerial(MTOPICS[0],'',0)"); await pg.click('.mq[data-j="0"] button')
      ok(f'{w}: plain ministerial list unaffected by exam hook',await pg.evaluate("minHook===null && !document.querySelector('.mq .pair')"))
      # 4) الأنهار والسدود
      await pg.evaluate("tab(3)"); await pg.click('.hub button:nth-child(4)')
      ok(f'{w}: 13 dams, 8 rivers drawn',await pg.evaluate("document.querySelectorAll('.dam').length===13 && document.querySelectorAll('.rv').length===8"))
      ok(f'{w}: dam tap area >=30px and a 44px button per dam',await pg.evaluate("Math.min(...[...document.querySelectorAll('.dam .hitc')].map(c=>c.getBoundingClientRect().width))>=30 && document.querySelectorAll('.opts button').length===13 && Math.min(...[...document.querySelectorAll('.opts button')].map(b=>b.offsetHeight))>=44"))
      ok(f'{w}: dam circles do not overlap',await pg.evaluate("A.dams.every((a,i)=>A.dams.every((b,j)=>i===j||Math.hypot(a.xy[0]-b.xy[0],a.xy[1]-b.xy[1])>=43))"))
      await pg.evaluate("damTap(7)"); ok(f'{w}: Dukan -> little Zab, Sulaymaniyah, page',await pg.evaluate("(t=>t.includes('سد دوكان')&&t.includes('الزاب الصغير')&&t.includes('السليمانية')&&t.includes('ص ٢٢'))(document.getElementById('rvmsg').textContent)"))
      ok(f'{w}: its river highlighted',await pg.evaluate("document.querySelectorAll('.rv.hi').length===1 && document.querySelectorAll('.dam.sel').length===1"))
      if w==360: await shot(pg,'08-rivers')
      await pg.evaluate("riverTap('diyala')"); ok(f'{w}: river tap lists its dams',await pg.evaluate("(t=>t.includes('سد دربندخان')&&t.includes('سد حمرين')&&t.includes('سد ديالى'))(document.getElementById('rvmsg').textContent)"))
      await pg.evaluate("rivers(1)")
      ok(f'{w}: quiz diagram is not drawn (no giveaway)',await pg.evaluate("!document.querySelector('#task svg[role=group]')"))
      for n in range(8):
        opts=await pg.evaluate("[...document.querySelectorAll('[data-opt]')].map(b=>b.dataset.opt)")
        if n==0: ok(f'{w}: river quiz has one right answer of 3',sorted(opts)==['0','0','1'],opts)
        await pg.click('[data-opt="0"]' if n==0 else '[data-opt="1"]'); await pg.click('#why button')
      ok(f'{w}: river quiz scores 7/8 after one miss',await pg.evaluate("rv.pts===7 && rv.q===8"))
      # 5) أقسام السطح
      await pg.evaluate("tab(3)"); await pg.click('.hub button:nth-child(5)')
      await pg.evaluate("zoneTap(3)"); ok(f'{w}: mountain zone lists Duhok/Erbil/Sulaymaniyah/Nineveh only',await pg.evaluate("(t=>['دهوك','أربيل','السليمانية','نينوى'].every(n=>t.includes(n))&&!t.includes('بغداد')&&t.includes('ص ٥'))(document.getElementById('trmsg').textContent)"))
      if w==360: await shot(pg,'09-terrain')
      await pg.evaluate("terrain(1);tr.deck=['النجف الأشرف','بغداد','صلاح الدين','نينوى','ديالى','دهوك'];terrainDraw()")
      await pg.evaluate("zoneTap(1)"); await pg.click('#why button.on')
      ok(f'{w}: Najaf with plain only is incomplete',await pg.evaluate("tr.pts===0 && document.getElementById('why').textContent.includes('الهضبة الغربية')"))
      await pg.click('#why button.on'); await pg.evaluate("zoneTap(1)"); await pg.click('#why button.on'); ok(f'{w}: Baghdad = plain',await pg.evaluate("tr.pts===1"))
      await pg.click('#why button.on'); await pg.evaluate("zoneTap(1);zoneTap(2);zoneTap(0)"); await pg.click('#why button.on'); ok(f'{w}: Salahaddin accepts optional Jazira plateau',await pg.evaluate("tr.pts===2"))
      await pg.click('#why button.on'); await pg.evaluate("zoneTap(3);zoneTap(2);zoneTap(0);zoneTap(1)"); await pg.click('#why button.on'); ok(f'{w}: extra wrong zone rejected for Nineveh',await pg.evaluate("tr.pts===2"))
      if w==360: await shot(pg,'10-terrain-quiz')
      ok(f'{w}: terrain no overflow',await flow())
      # 6) الخط الزمني
      await pg.evaluate("tab(3)"); await pg.click('.hub button:nth-child(6)')
      ok(f'{w}: timeline shows 6 events without years',await pg.evaluate("document.querySelectorAll('#task > button[onclick^=tlPick]').length===6 && !/هـ|\\d{4}م/.test([...document.querySelectorAll('#task > button[onclick^=tlPick]')].map(b=>b.textContent).join(''))"))
      await pg.evaluate("document.querySelector('#task > button[onclick=\"tlPick('+tl.sorted[5].order+',this)\"]').click()")
      ok(f'{w}: newest-first pick refused',await pg.evaluate("tl.n===0 && tl.fail"))
      for n in range(6): await pg.evaluate("document.querySelector('#task > button[onclick=\"tlPick('+tl.sorted[tl.n].order+',this)\"]').click()"); (await shot(pg,'11-timeline')) if (w==360 and n==2) else None
      ok(f'{w}: timeline ends 5/6 in order',await pg.evaluate("tl.n===6 && tl.pts===5 && document.querySelectorAll('.rail div').length===6"))
      ok(f'{w}: data order is strictly chronological',await pg.evaluate("A.timeline.map(e=>e.order).join()===[...A.timeline].map((e,i)=>i+1).join()"))
      # 7) التوصيل
      await pg.evaluate("tab(3)"); await pg.click('.hub button:nth-child(7)')
      for s in range(4):
        await pg.evaluate(f"match({s})")
        ok(f'{w}: match set {s} has 5 pairs, distinct provinces',await pg.evaluate("mt.pairs.length===5 && new Set(mt.pairs.map(p=>p[1])).size===5"),await pg.evaluate("mt.pairs.length"))
        if s==0:
          await pg.evaluate("matchPick(0);matchTo(1)"); ok(f'{w}: wrong match counted',await pg.evaluate("mt.miss===1 && mt.ok.size===0"))
          if w==360: await shot(pg,'12-match')
        for j in range(5): await pg.evaluate(f"matchPick({j});matchTo({j})")
        ok(f'{w}: match set {s} completes',await pg.evaluate("mt.ok.size===5 && !!document.querySelector('.rail')"))
      ok(f'{w}: match no overflow',await flow())
      # العودة والوحدات القديمة
      await pg.click('.tabs button:nth-child(1)'); ok(f'{w}: back to provinces works',await pg.evaluate("!geo.hidden && task.hidden"))
      # المعالم: رسم مختلف لكل محافظة
      arts=await pg.evaluate("P.map(p=>art(p.art,p.name).match(/translate\\(740 244\\)\">([\\s\\S]*?)<\\/g><g transform=\"translate\\(68|translate\\(740 244\\)\">([\\s\\S]*)/)[0].slice(0,400))")
      ok(f'{w}: 18 distinct landmark drawings',len(set(arts))==18,len(set(arts)))
      ok(f'{w}: no page errors',not errs,errs)
      if w==360:
        for j in range(18): await pg.evaluate(f"visit({j})"); await pg.locator('#scene').screenshot(path=f'{SHOTS}/art-{j:02d}.png') if SHOTS else None
      await ctx.close()
    await b.close()
  bad=[r for r in R if r[0]=='FAIL']
  for r in R: print(*r[:2], r[2] if r[0]=='FAIL' else '')
  print(f'\n{len(R)-len(bad)} passed, {len(bad)} failed'); sys.exit(1 if bad else 0)
asyncio.run(main())
