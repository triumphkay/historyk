"""Read-only pilot: independent AI labels, without changing canonical cards."""
from pathlib import Path
from datetime import datetime, timezone
import collections
import hashlib
import json
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'analysis/reports/AI_REVIEW_PILOT10_2026-10-08.json'
START = datetime(2026, 10, 8, 7, 38, 22, tzinfo=timezone.utc)
DECISIONS = {
 'ff9f57fcb79f': ('AI 재검토 필요', '조건·연도 구분',
  '6939002의 (나)는 3정보 상한과 유상 상환을 규정한 남한 농지개혁법이다. 이승만 정부 답은 타당하다. 다만 카드의 농지 분배라는 일반 힌트는 미군정·북한의 분배와도 구별되지 않고 1949는 법 제정 연도이지 실제 분배 실시 연도와 같지 않다.',
  '유상 매수·유상 분배 및 3정보 상한이라는 단서를 질문에 보존하고, 연도는 법 제정인지 분배 실시인지 구분한 뒤 결정한다.',
  ['https://theme.archives.go.kr/next/koreaOfRecord/farmlandReform.do', 'https://www.archives.go.kr/next/newsearch/listSubjectDescription.do?id=003655&pageFlag=A&sitePage=1-2-1']),
 '8a1d8e944ab1': ('AI 검토 완료', '문제 발견 없음',
  '6347004의 (라)는 송상현의 동래성 항전·순절이다. 해당 사건 당시 왕은 선조이며 1592도 타당하다. 순서형 정답 번호를 인물 힌트의 번호로 취급하지 않았다. 인물 생애 전체가 아니라 현재 질문의 일과 연결 원문의 항전 맥락을 기준으로 판정했다.',
  None, ['https://encykorea.aks.ac.kr/Article/E0030855']),
 '7f36f87f72f8': ('AI 재검토 필요', '타입',
  '6032101의 대한국 국제 반포와 대한제국이라는 국가 답은 타당하다. 대한국 국제는 국가 체제를 규정한 법규인데 현재 제도>정책으로 분류되어 있다. 원문은 부정형 질문이므로 이 선택지가 정답 번호가 아니라는 이유로 역사적으로 틀린 내용이라고 보지 않았다.',
  '정답은 유지하고 제도>법령으로 타입을 구체화하는 안을 검토한다.',
  ['https://contents.history.go.kr/mobile/kc/view.do?code=kc_age_40&levelId=kc_i401310']),
 '041793b47688': ('AI 재검토 필요', '조건 범위',
  '5819301은 동몽선습 간행, 7715301은 서당 학동의 학습이다. 1543년 중종 때의 간행은 타당하지만 후대에도 간행·학습되었으므로 일반적인 어느 왕 때의 것인가 질문으로 두 관계를 동일하게 채점하는지 검토가 필요하다. 요구조건이 왕이라는 이유만으로 자동 오류 판정하지 않고 두 출처의 행위를 비교했다.',
  '최초 간행 시점을 묻는다는 조건을 명시할지, 학습 사례는 별도 시기 관계로 둘지 사용자 확인 후 결정한다.',
  ['https://encykorea.aks.ac.kr/Article/E0016452', 'https://kabc.dongguk.edu/content/pop_seoji?dataId=ABC_NC_10114']),
 '89d2153cc138': ('AI 재검토 필요', '날짜 표기 기준',
  '5829001·7331002 모두 동학 농민군의 전주성 점령이다. 고종 답과 1894는 타당하며 4월 27일이라는 기록도 확인된다. 다만 date=1894-04-27이 음력인지 양력인지 카드에 명시되지 않아, 날짜를 양력으로 해석하거나 정렬한다면 혼동될 수 있다. 정답 오류로 분류하지 않는다.',
  '날짜 필드의 음력·양력 저장 규칙을 확인하고, 음력 표기라면 기준을 명시한다. 임의 날짜 변환은 하지 않는다.',
  ['https://contents.history.go.kr/mobile/tg/view.do?levelId=tg_004_0840', 'https://contents.history.go.kr/front/nh/view.do?levelId=nh_039_0060_0020_0020_0010']),
 '13f959dd6ed1': ('AI 검토 완료', '문제 발견 없음',
  '7049001은 제17회 한일 월드컵 개막·개최, 5749101은 대회 개최이다. 개최 당시 김대중 정부라는 답이 타당하다. 유치 결정과 개최를 혼동하지 않았다.',
  None, ['https://theme.archives.go.kr/next/monthly/viewMain.do?month=05&year=2010']),
 '09ce75ee7a1a': ('AI 검토 완료', '문제 발견 없음',
  '6225501·6724401·7224501은 모두 신립의 탄금대 전투이다. 왕을 사건 시기 식별용으로 묻는 관계에서 선조 답은 타당하다. 왕이 직접 전투를 수행했다는 주장으로 해석하지 않았다. 다른 전투 이후인지 여부로 오답인 출처도 해당 전투의 역사적 관계는 유지한다.',
  None, ['https://encykorea.aks.ac.kr/Article/Hashtag?tag=탄금대']),
 '8eb6c1c41874': ('AI 재검토 필요', '타입',
  '7232501·5741301·6433501·7039201은 조서 반포·발표 관계다. 1895와 조선 고종 답은 타당하지만 현재 단체>기관은 조서 자체의 타입으로 맞지 않는다.',
  '기관 타입을 제거하고 조서라는 문서의 성격에 맞춰 문화>기록 등 기존 타입 중 적절한 것으로 정리한다.',
  ['https://contents.history.go.kr/mobile/hm/view.do?levelId=hm_140_0040', 'https://encykorea.aks.ac.kr/Article/E0005550']),
 '1d89f3117043': ('AI 검토 완료', '문제 발견 없음',
  '6013301·6408201·6606301·6908501·7011301·7110201은 모두 감자·고구마 재배를 조선 후기 경제 모습으로 식별하는 관계다. 국가 일반이 아니라 해당 시대를 요구하므로 조선 후기 답이 적절하다. 이후 시대에도 재배된다는 이유만으로 오류로 분류하지 않는다. 사건은 넓은 타입이지만 활동 하위 타입 부재만으로 명백한 오류라고 단정하지 않는다.',
  None, ['https://encykorea.aks.ac.kr/Article/E0000815', 'https://encykorea.aks.ac.kr/Article/E0013156']),
 'aa8ba6ad5990': ('AI 재검토 필요', '정답 사실 오류',
  '7010001·7510101·6710301·7410201·7610101 모두 신숭겸의 공산 전투 전사를 가리킨다. 왕건의 고려 태조는 타당하다. 그러나 공산 전투는 견훤이 경애왕을 죽이고 경순왕을 세운 뒤 일어났으므로 전투 당시 신라 왕이라는 축에서는 경애왕을 답으로 인정할 수 없다. 7510101 원문도 경애왕 사망과 고창 전투 사이에 공산 전투를 두고 있다.',
  '신라 왕의 재위 시기까지 복수 답으로 유지한다면 고려 태조·신라 경순왕으로 정정한다. 전투 당사자를 묻는 안으로 변경한다면 별도로 답 범위를 설계한다.',
  ['https://encykorea.aks.ac.kr/Article/E0004338', 'https://contents.history.go.kr/mobile/ta/view.do?levelId=ta_p21r_0080_1020_0030']),
}

