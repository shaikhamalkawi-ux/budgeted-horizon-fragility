"""Download official pinned EIA source artifacts; fail closed on changed hashes."""
import argparse,hashlib,json,urllib.request
from pathlib import Path
Q=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
for x in json.loads((Q/'data/source_followup/R09_source_manifest.json').read_text()):
 f=a.raw/x['local_path'];f.parent.mkdir(parents=True,exist_ok=True)
 if not f.exists():
  tmp=f.with_suffix(f.suffix+'.part')
  req=urllib.request.Request(x['official_url'],headers={'User-Agent':'BHF academic reproducibility/0.9'})
  with urllib.request.urlopen(req,timeout=120) as r,tmp.open('wb') as z:
   while b:=r.read(1<<20):z.write(b)
  if hashlib.sha256(tmp.read_bytes()).hexdigest()!=x['sha256']:raise SystemExit('Source version/hash differs: '+str(tmp))
  tmp.replace(f)
 if hashlib.sha256(f.read_bytes()).hexdigest()!=x['sha256']:raise SystemExit('Source version/hash differs: '+str(f))
 print(x['year'],x['type'],'SHA256 OK')
