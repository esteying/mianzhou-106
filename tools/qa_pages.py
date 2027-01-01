"""Phone page-turn tests. Run tools/make.py and serve dist/ before testing."""
from playwright.sync_api import sync_playwright
from make import OUT,book
import sys

B=book()
URL=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:3000/'
errors=[]
N=B['released']


def observe(p):
    p.set_default_timeout(5000)
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)


def progress(p):
    return p.evaluate("JSON.parse(localStorage.getItem('mz-bus.v1.last'))")


def screen(p):
    return p.evaluate("""() => {
      const slider=document.querySelector('#seek');
      return [Number(slider.value),Number(slider.max)]
    }""")


def check_anchor(p):
    # Exercise the stored offset as text, independently of the page-start calculation.
    pos=progress(p)
    assert pos and pos['n']>0
    r=p.evaluate("""pos => {
      const root=document.querySelector('#p'+pos.p);
      const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
      let n,offset=pos.ch||0;
      const box=document.querySelector('#stage').getBoundingClientRect();
      while((n=walker.nextNode())){
        if(offset<n.length){
          const range=document.createRange();
          range.setStart(n,offset);
          range.setEnd(n,offset+1);
          const a=range.getBoundingClientRect();
          return [a.left>=-1 && a.right<=innerWidth+1 && a.top>=box.top-2 && a.bottom<=box.bottom+2,
                  a.left,a.top,a.right,a.bottom,box.top,box.bottom];
        }
        offset-=n.length;
      }
      return [false]
    }""",pos)
    assert r[0], (pos,r,screen(p))
    return pos


def swipe(client,xy1,xy2):
    """A touch sequence uses the browser gesture recognizer, including pointercancel."""
    for i in range(7):
        x=xy1[0]+(xy2[0]-xy1[0])*i/6
        y=xy1[1]+(xy2[1]-xy1[1])*i/6
        client.send('Input.dispatchTouchEvent',
                    {'type':'touchStart' if not i else 'touchMove','touchPoints':[{'x':x,'y':y}]})
    client.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})


