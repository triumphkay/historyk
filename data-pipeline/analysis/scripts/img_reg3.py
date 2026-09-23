import sys,json;sys.path.insert(0,'/tmp/img')
from q import pdf,locate3
S=200/72
R=json.load(open('/tmp/img/regions.json'))
miss=[(59, 4), (60, 6), (60, 28), (61, 18), (64, 1), (64, 16), (65, 3), (65, 16), (66, 1), (67, 16), (68, 1), (69, 1), (69, 13), (69, 16), (73, 8), (73, 15), (74, 3)]
for s,q in miss:
    if str(q) in R[str(s)]: continue
    r=locate3(pdf(s),q)
    if r: R[str(s)][str(q)]=(r[0],[r[1].x0*S,r[1].y0*S,r[1].x1*S,r[1].y1*S],'eng')
    print(s,q,bool(r),flush=True)
    json.dump(R,open('/tmp/img/regions.json','w'))
