from pathlib import Path
import sqlite3,json,re
P=Path(__file__).resolve().parents[2];O=P/'sources/original'
c=sqlite3.connect(f'file:{P}/output/historyk.db?mode=ro',uri=True);c.row_factory=sqlite3.Row
cases=[
('대전통편','대전통편 편찬','적용','편찬·완성·간행의 법전 제작 맥락이며 운영 장면이 아니다.'),
('대전회통','대전회통 편찬','적용','세 출처 모두 법전 편찬.'),
('대한국 국제','대한국 국제','보류','반포 사건과 법 조문 자체가 혼합된다. 조문에서 반포 행위를 직접 추출했다고 처리하지 않는다.'),
('무위영','무위영','보류','직책 추천·군영 직제 내용이며 창설을 직접 명시하지 않는다.'),
('속대전','속대전 편찬','적용','편찬·간행 자료와 연표 1746년 편찬 사건을 확인했다.'),
('시정 전시과','시정 전시과 제정','적용','제도를 처음 마련하여 관리에게 토지를 지급한 내용.'),
('신해통공','신해통공','유지','이름 자체가 특정 정책 시행을 가리킨다. 단행을 덧붙일 필요성이 낮다.'),
('염포 왜관','염포 왜관','보류','두 출처 모두 교역 장면이며 개항·설치 사건으로 바꾸면 원문과 달라진다.'),
('영선사','영선사','보류','청으로 가는 생도 장면. 파견 당시 왕을 묻는 관계로 다듬을지 질문과 함께 검토한다.'),
('육영공원','육영공원','보류','학생·교사·교사 초빙 장면이다. 설립 행위가 직접 추출되는 출처는 없다.'),
('전민변정도감','전민변정도감','보류','신돈의 책임자·판사 취임, 설치 건의, 농민의 호소가 혼합된다.'),
('전분6등법','전분6등법','보류','공법 확정 자료에 토지 비옥도와 풍흉이 함께 있다. 전분6등법만의 제정으로 축소할지 연분9등법 관계와 함께 판단한다.'),
('정계·계백료서','정계·계백료서 저술','적용','모든 출처가 지어 관리 규범을 제시하거나 반포한 내용.'),
('정동행성','정동행성','보류','설치 배경과 회의하는 관리 장면이 혼합된다.'),
('정방','정방','보류','설치 주체는 원문상 최우다. 고종은 당시 왕이므로 질문 관계 보완을 먼저 한다.'),
('지계아문','지계아문 설치','적용','설치했다는 선택지.'),
('계해약조','계해약조 체결','적용','모든 출처가 무역 규모를 규정한 약조 체결 맥락.'),
('기유약조','기유약조 체결','적용','두 출처 모두 체결을 통한 무역 재개.'),
('기유각서','기유각서','보류','사법권 박탈 사건이다. 순종이 이를 실시했다는 관계로 오해되지 않도록 질문부터 확인한다.'),
('경기도한정 대동법','경기도 대동법 시행','적용','두 출처 모두 경기도 한정 시행을 명시한다. 전국 시행으로 범위를 넓히지 않는다.'),
('상수리 제도','상수리 제도 시행','적용','실시·시행을 통해 지방 세력을 견제하는 정책 맥락. 최초 시행이라고 단정하는 표현은 넣지 않는다.'),
('을사늑약','을사늑약','보류','연표상의 사건 경계다. 당시 왕과 체결 주체의 역할을 구분하고 연표 단서를 유지한다.'),
('을사의병','을사의병','유지','사건·활동 이름 자체다. 원문 민종식의 홍주성 점령을 고종의 행위처럼 재작성하지 않는다.'),
('태봉','태봉','보류','건국 인물 연결이 핵심이다. 국가명을 사건으로 바꾸기보다 세운 인물을 묻는 관계가 맞는지 판단한다.'),
('포츠머스 조약','포츠머스 조약','보류','원문은 러시아·일본과 전쟁 종결 관계다. 고종을 조약 체결 주체로 읽게 하는 표현을 피한다.'),
('황국 중앙 총상회','황국 중앙 총상회','보류','창립이 명시되지만 고종이 창립했다는 근거는 아니다. 당시 왕 질문으로 구분해야 한다.'),
('훈련도감','훈련도감 창설','적용','네 출처 모두 삼수병 구성 군영의 창설·설치.'),
('보안회','보안회','보류','조직 행위는 있으나 고종이 직접 조직했다는 내용은 아니다. 당시 왕 관계를 점검한다.')]
store=json.loads((P/'analysis/review_edits.json').read_text())['entries'];lines=['# 4차 원문 검토 및 실제 적용','','28장 검토: 11장 적용, 2장 유지, 15장 보류. 남은 원문 확인 대기 135장.','', '검토 범위는 연결된 원본 문제 JSON이며 PDF 이미지 재검수나 역사 사실 전체 검증을 뜻하지 않는다. 유지·보류 카드의 데이터는 변경하지 않았다.',''];n=0
for old,new,status,why in cases:
 r=c.execute("select * from cards where keyword=? and req='실시한 국왕' and coalesce(excluded,'')=''",(new,)).fetchone();assert r
 ss=list(c.execute('select * from card_sources where card_id=? order by map_id',(r['card_id'],)));n+=len(ss)
 note=next((v.get('note','') for v in store.values() if v.get('after',{}).get('키워드')==new and v['after'].get('요구조건')==r['req'] and v['after'].get('정답')==r['answer']),'')
 lines += [f'## {old} — {status}','',f'- 현재: {new} + {r["req"]} → {r["answer"]}',f'- ID: `{r["card_id"]}`',f'- 판단: {why}',f'- 사용자 메모: {note or "없음"}','']
 for s in ss:
  q=next(q for q in json.loads((O/f'{s["session"]}.json').read_text()) if int(q['number'])==s['qnum']);slot=s['slot'];opts=q.get('statements') or q.get('options',[])
  t=opts[slot-1] if slot else {k:q[k] for k in ['passage-origin','timeline'] if q.get(k)}
  lines.append(f'- `{s["map_id"]}`: '+json.dumps(t,ensure_ascii=False))
 lines.append('')
