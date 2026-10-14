"""Generate disjoint factual-review assignments without changing cards."""
from pathlib import Path
import json, sqlite3, hashlib
root = Path(__file__).resolve().parents[1]
out = root / 'analysis/reports/parallel-facts-2026-10-08'
out.mkdir(exist_ok=True)
ledger = json.loads((root / 'analysis/reports/FACT_ANSWER_ALL2536_2026-10-08.json').read_text())
dbpath = root / 'canonical/cards.sqlite3'
assert hashlib.sha256(dbpath.read_bytes()).hexdigest() == ledger['database_sha256']
db = sqlite3.connect(f'file:{dbpath}?mode=ro', uri=True)
db.row_factory = sqlite3.Row
seen = {r['card_id'] for r in ledger['records']}
cards = [dict(r) for r in db.execute('select card_id,keyword,act,req,sub,answer from cards where excluded is null order by req,answer,keyword,card_id') if r['card_id'] not in seen]
db.close()
manifest = {'database_sha256': ledger['database_sha256'], 'previously_reviewed': len(seen), 'assigned': len(cards), 'shards': []}
for i in range(6):
    batch = cards[len(cards)*i//6:len(cards)*(i+1)//6]
    filename = f'assignment-{i+1:02}.json'
    (out / filename).write_text(json.dumps({'cards': batch}, ensure_ascii=False, indent=2)+'\n')
    manifest['shards'].append({'assignment': filename, 'count': len(batch), 'result': f'result-{i+1:02}.json'})
assert len({c['card_id'] for c in cards}) == len(cards) == ledger['remaining']
(out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n')
print(json.dumps(manifest, ensure_ascii=False))
