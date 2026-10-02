"""QUIZ_REVIEW.csv -> QUIZ_REVIEW.html (카드 보기 + 평가 → CSV 저장)"""
import csv, json, os
D = os.path.expanduser('~/mnt/historyk/data-pipeline/sources/original')
rows = list(csv.DictReader(open(f'{D}/QUIZ_REVIEW.csv', encoding='utf-8-sig')))
cols = list(rows[0].keys())
html = r'''<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>문제 검토</title>
<style>
:root{--bg:#f6f5f2;--card:#fff;--ink:#1d1d1f;--mute:#777;--line:#e4e2dc;--ok:#1f7a4d;--okbg:#e6f4ec;--acc:#2b59c3}
@media (prefers-color-scheme:dark){:root{--bg:#161616;--card:#222;--ink:#eee;--mute:#999;--line:#333;--ok:#6fd39d;--okbg:#1d3528;--acc:#8ab0ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 -apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif}
header{position:sticky;top:0;z-index:2;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 16px;display:flex;gap:8px;flex-wrap:wrap;align-items:center}
header b{margin-right:auto}button{font:inherit;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:8px;padding:5px 10px;cursor:pointer}
button.on{background:var(--acc);color:#fff;border-color:var(--acc)}
main{max-width:1100px;margin:0 auto;padding:16px}
h2{font-size:16px;margin:24px 0 10px;color:var(--mute)}h2 span{font-weight:400}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}
.c{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px}
.top{display:flex;justify-content:space-between;color:var(--mute);font-size:12px}
.kw{font-size:19px;font-weight:700;margin:6px 0 2px}.q{color:var(--mute);margin-bottom:8px}
ol{margin:0;padding:0;list-style:none}li{display:flex;gap:6px;padding:4px 8px;border-radius:6px;cursor:pointer}
li .n{color:var(--mute);width:16px}li .s{margin-left:auto;font-size:11px;color:var(--mute)}
.show li.a,li.a.rev{background:var(--okbg);color:var(--ok);font-weight:600}li.x{background:#f9e0e0;color:#a33}
.ev{display:flex;gap:4px;flex-wrap:wrap;margin-top:10px}.ev button{font-size:12px;padding:3px 8px}
.qi{display:flex;justify-content:center;background:#fff;border-radius:8px;padding:6px;margin:6px 0}.qi img{max-height:200px;max-width:100%}
li .oi{height:70px;max-width:110px;object-fit:contain;background:#fff;border-radius:4px}li .cap{font-size:12px;color:var(--mute)}body:not(.show) li .cap{visibility:hidden}
.tag{font-size:11px;border:1px solid var(--line);border-radius:4px;padding:0 4px;margin-left:4px}
textarea{width:100%;margin-top:6px;font:inherit;font-size:13px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink);padding:4px 6px;resize:vertical;min-height:30px}
</style></head><body>
<header><b>문제 검토 <span id="cnt"></span></b>
<button id="mode">정답 보기: 켬</button><button id="dl">평가 CSV 저장</button></header><main id="m"></main>
<script>
const R=__ROWS__,C=__COLS__,EV=["좋음","쉬움","이상함","카드오류"];
const KEY="qr_"+R.map(r=>r["고유넘버"]).join("").split("").reduce((h,c)=>(h*31+c.charCodeAt(0))|0,7);
let st={};try{st=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){}
R.forEach(r=>{const s=st[r["번호"]];if(s){r["평가"]=s.e||r["평가"];r["메모"]=s.m||r["메모"]}});
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(Object.fromEntries(R.map(r=>[r["번호"],{e:r["평가"],m:r["메모"]}]))))}catch(e){};cnt()};
const cnt=()=>document.getElementById("cnt").textContent=`· ${R.filter(r=>r["평가"]).length}/${R.length} 평가`;
const IM=f=>"../images/unique/"+encodeURIComponent(f);
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const g={};R.forEach(r=>{const k=r["요구조건"].split(" > ")[0];(g[k]=g[k]||[]).push(r)});
const m=document.getElementById("m");
Object.entries(g).sort((a,b)=>b[1].length-a[1].length).forEach(([k,rs])=>{
 m.insertAdjacentHTML("beforeend",`<h2>${esc(k)} <span>${rs.length}</span></h2><div class="grid">${rs.map(r=>{
  const sub=r["요구조건"].split(" > ")[1];
  const ops=[1,2,3,4,5].map(i=>r["보기"+i]?`<li data-i="${i}" class="${i==r["정답번호"]?"a":""}"><span class="n">${i}</span>${r["보기이미지"+i]?`<img class="oi" src="${IM(r["보기이미지"+i])}"><span class="cap">${esc(r["보기"+i])}</span>`:esc(r["보기"+i])}<span class="s">${esc(r["출처"+i])}</span></li>`:"").join("");
  const stem=r["이미지"]?`<div class="qi"><img src="${IM(r["이미지"])}"></div>`:`<div class="kw">${esc(r["앞면"]||r["키워드"])}</div>`;
  return `<div class="c" data-no="${r["번호"]}"><div class="top"><span>#${r["번호"]} · ${esc(r["고유넘버"])}${sub&&sub!="-"?" · "+esc(sub):""}</span><span>${r["형식"]&&r["형식"]!="글자"?`<span class="tag">${esc(r["형식"])}</span> `:""}기출 ${r["출제횟수"]}회</span></div>
  ${stem}<div class="q">${esc(r["질문"])}</div><ol>${ops}</ol>
  <div class="ev">${EV.map(e=>`<button class="${r["평가"]==e?"on":""}">${e}</button>`).join("")}</div>
  <textarea placeholder="메모">${esc(r["메모"])}</textarea></div>`}).join("")}</div>`)});
document.body.classList.add("show");
m.addEventListener("click",e=>{const c=e.target.closest(".c");if(!c)return;const r=R.find(x=>x["번호"]==c.dataset.no);
 if(e.target.matches(".ev button")){const v=e.target.textContent;r["평가"]=r["평가"]==v?"":v;c.querySelectorAll(".ev button").forEach(b=>b.classList.toggle("on",b.textContent==r["평가"]));save()}
 const li=e.target.closest("li");if(li&&!document.body.classList.contains("show")){li.classList.add(li.classList.contains("a")?"rev":"x");c.querySelector("li.a").classList.add("rev")}});
m.addEventListener("input",e=>{if(e.target.tagName=="TEXTAREA"){const c=e.target.closest(".c");R.find(x=>x["번호"]==c.dataset.no)["메모"]=e.target.value;save()}});
document.getElementById("mode").onclick=e=>{const on=document.body.classList.toggle("show");e.target.textContent="정답 보기: "+(on?"켬":"끔");document.querySelectorAll("li.rev,li.x").forEach(l=>l.classList.remove("rev","x"))};
document.getElementById("dl").onclick=()=>{const q=v=>/[",\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v;
 const t="﻿"+[C.join(","),...R.map(r=>C.map(k=>q(r[k]||"")).join(","))].join("\n");
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([t],{type:"text/csv"}));a.download="QUIZ_REVIEW.csv";a.click()};
cnt();
</script></body></html>'''
html = html.replace('__ROWS__', json.dumps(rows, ensure_ascii=False)).replace('__COLS__', json.dumps(cols, ensure_ascii=False))
open(f'{D}/QUIZ_REVIEW.html', 'w', encoding='utf-8').write(html)
print('QUIZ_REVIEW.html', len(rows), '장')
