# -*- coding: utf-8 -*-
"""K 결정 3건 + 1961~63 군정기 정리 + 남은 손메모 4건 (2026-10-15).
   군정기: 5·16(1961-05-16) ~ 민정 이양(1963-12-16) 사이의 일을
   '대한민국 박정희 군정 정부' 로 모은다. 이 구간에는 장면 내각도 박정희 정부도 없었다."""
import sqlite3,json,re,sys,os,time
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
src=open(P+"/review-web/server.py",encoding="utf-8").read(); ns={}
for n in ("ACTS","REQUIREMENTS","TYPES"):
    ns[n]=eval(re.search(rf"^{n}\s*=\s*(\[.*?\])\s*(?:#.*)?$",src,re.S|re.M).group(1))
_a=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
ns["ACTS"]=sorted(set(ns["ACTS"])|{x[0] for x in _a.execute("select distinct coalesce(act,'') from cards")}); _a.close()
GUN="대한민국 박정희 군정 정부"
#   (키워드, 지금 정답) : (바꿀 값, 질문, 메모)
PLAN=[
 # ── K 결정 1: 경제기획원 발족
 ("경제기획원 발족","대한민국 박정희 정부",{"정답":GUN,"연월일":"1961-07-22"},
  "경제기획원 발족: 어느 정부 때의 일인가?",
  "경제기획원 발족은 1961년 7월 22일로 5·16 이후 민정 이양 전이다. 장면 내각도 박정희 정부도 아니어서 "
  "'대한민국 박정희 군정 정부' 를 새로 두고 그 아래로 옮겼다 (K 결정 2026-10-15)."),
 # ── 같은 구간이라 함께 옮기는 2장
 ("중앙정보부","대한민국 박정희 정부",{"정답":GUN,"연월일":"1961-06-10"},
  "중앙정보부 창설: 어느 정부 때의 일인가?",
  "중앙정보부 창설은 1961년 6월 10일로 군정기다. 경제기획원 발족(7월)과 한 달 차이여서 같은 칸에 두지 않으면 "
  "자료가 서로 어긋난다 (K 결정 2026-10-15 군정기 정리)."),
 ("국가 재건 최고 회의","대한민국 장면 내각 정부",{"정답":GUN},None,
  "국가재건최고회의 구성은 1961년 5월 19일이고 장면 내각은 그 전날 총사퇴했다. 최고회의 자체가 군정 기구이므로 "
  "'날짜로 보면 장면' 이라던 판단을 군정 칸이 생긴 지금 그 칸으로 옮긴다 (K 결정 2026-10-15)."),
 # ── K 결정 2: 학도·유학생 시험
 ("학도·유학생 시험을 통한 관리 임용","1차 갑오개혁",
  {"요구조건":"해당 제도/기구","세부":"제도","정답":"문관시험규정","연월일":"1905-02-26"},
  "학도·외국 유학생을 시험하여 판임관으로 임용하도록 한 규정은?",
  "묻는 것이 어느 개혁이냐가 아니라 어떤 제도냐다. 해당 조항은 1905년 2월 26일 칙령 제12호 「문관시험규정」 제4조이고, "
  "1894년 1차 갑오개혁과는 11년 차이다 (K 확인 2026-10-15)."),
 # ── 남은 손메모
 ("박문국","통리기무아문 개화 정책",{"키워드":"박문국 설치"},
  "박문국 설치: 어느 개혁의 내용인가?",
  "원문 62-31 ④ 가 '박문국을 설치하여 한성순보를 발간하였다' 다. 기구 이름만으로는 한성순보 카드와 구별되지 않아 "
  "묻는 일을 키워드에 넣었다 (K 결정 2026-10-15)."),
 ("[사진]","감은사지 동 삼층 석탑",{"정답":"감은사지 동·서 삼층석탑"},None,
  "국가지정 명칭이 '감은사지 동·서 삼층석탑' 이다. 동탑만 떼어 부르면 공식 명칭과 어긋난다 (K 결정 2026-10-15)."),
 ("금동 관음보살 좌상","고려",{"정답":"조선"},None,
  "68-10 ⑤ 사진의 상은 조선 것이다 (K 확인 2026-10-15)."),
 ("조광조 신원 복구","조선 인종",{"키워드":"현량과 회복"},
  "현량과 회복: 어느 왕 때의 일인가?",
  "원문 75-22 (가) 는 인종의 유교(遺敎) '조광조 등의 벼슬을 모두 회복 … 현량과도 회복하여' 다. 1545년 인종 1년이므로 "
  "정답은 조선 인종이 맞고, 키워드만 원문 문구인 현량과 회복으로 바꿨다 (K 제안 반영 · 정답은 원문 근거로 유지)."),
]
DROP={("국가 보위 비상 대책 위원회","5.18 민주화 운동"):
  "5·18 민주화 운동의 원인을 국보위로 묻는 방향은 성립하지 않는다 (국보위는 5·18 뒤 1980년 5월 31일 설치). "
  "필요한 지식은 '국가 보위 비상 대책 위원회 설치 → 대한민국 최규하 정부' 이고 그 카드가 이미 있다 (K 결정 2026-10-15)."}
# 군정 세 장에 손으로 넣는 정부 오답풀 (K: 정부에 관련한 오답풀을 생성하라)
GOV=["대한민국 박정희 정부","대한민국 장면 내각 정부","대한민국 허정 과도 정부","대한민국 이승만 정부",
     "대한민국 최규하 정부","대한민국 전두환 정부","미군정기"]
