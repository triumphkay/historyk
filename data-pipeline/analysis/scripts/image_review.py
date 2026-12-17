#!/usr/bin/env python3
"""새 이미지 교체 검수표(html) 만들기 — 이름·기존 파일명·원래 이미지·최종 이미지·방법·상태.
사용: python3 analysis/scripts/image_review.py <원본 보관 폴더> <파일명 목록.json> <출력.html>
  파일명 목록.json: [["i581602.png","유물 마커 그림"], ...]  (출력은 analysis/_scratch/ 에 쓴다)
PIL 이 필요하다 (/opt/homebrew/bin/python3.13)."""
import json,io,base64,html,sys
from PIL import Image
B,L,O=sys.argv[1:4]
cards=json.load(open('output/image_cards.json'))['cards']; used={}; nm={}
for c in cards:
    if c['ask']=='이름':
        for f in c['files']: used[f]=1; nm[f]=c['image']
for n,gs in json.load(open('hardcodes/image-same.json'))['묶음'].items():
    for g in gs:
        for f in g: nm.setdefault(f,n)
def uri(p):
    im=Image.open(p).convert('RGB'); im.thumbnail((240,240)); b=io.BytesIO(); im.save(b,'JPEG',quality=80); return 'data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()
rows=[f"<tr><td>{html.escape(nm.get(f,'?'))}</td><td>{f}</td><td><img src='{uri(B.rstrip('/')+'/'+f)}'></td><td><img src='{uri('sources/images/'+f)}'></td><td>{html.escape(k)}</td><td>{'사용' if f in used else '합쳐서 미사용'}</td></tr>" for f,k in sorted(json.load(open(L)),key=lambda x:(nm.get(x[0],''),x[0]))]
open(O,'w',encoding='utf-8').write("<meta charset=utf-8><style>td,th{border:1px solid #ccc;padding:4px}img{max-width:240px;background:#eee}table{border-collapse:collapse}</style><table><tr><th>이름</th><th>기존 파일명</th><th>원래 이미지</th><th>최종 이미지</th><th>방법</th><th>상태</th></tr>%s</table>"%''.join(rows))
