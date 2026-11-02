import json,re,glob,collections,sqlite3,os
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
S='analysis/_scratch/'
os.makedirs(S,exist_ok=True)
D=json.load(open(S+'u.json')); keep=D['keep']; jkw=D['jkw']; ar=D['ar']; ae=D.get('ae',{}); pre=set(D['pre'])
KFIX=dict(l.rstrip('\n').split('\t') for l in open('analysis/scripts/kfix.tsv',encoding='utf-8') if l.strip())
dt=re.compile(r'\s\d{3,4}년(\s*\d{1,2}월)?(\s*\d{1,2}일)?$')
ACT=['간행','개설','개정','개척','개편','건립','게재','결성','공포','교환','구성','기용','도입','멸망','반포','반환','발급','발발','발표','병합','보급','복속','선포','설립','설치','수립','수복','승격','시해','시행','신원복구','실시','완성·반포','운영','유통','작성','재실시','저술','점령','정비','제작','제정','조성','조직','조판','주도','주조','준설','중건','증설','지급','진압','진출','창간','창건','창립','창설','책봉','천도','철폐','체결','추존','추진','축조','축출','침입','탈취','탈환','파견','편찬','폐지','함락','해산','혁파','확보','획득']
HARD=['전투','정변','반정','봉기','대첩','양요','왜란','호란','사화','환국']
pat=re.compile(r'^(.*?)\s*('+'|'.join(sorted(ACT,key=len,reverse=True))+r')$')
split={}
for k in keep:
    if k in KFIX: continue
    if re.search(r'('+'|'.join(HARD)+r')$',k): continue
    m=pat.match(k)
    if m and m.group(1).strip():
        n=m.group(1).strip()
        if jkw.get(n,0)+ar.get(n,0)+ae.get(n,0)>0: split[k]=n
U2=sorted({split.get(k,k) for k in keep})
c=sqlite3.connect('file:canonical/cards.sqlite3?mode=ro',uri=True)
cls=collections.defaultdict(collections.Counter)
for k,t,s,n in c.execute("select keyword,type,coalesce(nullif(type_sub,''),''),count(*) from cards group by 1,2,3"): cls[k][(t,s)]+=n
def inherit(k):
    v=cls.get(k)
    if not v: return None
    best=None
    for (t,s),n in sorted(v.items(),key=lambda x:(-x[1],-len(x[0][1]))):
        cl=t+(' > '+s if s else '')
        if cl.startswith(('설명','고유키워드')) and len(v)>1: continue
        best=best or cl
    return '사건 > 운동' if best=='사건 > 활동' else best
T2C={'왕':'인물 > 왕','인물':'인물','국가':'단체 > 국가','사건':'사건','정부':'시대 > 정권','단체':'단체 > 기관','지역':'지역 > 국내','기구':'제도 > 기구','문화유산':'문화 > 유산','운동':'사건 > 운동','군사조직':'단체 > 군사조직','선사시대':'선사시대','상대국가':'단체 > 국가','제도':'제도 > 정책','개혁':'개혁','종교':'문화 > 사상','조약':'제도 > 조약','역사서':'문화 > 기록 > 역사서','궁궐':'문화 > 유산 > 건축','헌법':'제도 > 헌법','신문':'문화 > 기록 > 신문','신분':'단체 > 신분','의병':'단체 > 의병','세시풍속':'문화 > 풍속','사절단':'단체 > 사절단','시기':'시대'}
votes=collections.defaultdict(collections.Counter)
for f in glob.glob('sources/handchecked/*.json'):
    for q in json.load(open(f,encoding='utf-8')):
        t=q.get('type')
        for fld in ('passage-analyze','analyze'):
            for x in (q.get(fld) or []):
                l=str(x)
                if ' - ' not in l: continue
                m=re.search(r'\[([^\]]*)\]',l); tail=None
                if m:
                    for p in m.group(1).split(','):
                        for seg in p.split(' > '):
                            if ':' in seg: tail=seg.split(':')[1].strip()
                cl=T2C.get(tail or t)
                if not cl: continue
                for a in l.rsplit(' - ',1)[1].split(','):
                    a=dt.sub('',a.strip()).strip()
                    if a: votes[split.get(a,a)][cl]+=1
json.dump({'split':split,'U2':U2,'votes':{k:dict(v) for k,v in votes.items()},
           'inh':{k:inherit(k) for k in U2 if inherit(k)}},open(S+'m.json','w'),ensure_ascii=False)
print('split',len(split),'U2',len(U2))
