"""Build a self-contained reader from the edited manuscript."""
from pathlib import Path
import json,base64,re,os
from edition import edition
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'dist'
OUT.mkdir(exist_ok=True)
def put(path,content):
    p=path.with_suffix(path.suffix+'.new')
    p.write_bytes(content if isinstance(content,bytes) else content.encode('utf-8'))
    os.replace(p,path)
def read(path):
    return (ROOT/path).read_text(encoding='utf-8')
def book():
    b=json.loads(read('book.json'))
    N=b['released'];V=b['volumes'];C=[];total=0;han=0
    for i,v in enumerate(V):
        v['label']='卷'+('一二三四五六七八九十'[i] if i<10 else str(i+1))
        v['to']=V[i+1]['from']-1 if i+1<len(V) else N
        assert 0<v['from']<=v['to']<=N
        for n in range(v['from'],v['to']+1):
            assert n==len(C)+1
            title,*text=[t.strip() for t in read('chapters/%03d.txt'%n).splitlines() if t.strip()]
            assert title and len(text)>4
            content=''.join(x for x in text if x!='* * *')
            wc=len(re.sub(r'\s','',content));han+=len(re.findall('[\u3400-\u9fff]',content))
            C.append(dict(name=title,text=text,vol=i,count=wc,before=total))
            total+=wc
    b.update(count=total,han=han,chapters=C)
    return b
def build(b):
    payload=json.dumps(b,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    cover=base64.b64encode((ROOT/'reader'/'cover.jpg').read_bytes()).decode()
    html=(read('reader/template.html')
          .replace('/*@@CSS@@*/',read('reader/styles.css'))
          .replace('/*@@JS@@*/',read('reader/pages.js')+'\n'+read('reader/reader.js'))
          .replace('@@COVER@@',cover).replace('@@BOOK@@',payload))
    assert '@@' not in html and '<script id="data"' in html
    put(OUT/'index.html',html)
    txt=['《'+b['name']+'》','',*b['description'],'','']
    for i,c in enumerate(b['chapters'],1):
        v=b['volumes'][c['vol']]
        if v['from']==i:txt.extend(['',v['label']+'　'+v['name'],''])
        txt.extend([f'第{i}章　'+c['name'],''])
        for p in c['text']:
            txt.append('　　'+p)
        txt.extend(['',''])
    txt.append('（全文完）' if b['complete'] else '（连载中）')
    put(OUT/'book.txt','\r\n'.join(txt)+'\r\n')
    put(OUT/'book.epub',edition(b,(ROOT/'reader'/'cover.jpg').read_bytes()))
    print('%d chapters · %d non-space chars · %d Han characters'%(len(b['chapters']),b['count'],b['han']))
if __name__=='__main__':build(book())
