"""Next 100 manually assessed relations. Never load question into decision input."""
from pathlib import Path
from datetime import datetime, timezone
import collections
import hashlib
import json
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT/'analysis/reports'
OUT = REPORTS/'LOGIC_STRUCTURE_NEXT100_2026-10-08.json'
START = datetime(2026,10,8,7,52,56,tzinfo=timezone.utc)
PILOT = {'ff9f57fcb79f','8a1d8e944ab1','7f36f87f72f8','041793b47688','89d2153cc138',
 '13f959dd6ed1','09ce75ee7a1a','8eb6c1c41874','1d89f3117043','aa8ba6ad5990'}
# Explicit individual judgments after reading only the five requested fields.

# Korean individual findings used in the user-facing record. No questions are consulted.
KOREAN = {
1:'회계·출납 기능에서 담당 기구를 묻는 관계다.',2:'학교 수업 연한이라는 제도 내용에서 교육령을 답한다.',
3:'박해 사건과 처형지 조건에서 관련 문화유산인 사적을 답한다.',4:'법의 특징에서 국가를 답한다.',
5:'독립 선언서는 여러 운동에 연결될 수 있는 일반 표현이다. 어떤 선언서인지 조건이 없다.',
6:'승격 행위가 명시되어 이를 실시한 왕을 답한다.',7:'특정 사건에서 당시 정부를 답한다.',8:'고유한 칭호에서 국가를 답한다.',
9:'위원회 출범 행위에서 당시 정부를 답한다.',10:'인물 이름만으로 실시한 국왕을 요구한다. 왕이 무엇을 실시했는지 행위가 없다.',
11:'사회 현상에서 대표적인 시대를 답한다.',12:'특정 기록물에서 국가를 답한다.',13:'고승 전기라는 일반 내용만으로 특정 전기 기록물을 한정하지 않는다.',
14:'저술명에서 관련 인물을 답한다.',15:'특정 지폐에서 관련 사업을 묻는 관계다.',16:'정치 세력을 압도한 행위에서 국가를 답한다.',
17:'김구가 조직했다는 행위에서 조직된 단체를 답한다.',18:'일제강점기 훼손은 여러 문화유산에 적용되는 일반 특징이다.',
19:'편찬자와 편찬 행위가 있어 왕의 추진 관계를 묻는 구조다. 왕을 실무 저자와 동일시하지 않는다.',20:'유물 특징에서 선사 시기를 답한다.',
21:'행정 구역명만으로 실시한 왕을 요구한다. 정비·개편 등 행위가 없다.',22:'독립 공채에서 발행 관련 단체를 답하는 관계다.',
23:'국가명과 사신만으로 파견·방문 방향 및 왕의 행위가 드러나지 않는다.',24:'법률 제정 행위에서 당시 정부를 답한다.',
25:'특정 전투를 그 전투가 속한 전쟁과 연결한다.',26:'특정 전각에서 소속 문화유산인 사찰을 답한다.',27:'건국 사건에서 당시 왕을 답한다.',
28:'특정 사화에서 이를 실시한 왕을 답한다.',29:'인물·작품·상영 장소가 결합된 문화 사건에서 시기를 답한다.',30:'종교 직책에서 국가를 답한다.',
31:'군대 해산 사건에서 관련 조약을 답한다.',32:'헌법에 선행하는 계기로 선거를 요구하는 인과 방향이다.',
33:'한국사 범위에서 독립 운동의 규모 특징을 운동명과 연결한다.',34:'국호·왕호·정책의 조합에서 실시한 왕을 답한다.',
35:'전쟁과 탈취 행위가 있어 관련 유물을 답한다.',36:'총독부 탄압은 여러 운동에 적용되는 일반 특징이다.',
37:'기록물명에서 실시한 왕을 요구하지만 작성·건립·기록된 사건 중 무엇을 실시했는지 불명확하다.',38:'특정 정변에서 당시 왕을 답한다.',
39:'인물을 대표 활동 사건과 연결하는 관계다.',40:'인물과 작품을 대표 문화 시기와 연결한다.',41:'저술명에서 관련 인물을 답한다.',
42:'인물 집단 축출 행위에서 실시한 왕을 답한다.',43:'기관명에서 국가를 답한다.',44:'저술명에서 관련 인물을 답한다.',
45:'궁궐 중건에서 관련 유산인 화폐를 답한다. 화폐도 유물이므로 답 유형만으로 불일치라 단정하지 않는다.',
46:'기관 창설 행위에서 해당 개혁을 답한다.',47:'상업 주체에서 대표 경제 시기를 답한다.',48:'별호에서 관련 인물을 답한다.',
49:'혼인 대상과 겁령구 입국이라는 구체적 관계에서 왕을 답한다.',50:'지역과 단독 선거 반대 행위에서 관련 사건을 답한다.',
51:'특정 계파의 대립에서 그 대립이 나타난 집단·회의를 답한다. 단체를 상설 기관에만 한정하지 않는다.',
52:'국왕 직속 사법이라는 기능에서 기구를 답한다.',53:'노동 조직을 한 정부에 연결하지만 창립 등 시점을 정하는 행위가 없다.',
54:'정치 조직에서 관련 헌법 개정을 답한다. 개헌 차수 답 형식을 허용한다.',55:'함선·공격 지역·행위가 있어 당시 왕을 답한다.',
56:'정책 폐지 행위에서 실시한 왕을 답한다.',57:'힌트에 이미 결과가 있고 세부도 결과다. 원사건의 결과인지 그 결과의 후속 결과인지 불명확하다.',
58:'특정 철수 사건에서 당시 정부를 답한다.',59:'상업 주체에서 대표 시기를 답한다.',60:'특정 의거에서 관련 단체를 답한다.',
61:'조직명에서 정부 시기 구분을 답하는 형식은 성립한다. 미군정기라는 역사적 대응의 정확성은 이번에 확증하지 않았다.',
62:'선언명에서 시기를 답한다.',63:'지역과 자유평등 운동 특징에서 관련 운동을 답한다.',64:'장소와 항전 행위가 있어 당시 왕을 답한다.',
65:'청군 진압은 여러 사건에 적용될 수 있는데 진압 대상·시기 조건이 약하다.',66:'특정 동맹에서 실시 왕을 묻는 관계다. 여러 나라의 왕을 허용하며 답의 전체 명단은 미검증이다.',
67:'공사관 경비병 주둔의 원인·계기로 관련 사건을 요구하는 방향이다.',68:'재상 합의 기능은 여러 시대의 기구에 해당할 수 있는데 국가·시기가 없다.',
69:'유신 헌법 철폐 요구는 여러 운동에 공통될 수 있어 지역·계기 조건이 필요한지 확인해야 한다.',70:'구체적인 상서에서 관련 인물을 답한다.',
71:'수출 대상과 품목에서 국가를 답한다.',72:'수도명에서 국가를 답한다.',73:'특정 사건을 뒤 사건의 결과·계기로 연결하는 형식이다. 시간차의 역사적 검증은 하지 않았다.',
74:'특정 선언에서 시기를 답한다.',75:'특정 전투에서 관련 운동을 답한다.',76:'생활 통제 특징에서 대표 정부를 답한다. 후대 유사 사례만으로 구조 오류로 보지 않는다.',
77:'건국자명에서 국가를 답한다.',78:'단체 창립 행위에서 시기를 답한다.',79:'기관 설치 행위에서 당시 왕을 답한다.',80:'선언문에서 관련 단체를 답한다.',
81:'특정 화폐 주조 행위에서 실시한 왕을 답한다.',82:'법의 특징에서 국가를 답한다.',83:'서울 수복에는 누구에게서 언제 수복했는지 조건이 없다.',
84:'특정 잡지에서 대표 창간 시기를 시대와 연결하는 형식이다. 실제 간행 연대는 미검증이다.',85:'특정 반란에서 당시 왕을 답한다.',
86:'유엔 소총회 결의는 여러 건일 수 있는데 결의 내용이 없어 시기를 특정하기 어렵다.',87:'명명된 시위에서 당시 정부를 답한다.',
88:'기관명에서 국가를 답한다.',89:'상위 조직과 무장 단체라는 조건에서 부대를 답한다.',90:'기관명만으로 실시한 왕을 요구한다. 설치·개편 등 왕의 행위가 없다.',
91:'특정 전투에서 당시 왕을 답한다.',92:'신문명에서 국가를 답한다.',93:'관의 모양만으로 여러 불상을 구별할 수 있는지, 복수 유물을 허용하는지 확인이 필요하다.',
94:'인물·추대 대상·행위가 결합되어 관련 부흥 운동을 답한다.',95:'국가의 군주권 특징 조합에서 국가를 답한다.',
96:'벽돌 모양의 석탑이라는 양식에서 특정 유산을 답한다. 같은 양식의 복수 유산을 허용하는지 확인이 필요하다.',
97:'병합 대상과 행위가 있어 실시한 왕을 답한다.',98:'사회 세력 성장 특징에서 대표 시기를 답한다.',
99:'특정 전투를 넓은 전쟁과 연결하는 구조다. 전쟁명의 역사적 명칭·범위는 미검증이다.',100:'특정 도시로 천도한 행위에서 당시 왕을 답한다.',
}
FLAGS = {
 5:('조건 범위','선언서 명칭·발표 주체 등 필요한 식별 조건을 검토한다.'),
 10:('행위·관계 누락','김종서의 활동 시기를 묻는지, 왕의 임명·지시 행위를 묻는지 요구조건 또는 힌트를 정한다.'),
 13:('조건 범위','고려 고승 등 기록물 범위를 정할 조건을 검토한다. 복수 전기 허용 시 유지할 수도 있다.'),
 18:('조건 범위','성곽·위치 등 구별 조건을 검토한다. 복수 문화유산 답을 허용하면 유지 가능하다.'),
 21:('행위·관계 누락','8도 체제 정비 등 국왕의 행위를 명시할지 검토한다.'),
 23:('행위·관계 누락','후당·오월에 사신 파견인지, 두 나라 사신의 방문인지 명시한다.'),
 36:('조건 범위','운동의 목표·주체 등 구별 조건을 검토한다. 관련 운동 복수 허용 시 완화할 수 있다.'),
 37:('행위·관계 누락','조성 당시 왕 또는 기록된 사건 당시 왕인지 요구조건·세부를 정한다.'),
 53:('행위·관계 누락','창립 당시 정부를 묻는다면 창립 행위를 넣는다. 활동 기간을 묻는 안은 별도다.'),
 57:('관계 방향 불명확','삼국 간섭 자체의 결과를 묻는다면 힌트의 결과와 세부의 결과가 중복되는 표현을 정리한다.'),
 65:('조건 범위','진압 대상·장소·시점을 구별할 조건을 검토한다.'),
 68:('조건 범위','국가·시대 또는 해당 기관의 구별 기능을 추가할지 검토한다.'),
 69:('조건 범위','부산·마산 등 사건 조건을 추가할지, 복수 관련 운동을 허용할지 확인한다.'),
 83:('조건 범위','해당 수복 사건을 특정하는 전쟁·주체·시점 조건이 필요한지 검토한다.'),
 86:('조건 범위','남한 총선거 등 결의 내용을 추가할지 검토한다.'),
 90:('행위·관계 누락','기관 설치를 묻는다면 설치 행위를 명시한다.'),
 93:('조건 범위','특정 불상의 자세·시기 등 조건이 필요한지, 복수 사례를 허용할지 확인한다.'),
 96:('조건 범위','사찰명·소재지 등 식별 조건이 필요한지, 복수 사례를 허용할지 확인한다.'),
}

