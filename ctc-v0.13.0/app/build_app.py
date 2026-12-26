"""Create a standalone, offline-capable English app; no external data calls."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[1]
# Copy the unchanged historical aggregate payload when building; use versioned JSON.
payload=json.loads((root/'app/historical_aggregate.json').read_text())
examples={p.stem:json.loads(p.read_text()) for p in sorted((root/'examples').glob('*.json'))}
for v in examples.values(): # No hidden outcomes in operational UI.
    for r in v['records']:r.pop('truth',None)
template=(root/'app/template.html').read_text()
(root/'app/certification.html').write_text(template.replace('__HISTORICAL__',json.dumps(payload,separators=(',',':'))).replace('__EXAMPLES__',json.dumps(examples,separators=(',',':'))))
