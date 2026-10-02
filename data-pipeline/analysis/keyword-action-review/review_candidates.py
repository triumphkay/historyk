"""Read-only candidate refinement. Writes reports only, never learning data."""
from pathlib import Path
import sqlite3,json,collections,hashlib
P=Path(__file__).resolve().parents[2]; O=P/'sources/original'
db=sqlite3.connect(f'file:{P}/output/historyk.db?mode=ro',uri=True); db.row_factory=sqlite3.Row
cards={r['card_id']:dict(r) for r in db.execute('select * from cards')}
store=json.loads((P/'analysis/review_edits.json').read_text())['entries']
notes={tuple(v.get('after',{}).get(k,'') for k in ['키워드','요구조건','정답']):v for v in store.values()}
rows=[]
for l in (O/'EVENT_KEYWORD_SCREENING_2026-10-02.md').read_text().splitlines():
 a=[x.strip() for x in l.split('|')]
 if len(a)>10 and a[5]=='행위 보완 후보': rows.append(a)
# Explicit judgments after reading the compact 258-card list.
already=set('3당 합당|강제 동원|경의선 복원|고구려의 신라 구원|고려 귀부|동모산 개국|미소 공동 위원회 무기 휴회|사유 재산·계급 발생|서울 진공 작전|원 황녀 혼인·겁령구 입국|위화도 회군|인천 상륙 작전|임시정부 광저우 청사 이전|태형 집행 헌병 경찰|토지 조사 사업|폐모살제|한국 민주당 창당|회사령 공포|거란 적대|고구려 구원요청|교복 자율화|안동도호부 요동 이전|양원제 국회 탄생|한일 국교 정상화 반대|남북 협상'.split('|'))
era_names=set('공녀|덕대|도고|만상|보부상|상품 화폐 경제|서당 교육|세책가|송상·송방|문민정부|안동 김씨|응방|전기수|촌락문서|헌병 경찰제|황국 신민 체조|경강상인|사개치부법|송상|신흥 무인 세력|울주 대곡리 반구대|향전'.split('|'))
roles=set('9재 학당|계백의 결사대|교정별감|수양대군|진성대군|해동삼국|을파소|유교 3대문제|관세주권|일본 치외법권'.split('|'))
new={
'과거제':('보완 근거 확인','고려 과거제 도입','대부분 처음 시행·도입. 75-15③은 쌍기의 도입 건의이므로 건의자와 실시한 왕을 구분한다. 단순 과거제 실시보다 도입이 광종과의 관계를 명확히 한다.'),
'균역법':('혼합 출처 보류','','제정·시행뿐 아니라 균역청 설치, 치적 언급, 균역사실 소개가 함께 있다. 설치·시행을 모든 원문에서 직접 추출한 것으로 표시하지 않는다.'),
'노비안검법':('보완 근거 확인','노비안검법 실시','실시·시행·왕의 안검 명령 또는 해당 정책의 목적·효과다. 원문 근거는 시행 행위와 목적·효과를 구별해 보존한다.'),
'동시전':('보완 근거 확인','동시전 설치','11개 출처 모두 시장 감독 관청을 설치한 내용이다.'),
'진대법':('보완 근거 확인','진대법 실시','세 출처 모두 실시·시행이며 을파소 등용·건의와 연결된다.'),
'직전법':('보완 근거 확인','직전법 도입','과전 폐지 후 현직 관리에게 주는 제도의 설치·제정·시행이다. 일반 운영 시기보다 도입을 묻는다.'),
'초계문신제':('보완 근거 확인','초계문신제 시행','문신 재교육을 위한 실시·시행·운영이다. 처음 설치라고 범위를 과도하게 좁히지 않는다.'),
'태학':('보완 근거 확인','태학 설립','네 출처 모두 인재 양성을 위한 설립이다.'),
'혜민국':('혼합 출처 보류','','65-9③은 약을 받아 가는 환자, 74-15④는 설치다. 환자 장면을 예종의 설치 행위로 치환하지 않는다.'),
'홍문관':('혼합 출처 보류','','집현전을 계승한 설치와 예문관 직제 분리·이관 및 경연 운영이다. 단순 설치보다 기능·직제 개편을 포함한 관계 검토가 필요하다.'),
'화통도감':('보완 근거 확인','화통도감 설치','다섯 출처 모두 설치·두었다는 표현과 화포 제작이다. 건의자는 최무선, 설치 당시 왕은 우왕이다.'),
'흑창':('중복·혼합 보류','','설치 출처가 대부분이나 74-17②는 곡식 대출 이용 장면이다. 흑창 설치라는 기존 카드도 있어 일괄 이름 변경 또는 새 카드 추가를 하지 않는다.'),
}
cache={}; details=[];results=[]
for a in rows:
 x=cards[a[1]];k=x['keyword'];e=notes.get((k,x['req'],x['answer']),{}); prop='';evidence='카드 단위 의미 판단';status='원문 확인 대기';reason='행위를 특정해야 하는지 출처 확인 필요; 설치·제정으로 자동 보완하지 않음'
 if k in already:status='사건화 불필요';reason='이미 행위·사건 자체를 표현한다. 기존 자동 선별의 누락어 때문에 후보가 된 사례; 정답/관계 정확성은 별도다.'
 elif k in era_names and x['req']=='해당 시대':status='사건화 불필요';reason='시대의 사회상·제도·인물군·자료를 식별하는 명사 단서다. 시대 특징 관계에 설치 행위를 강제할 필요가 없다.'
 elif k in roles:status='질문·관계 우선';reason='주체·소속·당시 왕 또는 구체적 활동이 불명확하다. 이름 뒤에 설치·시행을 붙이는 것으로 해결하지 않는다.'
 elif a[6]=='이전 원문 대조 근거 재사용':status='기존 보완 근거 있음';prop=a[7];reason='기존 대조 보고서의 제안. 기존 동일 카드·메모·정책 단계 충돌을 적용 전에 확인한다.';evidence='기존 원문 검토'
 if x['req']=='실시한 국왕' and k in new:
  status,prop,reason=new[k];evidence='이번 연결 원문 전체 대조'
  ss=[dict(r) for r in db.execute('select * from card_sources where card_id=? order by map_id',(x['card_id'],))]
  details += [f'### {k}', '',f'- ID: `{x["card_id"]}` / 정답: {x["answer"]} / 출처 {len(ss)}곳',f'- 판단: {status} / 제안: {prop or "일괄 변경 안 함"}',f'- 이유: {reason}',f'- 기존 상태: {e.get("status","미검토")} / 메모: {e.get("note") or "없음"}','']
  for s in ss:
   ses=s['session']
   if ses not in cache:cache[ses]={int(q['number']):q for q in json.loads((O/f'{ses}.json').read_text())}
   q=cache[ses][s['qnum']];slot=s['slot'];opts=q.get('statements') or q.get('options',[])
   content=opts[slot-1] if slot else {k:q.get(k) for k in ['passage-origin','timeline'] if q.get(k)}
   details.append(f'- [{ses}회 {s["qnum"]}번]({ses}.json), `{s["map_id"]}`: '+json.dumps(content,ensure_ascii=False))
  details.append('')
 # Detect exact proposed identity collision; never automatically merge.
 same=[v for v in cards.values() if prop and v['keyword']==prop and v['req']==x['req'] and v['answer']==x['answer'] and v['card_id']!=x['card_id']]
 if same:status='중복 보류';reason+=' 같은 키워드·요구조건·정답의 기존 카드: '+','.join(v['card_id'] for v in same)
 results.append((x,status,prop,reason,evidence,e))
