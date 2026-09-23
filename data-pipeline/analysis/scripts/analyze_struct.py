import sqlite3, json, collections, os, re
DB=os.path.expanduser("~/mnt/historyk/data-pipeline/database/korean-history.db")
c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
rows=[dict(r) for r in c.execute("select * from sessions")]
J=lambda s: json.loads(s or '[]')

# ---- 1) clue 재사용률 ----
q_of_clue=collections.defaultdict(set)   # clue -> 문항id
tgt_of_clue=collections.defaultdict(collections.Counter)
pair=[]
for r in rows:
    qt=r['type']
    for A,R in ((J(r['passage_analyze']),J(r['passage_result'])),
                (J(r['option_analyze']),J(r['option_result']))):
        if len(A)!=len(R): continue
        for a,t in zip(A,R):
            a=(a or '').strip(); t=(t or '').strip()
            if not a or not t: continue
            q_of_clue[a].add(r['id']); tgt_of_clue[a][t]+=1
            pair.append((a,qt,t))
n=collections.Counter(len(v) for v in q_of_clue.values())
tot=len(q_of_clue)
print(f"고유 clue {tot}개 / 등장 문항수 분포:")
for k in sorted(n)[:6]: print(f"   {k}개 문항에만 등장: {n[k]}개 ({n[k]/tot*100:.0f}%)")
print(f"   6개 이상: {sum(v for k,v in n.items() if k>=6)}개")
print(f"   평균 재사용: {sum(len(v) for v in q_of_clue.values())/tot:.2f} 문항/clue")
print()

# ---- 2) 답(target) 쪽 집중도 ----
tg=collections.Counter(t for _,_,t in pair)
print(f"고유 target {len(tg)}개 / 평균 {len(pair)/len(tg):.2f}회 등장")
print("상위 target:",tg.most_common(10))
print()

# ---- 3) target 좌표 정규화 후 집중도 ----
def norm(t):
    t=re.sub(r'\s*\d{1,4}년(\s*\d{1,2}월)?(\s*\d{1,2}일)?$','',t).strip()
    for m in ['전기','후기','중기','초기','상대','중대','하대','무신집권기','세도정치기','섭정기','민족말살기']:
        t=t.replace(' '+m,'')
    return t.strip()
tgn=collections.Counter(norm(t) for _,_,t in pair)
print(f"좌표 정규화 후 고유 target {len(tgn)}개 / 평균 {len(pair)/len(tgn):.2f}회")
print("상위:",tgn.most_common(10))
print()

# ---- 4) (clue, 분류) -> 답 이 결정적인가 ----
multi=[k for k,v in tgt_of_clue.items() if len(v)>1]
print(f"답이 2개 이상으로 갈리는 clue: {len(multi)}개 / {tot}개 ({len(multi)/tot*100:.1f}%)")
ck=collections.defaultdict(collections.Counter)
for a,qt,t in pair: ck[(a,qt)][t]+=1
mk=[k for k,v in ck.items() if len(v)>1]
print(f"(clue,분류) 조합으로도 갈리는 경우: {len(mk)}개 / {len(ck)}개 ({len(mk)/len(ck)*100:.1f}%)")
ckn=collections.defaultdict(collections.Counter)
for a,qt,t in pair: ckn[(a,qt)][norm(t)]+=1
mkn=[k for k,v in ckn.items() if len(v)>1]
print(f"좌표 정규화까지 적용하면: {len(mkn)}개 ({len(mkn)/len(ckn)*100:.1f}%) 만 남음")
print()
print("정규화 후에도 갈리는 사례 8개:")
for k in mkn[:8]:
    print(f"   {k} -> {dict(ckn[k])}")
