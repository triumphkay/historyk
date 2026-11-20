# check.issues 에 기계 표시를 다시 쓰는 공용 함수 (detect_reverse / detect_missing_cross 가 쓴다).
# - prefix 로 시작하는 기존 줄은 지우고 marks 를 새로 넣는다. 다른 issues 는 그대로.
# - `note` 는 issues 와 같은 길이·순서의 배열이다. K 가 답을 적는 자리 (6.1). 남는 줄의 note 는 보존하고 새 줄은 "" 로 둔다.
#   issues 가 비면 note 도 없앤다. 답을 적지 않은 note("") 는 K 가 문항을 직접 고쳐 해결했다는 뜻이다.
# - 파일은 통째로 덤프하지 않고 check 블록 텍스트만 바꿔 쓴다 (K 의 압축 포맷 보존).
import json,glob,re,os
def write_marks(prefix,marks):
    changed=0
    for f in sorted(glob.glob('sources/handchecked/*.json')):
        rd=os.path.basename(f)[:-5]; txt=open(f,encoding='utf-8').read(); qs=json.loads(txt)
        if not all('check' in q for q in qs): continue  # check 블록이 없는 문항이 있는 회차(분석 전 골조)는 표시하지 않음 (K 11-20)
        blocks=list(re.finditer(r'"check": \{\n(.*?)\n    \}',txt,re.S)); assert len(blocks)==len(qs),(f,len(blocks),len(qs))
        out=[];pos=0
        for q,m in zip(qs,blocks):
            qid=f"{rd}-{q['number']}"; ck=q['check']
            cur=ck.get('issues',[]); notes=ck.get('note') or ['']*len(cur)
            if len(notes)!=len(cur): notes=(notes+['']*len(cur))[:len(cur)]
            keep=[(s,n) for s,n in zip(cur,notes) if not s.startswith(prefix)]
            new=[(s,'') for s in marks.get(qid,[])]
            issues=[s for s,n in keep+new]; note=[n for s,n in keep+new]
            if cur==issues and (ck.get('note') or [])==(note if issues else []) and ('note' in ck)==bool(issues): continue
            res=ck['result']
            if not issues and res=='의심': res='ok'
            if new and res=='ok': res='의심'
            body=f'      "at": {json.dumps(ck["at"])},\n      "scope": {json.dumps(ck["scope"],ensure_ascii=False)},\n      "result": {json.dumps(res,ensure_ascii=False)},\n'
            if issues:
                body+='      "issues": [\n'+',\n'.join('        '+json.dumps(s,ensure_ascii=False) for s in issues)+'\n      ],\n'
                body+='      "note": ['+', '.join(json.dumps(n,ensure_ascii=False) for n in note)+']'
            else: body+='      "issues": []'
            out.append(txt[pos:m.start(1)]); out.append(body); pos=m.end(1); changed+=1
        if out:
            out.append(txt[pos:]); open(f,'w',encoding='utf-8').write(''.join(out)); json.load(open(f,encoding='utf-8'))
    return changed
