import sys,json;sys.path.insert(0,'/tmp/img')
from q import pdf,locate
from hdr import assign
S=200/72
def all_regions():
    R={}
    for s in range(57,78):
        d=pdf(s);R[s]={}
        h=assign(s)
        # q1 fallback
        if not any(m['q']==1 for m in h) and h and h[0]['q'] is None and h[0]['pi']==0: h[0]['q']=1
        for i,m in enumerate(h):
            if m['q'] is None: continue
            nxt=[n for n in h[i+1:] if n['pi']==m['pi'] and n['col']==m['col']]
            y2=nxt[0]['y'] if nxt else 10**6
            W=m['W'];x0,x1=(0,W/2) if m['col']==0 else (W/2,W)
            R[s][m['q']]=(m['pi'],[x0,m['y']-15,x1,y2-10],'ocr')
        if len(d[1].get_text())>100:
            for q in range(1,51):
                r=locate(d,q)
                if r: R[s][q]=(r[0],[r[1].x0*S,r[1].y0*S,r[1].x1*S,r[1].y1*S],'text')
    return R
if __name__=='__main__':
    R=all_regions();json.dump(R,open('/tmp/img/regions.json','w'))
    occ=json.load(open('/mnt/user-data/uploads/historyk/data-pipeline/analysis/_img_occ.json'))
    miss=sorted(set((o['s'],o['q']) for o in occ if o['q'] not in R[o['s']]))
    print(len(miss),miss)
