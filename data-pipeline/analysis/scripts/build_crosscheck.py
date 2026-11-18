"""교차 검증 — 다른 AI 에게 줄 눈가림 풀이 파일 (K 11-18).
학습 대상 글 카드의 문제(1형·2형·연도)를 정답을 숨기고 보기를 섞어 analysis/crosscheck/q01~.tsv 로 낸다. 이미지 카드는 q11.tsv 와 그림 모음(카드 한 장 = 사진을 번호 붙여 한 장으로 이은 그림, img/b01~ 에 10장씩)으로 낸다.
정답표는 analysis/_scratch/crosscheck-key.json (다른 AI 에게 주지 않는다 — git 에도 넣지 않는다).
보기 = 정답 + 오답 전부(앱은 오답 중 4개를 무작위로 쓰므로 모두 본다). 학습 제외·질문 안 내는 정답은 뺀다."""
import json,hashlib,random,os
os.chdir(os.path.join(os.path.dirname(__file__),'..','..'))
C=json.load(open('output/cards.json',encoding='utf-8'))['cards']
Q=json.load(open('output/questions.json',encoding='utf-8'))['cards']
D=json.load(open('output/distractors.json',encoding='utf-8'))['cards']
L=sorted([c for c in C if not c.get('excluded') and not c.get('no_quiz')],key=lambda c:(c['form'],c['category'] or c['ask'] or '',c['front_a']))
items={'1형':[],'2형':[],'연도':[]}
for c in L:
    e=D[c['card_id']]; qs=Q[c['card_id']]
    if c.get('multi'):
        a0=c['answers'][0]; q=qs[a0['name']]
        if not q.get('asked'): continue
        items[c['form']].append(dict(key=a0['review_key'],kind=c['form'],q=q['question'],ans=[a['display'] for a in c['answers']],opts=[o['display'] for o in e['answers'][a0['name']]['options']]))
        continue
    for a in c['answers']:
        q=qs[a['name']]; x=e['answers'][a['name']]
        if not q.get('asked'): continue
        items[c['form']].append(dict(key=a['review_key'],kind=c['form'],q=q['question'],ans=[a['display']],opts=[o['display'] for o in x['options']]))
        if q.get('year') and x.get('year_options'):
            items['연도'].append(dict(key=a['review_key'],kind='연도',q=q['year']['question'],ans=[q['year']['display']],opts=[o['display'] for o in x['year_options']]))
size={'1형':6,'2형':3,'연도':1}; files=[]; key={}; n=0; L8='ABCDEFGH'
for k in ('1형','2형','연도'):
    it=items[k]; m=size[k]; per=-(-len(it)//m)
    for i in range(m): files.append(it[i*per:(i+1)*per])
for fi,chunk in enumerate(files,1):
    rows=[]
    for x in chunk:
        n+=1; qid=f"Q{n:04d}"
        ch=list(dict.fromkeys(x['ans']+[o for o in x['opts'] if o not in x['ans']]))
        random.Random(hashlib.md5(x['key'].encode()+x['kind'].encode()).hexdigest()).shuffle(ch)
        key[qid]=dict(file=f"q{fi:02d}",key=x['key'],kind=x['kind'],question=x['q'],answer=sorted(L8[ch.index(a)] for a in x['ans']),choices={L8[i]:v for i,v in enumerate(ch)})
        rows.append('\t'.join([qid,x['q']]+[f"{L8[i]}. {v}" for i,v in enumerate(ch)]))
    open(f"analysis/crosscheck/q{fi:02d}.tsv",'w',encoding='utf-8').write('번호\t질문\t보기\n'+'\n'.join(rows)+'\n')
    print(f"q{fi:02d}.tsv {len(chunk)}문제 ({chunk[0]['kind']})")
# ---- 이미지 카드 (K 11-18: 이미지 카드도 넣는다)
from PIL import Image,ImageDraw,ImageFont
import shutil
I=sorted([c for c in json.load(open('output/image_cards.json',encoding='utf-8'))['cards'] if not c.get('excluded')],key=lambda c:(c['category'] or '',c['image']))
F=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc',28)
shutil.rmtree('analysis/crosscheck/img',ignore_errors=True)
rows=[]
for j,c in enumerate(I):
    nm=c['answers'][0]; x=D[c['card_id']]['answers'][nm]; q=Q[c['card_id']][nm]
    n+=1; qid=f"Q{n:04d}"; ans=[x['display']]
    ch=list(dict.fromkeys(ans+[o['display'] for o in x['options'] if o['display'] not in ans]))
    random.Random(hashlib.md5(c['review_keys'][nm].encode()).hexdigest()).shuffle(ch)
    ims=[Image.open('sources/images/'+f).convert('RGB') for f in c['files']]
    W=360; H=420; cols=min(4,len(ims)); rws=-(-len(ims)//cols)
    sheet=Image.new('RGB',(cols*W,60+rws*H),'white'); d=ImageDraw.Draw(sheet); d.text((10,10),f"{qid}  (사진 {len(ims)}장)",fill='black',font=F)
    for k,im in enumerate(ims):
        im.thumbnail((W-20,H-60)); X=(k%cols)*W; Y=60+(k//cols)*H
        sheet.paste(im,(X+10,Y+50)); d.text((X+10,Y+8),f"사진 {k+1}",fill='red',font=F)
    b=f"b{j//10+1:02d}"; os.makedirs(f"analysis/crosscheck/img/{b}",exist_ok=True); sheet.save(f"analysis/crosscheck/img/{b}/{qid}.png")
    key[qid]=dict(file='q11',batch=b,key=c['review_keys'][nm],kind='이미지',question=q['question'],answer=[L8[ch.index(ans[0])]],choices={L8[i]:v for i,v in enumerate(ch)},photos=c['files'])
    rows.append('\t'.join([qid,b,q['question'],f"사진 {len(ims)}장"]+[f"{L8[i]}. {v}" for i,v in enumerate(ch)]))
open('analysis/crosscheck/q11.tsv','w',encoding='utf-8').write('번호\t그림 묶음\t질문\t사진\t보기\n'+'\n'.join(rows)+'\n')
print(f"q11.tsv {len(I)}문제 (이미지) · 그림 analysis/crosscheck/img/b01~b{(len(I)-1)//10+1:02d}")
os.makedirs('analysis/_scratch',exist_ok=True)
json.dump(key,open('analysis/_scratch/crosscheck-key.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('모두',n,'문제 · 정답표 analysis/_scratch/crosscheck-key.json')