def main():
 if OUT.exists():raise RuntimeError('기존 결과 덮어쓰기 금지')
 prior=json.loads((REPORTS/'LOGIC_STRUCTURE_BATCH100_2026-10-08.json').read_text())
 excluded=PILOT|{r['card_id'] for r in prior['records']}
 queue=json.loads((REPORTS/'RISK_REVIEW_QUEUE_2026-10-08.json').read_text())
 ids=sorted([c['id'] for c in queue['cards'] if not c.get('previous_evidence') and c['id'] not in excluded],
  key=lambda i:hashlib.sha256(('logic100|'+i).encode()).hexdigest())[:100]
 assert len(ids)==100 and not(set(ids)&excluded) and set(KOREAN)==set(range(1,101))
 dbpath=ROOT/'canonical/cards.sqlite3';before=hashlib.sha256(dbpath.read_bytes()).hexdigest()
 assert before==queue['summary']['master_sha256']
 db=sqlite3.connect(f'file:{dbpath}?mode=ro',uri=True);db.row_factory=sqlite3.Row
 records=[]
 for n,cid in enumerate(ids,1):
  # Deliberately excludes question, question_image, type, date and original text.
  snapshot=dict(db.execute('select card_id,keyword,act,req,sub,answer from cards where card_id=?',(cid,)).fetchone())
  status='논리 구조 재검토' if n in FLAGS else '논리 구조 확인'
  kind,proposal=FLAGS.get(n,('구조상 문제 발견 없음',None))
  records.append(dict(number=n,card_id=cid,ai_logic_status=status,kind=kind,finding=KOREAN[n],
   unapplied_proposal=proposal,logic_snapshot=snapshot,
   logic_sha256=hashlib.sha256(json.dumps(snapshot,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),
   historical_fact_status='미검증',source_review_status='미대조',confirmed_answer_error=False))
 db.close();assert hashlib.sha256(dbpath.read_bytes()).hexdigest()==before
 end=datetime.now(timezone.utc);secs=(end-START).total_seconds()
 report=dict(started_at=START.isoformat(),finished_at=end.isoformat(),elapsed_seconds=secs,
  database_sha256=before,database_unchanged=True,
  scope=['keyword','act','req','sub','answer'],question_used=False,
  selection='이전 100장·시험 10장 제외. 원문 대조 기록 미연결 카드에서 기존 logic100|ID 해시 순서의 다음 100장.',
  counts=dict(collections.Counter(r['ai_logic_status'] for r in records)),
  issue_counts=dict(collections.Counter(r['kind'] for r in records if r['ai_logic_status']=='논리 구조 재검토')),
  limitation='논리 구조 재검토는 조건 부족·관계 불명확 의심이지 정답 오류 확정이 아니다. 복수 답 허용을 유지한다. 질문·타입·날짜·원문·외부 자료를 판정에 사용하지 않는다. 사용자 메모는 유지 결정 충돌 여부만 별도로 읽었으며 판정 입력은 5필드뿐이다.',
  storage='별도 JSON·MD의 AI 표시만 기록. 카드·정답·사용자 메모·기존 확인 상태·웹 UI 변경 없음.',records=records)
 OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 text=f'# 다음 100장 논리 구조 검토 — 질문 제외\n\n시작 {START.isoformat()} / 기록 생성 {end.isoformat()}. 검토·분류·기록 준비까지 {secs:.1f}초. 최종 검증·보고 시간 별도.\n\n'
 text+=f'결과: {report["counts"]}. 의심 분류: {report["issue_counts"]}.\n\n'
 text+='판정 기준은 **키워드·행위 → 요구조건·세부 → 정답**이다. 질문으로 관계를 보완하거나 정당화하지 않았다. 요구조건은 무엇을 답하는지 결정하고, 세부는 시기·정부·왕·원인·결과·전개 등의 방향을 결정한다. 왕의 정책 추진과 실무 수행자를 동일시하지 않는다. 복수 답을 허용하며 관련 대상이 여러 개라는 이유만으로 정답 오류로 확정하지 않는다.\n\n'
 text+=report['selection']+'\n\n'+report['limitation']+'\n\n'+report['storage']+'\n\n'
 def clean(x):return str(x or '').replace('|','／').replace('\n',' ')
 text+='## 재검토 목록\n\n| 번호 | 키워드·행위 | 요구조건·세부 → 정답 | 의심 구분 | 이유 | 미반영 제안 |\n|---|---|---|---|---|---|\n'
 for r in records:
  if r['ai_logic_status']!='논리 구조 재검토':continue
  c=r['logic_snapshot'];text+='| '+' | '.join(clean(x) for x in [r['number'],c['keyword']+(' / '+c['act'] if c['act'] else ''),c['req']+' / '+c['sub']+' → '+c['answer'],r['kind'],r['finding'],r['unapplied_proposal']])+' |\n'
 text+='\n## 100장 전체 개별 표시\n\n| 번호 | 카드 ID | 키워드 | 행위 | 요구조건 | 세부 | 정답 | AI 논리 표시 | 개별 판단 |\n|---|---|---|---|---|---|---|---|---|\n'
 for r in records:
  c=r['logic_snapshot'];text+='| '+' | '.join(clean(x) for x in [r['number'],r['card_id'],c['keyword'],c['act'],c['req'],c['sub'],c['answer'],r['ai_logic_status'],r['finding']])+' |\n'
 text+='\n이전 100장 결과는 질문을 포함한 다른 기준이므로 이번 결과와 같은 검사로 합산하지 않는다. 이번 구조 확인을 역사적 정답 확인 완료로 읽지 않는다. 질문 제외로 인물·기구 힌트에서 실시 왕을 묻는 행위 누락을 더 직접적으로 의심 표시했다.\n'
 OUT.with_suffix('.md').write_text(text)
 print(json.dumps({k:v for k,v in report.items() if k!='records'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
