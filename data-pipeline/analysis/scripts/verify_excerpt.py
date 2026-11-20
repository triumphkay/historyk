# 실제 문구 검증: 쉼표로 나눈 발췌 조각마다 원문(선택지·보기·지문)에 그대로 들어 있어야 하고, 원문 순서대로여야 한다 (PROJECT.md 6.2)
# 괄호 없는 줄(실제 문구 = 제시 키워드)도 본다 (11-20) — 꼬리 `:조건`·`@분류` 는 떼고 비교한다.
# 띄어쓰기만 다른 것은 어긋남과 따로 센다 (`띄어쓰기`).
import json,glob,re,os,sys
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
def norm(s): return re.sub(r'\s+',' ',s).strip()
bad=[]; total=0; total_nb=0
def nosp(x): return re.sub(r'\s+','',x)
TAIL=re.compile(r'(:[가-힣]+|@[^,]+)$')
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=f[-7:-5]
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        src_o=q.get('statements') if q.get('form')=='보기형식' else (q.get('timeline') if q.get('form')=='연표형식' else (q.get('options') or []))
        ptxt=' '.join(x if isinstance(x,str) else json.dumps(x,ensure_ascii=False) for x in (q.get('passage') or [])) + ' ' + ' '.join(q.get('timeline') or [])
        for k in ('passage-analyze','analyze'):
            for i,s in enumerate(q.get(k) or []):
                m=re.match(r'^(.*?)\[([^\]]*)\]\s*-\s*(.*)$',s)
                if m:
                    if not m.group(1).strip(): continue
                    raw=m.group(1); total+=1
                elif '[' not in s and ' - ' in s and s.split(' - ')[0].strip():
                    raw=s.split(' - ')[0]; total_nb+=1
                else: continue
                text=norm(ptxt) if k=='passage-analyze' else norm(src_o[i] if i<len(src_o) else '')
                frags=[TAIL.sub('',norm(x)).strip() for x in raw.split(',') if x.strip()]
                pos=-1; why=''
                for fr in frags:
                    j=text.find(fr,max(pos,0))
                    if j<0: j=text.find(fr)
                    if j<0:
                        why=(f'띄어쓰기: {fr}' if nosp(fr) in nosp(text) else f'없음: {fr}'); break
                    if j<pos: why=f'순서: {fr}'; break
                    pos=j
                if why: bad.append((f"{rd}-{q['number']}",k[:2]+str(i+1),raw,why))
sp=[b for b in bad if b[3].startswith('띄어쓰기')]; bad=[b for b in bad if not b[3].startswith('띄어쓰기')]+sp
print(f'실제 문구 {total+total_nb}줄(괄호 있는 줄 {total} · 없는 줄 {total_nb}) 중 원문과 어긋남 {len(bad)-len(sp)}줄 · 띄어쓰기만 다름 {len(sp)}줄')
with open('analysis/_scratch/excerpt-mismatch.tsv','w',encoding='utf-8') as w:
    w.write('문항\t줄\t실제 문구\t이유\n')
    for b in bad: w.write('\t'.join(b)+'\n')
if '-v' in sys.argv:
    for b in bad[:60]: print(' ',*b)
