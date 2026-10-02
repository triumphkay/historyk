from pathlib import Path
import sqlite3,json,re,collections
P=Path(__file__).resolve().parents[2];O=P/'sources/original'
c=sqlite3.connect(f'file:{P}/output/historyk.db?mode=ro',uri=True);c.row_factory=sqlite3.Row
applied={'국가 인권 위원회':'국가 인권 위원회 설립','농지 개혁법':'농지 개혁법 제정','반민족 행위 처벌법':'반민족 행위 처벌법 제정','토지 조사령':'토지 조사령 제정','거창 사건 특별 조치법':'거창 사건 특별 조치법 제정','진실·화해를 위한 과거사 정리 기본법':'진실·화해를 위한 과거사 정리 기본법 제정','친일 반민족 행위 진상 규명 위원회':'친일 반민족 행위 진상 규명 위원회 출범','호포제':'호포제 시행'}
keep={
'국민 징용령':'공포 이후와 강제 동원 생활상을 포괄하는 시대 단서. 공포 한 사건으로 좁히지 않는다.',
'1차 조선 교육령':'법의 제정·시행·교육 내용과 연표가 함께 있다. 시대 정책 이름을 유지한다.',
'조선 태형령':'제정·공포·시행·적용 사례를 포괄한다. 시대 식별 단서로 이름 유지.',
'여자 정신 근로령':'공포와 여성 강제 동원 사례가 함께 있다. 공포만으로 통일하지 않는다.',
'조선 사상범 예방 구금령':'제정·공포·시행의 여러 단계가 있으나 같은 통치 시기 정책을 묻는다. 이름을 유지한다.',
'모내기법':'확산·이모작과 실제 농업 장면이 섞인다. 전부 확산 사건으로 바꾸지 않는다.',
'설점수세제':'민간 광산 개발을 허용하는 제도 시행이라는 뜻이 원문에 일관되며 조선 후기 경제 특징을 묻는 데 명칭만으로 충분하다.',
'삼백 산업':'원조 물자 가공 산업이라는 시대 경제 특징이다. 발달을 붙여도 구별력이 크게 늘지 않아 유지한다.',
'긴급 조치':'제4호·제9호 및 탄압 사례가 혼합된다. 특정 호의 발동 사건으로 합치지 않는다.',
'보도 지침':'언론 통제 수단이라는 의미가 핵심이다. 문건·하달·통제 사례를 유지한다.',
'미곡 공출제':'시행과 쌀 공출 포스터를 통한 생활상이 함께 있다. 시대 정책 명칭으로 유지한다.',
'애국반':'조직과 반장의 홍보·통제 활동이 혼합된다. 시대의 조직 특징 명칭으로 유지한다.'}
hold={
'국민 기초 생활 보장법':'시행 선택지와 기초 생활 보장 제도라는 목록 단서가 혼합된다. 법 제정/시행과 제도 운영을 구분할지 보류.',
'금융 실명제':'긴급 명령 시행과 은행원 신분증 요구라는 운영 장면이 섞인다. 후자의 장면만으로 특정 정부를 확정하는지 확인 필요.',
'노사정 위원회':'구성·출범은 명확하나 정부 구분과 대통령 취임 전후의 정확한 날짜 관계를 검증한 뒤 반영한다.',
'최저 임금제':'실제 원문은 최저 임금법 제정과 위원회 설치·심의다. 최저 임금제 시행으로 일괄 바꾸지 않는다.',
'중앙정보부':'창설과 이후 탄압 사건이 혼합된다. 최초 창설 시점과 정부 범위도 별도 확인한다.',
'국가 보위 비상 대책 위원회':'설치·구성 행위는 명확하나 사건 시점과 정부 분류를 별도로 확인한 뒤 반영한다.',
'남북 기본 합의서':'채택·서명·교환을 구분한다. 채택 하나로 모든 출처를 덮지 않는다.',
'남북 조절 위원회':'구성·발족과 운영 합의가 섞여 있다. 운영 합의를 창설 사건으로 바꾸지 않는다.',
'국가 총동원법':'제정·시행과 전시 동원 일반 장면이 혼합되며, 일부 원문에는 법명이 직접 없다. 출처별 추출 타당성도 확인 필요.',
'신문지법':'제정·공포는 명확하지만 고종/순종 교체 시기의 정확한 날짜와 요구조건을 확인한 뒤 적용한다.',
'남면북양':'원문은 대공황 이후 농촌 정책을 가리킨다. 문화통치기/민족말살기 경계를 명확히 확인해야 한다.',
'치안 유지법':'제정·공포와 적용 장면이 혼합된다. 적용이 제정 시기에만 해당하지 않으므로 시기 한정이 필요한지 보류.'}
order=list(applied)+list(keep)+list(hold);assert len(order)==32
lines=['# 5차 시대 카드 검토·수정','','32장: 8장 적용, 12장 유지, 12장 보류. 연결 원본 JSON을 대조했으며 PDF 이미지 재검수는 아니다.','', '단순히 법·기관이라는 이유만으로 제정·설립을 붙이지 않는다. 특정 정부를 묻는 경우 사건의 시점과 운영 시점을 구별한다. 보류 항목의 역사적 오류를 확정한 것은 아니다.',''];n=0
reviews=json.loads((P/'analysis/review_edits.json').read_text())['entries']
for old in order:
 new=applied.get(old,old);r=c.execute("select * from cards where keyword=? and req='해당 시대' and coalesce(excluded,'')=''",(new,)).fetchone();assert r
 status='적용' if old in applied else '유지' if old in keep else '보류'
 why=keep.get(old) or hold.get(old) or '연결 원문에서 제정·설립·출범·시행을 확인했다. 기존 정답과 관계는 보존하고 핵심 행위를 보완했다.'
 e=next((v for v in reviews.values() if v['after']['키워드']==new and v['after']['요구조건']==r['req'] and v['after']['정답']==r['answer']),{})
 lines += [f'## {old} — {status}','',f'- 현재: {new} → {r["answer"]}',f'- ID: `{r["card_id"]}`',f'- 이유: {why}',f'- 사용자 메모: {e.get("note") or "없음"}','']
 for s in c.execute('select * from card_sources where card_id=? order by map_id',(r['card_id'],)):
  n+=1;q=next(q for q in json.loads((O/f'{s["session"]}.json').read_text()) if int(q['number'])==s['qnum']);slot=s['slot'];opts=q.get('statements') or q.get('options',[])
  t=opts[slot-1] if slot else {k:q[k] for k in ['passage-origin','timeline'] if q.get(k)}
  lines.append(f'- `{s["map_id"]}`: '+json.dumps(t,ensure_ascii=False))
 lines.append('')
