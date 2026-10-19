import json,os,csv,collections,re,sys
H=os.path.expanduser
S=int(sys.argv[1])
_tp=H("~/hk/pilot/types.json")
T=json.load(open(_tp,encoding="utf-8")) if os.path.exists(_tp) else {}
for f in ("guess62",):
    p=H(f"~/hk/{f}.json")
    if os.path.exists(p): T.update(json.load(open(p,encoding="utf-8")))
RAW=json.load(open(H(f"~/mnt/historyk/data-pipeline/sources/original/{S}.json")))
RAW={q['number']:q for q in RAW}
# 분석의 원본은 analysis/verified 하나뿐이다 (작업본과 갈라지지 않도록)
src=H(f"~/mnt/historyk/data-pipeline/analysis/verified/{S}.json")
d=json.load(open(src,encoding="utf-8"))
def clean(h):
    h=re.split(r'\s*>\s*',h)[0]
    h=re.sub(r':[가-힣/]+$','',h.strip())
    return h.strip(' ,·')
def guess(h):
    s=h.strip()
    if re.search(r'(왕|종|조)$',s) and re.match(r'^(고구려|백제|신라|발해|고려|조선)',s): return '왕'
    if re.search(r'(조약|약조|협정|늑약|법$|령$|헌법|칙령|조칙|각서|의정서)',s): return '조약/법령'
    if re.search(r'(전투|대첩|의 난|정변|봉기|항쟁|사변|양요|사건|침입|정벌|출병|천도|파견|공격|격퇴|진압|점령|수복|의거|암살|처형|피살|전사|즉위|폐위|환도|체결|반포|창건|간행|편찬|저술|발행|개최|결성|조직|설치|설립|창설|제정|시행|실시|폐지|혁파|해산|해체|반환|환수|철폐|파병|이동|수용|공인|개혁$|운동$|혁명$|전쟁$|회의$|담판|협상|교섭|모의|유포|항전|수출|교역|재배|보급|선언$|성명$)',s): return '사건/활동'
    if re.search(r'(청$|감$|부$|원$|관$|소$|서$|창$|단$|회$|당$|군$|대$|영$|국$|점$|학교$|학당$|서원$|향교$|진$)',s): return '기관/단체'
    if re.search(r'(제$|과$|정책$|제도$|전$|공법|납법|조법|역법|연호)',s): return '제도/정책'
    if re.search(r'(탑$|불상$|입상$|좌상$|사지|대웅전|극락전|각황전|무량수전|청자|백자|자기|향로$|금관$|왕릉$|궁$|문$|성곽$)',s): return '문화유산'
    if re.search(r'(토기|돌칼|석기|동검|동경|방울|기와|수막새|치미|무덤|고분|유적|유물|비$|비석|석표|당간|덩이쇠|주먹도끼|가락바퀴|뼈바늘|탄화미|명도전|통보|중보|은병|활구|농기구)',s): return '유물/유적'
    if re.search(r'(사$|기$|전$|록$|지$|요$|보$|신문$|잡지$|도$|가$)',s): return '기록/작품'
    return '사건/활동'
REQ={'시대':'해당 시대/국가','시기':'해당 시대/국가','국가':'해당 시대/국가','정부':'해당 시대/국가',
 '선사시대':'해당 시대/국가','왕':'실시한 국왕','인물':'주도/관련 인물','사건':'촉발/관련 사건',
 '주제':'해당 제도/기구','기구':'해당 제도/기구','개혁':'해당 제도/기구','제도':'해당 제도/기구',
 '단체':'소속 단체/부대','군사조직':'소속 단체/부대','의병':'소속 단체/부대','사절단':'소속 단체/부대',
 '지역':'관련 지역/장소','조약':'체결 조약/법령','헌법':'체결 조약/법령','상대국가':'대립 상대',
 '문화유산':'문화유산/양식','궁궐':'문화유산/양식','역사서':'문화유산/양식','신문':'문화유산/양식',
 '종교':'종교/사상','신분':'신분/사회','세시풍속':'신분/사회','운동':'촉발/관련 사건','배경':'촉발/관련 사건','역사서':'문화유산/양식'}
TIME={'기간형','기간부정형','이후형','이후부정형','이전형','이전부정형','연표형','순서형'}
from qform import reign_time
RT = reign_time([S])            # '재위 시기에 있었던 사실' 형태 — 선택지는 시기를 묻는다
rows=[]; wrong=[]; miss=set()
for q in sorted(d,key=lambda x:x['number']):
    n=q['number']
    req='해당 시대/국가' if q['form'] in TIME else REQ.get(q['asks'])
    if not req: miss.add(q['asks']); req='해당 시대/국가'
    req_opt = '해당 시대/국가' if (S, n) in RT else req   # 선택지 쪽 요구조건
    r=RAW[n]
    if not (1<=r.get('answer',0)<=len(r['options'])): continue   # 출제 철회 문항 제외
    if r.get('statements'):
        KEY=['ㄱ','ㄴ','ㄷ','ㄹ','ㅁ']
        comb=r['options'][r['answer']-1]
        ok={KEY.index(x)+1 for x in re.split(r'[,\s]+',comb.strip()) if x in KEY}
        aa=set(r.get('actual-answer') or [])
        if aa and aa!=ok: print(f"  ! {S}회 {n}번 actual-answer {sorted(aa)} != 정답 선택지 {sorted(ok)}")
    else:
        ok={r['answer']}
    seq=collections.Counter()
    def add(o,h,a,dt):
        seq[o]+=1
        row={'매핑 ID':f"{S}{n:02d}{o}{seq[o]:02d}",'고유 키워드':h,
            '키워드 타입':T.get(h) or guess(h) or '사건','표준 요구조건':(req if o==0 else req_opt),'정답':a,'연월일':dt or '',
            '상태':'','비고':''}
        (rows if (o==0 or o in ok) else wrong).append(row)
    for x in q.get('passage',[])+q.get('targets',[])+q.get('timeline',[]):
        if x.get('hint'): add(0,clean(x['hint']),x.get('answer',''),x.get('date'))
    for o in q['options']:
        if o.get('hint'): add(o['n'],clean(o['hint']),o.get('answer',''),o.get('date'))
FN=['매핑 ID','고유 키워드','키워드 타입','표준 요구조건','정답','연월일','상태','비고']
def dump(path,data):
    with open(path,"w",encoding="utf-8-sig",newline="") as fp:
        w=csv.DictWriter(fp,fieldnames=FN); w.writeheader(); [w.writerow(x) for x in data]
dump(H(f"~/hk/{S}.csv"),rows)
dump(H(f"~/hk/{S}_오답.csv"),wrong)
print(f"{S}회 정답 {len(rows)}행 / 오답 {len(wrong)}행 / 미매핑 asks {miss or '없음'}")

# 정답의 축과 요구조건이 맞는지 본다 (K 결정 2026-10-19).
#   '대한제국' 처럼 나라 이름으로도 읽히는 시대 이름을 '해당 국가' 축에 두는 실수가 2026-10-16 에
#   9장 생겼다. 눈으로 매번 잡지 말고 회차를 뽑을 때 바로 걸리게 한다.
import check_axis
rc = 0
for p in (H(f"~/hk/{S}.csv"), H(f"~/hk/{S}_오답.csv")):
    rc |= check_axis.report(check_axis.check_csv(p), os.path.basename(p))
if rc:
    print("  ! 위 행들은 정답이 왕·시대·나라 이름인데 요구조건이 그 축이 아니다.")
    print("    analysis/verified 의 asks·form 을 고치거나, 카드로 넣을 때 요구조건을 손으로 맞춰라.")
