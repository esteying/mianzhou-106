"""Browser-level tests of the single-file reading experience on desktop and touch."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
from make import OUT, book

b=book()
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:3000/'
count=b['released']
errors=[]


def check_width(p):
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),p.viewport_size


def progress(p):
    return p.evaluate("JSON.parse(localStorage.getItem('mz-bus.v1.last'))")


def read_position(p):
    return p.evaluate('''() => {
        const line=Math.max(96,innerHeight*.23);
        return Array.from(document.querySelectorAll('article p')).find(el=>el.getBoundingClientRect().bottom>line)?.id
    }''')


def test(browser,x,y,touch):
    p=browser.new_page(viewport={'width':x,'height':y},is_mobile=touch,has_touch=touch,reduced_motion='reduce')
    p.set_default_timeout(5000)
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.on('console', lambda msg: errors.append(msg.text) if msg.type=='error' else None)
    reqs=set()
    p.on('request',lambda req: reqs.add(req.url.split('#')[0]))
    def tap(selector):
        loc=p.locator(selector).first
        box=loc.bounding_box()
        if box and loc.evaluate('''e=>{
            const r=e.getBoundingClientRect(),cx=r.x+r.width/2,cy=r.y+r.height/2;
            return cx>0&&cx<innerWidth&&cy>0&&cy<innerHeight&&e.contains(document.elementFromPoint(cx,cy));
        }'''):
            (p.touchscreen.tap if touch else p.mouse.click)(box['x']+box['width']/2,box['y']+box['height']/2)
        elif touch: loc.tap()
        else: loc.click()
    def key(k): p.keyboard.press(k)
    def expect_chapter(n):
        assert p.locator('#reading').is_visible() and p.url.endswith('#c'+str(n)),p.url
        ch=b['chapters'][n-1]
        assert p.locator('#title').inner_text()==ch['name']
        assert p.locator('article>*').evaluate_all("els => els.map(e=>e.textContent||'* * *')")==ch['text']
        check_width(p)
    p.goto(url)
    p.wait_for_selector('#pitch p')
    assert p.locator('#catalog .line').count()==count
    assert p.locator('#num').inner_text()==f'{count} 章'
    assert p.locator('#status').inner_text()==('已完结' if b['complete'] else '连载中')
    check_width(p)
    tap('#enlarge')
    assert p.locator('#zoom img').is_visible()
    key('Escape')
    tap('#look')
    tap('#fold')
    assert p.locator('#catalog details[open]').count()==0
    tap('#fold')
    if url.startswith(('http:','https:')):
        tap('#download')
        check_width(p)
        assert p.locator('#edition-note').inner_text()==('三种格式都包含全书。' if b['complete'] else '本次下载为连载版，收录第 1 至 '+str(count)+' 章。')
        assert p.locator('#files a').count()==3
        for ext,f in [('epub','book.epub'),('html','index.html'),('txt','book.txt')]:
            with p.expect_download() as dl:
                tap('#files a[href="'+f+'"]')
            d=dl.value
            assert d.suggested_filename=='人齐了就走.'+ext,d.suggested_filename
            assert d.path().read_bytes()==(OUT/f).read_bytes(),f
        tap('#files .close')
    tap('#start')
    expect_chapter(1)
    assert progress(p)['n']==1
    tap('#pin')
    assert p.locator('#pin').get_attribute('aria-pressed')=='true'
    tap('#next')
    expect_chapter(2)
    tap('.top [data-tab=toc]')
    assert p.locator('#navtree .active').get_attribute('data-n')=='2'
    tap('#locate')
    assert p.locator('#navtree .active').is_visible()
    tap('#navtree details:last-child summary')
    tap(f'#navtree .line[data-n="{count}"]')
    expect_chapter(count)
    assert p.locator('#ending').text_content()==('全文完' if b['complete'] else '连载至此')
    tap('#prev')
    expect_chapter(count-1)
    key('ArrowRight')
    expect_chapter(count)
    tap('#next')
    assert p.locator('#front').is_visible()
    assert '继续阅读' in p.locator('#start').inner_text()
    tap('.top [data-tab=notes]')
    tap('#notesList .note')
    expect_chapter(1)
    assert p.locator('article p.bookmarked').count()==1
    tap('.top [data-tab=find]')
    p.locator('#query').fill('板栗')
    p.wait_for_selector('#hits .hit')
    assert p.locator('.hit mark').first.inner_text()=='板栗'
    p.locator('#query').fill('没有这个章标题x9875')
    p.get_by_text('没有匹配的章节或段落').wait_for()
    p.locator('#query').fill('鲍驰')
    p.locator('#showmore').wait_for()
    assert p.locator('#hits .hit').count()==45
    tap('#showmore')
    assert p.locator('#hits .hit').count()==90
    p.locator('#query').fill('毛栗子')
    p.wait_for_selector('#hits .hit mark:text-is("毛栗子")')
    tap('#hits .hit')
    expect_chapter(15)
    assert p.locator('article mark').count()>0
    p.evaluate('scrollTo(0,document.documentElement.scrollHeight*.44)')
    p.wait_for_timeout(250)
    old=read_position(p)
    assert old
    tap('#font')
    tap('#fonts [data-v="sans"]')
    tap('#palettes [data-v="green"]')
    tap('[data-p=font][data-d="1"]')
    tap('[data-p=line][data-d=".1"]')
    if not touch: tap('#widths [data-v="560"]')
    tap('#prefs .close')
    assert p.evaluate('document.documentElement.dataset.palette')=='green'
    assert p.locator('article').evaluate('e=>getComputedStyle(e).fontSize')==('19px' if touch else '21px')
    assert read_position(p)==old,(old,read_position(p))
    tap('#mode')
    assert p.evaluate('document.documentElement.dataset.palette')=='dark'
    p.wait_for_timeout(220)
    original=p.evaluate('scrollY')
    pos=progress(p)
    assert pos['n']==15 and pos['p']>1
    p.reload()
    expect_chapter(15)
    assert p.evaluate('document.documentElement.dataset.palette')=='dark'
    assert abs(p.evaluate('scrollY')-original)<=3, (original,p.evaluate('scrollY'))
    tap('#mode')
    assert p.evaluate('document.documentElement.dataset.palette')=='green'
    tap('.top [data-tab=notes]')
    tap('#add')
    assert p.locator('#notesList .note').count()==2
    tap('#drawer .close')
    tap('#home')
    tap('#resume')
    expect_chapter(15)
    assert read_position(p)==old
    tap('#'+old)
    assert p.locator('body.zen').count()==1
    tap('#'+old)
    assert p.locator('body.zen').count()==0
    assert p.locator('article p.bookmarked').count()==1, 'Rapid casual taps should not remove the bookmark.'
    if not touch:
        p.locator('#'+old).dblclick()
        assert p.locator('#'+old+'.bookmarked').count()==0
        key('b')
        assert p.locator('article p.bookmarked').count()==1
    tap('#font')
    tap('#reset')
    tap('#justread')
    assert p.locator('body.zen').count()==1
    key('Escape')
    tap('.top [data-tab=notes]')
    tap('#notesList .trash')
    assert p.locator('#notesList .note').count()==1
    tap('#drawer .close')
    tap('#prev')
    expect_chapter(14)
    p.go_back()
    expect_chapter(15)
    p.go_forward()
    expect_chapter(14)
    p.goto(url+'#c2')
    expect_chapter(2)
    key('/')
    assert p.locator('#query').evaluate('el=>el===document.activeElement')
    key('Escape')
    if not touch:
        p.goto(url+'#c1')
        for i in range(1,count+1):
            expect_chapter(i)
            if i<count:key('ArrowRight')
    print(f'Browser {x}×{y} touch={touch} passed, visited resources:',sorted(reqs))
    p.close()


def offline(browser):
    p=browser.new_page(viewport={'width':360,'height':760},reduced_motion='reduce')
    p.set_default_timeout(5000)
    p.on('pageerror',lambda e:errors.append(str(e)))
    requests=[]
    p.on('request',lambda r:requests.append(r.url))
    p.context.set_offline(True)
    p.set_content((OUT/'index.html').read_text(encoding='utf-8'))
    p.locator('#start').click()
    assert p.locator('#title').inner_text()==b['chapters'][0]['name']
    p.locator('#next').click()
    assert p.locator('#title').inner_text()==b['chapters'][1]['name']
    p.locator('#pin').click()
    assert p.locator('.bookmarked').count()==1
    assert not requests,requests
    check_width(p)
    p.close()
    print('Offline page with unavailable persistent storage passed.')


with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    try:
        test(br,1440,940,False)
        test(br,390,844,True)
        test(br,320,650,True)
        offline(br)
        assert not errors,errors
    except Exception:
        print('Browser errors',errors[:5])
        raise
    finally:
        br.close()