(O/'EVENT_KEYWORD_FIFTH_PASS_2026-10-02.md').write_text('\n'.join(lines))
log=(O/'EVENT_KEYWORD_APPLIED_2026-10-02.md').read_text();ids=re.findall(r'^\| ([a-f0-9]{12}) \| ([a-f0-9]{12}) \|',log,re.M);assert len(ids)==47
assert c.execute('select count(*) from cards').fetchone()[0]==2693
assert c.execute('pragma integrity_check').fetchone()[0]=='ok'
for old,new in ids:assert c.execute('select count(*) from cards where card_id=?',(new,)).fetchone()[0]==1
with (O/'README.md').open('a') as f:f.write(f'''\n\n## 2026-10-02 — 5차 시대 카드 검토 (누적 47장 적용)\n\n- [5차 상세](EVENT_KEYWORD_FIFTH_PASS_2026-10-02.md): 32장, {n}개 연결 원문 대조. 8장 적용, 12장 이름 유지, 12장 시점·출처 혼합 등으로 보류.\n- 국가 인권 위원회 설립, 농지 개혁법 제정, 반민족 행위 처벌법 제정, 토지 조사령 제정, 거창 사건 특별 조치법 제정, 진실·화해를 위한 과거사 정리 기본법 제정, 친일 반민족 행위 진상 규명 위원회 출범, 호포제 시행 반영.\n- 적용 도구를 요구조건별로 정확히 대상을 지정하도록 확장했다. 기존 국왕 관계와 이번 시대 관계가 서로 영향을 주지 않도록 검증했다. 통합 CSV/DB/검토 이력/오답 키/수동 분류 참조를 함께 갱신하고, 메모·상태·출처·순서 및 비대상 DB 행 보존 검사를 통과했다.\n- 최신 258장 처리 현황: 적용 47, 유지 61, 질문·관계 우선 10, 보류 37, 원문 확인 대기 103. [적용 목록·ID 대응](EVENT_KEYWORD_APPLIED_2026-10-02.md)을 최신 상태로 사용한다.\n''')
print({'reviewed':32,'sources':n,'applied':8,'total_applied':47,'remaining':103})
