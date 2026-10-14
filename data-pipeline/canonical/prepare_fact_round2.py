from pathlib import Path
import json, sqlite3
root = Path(__file__).resolve().parents[1]
d = root / 'analysis/reports/parallel-facts-2026-10-08'
seen = {r['card_id'] for r in json.loads((root/'analysis/reports/FACT_ANSWER_ALL2536_2026-10-08.json').read_text())['records']}
seen.update(r['card_id'] for r in json.loads((d/'collected.json').read_text())['records'])
db = sqlite3.connect(f'file:{root}/canonical/cards.sqlite3?mode=ro', uri=True)
db.row_factory = sqlite3.Row
cards = [dict(r) for r in db.execute('select card_id,keyword,act,req,sub,answer from cards where excluded is null order by req,answer,keyword,card_id') if r['card_id'] not in seen]
db.close()
out = d / 'round2'
out.mkdir(exist_ok=True)
manifest = {'remaining_at_start': len(cards), 'batches': []}
for start in range(0,len(cards),50):
    n = start//50+1
    batch = cards[start:start+50]
    filename = f'assignment-{n:02}.json'
    path = out/filename
    payload = {'cards':batch}
    if path.exists(): assert json.loads(path.read_text()) == payload
    else: path.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n')
    manifest['batches'].append({'assignment':filename,'result':f'result-{n:02}.json','count':len(batch)})
assert len({r['card_id'] for r in cards}) == len(cards)
(out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'remaining':len(cards),'batches':len(manifest['batches'])}))