def test_phone(browser,w,h,animated=False):
    print('Testing',w,h,'motion',animated,flush=True)
    p=browser.new_page(viewport={'width':w,'height':h},has_touch=True,is_mobile=True,
                       reduced_motion='no-preference' if animated else 'reduce')
    observe(p)
    client=p.context.new_cdp_session(p)
    def tap(sel):
        el=p.locator(sel).first
        box=el.bounding_box()
        if box and el.evaluate('''e=>{
              const a=e.getBoundingClientRect(),x=a.left+a.width/2,y=a.top+a.height/2;
              return e.contains(document.elementFromPoint(x,y));
           }'''):
            p.touchscreen.tap(box['x']+box['width']/2,box['y']+box['height']/2)
        else:
            el.tap()
    def wait():p.wait_for_timeout(260 if animated else 55)
    def zone(x=.5,y=.4):
        p.touchscreen.tap(w*x,h*y)
        wait()
    def go(a,b):
        swipe(client,a,b)
        wait()
    def menu(active=True):
        if p.locator('body.zen').count()==int(active):
            zone()
        assert bool(p.locator('body.zen').count())!=active
    p.goto(URL)
    tap('#frontLayout [data-layout="pages"]')
    tap('#start')
    wait()
    assert p.locator('body.zen.paged').count()==1
    assert screen(p)[0]==1 and screen(p)[1]>3
    check_anchor(p)
    zone(.85)
    assert screen(p)[0]==2
    check_anchor(p)
    zone(.14)
    assert screen(p)[0]==1
    go((.82*w,h*.5),(.19*w,h*.52))
    assert screen(p)[0]==2
    go((.5*w,.68*h),(.48*w,.25*h))
    assert screen(p)[0]==2 and p.locator('body.zen').count()
    go((.15*w,.43*h),(.8*w,.42*h))
    assert screen(p)[0]==1
    go((.2*w,.42*h),(.8*w,.42*h))
    assert screen(p)[0]==1
    zone(.83)
    split=None
    for i in range(2,screen(p)[1]+1):
        at=check_anchor(p)
        assert screen(p)[0]==i,(screen(p),i,p.evaluate('[document.body.className,getSelection().toString(),scrollY,visualViewport.scale]'),at)
        if at.get('ch',0)>0:
            split=i
            break
        zone(.84)
    assert split,'Expected a page break in the middle of a paragraph'
    print(' Mid-paragraph page',split,at,flush=True)
    tap('#leafMark')
    assert p.locator('#leafMark').get_attribute('aria-pressed')=='true'
    zone(.87)
    assert p.locator('#leafMark').get_attribute('aria-pressed')=='false'
    menu()
    tap('.top [data-tab=notes]')
    tap('#notesList .note')
    wait()
    assert screen(p)[0]==split
    saved=check_anchor(p)
    assert (saved['p'],saved['ch'])==(at['p'],at['ch'])
    p.reload()
    wait()
    assert screen(p)[0]==split
    assert check_anchor(p)==saved
    for x,y in [(h,w),(w,h-88),(w,h)]:
        p.set_viewport_size({'width':x,'height':y})
        p.wait_for_timeout(280)
        assert check_anchor(p)==saved
        assert p.evaluate('scrollY===0&&document.documentElement.scrollWidth<=innerWidth+1')
    menu()
    tap('#font')
    tap('#palettes [data-v=green]')
    tap('#fonts [data-v=sans]')
    tap('[data-p="font"][data-d="1"]')
    tap('[data-p="line"][data-d=".1"]')
    tap('#prefs .close')
    wait()
    assert check_anchor(p)==saved
    menu()
    tap('#deck [data-layout=scroll]')
    wait()
    assert p.locator('body.paged').count()==0
    assert p.locator('body.zen').count()==0
    assert p.evaluate('scrollY')>0
    where=progress(p)
    assert where['n']==saved['n'] and abs(where['p']-saved['p'])<=1,(where,saved)
    tap('#font')
    tap('#turnMode [data-layout=pages]')
    tap('#prefs .close')
    wait()
    assert p.locator('body.paged.zen').count()==1
    after=check_anchor(p)
    assert abs(after['p']-saved['p'])<=1,(after,saved)
    menu()
    tap('#mode')
    assert p.locator('html').get_attribute('data-palette')=='dark'
    tap('.top [data-tab=find]')
    p.locator('#query').fill('毛栗子')
    p.locator('#hits .hit mark:text-is("毛栗子")').first.wait_for()
    tap('#hits .hit')
    wait()
    assert check_anchor(p)['n']==15
    assert p.locator('article mark').first.evaluate('e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth+1}')
    menu()
    tap('#chapterAhead')
    assert check_anchor(p)['n']==16 and screen(p)[0]==1
    go((.2*w,.4*h),(.75*w,.4*h))
    assert check_anchor(p)['n']==15 and screen(p)[0]==screen(p)[1]
    go((.7*w,.42*h),(.15*w,.42*h))
    assert check_anchor(p)['n']==16 and screen(p)[0]==1
    menu()
    tap('#chapterBack')
    assert check_anchor(p)['n']==15 and screen(p)[0]==1
    menu()
    tap('#leafAhead')
    wait()
    assert screen(p)[0]==2
    tap('#leafBack')
    wait()
    assert screen(p)[0]==1
    tap('#seek')
    wait()
    assert 1<screen(p)[0]<screen(p)[1]
    resume=check_anchor(p)
    menu()
    tap('#home')
    tap('#resume')
    assert check_anchor(p)==resume
    p.keyboard.press('ArrowRight')
    wait()
    check_anchor(p)
    p.go_back()
    assert p.locator('#front').is_visible()
    p.go_forward()
    wait()
    assert p.locator('body.paged.zen').count()==1
    p.goto(URL+'#c'+str(N))
    wait()
    assert check_anchor(p)['n']==N
    p.keyboard.press('End')
    assert screen(p)[0]==screen(p)[1]
    assert p.locator('#leafEnd').text_content()==('全文完' if B['complete'] else '连载至此')
    zone(.82)
    assert p.locator('#deck').is_visible()
    assert p.locator('#leafAhead').is_disabled()
    tap('#chapterAhead')
    assert p.locator('#front').is_visible()
    tap('#frontLayout [data-layout=scroll]')
    tap('#resume')
    assert p.locator('body.paged').count()==0
    p.evaluate('scrollTo(0,0)')
    tap('#pageQuick')
    assert p.locator('body.paged').count()==1 and screen(p)[0]==1
    p.close()
    print(' Phone interactions passed.',flush=True)

