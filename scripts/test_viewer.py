from pathlib import Path
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=str(base/'browser-cache/chrome-headless-shell-linux64/chrome-headless-shell'),headless=True,args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':360,'height':640},device_scale_factor=1,has_touch=True,is_mobile=True)
    page.on('pageerror',lambda e: print('ERROR:',e))
    page.on('console',lambda m: print('CONSOLE',m.type,m.text[:300]) if m.type=='error' else None)
    page.goto((base/'app/src/main/assets/index.html').as_uri())
    page.get_by_text("3D ready · 10 motions",exact=True).wait_for(timeout=40000)
    page.get_by_text("PBR · 5 maps loaded",exact=True).wait_for(timeout=10000)
    assert page.locator("#stage").get_attribute("data-pbr-ready")=="true"
    page.get_by_role('button',name='Reference',exact=True).click()
    assert page.locator('#reference-panel').is_visible()
    page.locator('#reference-panel img').wait_for(state='visible')
    assert page.locator('#reference-panel img').evaluate('(img)=>img.complete && img.naturalWidth>0')
    page.screenshot(path=str(base/'reference-viewer.png'))
    page.get_by_role('button',name='Hide ref',exact=True).click()
    assert not page.locator('#reference-panel').is_visible()

    page.wait_for_timeout(1000)
    page.screenshot(path=str(base/'demo-phone.png'))
    page.get_by_role('button',name='Pause animation').click()
    page.get_by_role('button',name='Inspect face').click()
    page.wait_for_timeout(500)
    studio=page.locator('#view').screenshot()
    page.screenshot(path=str(base/'pbr-studio.png'))
    page.get_by_role('button',name='Lighting: Studio').click()
    assert page.get_by_role('button',name='Lighting: Warm').count()==1
    page.wait_for_timeout(600)
    warm=page.locator('#view').screenshot()
    assert studio!=warm, 'Paused model must respond to lighting change'
    page.screenshot(path=str(base/'pbr-warm.png'))
    page.get_by_role('button',name='Lighting: Warm').click()
    page.get_by_role('button',name='Lighting: Cool').click()
    page.get_by_role('button',name='Full body').click()
    page.get_by_role('button',name='Resume animation').click()
    page.get_by_role('button',name='Walk',exact=True).click()
    page.wait_for_timeout(400)
    a=page.locator('#view').screenshot()
    page.wait_for_timeout(450)
    b=page.locator('#view').screenshot()
    assert a!=b, 'Walk rendered frames must differ'
    page.screenshot(path=str(base/'demo-walk.png'))
    for name in ('Idle','Walk','Run','Sit','Sleep','Talk','Work','Dig','Harvest','Attack'):
        page.get_by_role('button',name=name,exact=True).click()
        assert page.locator('#current').inner_text()==name
        page.wait_for_timeout(160)
        if name in ('Dig','Work','Harvest','Attack','Sit','Sleep'):
            assert page.locator('#stage').get_attribute('data-active-prop')==name.lower()
    page.get_by_role('button',name='Dig',exact=True).click()
    page.wait_for_timeout(650)
    page.screenshot(path=str(base/'polished-dig-phone.png'))
    page.locator('#orbit').fill('80')
    page.wait_for_timeout(450)
    page.screenshot(path=str(base/'polished-dig-side.png'))
    page.get_by_role('button',name='Reset camera').click()
    page.get_by_role('button',name='Sleep',exact=True).click()
    page.wait_for_timeout(700)
    page.screenshot(path=str(base/'polished-sleep-phone.png'))
    page.get_by_role('button',name='Attack',exact=True).click()
    page.locator('#pose').fill('45')
    assert page.locator('#pose-value').inner_text()=='45%'
    assert page.get_by_role('button',name='Resume animation').count()==1
    page.get_by_role('button',name='Resume animation').click()
    page.get_by_role('button',name='Pause animation').click()
    assert page.get_by_role('button',name='Resume animation').count()==1
    page.get_by_role('button',name='Resume animation').click()
    page.get_by_role('button',name='Change playback speed: 1× speed').click()
    assert page.locator('#speed').inner_text()=='1.5× speed'
    assert page.get_by_role('button',name='Change playback speed: 1.5× speed').count()==1
    page.get_by_role('button',name='Zoom in').click()
    page.get_by_role('button',name='Reset camera').click()
    page.get_by_role('button',name='Auto play').click()
    page.locator("#current").filter(has_text="Idle").wait_for(timeout=30000)
    page.set_viewport_size({'width':780,'height':360})
    page.wait_for_timeout(500)
    page.screenshot(path=str(base/'demo-landscape.png'))
    assert page.locator('#motions').is_visible()
    print('PASS all 10 controls, pause/resume, speed, zoom/reset, autoplay, landscape')
    browser.close()