PIN_GUN=["경제기획원 발족","중앙정보부","국가 재건 최고 회의"]
# 새 칸이 다른 카드의 오답으로도 쓰이게 한다 — 1960~67 사이 '정부' 를 묻는 카드에만 덧붙인다
# 정답이 바뀌어 오답풀이 비는 두 장은 손으로 채운다
PIN2={("학도·유학생 시험을 통한 관리 임용","문관시험규정"):
        [("전고국조례","지정"),("선거조례","지정"),("문관전고소규제","지정"),
         ("독서삼품과","지정"),("현량과","지정"),("과거제","지정")],
      ("[사진]","감은사지 동·서 삼층석탑"):
        [("분황사 모전석탑","기출"),("정혜사지 십삼층석탑","기출"),("미륵사지 석탑","기출"),
         ("영광탑","기출"),("경천사지 십층석탑","풀"),("불국사 삼층석탑","풀")]}
ADD_GUN=["4.19 혁명","내각 책임제 개헌","양원제 개헌","6.3 시위","한일 기본 조약","한일 협정 체결",
         "브라운 각서","2차 경제 개발 5개년 계획","경제 개발 5개년 계획"]
DRY = "--apply" not in sys.argv
c=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); c.row_factory=sqlite3.Row
def save(kw,ans,ch,q,note,status="재검토"):
    rs=c.execute("select * from cards where keyword=? and answer=?",(kw,ans)).fetchall()
    if len(rs)!=1: print("   ! 1장이 아니다:",kw,ans,len(rs)); return
    r=dict(rs[0]); v=master.values(r); v.update(ch)
    print(f"  {kw[:24]:26}→ 키워드 {v['키워드'][:18]:20}|{v['요구조건']}/{v['세부']:6}|정답 {v['정답'][:24]:26}|{v['연월일'] or '-'}")
    if DRY: return
    master.save(W,{"revision":master.revision(W),"card_id":r["card_id"],"values":v,"status":status,"note":note,
      "settings":{"question":q or r["question"],"question_image":q or r["question"]}},
      ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
print("## 카드 고치기")
for kw,ans,ch,q,note in PLAN: save(kw,ans,ch,q,note)
print("## 학습제외")
def norm(s): return re.sub(r'[\s·.,()\-]','',s or '')
if not DRY:
  with master.locked(W), master.connect(W) as db:
    db.execute('begin immediate')
    for (kw,ans),why in DROP.items():
        r=db.execute('select * from cards where keyword=? and answer=?',(kw,ans)).fetchone()
        if not r: print("   ! 못 찾음",kw,ans); continue
        print(f"  {kw[:30]:32}| {ans}")
        db.execute("update cards set excluded=?,study_order=null where card_id=?",(why,r['card_id']))
        db.execute('delete from distractors where card_id=?',(r['card_id'],))
        for d in db.execute('select deck,position,row_json from deck_rows where card_id=?',(r['card_id'],)).fetchall():
            item=json.loads(d['row_json']); item['학습제외']=why
            db.execute('update deck_rows set row_json=? where deck=? and position=?',(master.dumps(item),d['deck'],d['position']))
    print("## 군정 세 장 정부 오답풀 지정")
    for kw in PIN_GUN:
        r=db.execute('select * from cards where keyword=? and answer=?',(kw,GUN)).fetchone()
        if not r: print("   ! 못 찾음",kw); continue
        db.execute('delete from distractors where card_id=?',(r['card_id'],))
        for rank,o in enumerate(GOV,1):
            db.execute('insert into distractors values(?,?,?,?,?)',(r['card_id'],GUN,rank,o,'지정'))
        db.execute("update cards set pool_status='확인' where card_id=?",(r['card_id'],))
        print(f"  {kw[:30]:32}| {len(GOV)}개")
    print("## 다른 카드에 군정 칸 덧붙이기")
    for kw in ADD_GUN:
        for r in db.execute("select * from cards where keyword=? and sub like '정부%' and excluded is null",(kw,)).fetchall():
            have={x['option'] for x in db.execute('select option from distractors where card_id=?',(r['card_id'],))}
            if GUN in have or norm(r['answer'])==norm(GUN): continue
            mx=db.execute('select coalesce(max(rank),0) from distractors where card_id=?',(r['card_id'],)).fetchone()[0]
            for a in [x.strip() for x in r['answer'].split('·') if x.strip()] or [r['answer']]:
                db.execute('insert into distractors values(?,?,?,?,?)',(r['card_id'],a,mx+1,GUN,'지정'))
            print(f"  {kw[:30]:32}| +{GUN}")
    print("## 정답이 바뀌어 빈 오답풀 채우기")
    for (kw,ans),opts in PIN2.items():
        r=db.execute('select * from cards where keyword=? and answer=?',(kw,ans)).fetchone()
        if not r: print("   ! 못 찾음",kw,ans); continue
        db.execute('delete from distractors where card_id=?',(r['card_id'],))
        for a in [x.strip() for x in r['answer'].split('·') if x.strip()] or [r['answer']]:
            for rank,(o,srcl) in enumerate(opts,1):
                db.execute('insert into distractors values(?,?,?,?,?)',(r['card_id'],a,rank,o,srcl))
        db.execute("update cards set pool_status='확인' where card_id=?",(r['card_id'],))
        print(f"  {kw[:30]:32}| {len(opts)}개")
    at=time.strftime('%Y-%m-%dT%H:%M:%S')
    db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',
               ('*',at,master.dumps(dict(operation='gunjeong_2026-10-15',at=at,label=GUN,pinned=PIN_GUN,added=ADD_GUN))))
    db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
    db.execute('insert or replace into meta values(?,?)',('count_distractors',str(db.execute('select count(*) from distractors').fetchone()[0])))
    db.commit()
  master.export_unlocked(W)
print("[적용]" if not DRY else "[미리보기]")