def check_columns(browser):
    """Inspect rendered lines for the complete book and reflow at font extremes."""
    p=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,reduced_motion='reduce')
    observe(p)
    p.goto(URL)
    p.locator('#frontLayout [data-layout=pages]').tap()
    p.locator('#start').tap()
    p.evaluate("""() => {
      window.inspectColumns = () => {
        const $=sel=>document.querySelector(sel);
        const flow=$('#flow').getBoundingClientRect(),box=$('#stage').getBoundingClientRect();
        const step=box.width, total=+$('#seek').max, pages=new Set(), problems=[];
        let prev=-1,lines=0,prevY=-1;
        const range=document.createRange();
        for(const el of document.querySelectorAll('article p,#title')){
          range.selectNodeContents(el);
          const id=el.id;
          for(const a of range.getClientRects()){
            if (a.width<.5 || a.height<1)continue;
            const idx=Math.floor((a.left+a.width/2-flow.left)/step);
            const x=a.left-idx*step-flow.left;
            const y=a.top-flow.top;
            if((idx<prev || idx>=total || idx<0 || x < -6 || x+a.width>flow.width+6 ||
                y < -3 || a.bottom>box.bottom+3 || (prev===idx&&y+4<prevY)) && problems.length<4)
              problems.push({id,idx,x,y,w:a.width,h:a.height,prev,prevY,width:flow.width,height:box.height,total});
            prev=idx;
            prevY=y;
            pages.add(idx);
            lines++;
          }
        }
        return {total, pages:pages.size,lines,problems,compressed:box.height,width:document.documentElement.scrollWidth};
      }
    }""")
    for w,h,fs,lh,full in [(390,844,18,1.95,True),(320,568,32,2.65,False),
                           (414,896,15,1.45,False),(844,390,32,2.65,False)]:
        p.set_viewport_size({'width':w,'height':h})
        p.wait_for_timeout(220)
        p.evaluate("""([fs,lh])=>{
            document.documentElement.style.setProperty('--fs',fs+'px');
            document.documentElement.style.setProperty('--lh',lh)
        }""",[fs,lh])
        pages=lines=0
        ids=list(range(1,N+1)) if full else sorted(set([1,5,15,27,46,61,83,91,106,114,132,N-1,N]))
        for n in ids:
            p.evaluate("""n=>{
              window.dispatchEvent(new PopStateEvent('popstate',{state:{n}}))
            }""",n)
            result=p.evaluate("inspectColumns()")
            assert not result['problems'],(n,w,fs,result)
            assert result['width']==w and result['pages']==result['total'],(n,w,result)
            pages+=result['pages']
            lines+=result['lines']
            assert p.locator('article>*').evaluate_all("els=>els.map(e=>e.textContent||'* * *')")==B['chapters'][n-1]['text']
        print(f'  {len(ids)} chapters at {w}×{h} font {fs}/{lh}: {pages} pages, {lines} line fragments.',flush=True)
    p.close()

def test_offline(browser):
    p=browser.new_page(viewport={'width':360,'height':760},has_touch=True,is_mobile=True,reduced_motion='reduce')
    observe(p)
    requests=[]
    p.on('request',lambda r: requests.append(r.url))
    p.context.set_offline(True)
    p.set_content((OUT/'index.html').read_text(encoding='utf8'))
    p.locator('#frontLayout [data-layout=pages]').tap()
    p.locator('#start').tap()
    assert screen(p)[0]==1
    p.touchscreen.tap(323,450)
    assert screen(p)[0]==2
    p.locator('#leafMark').tap()
    assert p.locator('#leafMark').get_attribute('aria-pressed')=='true'
    p.touchscreen.tap(163,390)
    p.locator('#deck [data-layout=scroll]').tap()
    assert p.locator('body.paged').count()==0
    assert not requests,requests
    p.close()
    print('  Offline and blocked storage passed.',flush=True)


if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
        try:
            if 'columns' in sys.argv:
                check_columns(b)
                test_offline(b)
                assert not errors,errors
                sys.exit()
            test_phone(b,390,844)
            test_phone(b,320,568)
            test_phone(b,430,932,True)
            assert not errors,errors
        finally:
            b.close()
