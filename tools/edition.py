"""EPUB 3.3 (including an NCX for older readers), built with the standard library."""
from datetime import datetime, timezone
from html import escape as esc
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

UID = 'urn:uuid:b947cf7a-5c11-4a73-ac31-959d21adfb4f'
XML = '<?xml version="1.0" encoding="UTF-8"?>\n'
CONTAINER = XML + """<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
<rootfiles><rootfile full-path="EPUB/book.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""
CSS = """
@page {margin: 6% 5%;}
html,body {padding:0; margin:0;}
body {line-height:1.72; font-family:serif; orphans:2; widows:2;}
p {text-indent:2em; text-align:justify; margin:0.28em 0; padding:0; word-wrap:break-word;}
p.flat {text-indent:0; text-align:left; margin:0.42em 1em; line-height:1.65;}
h1,h2 {margin:0; font-weight:bold; line-height:1.42; page-break-after:avoid; break-after:avoid;}
h1 {font-size:1.55em;}
h2 {font-size:1.22em;}
a {color:inherit; text-decoration:none;}
header {padding:1.65em 0 2.15em; page-break-inside:avoid; page-break-after:avoid;}
header h1 {text-align:left; padding-left:0.45em; border-left:0.15em solid #c24a2e;}
header p, p.meta, .kicker, .stub {font-family:sans-serif; font-size:0.8em; text-indent:0;}
header p {text-align:left; margin:0.5em 0 0.75em 1.3em;}
.break, p.end {text-align:center; text-indent:0; margin:1.4em auto; font-size:0.91em;}
p.end {letter-spacing:0.2em;}
.break {letter-spacing:0.4em;}
.cover {text-align:center; text-indent:0; margin:0; padding:0;}
.cover img {width:auto; height:auto; max-height:96vh; max-width:100%; margin:0 auto;}
.front {padding:1em 4%;}
.front h1 {text-align:center; margin:1.7em auto 0.3em; font-size:2em; letter-spacing:0.14em;}
.front p {text-indent:0; margin:1.2em auto;}
.front .meta {text-align:center; margin:0 auto 3em;}
.front .navlink {text-align:center; margin:2.5em auto 0.5em;}
.pass {margin:3.5em 6% 1em; padding:0; border:0.09em solid currentColor; page-break-inside:avoid;}
.pass p {text-indent:0; text-align:center;}
.pass h1 {text-align:center; font-size:1.65em; margin:1.7em auto 2.15em; padding:0 0.2em;}
.volno {font-size:0.64em; line-height:2.6; font-weight:normal; letter-spacing:0.2em;}
.kicker {border-bottom:1px dashed currentColor; padding:0.7em 0; margin:0; letter-spacing:0.3em;}
.stub {border-top:1px dashed currentColor; padding:0.7em 0; margin:0;}
nav h1 {margin:0.65em 0 0.5em;}
nav ol {list-style:none; margin:0; padding:0;}
nav ol ol {margin:0.2em 0 1.4em 1.25em;}
nav li {padding:0.26em 0; line-height:1.45; font-size:1em;}
nav b {font-size:1.12em;}
[hidden] {display:none;}
"""


def xhtml(title, body, klass=''):
    return XML + f"""<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="zh-Hans" lang="zh-Hans">
<head><title>{esc(title)}</title><link rel="stylesheet" type="text/css" href="edition.css"/></head>
<body class="{klass}">
{body}
</body></html>"""


def chapter_page(n, c, vol, is_end):
    title = f'第{n}章　{c["name"]}'
    body = [f'<section epub:type="chapter"><header><p>{esc(vol["label"])}　{esc(vol["name"])}　·　第{n}章</p>',
            f'<h1>{esc(c["name"])}</h1></header>']
    for s in c['text']:
        if s == '* * *':
            body.append('<div class="break" role="separator">* * *</div>')
        elif s.startswith('【'):
            body.append(f'<p class="flat">{esc(s)}</p>')
        else:
            body.append(f'<p>{esc(s)}</p>')
    if is_end:
        body.append('<p class="end">全文完</p>')
    body.append('</section>')
    return title, xhtml(title, '\n'.join(body), 'chapter')


def edition(b, cover):
    """Make an offline edition. The order in the spine is the order of add_page calls."""
    name = esc(b['name'])
    mod = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    manifest, spine, parts = [], [], {}
    nav, ncx = [], []
    point_no = 0

    def add(i, filename, kind, data, prop=''):
        assert filename not in parts and data
        parts[filename] = data
        attr = f' properties="{prop}"' if prop else ''
        manifest.append(f'<item id="{i}" href="{filename}" media-type="{kind}"{attr}/>')

    def add_page(i, doc, prop=''):
        add(i, i+'.xhtml', 'application/xhtml+xml', doc, prop)
        spine.append(f'<itemref idref="{i}"/>')

    def point(src, title, nested=False):
        nonlocal point_no
        point_no += 1
        title = esc(title)
        tag = f'<a href="{src}.xhtml">{title}</a>'
        nav.append('<li><b>'+tag+'</b><ol>' if nested else '<li>'+tag+'</li>')
        ncx.append(f'<navPoint id="item{point_no}" playOrder="{point_no}"><navLabel><text>{title}</text></navLabel><content src="{src}.xhtml"/>')
        if not nested:
            ncx.append('</navPoint>')

    add('cover-image', 'cover.jpg', 'image/jpeg', cover, 'cover-image')
    add('style', 'edition.css', 'text/css', CSS)
    add_page('cover', xhtml('封面',
        f'<div epub:type="cover" class="cover"><img src="cover.jpg" alt="《{name}》封面，一条红鲤鱼驮着蓝白中巴跃出江面。"/></div>', 'cover'))
    pitch = ''.join(f'<p>{esc(p)}</p>' for p in b['description'])
    tag = '全书完' if b['complete'] else '连载中'
    add_page('title', xhtml(b['name'], f"""<section epub:type="titlepage">
<h1>{name}</h1>
<p class="meta">无限流　群像　双男主　轻喜剧</p>
{pitch}
<p class="navlink"><a href="nav.xhtml">全书目录</a>　·　<a href="c001.xhtml">开始阅读</a></p>
<p class="meta">共 {b['released']} 章　{tag}</p>
</section>""", 'front'))
    point('title', '扉页')
    for i, v in enumerate(b['volumes'], 1):
        vid = f'v{i}'
        part = v['label']+'　'+v['name']
        add_page(vid, xhtml(part, f"""<section epub:type="part" class="pass">
<p class="kicker">棉州客运</p>
<h1><span class="volno">{esc(v['label'])}</span><br/>{esc(v['name'])}</h1>
<p class="stub"><a href="c{v['from']:03d}.xhtml">第 {v['from']} — {v['to']} 章</a></p>
</section>""", 'divider'))
        point(vid, part, True)
        for j in range(v['from'],v['to']+1):
            ch = b['chapters'][j-1]
            title, doc = chapter_page(j,ch,v,b['complete'] and j==b['released'])
            cid = f'c{j:03d}'
            add_page(cid, doc)
            point(cid, title)
        nav.append('</ol></li>')
        ncx.append('</navPoint>')

    add_page('nav', xhtml('目录', f"""<nav epub:type="toc" id="toc" role="doc-toc">
<h1>目录</h1><ol>{''.join(nav)}</ol></nav>
<nav epub:type="landmarks" hidden="hidden"><h2>导航</h2><ol>
<li><a epub:type="cover" href="cover.xhtml">封面</a></li>
<li><a epub:type="titlepage" href="title.xhtml">扉页</a></li>
<li><a epub:type="toc" href="nav.xhtml">目录</a></li>
<li><a epub:type="bodymatter" href="c001.xhtml">正文</a></li>
</ol></nav>""", 'contents'), 'nav')
    add('ncx', 'toc.ncx', 'application/x-dtbncx+xml', XML+f"""<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="zh-Hans">
<head><meta name="dtb:uid" content="{UID}"/><meta name="dtb:depth" content="2"/>
<meta name="dtb:totalPageCount" content="0"/><meta name="dtb:maxPageNumber" content="0"/></head>
<docTitle><text>{name}</text></docTitle>
<navMap>{''.join(ncx)}</navMap></ncx>""")
    desc = esc('\n'.join(b['description']))
    parts['book.opf'] = XML + f"""<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="zh-Hans">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">{UID}</dc:identifier>
<dc:title>{name}</dc:title><dc:language>zh-Hans</dc:language>
<dc:description>{desc}</dc:description>
<dc:subject>长篇小说</dc:subject><dc:subject>无限流</dc:subject><dc:subject>群像</dc:subject>
<meta property="dcterms:modified">{mod}</meta>
<meta name="cover" content="cover-image"/>
</metadata>
<manifest>{''.join(manifest)}</manifest>
<spine toc="ncx" page-progression-direction="ltr">{''.join(spine)}</spine>
</package>"""
    buf = BytesIO()
    with ZipFile(buf, 'w', compression=ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr('mimetype',b'application/epub+zip',compress_type=ZIP_STORED)
        z.writestr('META-INF/container.xml',CONTAINER)
        for path, data in parts.items():
            z.writestr('EPUB/'+path,data,compress_type=ZIP_STORED if path.endswith('.jpg') else ZIP_DEFLATED)
    return buf.getvalue()
