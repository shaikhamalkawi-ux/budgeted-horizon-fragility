"""Check all reproduced historical outputs against the frozen original SHA-256 values."""
from pathlib import Path
import argparse,json,hashlib
p=argparse.ArgumentParser();p.add_argument('--replay',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];qa=json.loads((root/'qa/public_historical_replay_QA.json').read_text())
for row in qa['checked_files']:
    f=a.replay/row['file']
    assert f.is_file(),f'Missing: {f}'
    got=hashlib.sha256(f.read_bytes()).hexdigest()
    assert got==row['sha256'],f'Mismatch: {f.name}'
    print('PASS',f.name)
print(f"{len(qa['checked_files'])}/{len(qa['checked_files'])} byte-identical to original R12.")
