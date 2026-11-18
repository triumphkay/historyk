# 데이터 세션 도구 (11-18). 문서 점검 — 합쳐진 이력 줄·표 칸 수·없는 커밋·없는 경로.
#   python3 data-pipeline/analysis/scripts/doc_check.py PROJECT.md HANDOFF.md   (파일은 저장소 뿌리 기준)
import re,os,subprocess,sys
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # 저장소 뿌리 (historyk)
files=sys.argv[1:]
hashes=set(subprocess.run(['git','-C',ROOT,'log','--all','--format=%h %H'],capture_output=True,text=True).stdout.split())
def exists_hash(h): return any(x.startswith(h) for x in hashes)
for f in files:
    L=open(os.path.join(ROOT,f),encoding='utf-8').read().split('\n')
    print('=====',f,len(L))
    # 1 merged list items
    for i,l in enumerate(L,1):
        for m in re.finditer(r'(?<!^)(?<=\S)\s*- \*\*20\d\d-',l):
            if m.start()>0: print(f'  합쳐진 이력? {i}: …{l[max(0,m.start()-40):m.start()+30]}')
    # 2 tables
    i=0
    while i<len(L):
        if L[i].lstrip().startswith('|') and i+1<len(L) and re.match(r'^\s*\|[\s:\-|]+\|\s*$',L[i+1]):
            hdr=L[i]; n=len(re.findall(r'(?<!\\)\|',re.sub(r'`[^`]*`','',hdr)))
            j=i+2
            while j<len(L) and L[j].lstrip().startswith('|'):
                k=len(re.findall(r'(?<!\\)\|',re.sub(r'`[^`]*`','',L[j])))
                if k!=n: print(f'  표 칸 수 {k}≠{n} 줄 {j+1}: {L[j][:70]}')
                j+=1
            i=j
        else: i+=1
    # 3 commit hashes
    for i,l in enumerate(L,1):
        for h in re.findall(r'`([0-9a-f]{7,40})`',l):
            if not exists_hash(h): print(f'  없는 커밋 {h} 줄 {i}')
    # 4 paths
    seen=set()
    for i,l in enumerate(L,1):
        for p in re.findall(r'`((?:data-pipeline/|analysis/|hardcodes/|output/|web/|sources/|backups/|scripts/)[^`\s]*)`',l):
            p2=p.rstrip('/').split('#')[0]
            if '*' in p2 or '<' in p2 or '{' in p2: continue
            cands=[os.path.join(ROOT,p2),os.path.join(ROOT,'data-pipeline',p2),os.path.join(ROOT,'data-pipeline/analysis',p2)]
            if not any(os.path.exists(c) for c in cands) and p2 not in seen:
                seen.add(p2); print(f'  없는 경로 {p2} 줄 {i}')