(O/'EVENT_KEYWORD_FOURTH_PASS_2026-10-02.md').write_text('\n'.join(lines))
log=(O/'EVENT_KEYWORD_APPLIED_2026-10-02.md').read_text();ids=re.findall(r'^\| ([a-f0-9]{12}) \| ([a-f0-9]{12}) \|',log,re.M);assert len(ids)==39
assert c.execute('select count(*) from cards').fetchone()[0]==2693
assert c.execute('pragma integrity_check').fetchone()[0]=='ok'
for old,new in ids:assert c.execute('select count(*) from cards where card_id=?',(new,)).fetchone()[0]==1
with (O/'README.md').open('a') as f:f.write(f'''\n\n## 2026-10-02 — 4차 검토·수정 (누적 39장 적용)\n\n- [4차 원문 검토](EVENT_KEYWORD_FOURTH_PASS_2026-10-02.md): 28장, {n}개 연결 원문 확인. 11장 실제 적용, 2장 이름 유지, 15장 질문 관계·출처 혼합 등으로 보류.\n- 대전통편 편찬, 대전회통 편찬, 속대전 편찬, 시정 전시과 제정, 정계·계백료서 저술, 지계아문 설치, 계해약조 체결, 기유약조 체결, 경기도 대동법 시행, 상수리 제도 시행, 훈련도감 창설을 반영했다.\n- [누적 적용 39장 및 ID 대응](EVENT_KEYWORD_APPLIED_2026-10-02.md). 카드 총수 2,693장 유지, 의도한 이름·ID 이외의 DB 값과 사용자 메모·상태·출처·학습 순서 보존 검사 통과.\n- 258장 후보의 최신 현황: 적용 39, 사건화 불필요/유지 49, 질문·관계 우선 10, 보류 25, 원문 확인 대기 135. 기존 선별표는 이전 상태의 스냅샷이다.\n''')
print({'reviewed':28,'sources':n,'applied_this_turn':11,'applied_total':39,'remaining':135})
