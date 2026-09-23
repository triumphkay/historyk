import csv,re,glob,json
def load(s,pi):
    L=[]
    for r in csv.DictReader(open(f'/tmp/img/ocr/{s}_{pi}.tsv'),delimiter='\t',quoting=3):
        t=(r.get('text') or '').strip()
        if t: L.append((t,int(r['left']),int(r['top']),int(r['width']),int(r['height'])))
    return L
def page_heads(L):
    W=max(x+w for t,x,y,w,h in L); mid=W/2
    H=[]
    for t,x,y,w,h in L:
        col=0 if x<mid else 1
        cx=x-(0 if col==0 else mid)
        if re.fullmatch(r'\[?[123][점\]]?',t) and cx>mid*0.8:   # score marker at right edge of column
            H.append((col,y,'s'))
        elif re.fullmatch(r'\d{1,2}[.,]',t) and cx<mid*0.2:
            H.append((col,y,'n',int(re.match(r'\d+',t).group())))
    # merge by (col, y within 25)
    H.sort(key=lambda h:(h[0],h[1]))
    M=[]
    for h in H:
        if M and M[-1]['col']==h[0] and abs(M[-1]['y']-h[1])<30:
            if h[2]=='n': M[-1]['n']=h[3]
            continue
        M.append(dict(col=h[0],y=h[1],n=h[3] if h[2]=='n' else None))
    return W,M
def session_heads(s):
    files=sorted(glob.glob(f'/tmp/img/ocr/{s}_*.tsv'),key=lambda f:int(f.split('_')[-1][:-4]))
    allh=[]
    for pi in range(len(files)):
        W,M=page_heads(load(s,pi))
        for m in M: m['pi']=pi;m['W']=W;allh.append(m)
    return allh
if __name__=='__main__':
    for s in range(57,78):
        h=session_heads(s);ns=[m['n'] for m in h]
        print(s,len(h),ns)

def assign(s):
    h=session_heads(s)
    # LIS on numbered heads
    idx=[i for i,m in enumerate(h) if m['n'] is not None and 1<=m['n']<=50]
    best={};prev={}
    for a in idx:
        best[a]=1;prev[a]=None
        for b in idx:
            if b>=a: break
            if h[b]['n']<h[a]['n'] and best[b]+1>best[a]: best[a]=best[b]+1;prev[a]=b
    end=max(idx,key=lambda i:best[i]);chain=[]
    while end is not None: chain.append(end);end=prev[end]
    chain=chain[::-1]
    for m in h: m['q']=None
    for i in chain: h[i]['q']=h[i]['n']
    anchors=[(-1,0)]+[(i,h[i]['n']) for i in chain]+[(len(h),51)]
    for (i0,q0),(i1,q1) in zip(anchors,anchors[1:]):
        mid=list(range(i0+1,i1))
        if len(mid)==q1-q0-1:
            for k,i in enumerate(mid): h[i]['q']=q0+1+k
    return h
def regions(s):
    h=assign(s);R={}
    for i,m in enumerate(h):
        if m['q'] is None: continue
        nxt=[n for n in h[i+1:] if n['pi']==m['pi'] and n['col']==m['col']]
        y2=nxt[0]['y'] if nxt else 10**6
        W=m['W'];x0,x1=(0,W/2) if m['col']==0 else (W/2,W)
        R[m['q']]=(m['pi'],(x0,m['y']-15,x1,y2-10))
    return R
