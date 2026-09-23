# -*- coding: utf-8 -*-
"""한 문항에서 같은 정답을 가리키는 지문 단서가 여러 개일 때(과다 추출) 여분을 추려 낸다.
   기준(K): 식별 대상마다 핵심 단서 1개, 필요할 때만 2개.
   - 다른 문항에도 나오는 카드는 이 문항 매핑을 빼도 카드가 남는다 -> 배울 양이 안 줄어 목록에서 뺀다
   - 이 문항에만 있는 카드만 후보로 올린다 (빼면 카드가 사라진다)
   결과: analysis/HINT_TRIM.csv + analysis/HINT_TRIM.html (사람이 하나씩 보고 정하는 페이지)
   확정한 것은 analysis/hint_trim.json 으로 옮기면 override.py 의 DROP 이 읽어 간다."""
import csv, json, os, collections, html
B = os.path.expanduser("~/mnt/historyk/data-pipeline")
rows = []
for n in ('all.csv', 'all_wrong.csv'):
    for r in csv.DictReader(open(f"{B}/sources/original/{n}", encoding='utf-8-sig')):
        r['_덱'] = '정답덱' if n == 'all.csv' else '오답풀'; rows.append(r)
key = lambda r: (r['키워드'], r['요구조건'], r['정답'])
use = collections.defaultdict(list); cardmaps = collections.defaultdict(set)
for r in rows:
    for mid in r['매핑 ID'].split():
        q = mid[:4]; use[q].append((key(r), mid, r)); cardmaps[key(r)].add(q)
DONE = set()
_sp = f"{B}/analysis/hint_trim.json"
HAND = json.load(open(_sp, encoding='utf-8')) if os.path.exists(_sp) else []
for h in HAND: DONE.add(h['매핑 ID'])
# 원문 지문 (slot 0) — 문항마다 단서 전체를 보여 주기 위해
# 지문 항목 하나하나가 '시기 기준점' 인 문항은 단서를 줄이면 안 된다 (K 확인 2026-09-23)
#   연표형·순서형 — 항목마다 연도가 있어야 순서/위치를 잡는다
#   기간형        — 앞뒤 경계가 둘 다 필요하다
#   이후형        — 기준 시점이 지문 단서다
#   복수대상형     — 대상마다 단서가 하나씩 필요하다
SKIP_FORM = {'연표형', '순서형', '기간형', '이후형', '복수대상형'}
PASS = {}
for s in range(57, 78):
    for x in json.load(open(f"{B}/analysis/verified/{s}.json", encoding='utf-8')):
        q = f"{s}{x['number']:02d}"
        PASS[q] = {'asks': x.get('asks', ''), 'form': x.get('form', ''),
                   'hints': [(p.get('label', ''), p.get('hint', ''), p.get('answer', ''), p.get('date', ''))
                             for p in x.get('passage', [])]}
out = []
for q, items in sorted(use.items()):
    if PASS.get(q, {}).get('form') in SKIP_FORM: continue
    p = [(k, m, r) for k, m, r in items if m[4] == '0']
    g = collections.defaultdict(list)
    seen = set()
    for k, m, r in p:                      # 같은 카드가 한 문항에 두 번 걸린 것(이름 통일로 합쳐진 단서)은 한 장으로
        if k in seen: continue
        seen.add(k); g[k[2]].append((k, m, r))
    for ans, lst in g.items():
        if len(lst) < 2: continue
        lst = sorted(lst, key=lambda x: (-len(cardmaps[x[0]]), x[1]))
        keep = lst[0]
        for k, m, r in lst[1:]:
            if (r.get('학습등급') or '필수') != '필수': continue   # '참고' 는 이미 학습 대상이 아니다
            if len(cardmaps[k]) > 1: continue        # 다른 문항에도 있는 카드는 빼도 안 줄어든다
            if m in DONE: continue
            out.append({'회차': q[:2], '문항': q[2:], '정답': ans, '덱': r['_덱'],
                        '남길 단서': keep[0][0], '뺄 단서': k[0], '요구조건': k[1],
                        '타입': r['타입'], '세부': r['세부'], '연월일': r['연월일'], '매핑 ID': m})
