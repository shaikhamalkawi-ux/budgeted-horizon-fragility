"""Fast second reader for the frozen EIA XLSX XML dialect.
Fails closed for nonstandard relevant cells, verifies all expected fields.
"""
import re,html
from fast_xlsx_r09 import Workbook as XMLWorkbook
ROW=re.compile(rb'<row\b[^>]*?\br="(\d+)"[^>]*?(?:/>|>(.*?)</row>)',re.S)
ALL=re.compile(rb'<c r="([A-Z]+)\d+"([^>]*?)(?:/>|>(.*?)</c>)',re.S)
TYPE=re.compile(rb'\bt="([^"]+)"'); VALUE=re.compile(rb'<v>(.*?)</v>',re.S);TXT=re.compile(rb'<t(?:\s[^>]*)?>(.*?)</t>',re.S)
class Workbook(XMLWorkbook):
 def decode_raw(self,attrs,body):
  if not body:return None
  if b'<f' in body:raise ValueError('Formula in relevant cell')
  tt=TYPE.search(attrs);t=tt.group(1) if tt else b'n';v=VALUE.search(body)
  if t==b'inlineStr':return ''.join(html.unescape(x.decode()) for x in TXT.findall(body))
  if v is None:return None
  v=v.group(1)
  if t==b's':return self.ss[int(v)]
  if t==b'n':return float(v) if b'.' in v or b'e' in v or b'E' in v else int(v)
  if t in (b'str',b'b',b'e',b'd'):return html.unescape(v.decode())
  raise ValueError(t)
 def selected(self,t,headers,fields):
  mapping=None;pattern=None
  xml=self.z.read(self.paths[t]);assert b'<sheetData>' in xml
  for match in ROW.finditer(xml):
   j=int(match.group(1));body=match.group(2) or b''
   if mapping is None:
    cells={c.group(1):self.decode_raw(c.group(2),c.group(3)) for c in ALL.finditer(body)}
    if all(x in cells.values() for x in headers):
     mapping={k:v for k,v in cells.items() if v in fields}
     assert headers<=set(mapping.values())
     pattern=re.compile(rb'<c r="('+b'|'.join(mapping)+rb')\d+"([^>]*?)(?:/>|>(.*?)</c>)',re.S)
    if j>7 and mapping is None:raise ValueError('missing header '+t)
   else:
    d={mapping[c.group(1)]:self.decode_raw(c.group(2),c.group(3)) for c in pattern.finditer(body)}
    yield j,d
  assert mapping is not None
