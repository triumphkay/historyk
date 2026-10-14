'use strict';
const esc=v=>String(v??'').replace(/[&<>"']/g,s=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]));
const key='historyk-pilot-proposals-v1';let records=[],feedback={},csrf='',busy=false;
try{feedback=JSON.parse(localStorage.getItem(key)||'{}');if(!feedback||Array.isArray(feedback)||typeof feedback!=='object')feedback={};}catch{}
const relation=c=>`<div class="relation"><span><b>${esc(c.keyword)}</b>${c.act?' · '+esc(c.act):''}</span><span class="label">${esc(c.req)} / ${esc(c.sub)}</span><span class="answer">→ ${esc(c.answer)}</span>${c.question?'<span class="label">학습 질문: '+esc(c.question)+'</span>':''}</div>`;
const text=v=>Array.isArray(v)?v.map(text).join('\n'):v&&typeof v==='object'?Object.entries(v).map(([k,x])=>k+': '+text(x)).join('\n'):String(v??'');
const options=['미확인','방향 동의','수정 요청','보류'];
const reviewGroup=r=>r.held?'held':r.sequence_deferred||(r.note+' '+(r.latest_note||'')).includes('순서')?'sequence':r.adopted?'done':'general';
const reviewFilters=[['general','일반 카드 확인'],['sequence','순서 관련 · 별도 작업'],['done','반영 완료'],['held','학습 보류'],['','전체 225장'],['ready','미반영 · 적용 가능'],['pending','미반영 · 보강 필요']];
document.getElementById('filter-proposals').innerHTML=reviewFilters.map(([value,label])=>`<option value="${value}">${label}</option>`).join('');
document.querySelector('h1').textContent='남은 카드 검토';
function render(){
 const query=document.getElementById('search-proposals').value.trim().toLowerCase(),filter=document.getElementById('filter-proposals').value;
 const visible=records.filter(r=>(!query||[r.before.keyword,r.note,r.latest_note,r.reason,r.category,r.before.answer].join(' ').toLowerCase().includes(query))&&(!filter||(filter==='ready'?r.ready&&!r.adopted&&!r.held:filter==='pending'?!r.ready&&!r.adopted&&!r.held:reviewGroup(r)===filter)));
 const counts=Object.fromEntries(['general','sequence','done','held'].map(k=>[k,records.filter(r=>reviewGroup(r)===k).length]));
 document.getElementById('proposal-count').textContent=`일반 확인 ${counts.general}장 · 순서 ${counts.sequence}장 · 반영 완료 ${counts.done}장 · 학습 보류 ${counts.held}장 · 표시 ${visible.length}장`;
 for(const option of document.getElementById('filter-proposals').options){const label=reviewFilters.find(([v])=>v===option.value)[1];option.textContent=label+(option.value in counts?` (${counts[option.value]}장)`:'');}
 document.getElementById('pilot-rows').innerHTML=visible.map((r,i)=>{const f=feedback[r.card_id]||{};return `<tr data-id="${esc(r.card_id)}"><td><b>${i+1}. ${esc(r.before.keyword)}</b><div class="category">${esc(r.category)}</div><div class="pill">${r.adopted?'실제 반영됨':r.ready?'채택 시 바로 반영':'적용 잠금'}</div><small>${esc(r.scope)}</small></td><td>${relation(r.current||r.before)}${r.adopted?'<details><summary>변경 전</summary>'+relation(r.before)+'</details>':''}</td><td>${r.after.map(relation).join('')||(r.action==='exclude'?'<b>현재 카드 학습 제외 제안</b><p>원문과 출처는 보존</p>':'<b>개별 수정안 작성 대기</b>')}${r.action==='update'&&r.ready?'<p class="label">채택 시 이 카드의 기존 오답 보기는 비우고 재검토 대상으로 둡니다.</p>':''}</td><td><div class="memo">${esc(r.note||'(메모 없음)')}</div><p>${esc(r.reason)}</p></td><td><b>확인할 사항</b><p>${esc(r.decision)}</p><details><summary>출처 문항 ${r.questions.length}개 펼치기</summary>${r.questions.map(q=>`<details><summary>${esc(q.session)}회 ${esc(q.qnum)}번</summary><pre>${esc(q.question)}\n\n지문\n${esc(text(q.passage))}\n\n보기·연표\n${esc(text(q.statements))}\n${esc(text(q.timeline))}\n\n선택지\n${q.options.map((o,j)=>esc((j+1)+'. '+text(o))).join('\n')}\n\n원문 정답: ${esc(q.answer)}번</pre></details>`).join('')}</details><details><summary>기존 AI 근거 · 새 확정 아님</summary><p>${esc(r.prior_evidence.finding)}</p><p>${esc(r.prior_evidence.evidence_detail)}</p>${(r.prior_evidence.sources||[]).filter(u=>/^https?:\/\//.test(u)).map(u=>`<a target="_blank" rel="noopener noreferrer" href="${esc(u)}">근거 자료 ↗</a><br>`).join('')}</details></td><td><button type="button" class="adopt-toggle ${r.adopted?'on':''}" role="switch" aria-checked="${r.adopted}" aria-label="${esc(r.before.keyword)} 채택" data-adopt="${esc(r.card_id)}" ${busy||r.conflict||(!r.ready&&!r.adopted)?'disabled':''}>${r.adopted?'● 채택됨 · 끄면 복원':'○ 채택 · 켜면 실제 반영'}</button><p class="blocked">${esc(r.conflict?'추가 수정 또는 제안 변경이 있어 자동 처리를 잠갔습니다.':r.blocked_reason||'')}</p><select data-decision="${esc(r.card_id)}" aria-label="${esc(r.before.keyword)} 수정안 의견">${options.map(o=>`<option${o===f.status?' selected':''}>${o}</option>`).join('')}</select><textarea class="feedback" data-feedback="${esc(r.card_id)}" aria-label="${esc(r.before.keyword)} 수정안 메모" placeholder="추가 의견…">${esc(f.note||'')}</textarea></td></tr>`;}).join('');
 document.querySelectorAll('#pilot-rows tr').forEach((row,i)=>{
  const grade=document.createElement('div');
  grade.className='category';
  grade.textContent=`현재 등급: ${visible[i].tier||'미지정'}${visible[i].held?' · 학습 보류':''}`;
  row.cells[1].prepend(grade);
  if(visible[i].locked_applied){const toggle=row.querySelector('[data-adopt]');toggle.disabled=true;toggle.textContent='반영 완료 · 이력 보존';}
  if(visible[i].latest_note){const memo=document.createElement('p');memo.textContent='최신 의견: '+visible[i].latest_note;row.cells[3].prepend(memo);}
 });
}
async function load(){
 const response=await fetch('/api/proposals');if(!response.ok)throw new Error('수정안 불러오기 실패');const data=await response.json();records=data.records;csrf=data.csrf;
 document.getElementById('error').hidden=true;
 document.title='Historyk · 최신 수정 요청 검토';
 document.querySelector('.notice').firstElementChild.textContent='최신 JSON 요청의 반영 결과입니다. 기존 메모와 출처는 보존했습니다. 추가 의견은 별도로 내보내 주세요.';
 reviewFilters.find(([v])=>v==='')[1]=`전체 최신 요청 ${records.length}장`;
 render();
}
function save(e){const id=e.target.dataset.decision||e.target.dataset.feedback;if(!id)return;const r=records.find(r=>r.card_id===id);feedback[id]={...feedback[id],proposal_signature:JSON.stringify(r.after),[e.target.dataset.decision?'status':'note']:e.target.value,updated_at:new Date().toISOString()};try{localStorage.setItem(key,JSON.stringify(feedback));document.getElementById('save-state').textContent='✓ 추가 의견을 이 브라우저에 저장했습니다.';}catch{document.getElementById('save-state').textContent='의견 저장 실패 · 창을 닫기 전 내보내 주세요.';}}
document.getElementById('pilot-rows').addEventListener('input',save);document.getElementById('pilot-rows').addEventListener('change',save);
document.getElementById('pilot-rows').addEventListener('click',async e=>{
 const button=e.target.closest('[data-adopt]');if(!button||busy)return;
 const r=records.find(r=>r.card_id===button.dataset.adopt),enabled=!r.adopted;busy=true;
 document.querySelectorAll('[data-adopt]').forEach(b=>b.disabled=true);
 const status=document.getElementById('apply-status');status.textContent=enabled?'실제 카드에 반영 중…':'변경 전 값으로 복원 중…';
 try{
  const response=await fetch('/api/proposals/adopt',{method:'POST',headers:{'Content-Type':'application/json','X-Historyk-CSRF':csrf},body:JSON.stringify({card_id:r.card_id,enabled,etag:r.etag,proposal_signature:r.proposal_signature})});
  const result=await response.json();if(!response.ok)throw new Error(result.error||'저장 실패');
  status.textContent=result.message;
 }catch(error){status.textContent='처리 결과 확인 필요: '+error.message+' · 새로고침하여 실제 상태를 확인하세요.';}
 finally{busy=false;try{await load();}catch(error){status.textContent+=' 목록 갱신 실패: '+error.message;}}
});
document.getElementById('search-proposals').addEventListener('input',render);document.getElementById('filter-proposals').addEventListener('change',render);
document.getElementById('reload-proposals').onclick=()=>load().catch(e=>{document.getElementById('apply-status').textContent=e.message;});
document.getElementById('export-pilot').onclick=()=>{const payload={format:key,exported_at:new Date().toISOString(),adoption_storage:'canonical database',records:records.filter(r=>feedback[r.card_id]||r.adopted).map(r=>({card_id:r.card_id,before:r.before,after:r.after,original_note:r.note,adopted:r.adopted,...feedback[r.card_id]}))};const url=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='historyk-proposal-feedback-'+new Date().toISOString().slice(0,10)+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);};
load().catch(e=>{document.getElementById('error').textContent=e.message;});