# --- 검토 웹에 '재검토' 로 올린다 (python3 hinttrim.py --mark) ---
import sys, hashlib
if "--mark" in sys.argv:
    SP = f"{B}/analysis/review_edits.json"; d = json.load(open(SP, encoding="utf-8")); E = d["entries"]
    idmap = {key(r): r for r in rows}
    n = 0
    for o in out:
        k3 = (o["뺄 단서"], o["요구조건"], o["정답"]); r = idmap.get(k3)
        if not r: continue
        kid = hashlib.sha1("|".join(k3).encode()).hexdigest()[:12]
        vals = {f: r[f] for f in ("키워드", "타입", "요구조건", "세부", "정답", "연월일")}
        note = (f"[과다추출] {o['회차']}회 {int(o['문항'])}번 — 같은 정답({o['정답']})을 "
                f"'{o['남길 단서']}' 가 이미 가리킨다. 이 키워드는 이 문항에서만 나오므로 빼면 카드가 사라진다. "
                f"뺄 것이면 메모 맨 앞에 '제외' 라고 적어 주세요.")
        e = E.get(kid)
        if e is None:
            mp = set(r["매핑 ID"].split())
            for k2, e2 in E.items():
                if mp & set(e2.get("maps", [])) and k3 in (
                        tuple(e2["before"][f] for f in ("키워드","요구조건","정답")),
                        tuple((e2.get("after") or e2["before"])[f] for f in ("키워드","요구조건","정답"))):
                    kid, e = k2, e2; break
        if e:
            old = (e.get("note") or "").strip()
            e["status"] = "재검토"
            e["note"] = note + ("\n─── 이전 메모 ───\n" + old if old and not old.startswith("[과다추출]") else "")
            e["after"] = vals; e["before"] = e.get("before", vals)
        else:
            E[kid] = {"before": vals, "after": vals, "maps": r["매핑 ID"].split(),
                      "status": "재검토", "note": note, "history": []}
        n += 1
    json.dump(d, open(SP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"검토 웹에 '재검토' 표시 {n}건 — 키워드 전체 검토에서 '재검토' 로 거르면 된다")

P = f"{B}/analysis/HINT_TRIM.csv"
with open(P, 'w', encoding='utf-8-sig', newline='') as fp:
    w = csv.DictWriter(fp, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
byq = collections.defaultdict(list)
for o in out: byq[o['회차'] + o['문항']].append(o)
E = html.escape
sec = []
for q in sorted(byq):
    info = PASS.get(q, {'asks': '', 'form': '', 'hints': []})
    hs = []
    drop_kw = {o['뺄 단서'] for o in byq[q]}; keep_kw = {o['남길 단서'] for o in byq[q]}
    for lb, h, a, dt in info['hints']:
        cls = 'drop' if h in drop_kw else ('keep' if h in keep_kw else '')
        hs.append(f"<li class='{cls}'>{E(lb)} <b>{E(h)}</b> <span class=ar>→ {E(a)}</span>"
                  f"{'<span class=dt>'+E(dt)+'</span>' if dt else ''}</li>")
    cs = []
    for o in byq[q]:
        cs.append(f"""<div class=cand data-id="{o['매핑 ID']}">
  <div class=ck><b>{E(o['뺄 단서'])}</b> <span class=req>{E(o['요구조건'])}</span> → {E(o['정답'])}
    <span class=note>같은 정답을 <b>{E(o['남길 단서'])}</b> 가 이미 가리킨다 · 이 카드는 이 문항에서만 나온다</span></div>
  <div class=btns><button data-v="제외">제외</button><button data-v="유지">유지</button>
    <input placeholder="메모"></div></div>""")
    sec.append(f"""<section data-q="{q}"><h2>{q[:2]}회 {int(q[2:])}번 <span class=meta>{E(info['form'])} · {E(info['asks'])}</span></h2>
<ul class=hints>{''.join(hs)}</ul>{''.join(cs)}</section>""")
doc = """<!doctype html><meta charset=utf-8><title>지문 단서 정리</title>
<style>
body{font:15px/1.6 -apple-system,'Apple SD Gothic Neo',sans-serif;margin:0;background:#f6f6f7;color:#222}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #ddd;padding:10px 16px;display:flex;gap:12px;align-items:center;z-index:9}
header b{font-size:17px}#stat{color:#666}button{font:inherit;padding:4px 12px;border:1px solid #bbb;background:#fff;border-radius:6px;cursor:pointer}
button.on[data-v="제외"]{background:#c0392b;color:#fff;border-color:#c0392b}
button.on[data-v="유지"]{background:#2d7a3e;color:#fff;border-color:#2d7a3e}
main{max-width:860px;margin:0 auto;padding:16px}
section{background:#fff;border:1px solid #e2e2e4;border-radius:10px;padding:14px 16px;margin:0 0 14px}
h2{font-size:16px;margin:0 0 8px}.meta{font-weight:400;color:#888;font-size:13px}
ul.hints{list-style:none;margin:0 0 10px;padding:0;font-size:14px}
ul.hints li{padding:2px 0;color:#555}ul.hints li.keep{color:#1b6b31;font-weight:600}
ul.hints li.drop{color:#b03a2e}.ar{color:#999}.dt{color:#aaa;margin-left:6px;font-size:12px}
.cand{border-top:1px dashed #ddd;padding:10px 0 4px}.req{color:#888;font-size:13px}
.note{display:block;color:#888;font-size:12.5px;margin-top:2px}
.btns{margin-top:6px;display:flex;gap:8px}.btns input{flex:1;font:inherit;padding:4px 8px;border:1px solid #ccc;border-radius:6px}
section.done{opacity:.5}
</style>
<header><b>지문 단서 정리</b><span id=stat></span><button id=save>CSV 저장</button>
<label><input type=checkbox id=hide> 정한 것 숨기기</label></header><main>__SEC__</main>
<script>
const K='hinttrim_v1', S=JSON.parse(localStorage.getItem(K)||'{}');
function draw(){let n=0;document.querySelectorAll('.cand').forEach(c=>{const s=S[c.dataset.id]||{};
 c.querySelectorAll('button').forEach(b=>b.classList.toggle('on',b.dataset.v===s.v));
 c.querySelector('input').value=s.m||'';if(s.v)n++;});
 document.querySelectorAll('section').forEach(s=>{const cs=[...s.querySelectorAll('.cand')];
  s.classList.toggle('done',cs.every(c=>(S[c.dataset.id]||{}).v));
  s.style.display=(document.getElementById('hide').checked&&s.classList.contains('done'))?'none':'';});
 document.getElementById('stat').textContent=n+' / '+document.querySelectorAll('.cand').length+' 정함';}
document.addEventListener('click',e=>{const b=e.target.closest('.btns button');if(!b)return;
 const c=b.closest('.cand'),id=c.dataset.id,s=S[id]||{};s.v=(s.v===b.dataset.v)?'':b.dataset.v;
 s.m=c.querySelector('input').value;S[id]=s;localStorage.setItem(K,JSON.stringify(S));draw();});
document.addEventListener('input',e=>{if(!e.target.matches('.cand input'))return;
 const c=e.target.closest('.cand'),id=c.dataset.id,s=S[id]||{};s.m=e.target.value;S[id]=s;
 localStorage.setItem(K,JSON.stringify(S));});
document.getElementById('hide').onchange=draw;
document.getElementById('save').onclick=()=>{let L=['매핑 ID,판정,메모'];
 document.querySelectorAll('.cand').forEach(c=>{const s=S[c.dataset.id]||{};
  if(s.v||s.m)L.push([c.dataset.id,s.v||'',(s.m||'').replace(/[",]/g,' ')].join(','));});
 const b=new Blob(['\\ufeff'+L.join('\\n')],{type:'text/csv'}),a=document.createElement('a');
 a.href=URL.createObjectURL(b);a.download='HINT_TRIM_checked.csv';a.click();};
draw();
</script>"""
open(f"{B}/analysis/HINT_TRIM.html", 'w', encoding='utf-8').write(doc.replace('__SEC__', ''.join(sec)))
print(f"과다 추출 후보 {len(out)}장 / 문항 {len(byq)}개 -> analysis/HINT_TRIM.csv + HINT_TRIM.html  (이미 정한 것 {len(DONE)}건 제외)")