def main():
 if OUT.exists():
  raise RuntimeError('Existing pilot must not be overwritten')
 dbpath=ROOT/'canonical/cards.sqlite3'
 before=hashlib.sha256(dbpath.read_bytes()).hexdigest()
 queue=json.loads((ROOT/'analysis/reports/RISK_REVIEW_QUEUE_2026-10-08.json').read_text())
 assert before==queue['summary']['master_sha256'], 'Queue stale'
 candidates=[c for c in queue['cards'] if not c.get('previous_evidence')]
 chosen=[]
 for lo,hi,n in [(1,1,3),(2,2,3),(3,4,2),(5,100,2)]:
  group=sorted([c for c in candidates if lo<=len(c['sources'])<=hi],key=lambda c:hashlib.sha256(('pilot10|'+c['id']).encode()).hexdigest())
  chosen+=group[:n]
 assert {c['id'] for c in chosen}==set(DECISIONS)
 db=sqlite3.connect(f'file:{dbpath}?mode=ro',uri=True);db.row_factory=sqlite3.Row
 records=[]
 for c in chosen:
  cid=c['id']; label,kind,finding,proposal,refs=DECISIONS[cid]
  card=dict(db.execute('select * from cards where card_id=?',(cid,)).fetchone())
  sources=[dict(s) for s in db.execute('select * from card_sources where card_id=?',(cid,))]
  raw={}
  for s in sources:
   p=ROOT/f"sources/original/{s['session']:02}.json"
   raw[str(s['session'])]=hashlib.sha256(p.read_bytes()).hexdigest()
  records.append(dict(card_id=cid,ai_status=label,kind=kind,finding=finding,proposal=proposal,fact_sources=refs,
   card_snapshot=card,source_snapshot=sources,raw_file_sha256=raw,existing_note=c['note'],
   scope='原문 JSON 전체 문항 맥락·연결 관계·타입·날짜. PDF/이미지 시각 검증은 하지 않음. 텍스트만 카드만 선정. 활성 텍스트 질문 기준; 비활성 이미지용 질문은 완료 판정 범위 제외.'))
 db.close()
 assert before==hashlib.sha256(dbpath.read_bytes()).hexdigest(), 'Database changed during review'
 end=datetime.now(timezone.utc); seconds=(end-START).total_seconds()
 counts=dict(collections.Counter(r['ai_status'] for r in records))
 payload=dict(started_at=START.isoformat(),finished_at=end.isoformat(),elapsed_seconds=seconds,
  selection='재검토 기록 없는 카드에서 출처수별 1개 3장, 2개 3장, 3~4개 2장, 5개 이상 2장. 고정 해시 순서. 통계적 대표 표본은 아님.',
  counts=counts,source_positions=sum(len(r['source_snapshot']) for r in records),
  database_sha256=before,database_unchanged=True,records=records,
  limitation='이전 10장 후보와 다른 카드로 신규 대조. 단일 표본의 단순 외삽은 시간 보장이나 전체 오류율이 아님. 별도 표시 파일이며 웹 UI·canonical 사용자 상태는 변경하지 않음.')
 OUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n')
 text=f'# AI 검토 10장 시간 측정 — 2026-10-08\n\n시작 {START.isoformat()}, 종료 {end.isoformat()}. 대조·검색·판정·기록 생성까지 {seconds:.1f}초. 카드 10장, 출처 {payload["source_positions"]}곳.\n\n'
 text+=f'결과: {counts}. 카드·정답·사용자 상태·메모·원문은 수정하지 않았다. AI 표시는 이 대장에만 저장했다. 텍스트 JSON 대조이며 PDF 시각 검수는 아니고 비활성 이미지용 질문은 범위 밖이다.\n\n'
 text+='| 키워드 | 별도 AI 표시 | 판정 구분 |\n|---|---|---|\n'
 for r in records:text+=f'| {r["card_snapshot"]["keyword"]} | {r["ai_status"]} | {r["kind"]} |\n'
 for r in records:
  c=r['card_snapshot'];text+=f'\n## {c["keyword"]} — {r["ai_status"]}\n\nID: `{r["card_id"]}`\n\n{c["keyword"]} / {c["act"] or "행위 공란"} / {c["req"]} → {c["answer"]}\n\n출처: '+', '.join(s['map_id'] for s in r['source_snapshot'])+'\n\n'+r['finding']+'\n\n'
  if r['proposal']:text+='미반영 제안: '+r['proposal']+'\n\n'
  text+='근거: '+' / '.join(f'[자료 {i+1}]({u})' for i,u in enumerate(r['fact_sources']))+'\n'
 text+='\n## 시간 해석\n\n준비·검색·기록을 포함한 실제 경과 시간이다. 10장만의 속도로 2,002장을 확정 예측할 수 없다. 표본의 출처 평균은 2.7곳, 전체 대상은 4,864/2,002=약 2.43곳이며 역사·이미지 난이도 차이는 반영하지 않았다. 기록 생성 종료 이후 무변경 검증·사용자 보고에 걸리는 시간은 위 수치 밖이다.\n'
 OUT.with_suffix('.md').write_text(text)
 print(json.dumps({k:v for k,v in payload.items() if k!='records'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
