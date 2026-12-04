"""Build the standalone catalogue without reverting the approved interface."""
import json
import re
from pathlib import Path
from collect import apply_archive, apply_market_policy

ROOT = Path(__file__).resolve().parent
template = (ROOT / 'catalogue-template.html').read_text()
data = json.loads((ROOT / 'catalog.json').read_text())
domains = json.loads((ROOT / 'domains.json').read_text())
registry = {entry['repo']: entry for entry in json.loads((ROOT / 'registry.json').read_text())}
data['catalogUrl'] = json.loads((ROOT / 'settings.json').read_text()).get('catalogUrl')
assert set(domains) <= {r['repo'] for r in data['tokens']}, 'unknown repository in domains'
assert all(re.fullmatch(r'https?://[a-z0-9.-]+\.ton(?:\.run)?(?:/[^\s]*)?', url, re.I) for url in domains.values()), 'invalid TON domain URL'
for row in data['tokens']:
    row['domain'] = domains.get(row['repo'])
    apply_archive(row, registry.get(row['repo'], {}))
    apply_market_policy(row, registry.get(row['repo'], {}))
marker = '<script type="application/json" id="catalog-data">__CATALOG_PAYLOAD__</script>'
assert template.count(marker) == 1, 'expected one catalogue payload marker'
payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False).replace('<', '\\u003c')
html = template.replace(marker, marker.replace('__CATALOG_PAYLOAD__', payload), 1)
assert '__CATALOG_PAYLOAD__' not in html
assert 'id="lang"' in html and 'trade-buy' in html and 'id="filter"' not in html
target = ROOT / 'index.html'
temp = target.with_suffix('.tmp')
temp.write_text(html)
temp.replace(target)
print('Built', len(data['tokens']), 'projects;', len(html.encode()), 'bytes')
