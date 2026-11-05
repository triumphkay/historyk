# 실제 문구 검증: 쉼표로 나눈 발췌 조각마다 원문(선택지·보기·지문)에 그대로 들어 있어야 하고, 원문 순서대로여야 한다 (PROJECT.md 6.2)
import json,glob,re,os,sys
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
def norm(s): return re.sub(r'\s+',' ',s).strip()
bad=[]; total=0
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=f[-7:-5]
    for q in json.load(open(f,encoding='utf-8')):
        src_o=q.get('statements') if q.get('form')=='보기형식' else (q.get('timeline') if q.get('form')=='연표형식' else (q.get('options') or []))
        ptxt=' '.join(x if isinstance(x,str) else json.dumps(x,ensure_ascii=False) for x in (q.get('passage') or [])) + ' ' + ' '.join(q.get('timeline') or [])
        for k in ('passage-analyze','analyze'):
            for i,s in enumerate(q.get(k) or []):
                m=re.match(r'^(.*?)\[([^\]]*)\]\s*-\s*(.*)$',s)
                if not m or not m.group(1).strip(): continue
                raw=m.group(1); total+=1
                text=norm(ptxt) if k=='passage-analyze' else norm(src_o[i] if i<len(src_o) else '')
                frags=[norm(x) for x in raw.split(',') if x.strip()]
                pos=-1; why=''
                for fr in frags:
                    j=text.find(fr)
                    if j<0: why=f'없음: {fr}'; break
                    if j<pos: why=f'순서: {fr}'; break
                    pos=j
                if why: bad.append((f"{rd}-{q['number']}",k[:2]+str(i+1),raw,why))
print(f'실제 문구 {total}줄 중 원문과 어긋남 {len(bad)}줄')
with open('analysis/_scratch/excerpt-mismatch.tsv','w',encoding='utf-8') as w:
    w.write('문항\t줄\t실제 문구\t이유\n')
    for b in bad: w.write('\t'.join(b)+'\n')
if '-v' in sys.argv:
    for b in bad[:60]: print(' ',*b)
