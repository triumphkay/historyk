from pathlib import Path
import json
root = Path(__file__).resolve().parents[1]
d = root/'analysis/reports/parallel-facts-2026-10-08'
all_records = json.loads((root/'analysis/reports/FACT_ANSWER_ALL2536_2026-10-08.json').read_text())['records'] + json.loads((d/'ALL_PROGRESS.json').read_text())['records']
suspects = [r for r in all_records if r['verdict'] != '정답 타당']
assert len({r['card_id'] for r in suspects}) == len(suspects)
out = d/'integration-audit'; out.mkdir(exist_ok=True)
manifest = {'scope':'1차 정답 타당 이외의 판정 전수 재확인. 마지막 미검토 38장의 새 의심 항목은 후속 추가 필요.', 'count':len(suspects),'batches':[]}
for i in range(5):
    rows = suspects[len(suspects)*i//5:len(suspects)*(i+1)//5]
    assert len(rows) <= 50
    name = f'assignment-{i+1:02}.json'
    payload = {'records':rows}
    p = out/name
    if p.exists(): assert json.loads(p.read_text()) == payload
    else: p.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n')
    manifest['batches'].append({'assignment':name,'result':f'result-{i+1:02}.json','count':len(rows)})
(out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(manifest,ensure_ascii=False))
