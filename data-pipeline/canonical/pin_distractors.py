# -*- coding: utf-8 -*-
"""오답 선택지를 손으로 지정한다 (K 결정 2026-10-15).
   세부가 1장짜리라 뽑을 집단이 없는 카드와, 같은 분류에 카드가 2~3장뿐인 카드다.
   요구조건·세부는 건드리지 않는다 — K 결정. 지정한 선택지는 '지정' 딱지로 남아 재생성에도 살아남는다.
   전부 지금 데이터에 실제로 쓰이는 이름이다."""
import sqlite3,json,re,sys,os,time
W=os.path.expanduser(sys.argv[1]) if len(sys.argv)>1 and sys.argv[1].startswith("/") else os.path.expanduser("~/hk/w7")
sys.path.insert(0,W+"/canonical"); import store as master
PIN={
 "해동삼국":["삼국유사","제왕운기","동국통감","고려사","해동고승전","동명왕편"],
 "에도 파견":["영선사","보빙사","조사시찰단","2차 수신사","조천사"],          # 회답 겸 쇄환사 제외 (K: 조선통신사와 유사)
 "동북항일연군 개편":["조선혁명군","한국 독립군","조선의용대","한국광복군","북로군정서","조선의용군"],
 "경복궁 중건을 위해 제작":["상평통보","백동화","해동통보","명도전","건원중보","전환국"],
 "2천만 민중의 공의":["좌우 합작 위원회","조선 건국 준비 위원회","대한민국 임시 정부","신한 청년당","동제사","독립 협회"],
 "경학사":["독립 협회","대한 자강회","보안회","신간회","대한광복회","조선어학회"],
 "중종반정으로 폐위":["조선 광해군","조선 단종","조선 중종","조선 명종","조선 세조","조선 인종"],
 "미륵불 자처":["후백제 견훤","고려 태조","신라 경순왕 김부","의천","지눌","원효"],
 "왕실 외척 다툼":["기묘사화","갑자사화","무오사화","계유정난","중종반정","인조반정"],
 "민종식의 의병부대 홍주성 점령":["정미의병","호남 의병","13도 창의군","을사사화","중종반정","인조반정"],
 "진성대군 추대":["인조반정","계유정난","을사사화","기묘사화","갑자사화","무오사화"],
}
DROP={  # 학습제외: 같은 내용을 담은 카드가 이미 있다
 ("양현고 운영·재정 관리","관학 교육의 재정 지원"):
   "출처 3자리(61-9 ④·65-10 ④·68-9 ③) 모두 '다른 왕 때 일'을 가리는 오답 보기다. 학습 가치는 양현고 → 고려 예종 이고 그 카드가 이미 있다. 답이 문장이라 외울 대상도 아니다.",
 ("조선 형평사","백정의 신분 해방과 사회적 차별 철폐"):
   "출처 74-40 ② 는 일제강점기에 안 맞는 것을 고르는 문항의 오답 보기다(정답은 ⑤ 새마을 운동). 필요한 지식은 조선 형평사 → 일제강점기 문화통치기 이고 그 카드가 5자리로 이미 있다.",
}
DRY = "--apply" not in sys.argv
def norm(s): return re.sub(r'[\s·.,()\-]','',s or '')
with master.locked(W), master.connect(W) as db:
    db.execute('begin immediate')
    cards={r['keyword']+'|'+(r['answer'] or ''):dict(r) for r in db.execute('select * from cards where excluded is null')}
    bykw={}
    for r in db.execute('select * from cards where excluded is null'):
        bykw.setdefault(r['keyword'],[]).append(dict(r))
    n=m=0
    for kw,opts in PIN.items():
        rs=[r for r in bykw.get(kw,[]) if len({x['option'] for x in db.execute('select option from distractors where card_id=?',(r['card_id'],))})<4]
        for r in rs:
            own={norm(x) for x in (r['answer'] or '').split('·')}|{norm(r['answer'])}
            keep=[o for o in opts if norm(o) not in own]
            have=[x['option'] for x in db.execute('select distinct option from distractors where card_id=?',(r['card_id'],))]
            final=list(dict.fromkeys(have+keep))[:8]
            print(f"  {kw[:28]:30}| 정답 {r['answer'][:20]:22}| {len(have)} -> {len(final)}개  {final}")
            n+=1
            if DRY: continue
            db.execute('delete from distractors where card_id=?',(r['card_id'],))
            parts=[x.strip() for x in r['answer'].split('·') if x.strip()] or [r['answer']]
            srcmap={o:('지정' if o in keep else '기출') for o in final}
            for a in parts:
                for rank,o in enumerate(final,1):
                    db.execute('insert into distractors values(?,?,?,?,?)',(r['card_id'],a,rank,o,srcmap[o]))
            db.execute("update cards set pool_status='확인' where card_id=?",(r['card_id'],))
    for (kw,ans),why in DROP.items():
        r=cards.get(kw+'|'+ans)
        if not r: print("   ! 못 찾음:",kw,ans); continue
        print(f"  학습제외  {kw[:26]:28}| {ans[:30]}")
        m+=1
        if DRY: continue
        db.execute("update cards set excluded=?,study_order=null where card_id=?",(why,r['card_id']))
        db.execute('delete from distractors where card_id=?',(r['card_id'],))
        # 배포 CSV 도 같이 맞춘다 — store.save 와 달리 여기서는 직접 갱신해야 한다
        for d in db.execute('select deck,position,row_json from deck_rows where card_id=?',(r['card_id'],)).fetchall():
            item=json.loads(d['row_json']); item['학습제외']=why
            db.execute('update deck_rows set row_json=? where deck=? and position=?',(master.dumps(item),d['deck'],d['position']))
    if not DRY:
        at=time.strftime('%Y-%m-%dT%H:%M:%S')
        db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',
                   ('*',at,master.dumps(dict(operation='pin_distractors',at=at,pinned=n,excluded=m))))
        db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        db.execute('insert or replace into meta values(?,?)',('count_distractors',str(db.execute('select count(*) from distractors').fetchone()[0])))
        db.commit()
    else: db.rollback()
print(("[적용] " if not DRY else "[미리보기] ")+f"지정 {n}장 · 학습제외 {m}장")
if not DRY: master.export_unlocked(W)
