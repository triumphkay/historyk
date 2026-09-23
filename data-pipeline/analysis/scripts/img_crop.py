import sys,json;sys.path.insert(0,'/tmp/img')
from q import *
from PIL import Image,ImageDraw
# (고유넘버, 키워드, 매핑ID, 회차, 문항, crop box @150dpi region coords, whiteout)
T=[('K0150','경천사지 십층석탑','7217001',72,17,(305,94,584,600),[(0,0,50,166)]),
   ('K1001','월정사 팔각구층석탑','7217301',72,17,(511,697,666,875),[]),
   ('K0321','금동 대향로','7604001',76,4,(100,190,370,480),[]),
   ('K0241','관촉사 석조 미륵보살 입상','7518001',75,18,(460,120,720,556),[]),
   ('K0995','원각사지 십층 석탑','5720101',57,20,(208,464,312,606),[]),
   ('K1051','이불병좌상','6810101',68,10,(170,512,341,691),[]),
   ('K1303','천마도','7704001',77,4,(280,362,470,455),[]),
   ('K0376','나큰 석상 미륵존','6716001',67,16,(502,521,621,693),[]),
   ('K1112','장군총','7403001',74,3,(185,284,445,537),[]),
]
meta=[]
for k,kw,mid,s,q,b,wo in T:
    d=pdf(s);pi,r=locate3(d,q)
    pm=d[pi].get_pixmap(clip=r,dpi=300);im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
    c=im.crop(tuple(v*2 for v in b));dr=ImageDraw.Draw(c)
    for w in wo: dr.rectangle(tuple(v*2 for v in w),fill=c.getpixel((c.width-5,5)))
    fn=f'{k}_{mid}.jpg';c.save('out/'+fn,quality=88);meta.append(dict(고유넘버=k,키워드=kw,매핑ID=mid,회차=s,문항=q,파일=fn))
json.dump(meta,open('out/images.json','w'),ensure_ascii=False,indent=1)
ims=[Image.open('out/'+m['파일']) for m in meta];H=300
row=[i.resize((int(i.width*H/i.height),H)) for i in ims];W=sum(i.width for i in row)+10*len(row)
s=Image.new('RGB',(W,H),'white');x=0
for i in row: s.paste(i,(x,0));x+=i.width+10
s.save('crops.png')