counts=collections.Counter(r[1] for r in results)
report=['# 행위 보완 후보 258장 재판단','','2026-10-02','', '## 이번에 한 일','', '258장 전체의 짧은 카드 목록을 읽고, 자동 선별에서 과하게 잡힌 행위 표현과 시대 특징 명사를 분리했다. 그중 12장은 연결된 원문을 모두 대조했다. 나머지 원문 확인 대기는 수정 확정이 아니다. 원문 대조는 원본 문제 JSON 기준이며 PDF 이미지 재검수는 아니다.','', '**실제 학습 데이터 수정은 아직 없다.** 기존 메모·확인 상태·학습제외를 유지한다. 아래는 적용 전 판정이다.','', '| 재판단 | 수 |','|---|---:|']+[f'| {k} | {v} |' for k,v in counts.items()]
report+=['','## 258장 처리 목록','','| ID | 등급 | 키워드 | 요구조건 → 정답 | 재판단 | 제안 | 이유 | 근거 수준 | 기존 메모 |','|---|---|---|---|---|---|---|---|---|']
def esc(v):return str(v or '').replace('|','／').replace('\n',' / ')
for x,s,p,r,b,e in results:report.append('| '+' | '.join(map(esc,[x['card_id'],x['tier'],x['keyword'],x['req']+' → '+x['answer'],s,p,r,b,e.get('note')]))+' |')
report+=['','## 이번에 원문을 대조한 12장','']+details
path=O/'EVENT_KEYWORD_SECOND_PASS_2026-10-02.md';path.write_text('\n'.join(report)+'\n')
print(dict(counts));print('new source mappings',sum(len(list(db.execute('select 1 from card_sources where card_id=?',(x['card_id'],)))) for x,*rest in results if x['req']=='실시한 국왕' and x['keyword'] in new))
