import pdfplumber, re, os, json, glob, sys
H=os.path.expanduser
OUT=H("~/hk/pdf_scores_all.json")
res=json.load(open(OUT)) if os.path.exists(OUT) else {}
qnum=re.compile(r'^(\d{1,2})\.$'); sc=re.compile(r'^\[(\d)점\]$')
files=sorted(glob.glob(H("~/mnt/historyk/temp/pdf/*.pdf")))
budget=int(sys.argv[1]) if len(sys.argv)>1 else 3
done=0
for f in files:
    sess=re.match(r'(\d{2})',os.path.basename(f)).group(1)
    if sess in res: continue
    if done>=budget: break
    qs=[];ss=[]
    with pdfplumber.open(f) as pdf:
        for pi,page in enumerate(pdf.pages):
            W=page.width
            for w in page.extract_words():
                x,y,txt=w['x0'],w['top'],w['text']
                col=0 if x<W/2 else 1
                m=qnum.match(txt)
                if m and x < (W/2 if col else 0)+W*0.12: qs.append((pi,col,y,int(m.group(1))))
                m2=sc.match(txt)
                if m2: ss.append((pi,col,y,int(m2.group(1))))
    d={}
    for pi,col,y,v in ss:
        cand=[q for q in qs if q[0]==pi and q[1]==col and q[2]<=y+6]
        if cand: d.setdefault(max(cand,key=lambda z:z[2])[3],v)
    res[sess]={"scores":{str(k):v for k,v in d.items()},
               "matched":len(d),"qmark":len(qs),"smark":len(ss),"total":sum(d.values())}
    json.dump(res,open(OUT,"w"),ensure_ascii=False)
    print(f"{sess}회: 매칭 {len(d)}/50  합계 {sum(d.values())}점  (q{len(qs)}/s{len(ss)})",flush=True)
    done+=1
print("완료 회차:",sorted(res),flush=True)
