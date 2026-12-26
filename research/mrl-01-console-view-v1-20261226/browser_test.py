from pathlib import Path
from playwright.sync_api import sync_playwright
import json,hashlib
P=Path(__file__).resolve().parent
res=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True,timeout=15000)
    try:
        for w,h in [(1280,900),(390,844),(320,800)]:
            ctx=browser.new_context(viewport={'width':w,'height':h},offline=True)
            page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto((P/'index.html').as_uri(),wait_until='domcontentloaded')
            assert page.locator('[data-study]').count()==4
            assert page.locator('[data-study="MRL-01C"]').count()==2
            assert page.locator('#virtual-orders').inner_text()=='118' and page.locator('#virtual-fills').inner_text()=='51' and page.locator('#real-orders').inner_text()=='0'
            assert page.locator('#attention').is_visible() and '未确定' in page.locator('[data-study]').first.inner_text()
            detail=page.locator('details[data-domain=global]')
            detail.locator('summary').click();assert detail.evaluate('(e)=>e.open') and 'HOLD' in detail.inner_text()
            detail.locator('summary').click();assert not detail.evaluate('(e)=>e.open')
            dims=page.evaluate('()=>({w:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth})')
            assert dims['scroll']<=dims['w'] and not errors
            res.append({'width':w,'height':h,'cards':4,'c_cards':2,'scroll_width':dims['scroll'],'interaction':'PASS','page_errors':len(errors)})
            ctx.close()
    finally:browser.close()
print(json.dumps({'status':'PASS_SCOPED_SIMULATED_VIEWPORTS','actual_chromium':True,'browser_sandbox_enabled':True,'offline':True,'results':res,'html_sha256':hashlib.sha256((P/'index.html').read_bytes()).hexdigest(),'limits':'Local static evidence view only. Not actual owner handset, private access, deployed live console, backend control, or formal M11.'},sort_keys=True))
