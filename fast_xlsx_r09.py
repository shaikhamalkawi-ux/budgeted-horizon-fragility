"""Streaming XLSX selected-column reader. Independent of openpyxl's row parser.
Public EIA xlsx files use shared strings or inline strings and literal numeric cells.
No formulas interpreted. Unsupported/date/boolean types in relevant columns raise.
"""
import posixpath,zipfile,re
from lxml import etree as E
NS='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}';R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
def clear(e):
    e.clear()
    while e.getprevious() is not None:del e.getparent()[0]
class Workbook:
    def __init__(self,p):
        self.z=zipfile.ZipFile(p)
        wb=E.fromstring(self.z.read('xl/workbook.xml'));rels=E.fromstring(self.z.read('xl/_rels/workbook.xml.rels'))
        rm={r.get('Id'):r.get('Target') for r in rels}
        self.paths={s.get('name'):posixpath.normpath(rm[s.get(R+'id')].lstrip('/') if rm[s.get(R+'id')].startswith('/') else posixpath.join('xl',rm[s.get(R+'id')])) for s in wb.findall('.//'+NS+'sheet')}
        self.ss=[]
        if 'xl/sharedStrings.xml' in self.z.namelist():
            with self.z.open('xl/sharedStrings.xml') as f:
                for _,s in E.iterparse(f,events=('end',),tag=NS+'si'):
                    self.ss.append(''.join(t.text or '' for t in s.iter(NS+'t')));clear(s)
    def decode(self,c):
        t=c.get('t','n');v=c.findtext(NS+'v')
        if c.find(NS+'f') is not None:raise ValueError('Unexpected formula in relevant EIA cell')
        if t=='inlineStr':return ''.join(x.text or '' for x in c.iter(NS+'t'))
        if v is None:return None
        if t=='s':return self.ss[int(v)]
        if t=='str':return v
        if t=='n':return float(v) if any(k in v for k in '.eE') else int(v)
        if t in ('b','e','d'):return v
        raise ValueError(t)
    def selected(self,t,headers,fields):
        mapping=None
        with self.z.open(self.paths[t]) as f:
            for _,r in E.iterparse(f,events=('end',),tag=NS+'row'):
                j=int(r.get('r'))
                if mapping is None:
                    cells={re.match(r'[A-Z]+',c.get('r')).group():self.decode(c) for c in r if c.tag==NS+'c'}
                    if all(x in cells.values() for x in headers):
                        mapping={k:v for k,v in cells.items() if v in fields}
                    if j>7 and mapping is None:raise ValueError(f'header not found {t}')
                else:
                    d={}
                    for c in r:
                        if c.tag!=NS+'c':continue
                        k=re.match(r'[A-Z]+',c.get('r')).group()
                        if k in mapping:d[mapping[k]]=self.decode(c)
                    yield j,d
                clear(r)
        assert mapping is not None
    def close(self):self.z.close()
