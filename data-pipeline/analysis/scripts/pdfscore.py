import pdfplumber, re, os, json, sys
p=os.path.expanduser("~/mnt/historyk/temp/pdf/76회 한국사_문제지(심화).pdf")
qnum=re.compile(r'^(\d{1,2})\.$'); sc=re.compile(r'^\[(\d)점\]$')
res={}; qs=[]; ss=[]
with pdfplumber.open(p) as pdf:
    for pi,page in enumerate(pdf.pages):
        W=page.width
        for w in page.extract_words():
            x,y=w['x0'],w['top']; txt=w['text']
            col=0 if x < W/2 else 1
            m=qnum.match(txt)
            if m and x < W/2*col + W*0.12 + (W/2 if col else 0):
                qs.append((pi,col,y,int(m.group(1))))
            m2=sc.match(txt)
            if m2: ss.append((pi,col,y,int(m2.group(1))))
print("q markers:",len(qs),"score markers:",len(ss))
for pi,col,y,v in ss:
    cand=[q for q in qs if q[0]==pi and q[1]==col and q[2]<=y+6]
    if not cand: print("  미매칭 배점:",pi,col,y,v); continue
    q=max(cand,key=lambda z:z[2])
    if q[3] in res and res[q[3]]!=v: print("  충돌:",q[3],res[q[3]],v)
    res.setdefault(q[3],v)
miss=[i for i in range(1,51) if i not in res]
print("매칭:",len(res),"누락:",miss,"합계:",sum(res.values()))
json.dump(res,open(os.path.expanduser("~/hk/76_pdf_scores.json"),"w"))
