import json,sys,fitz,os;sys.path.insert(0,'/tmp/img')
from q import pdf
from rev import region_img
from PIL import Image,ImageDraw
B=json.load(open('blobs.json'))
from rev import blobs
# (고유넘버, 키워드, 회차, 문항, slot설명, 방식, 값)
T=[('K0150','경천사지 십층석탑',72,17,'지문','box',(305,94,584,600)),
   ('K0150','경천사지 십층석탑',75,18,'보기3','blob',3),
   ('K1001','월정사 팔각구층석탑',72,17,'보기3','blob',5),
   ('K0995','원각사지 십층 석탑',57,20,'보기1','blob',3),
   ('K1051','이불병좌상',68,10,'보기1','blob',1),
   ('K0241','관촉사 석조 미륵보살 입상',67,16,'보기3','blob',3),
   ('K0314','금강내산',73,26,'보기1','blob',1),
   ('K0321','금동 대향로',69,16,'보기1','blob',4),
   ('K0335','기마인물형 토기',74,13,'보기1','blob',2),
   ('K0372','나전 국화 넝쿨무늬 합',62,13,'보기1','blob',5),
   ('K0833','수월관음도',62,13,'보기3','blob',7),
   ('K0624','백두산정계비',71,24,'지문','box',(233,272,428,536)),
   ('K0700','비파형 동검',70,1,'지문','box',(280,462,375,650)),
   ('K0724','산수무늬벽돌',76,4,'보기1','blob',3),
   ('K1303','천마도',75,3,'보기5','blob',6),
   ('K1305','천마총 금제 관식',77,4,'보기4','blob',4),
   ('K1316','청자 어룡 모양 주전자',76,17,'보기1','blob',1),
   ('K1491','호우총 청동 그릇',77,13,'보기4','blob',7),
   ('K0082','가지무늬토기',68,49,'보기3','page',(11,(612,489,680,552))),
]
os.makedirs('out2',exist_ok=True);meta=[]
for k,kw,s,q,sl,mode,v in T:
    if mode=='page':
        pi,r=v;pm=pdf(s)[pi].get_pixmap(clip=fitz.Rect(*r),dpi=300);c=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
    else:
        im=region_img(s,q,dpi=300)
        if mode=='blob':
            bl=blobs(region_img(s,q));b=bl[v]
        else: b=v
        c=im.crop(tuple(x*2 for x in b))
        if (k,s)==('K0150',72):
            ImageDraw.Draw(c).rectangle((0,0,100,332),fill=c.getpixel((c.width-5,5)))
    fn=f'{k}_{s}-{q}.jpg';c.save('out2/'+fn,quality=88)
    meta.append(dict(고유넘버=k,키워드=kw,회차=s,문항=q,위치=sl,파일=fn))
json.dump(meta,open('out2/images.json','w'),ensure_ascii=False,indent=1)
ims=[Image.open('out2/'+m['파일']) for m in meta];H=240
row=[i.resize((max(1,int(i.width*H/i.height)),H)) for i in ims]
lines=[];cur=[];w=0
for r in row:
    if w+r.width>2400: lines.append(cur);cur=[];w=0
    cur.append(r);w+=r.width+10
lines.append(cur)
s=Image.new('RGB',(2400,(H+10)*len(lines)),'white')
for li,l in enumerate(lines):
    x=0
    for r in l: s.paste(r,(x,li*(H+10)));x+=r.width+10
s.save('crops2.png');print(len(meta))
