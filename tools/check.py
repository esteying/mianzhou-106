"""Cross-check the publication formats against the manuscript, down to each paragraph."""
import base64
import json
import re
from collections import Counter
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_STORED
from make import OUT, ROOT, book


def html_and_txt(b):
    text = (OUT/'index.html').read_text(encoding='utf-8')
    payload = text.split('<script id="data" type="application/json">',1)[1].split('</script>',1)[0]
    assert json.loads(payload) == b
    cover = re.search(r'<img src="data:image/jpeg;base64,([^"]+)"',text).group(1)
    assert base64.b64decode(cover,validate=True) == (ROOT/'reader/cover.jpg').read_bytes()
    assert not re.search(r'(?:src|href)="(?:https?:)?//',text)
    lines = [x.strip() for x in (OUT/'book.txt').read_text(encoding='utf-8').splitlines() if x.strip()]
    expected = [f'《{b["name"]}》',*b['description']]
    for i, ch in enumerate(b['chapters'],1):
        vol = b['volumes'][ch['vol']]
        if i==vol['from']:
            expected.append(vol['label']+'　'+vol['name'])
        expected.extend([f'第{i}章　'+ch['name'],*ch['text']])
    expected.append('（全文完）' if b['complete'] else '（连载中）')
    assert lines==expected
    print('HTML and TXT: exact text and order; all reader assets embedded.')


def verify_epub(b):
    with ZipFile(OUT/'book.epub') as z:
        assert z.testzip() is None
        names = z.namelist()
        assert names[0]=='mimetype' and len(names)==len(set(names))
        assert z.infolist()[0].compress_type==ZIP_STORED and not z.infolist()[0].extra
        assert z.read('mimetype') == b'application/epub+zip'
        loc = ET.fromstring(z.read('META-INF/container.xml')).find('.//{*}rootfile')
        assert loc.attrib['full-path']=='EPUB/book.opf'
        opf = ET.fromstring(z.read('EPUB/book.opf'))
        assert opf.find('.//{*}title').text == b['name']
        manifest = {x.get('id'):x.get('href') for x in opf.find('{*}manifest')}
        assert sorted('EPUB/'+s for s in manifest.values())==sorted(set(names)-{'mimetype','META-INF/container.xml','EPUB/book.opf'})
        assert z.read('EPUB/'+manifest['cover-image']) == (ROOT/'reader/cover.jpg').read_bytes()
        spine = [manifest[x.get('idref')] for x in opf.find('{*}spine')]
        expected_order, titles = ['cover.xhtml','title.xhtml'], ['扉页']
        ends, pars = 0, 0
        def doc(path):
            return ET.fromstring(z.read('EPUB/'+path))
        for path in spine:
            root=doc(path)
            assert root.get('lang')=='zh-Hans'
            ids = [node.get('id') for node in root.iter() if node.get('id')]
            assert len(ids)==len(set(ids))
            for node in root.iter():
                for attr in ('src','href'):
                    if attr in node.attrib:
                        assert node.get(attr) in manifest.values(),(node.attrib,path)
        for i, ch in enumerate(b['chapters'],1):
            vol=b['volumes'][ch['vol']]
            if i==vol['from']:
                expected_order.append(f'v{ch["vol"]+1}.xhtml')
                titles.append(vol['label']+'　'+vol['name'])
            chapter_page=f'c{i:03d}.xhtml'
            expected_order.append(chapter_page)
            titles.append(f'第{i}章　'+ch['name'])
            root=doc(chapter_page)
            assert root.find('.//{*}title').text==titles[-1]
            assert root.find('.//{*}h1').text==ch['name']
            paras=[]
            for node in root.find('.//{*}section'):
                if node.tag.endswith('}header'):
                    continue
                if node.get('class')=='end':
                    ends+=1
                    assert i==b['released'] and node.text=='全文完'
                else:
                    paras.append(node.text)
            assert paras==ch['text'],i
            pars+=len(paras)
        assert ends==int(b['complete'])
        assert spine==expected_order+['nav.xhtml']
        nav=doc('nav.xhtml').find('.//{*}nav')
        anchors=nav.findall('.//{*}a')
        assert [x.get('href') for x in anchors]==expected_order[1:]
        assert [x.text for x in anchors]==titles
        ncx=doc('toc.ncx')
        assert [x.get('src') for x in ncx.findall('.//{*}content')]==expected_order[1:]
        assert [x.text for x in ncx.findall('.//{*}navLabel/{*}text')]==titles
        print('EPUB: XML, manifest, resources, spine, navigation, NCX, chapter titles,',pars,'text and scene-break elements verified.')


def check_source(b):
    sources=sorted((ROOT/'chapters').glob('*.txt'))
    assert len(sources)>=b['released']
    if b['complete']: assert len(sources)==b['released']
    titles = Counter(c['name'] for c in b['chapters'])
    repeats=[k for k,v in titles.items() if v>1]
    if repeats: print('Review recurring chapter titles:', repeats)
    for i,c in enumerate(b['chapters'],1):
        src=[x.strip() for x in sources[i-1].read_text(encoding='utf-8').splitlines() if x.strip()]
        assert src == [c['name'],*c['text']]
        assert c['text'][0]!='* * *' and c['text'][-1]!='* * *'
        for s in src:
            assert '\ufffd' not in s and not s.startswith(('#','```','TODO','待补','正文开始')),(i,s)
    print(f"{len(b['volumes'])} volumes, {b['released']} chapters, {b['count']:,} characters, {b['han']:,} Han characters.")


if __name__=='__main__':
    b=book()
    check_source(b)
    html_and_txt(b)
    verify_epub(b)
