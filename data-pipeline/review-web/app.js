const $ = s => document.querySelector(s);
const esc = x => String(x ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let catalog, detail, selected, filtered=[], token, dirty=false, busy=false, requestId=0;
async function api(path, body){const r=await fetch(path,body?{method:'POST',headers:{'Content-Type':'application/json','X-Review-Token':token},body:JSON.stringify(body)}:{});const j=await r.json();if(!r.ok)throw Error(j.error||'요청에 실패했습니다.');return j;}
function toast(text,error=false){const box=$('#toast');($('#card-modal').open?$('#card-modal'):document.body).append(box);$('#toast').textContent=text;$('#toast').classList.toggle('error',error);$('#toast').style.display='block';clearTimeout(toast.timer);toast.timer=setTimeout(()=>$('#toast').style.display='none',error?12000:4000);}
function setDirty(v){dirty=v;$('#dirty').textContent=v?'저장하지 않은 변경':'';}
function canLeave(){return !dirty||confirm('저장하지 않은 입력이 있습니다. 입력을 버리고 이동할까요?');}
function options(el,items){el.innerHTML=items.map(x=>`<option>${esc(x)}</option>`).join('');}
async function load(){catalog=await api('/api/cards');const n=catalog.cards.filter(x=>x.status==='확인 완료').length;$('#progress').textContent=`${n.toLocaleString()} / ${catalog.cards.length.toLocaleString()} 확인`;$('#bar').style.width=(n/catalog.cards.length*100)+'%';renderList();}
function renderList(){const q=$('#search').value.trim().toLowerCase();filtered=catalog.cards.filter(c=>(!q||[c.keyword,c.answer,c.note].join(' ').toLowerCase().includes(q))&&(!$('#status').value||c.status===$('#status').value)&&(!$('#req').value||c.req===$('#req').value)&&(!$('#type').value||[c.type,c.type_sub].filter(Boolean).join('>')===$('#type').value)&&(!$('#deck').value||c[$('#deck').value==='answer'?'in_answer_deck':'in_wrong_pool']));const sort=$('#sort').value;filtered.sort(sort==='keyword'?(a,b)=>a.keyword.localeCompare(b.keyword,'ko'):(a,b)=>b[sort]-a[sort]||a.keyword.localeCompare(b.keyword,'ko'));$('#count').textContent=`${filtered.length.toLocaleString()}개 카드`;$('#list').innerHTML=filtered.length?filtered.map(c=>{const hasNote=c.note&&c.note.trim()&&c.status!=='확인 완료';return`<div class="list-card ${c.card_id===selected?'active':''} ${c.status==='확인 완료'?'confirmed':''} ${hasNote?'has-note':''}" data-id="${c.card_id}"><span class="card-meta"><span>${esc([c.type,c.type_sub].filter(Boolean).join(' › '))}</span><span class="status">${esc(c.status==='미검토'?'':c.status)}</span></span><strong>${esc(c.keyword)}</strong><span class="card-question">${esc(c.question)}</span><span class="card-requirement">${esc(c.req)}${c.sub&&c.sub!=='-'?' · '+esc(c.sub):''}</span><span class="card-answer">${esc(c.answer)}</span>${c.date?`<span class="card-date">연월일 ${esc(c.date)}</span>`:''}<span class="card-options">${(c.options||[]).length?`<b>오답 ${c.options.length}</b> `+c.options.map(o=>esc(o)).join(' · '):`<b class="no-pool">오답 없음</b>`}</span><span class="card-footer"><span>${(catalog.source_changes||[]).some(x=>x.cards.includes(c.card_id))?'원문 변경 · ':''}${c.excluded?'학습제외':c.tier==='필수'?'학습대상':'참고'} · ${c.exam_count}개 출처 · 중요도 ${c.importance.toFixed(1)}</span><span>${hasNote?`<span class="note-badge">✎ 메모</span>`:''}${c.edited?'수정됨':c.in_answer_deck&&c.in_wrong_pool?'정답·오답':c.in_answer_deck?'정답 덱':'오답 풀'}</span></span><div class="card-actions"><button type="button" class="btn-confirm ${c.status==='확인 완료'?'active':''}" data-action="confirm">${c.status==='확인 완료'?'✓ 확인 완료':'확인 완료'}</button><button type="button" class="btn-detail" data-action="detail">세부보기</button></div></div>`}).join(''):'<div class="empty">조건에 맞는 카드가 없습니다.</div>';navigation();}
function navigation(){let i=filtered.findIndex(x=>x.card_id===selected);$('#position').textContent=i<0?'현재 필터 밖의 카드':`${i+1} / ${filtered.length} · 키워드 검토`;$('#prev').disabled=busy||i<=0;$('#next').disabled=busy||i<0||i>=filtered.length-1;}
function fill(values){for(const [k,v] of Object.entries(values)){const el=$('#form').elements.namedItem(k);if(el.tagName==='SELECT'&&!Array.from(el.options).some(o=>o.value===v))el.add(new Option(v,v));el.value=v;}}
async function toggleConfirm(id){
 if(busy)return;
 busy=true;
 try{
  const d=await api('/api/card/'+id);
  const status=d.edit?.status==='확인 완료'?'미검토':'확인 완료';
  const result=await api('/api/save',{card_id:id,revision:d.revision,values:d.values,status,note:d.edit?.note||''});
  await load();toast(result.message);
 }catch(e){toast(e.message,true);}finally{busy=false;}
}
const settingKeys=['question','question_image','form','image_id','tier','excluded'];
function fillSettings(d){
 $('#master-settings').hidden=!catalog.canonical;
 for(const k of settingKeys)$('#master-'+k).value=d.card[k]||'';
 const changed=(catalog.source_changes||[]).some(x=>x.cards.includes(d.card.card_id));
 $('#source-change-warning').textContent=changed?'원문이 변경되었습니다. 아래는 카드 검토 당시의 원문입니다. 변경된 원문과 대조가 필요하며 카드 내용은 보존되어 있습니다.':'';
}
function historyHTML(history){
 const isRecord = value => value !== null && typeof value === 'object' && !Array.isArray(value);
 const display = value => value == null ? '—' : typeof value === 'object' ? JSON.stringify(value) : String(value);
 if(!Array.isArray(history)||!history.length)return '<p>아직 수정한 기록이 없습니다.</p>';
 return history.slice().reverse().map(h=>{
  if(!isRecord(h))return `<pre>${esc(display(h))}</pre>`;
  const lines=[];
  if(isRecord(h.before)&&isRecord(h.after)){
   for(const key of new Set([...Object.keys(h.before),...Object.keys(h.after)])){
    if(JSON.stringify(h.before[key])!==JSON.stringify(h.after[key]))lines.push(`${key}: ${display(h.before[key])} → ${display(h.after[key])}`);
   }
  }else{
   if(h.before!=null)lines.push('변경 전: '+display(h.before));
   if(h.after!=null)lines.push('변경 후: '+display(h.after));
  }
  for(const [key,value] of Object.entries(h)){
   if(!['at','status','before','after','note'].includes(key)&&value!=null)lines.push(`${key}: ${display(value)}`);
  }
  if(h.note)lines.push('메모: '+display(h.note));
  const heading=[h.at,h.status].filter(Boolean).join(' · ')||'검토 이력';
  return `<p>${esc(heading)}</p><pre>${esc(lines.join('\n')||'검토 상태·메모 저장')}</pre>`;
 }).join('');
}
async function select(id){if(busy||!canLeave())return;const req=++requestId;try{const d=await api('/api/card/'+id);if(req!==requestId)return;detail=d;selected=id;$('#empty').hidden=true;$('#editor').hidden=false;$('#title').textContent=d.card.keyword;$('#tags').innerHTML=[d.card.in_answer_deck?'정답 덱':'',d.card.in_wrong_pool?'오답 풀':'',d.card.req,`${d.card.exam_count}개 출처`].filter(Boolean).map(x=>`<span class="tag">${esc(x)}</span>`).join('');$('#hint').textContent=[d.card.keyword,d.card.act].filter(Boolean).join(' ');$('#question').textContent=d.image&&d.card.form==='이미지만'?d.card.question_image:d.card.question;$('#answer').textContent=d.card.answer;$('#photo').hidden=!d.image;if(d.image)$('#photo').src='/images/'+encodeURIComponent(d.image);$('#distractors').innerHTML=(d.card.pool_status==='검토 필요'?'<p>오답 후보 재검토가 필요합니다.</p>':'')+d.distractors.map(x=>`<span class="tag">${esc(x.option)}</span>`).join('')||'후보 없음';fill(d.values);fillSettings(d);$('#edit-status').value=d.edit?.status||'미검토';$('#note').value=d.edit?.note||'';$('#original').disabled=!d.edit;$('#source-count').textContent=`${d.sources.length}개 출처`;$('#sources').innerHTML=d.sources.map(sourceHTML).join('');$('#history').innerHTML=historyHTML(d.edit?.history);setDirty(false);renderList();if(!$('#card-modal').open)$('#card-modal').showModal();$('#card-modal').scrollTop=0;}catch(e){toast(e.message,true);}}
async function save(next=false){if(busy||!detail||!$('#form').reportValidity())return;const oldIndex=filtered.findIndex(x=>x.card_id===selected);const nextId=filtered[oldIndex+1]?.card_id;const values=Object.fromEntries(new FormData($('#form')));busy=true;$('#save').disabled=$('#save-next').disabled=true;$('#save').textContent='적용 중…';navigation();try{const result=await api('/api/save',{card_id:selected,revision:detail.revision,values,settings:catalog.canonical?Object.fromEntries(settingKeys.map(k=>[k,$('#master-'+k).value])):undefined,status:next?'확인 완료':$('#edit-status').value,note:$('#note').value});setDirty(false);await load();busy=false;await select(next&&nextId?nextId:result.card_id);toast(result.message);}catch(e){toast(e.message,true);}finally{busy=false;$('#save').disabled=$('#save-next').disabled=false;$('#save').textContent='저장 · 적용';navigation();}}
$('#list').onclick=e=>{const btn=e.target.closest('button[data-action]');const card=e.target.closest('[data-id]');if(!card)return;if(btn?.dataset.action==='confirm'){e.stopPropagation();toggleConfirm(card.dataset.id);}else if(btn?.dataset.action==='detail'){e.stopPropagation();select(card.dataset.id);}};
for(const s of ['#search','#status','#deck','#req','#type','#sort'])$(s).addEventListener('input',()=>catalog&&renderList());
$('#form').addEventListener('input',()=>setDirty(true));$('#form').onsubmit=e=>{e.preventDefault();save();};$('#save-next').onclick=()=>save(true);
$('#prev').onclick=()=>{const i=filtered.findIndex(c=>c.card_id===selected);if(i>0)select(filtered[i-1].card_id);};$('#next').onclick=()=>{const i=filtered.findIndex(c=>c.card_id===selected);if(i>=0&&i<filtered.length-1)select(filtered[i+1].card_id);};
$('#reset').onclick=()=>{fill(detail.values);fillSettings(detail);$('#edit-status').value=detail.edit?.status||'미검토';$('#note').value=detail.edit?.note||'';setDirty(false);};$('#original').onclick=()=>{if(detail.edit){fill(detail.edit.before);setDirty(true);toast('최초 값을 불러왔습니다. 저장하면 적용됩니다.');}};
$('#refresh').onclick=async()=>{if(busy||!canLeave())return;try{setDirty(false);await load();}catch(e){toast(e.message,true);}};
$('#toggle-confirmed').onclick=()=>{const hiding=$('#list').classList.toggle('hide-confirmed');$('#toggle-confirmed').classList.toggle('active',hiding);$('#toggle-confirmed').textContent=hiding?'✓ 완료 보이기':'✓ 완료 가리기';};
window.addEventListener('beforeunload',e=>{if(dirty||busy){e.preventDefault();e.returnValue='';}});
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key==='s'){e.preventDefault();if($('#card-modal').open)save();}});
(async()=>{try{token=(await api('/api/session')).token;await load();$('#master-image_id').innerHTML='<option value="">이미지 없음</option>'+(catalog.images||[]).map(x=>`<option value="${esc(x.image_id)}">${esc(x.name)}</option>`).join('');for(const [id,items] of [['req',catalog.requirements],['type',catalog.types]]){const el=$('#'+id);for(const x of items)el.add(new Option(x,x));}options($('#form').elements.namedItem('타입'),catalog.types);options($('#form').elements.namedItem('요구조건'),catalog.requirements);$('#edit-act').innerHTML=(catalog.acts||['']).map(x=>`<option value="${esc(x)}">${esc(x||'— 없음')}</option>`).join('');}catch(e){toast(e.message,true);$('#empty').hidden=false;$('#empty').textContent='데이터를 불러오지 못했습니다. '+e.message;}})();

function sourceHTML(s,i){
 const label=s.slot===0?'지문':s.statements.length?'보기 '+['ㄱ','ㄴ','ㄷ','ㄹ','ㅁ'][s.slot-1]:s.slot+'번 선택지';
 const statements=s.statements.length?`<p><b>보기</b></p><ul>${s.statements.map((x,j)=>`<li class="${j+1===s.slot?'selected':''}">${esc(x)} ${s.actual_answers.includes(j+1)?'<span class="correct">옳은 보기</span>':''}</li>`).join('')}</ul>`:'';
 return `<details class="source" ${i===0?'open':''}><summary>${s.session}회 ${s.qnum}번 · ${label} <span class="tag">${esc(s.side)} 쪽</span></summary><p>${esc(s.question)}</p><div class="passage">${esc(s.passage.join('\n'))}</div>${statements}<ol>${s.options.map((o,j)=>`<li class="${!s.statements.length&&j+1===s.slot?'selected':''}">${esc(o)} ${j+1===s.correct?'<span class="correct">정답</span>':''}</li>`).join('')}</ol><small>추출 힌트: ${esc(s.hint)} · 출처 번호 ${esc(s.map_id)}</small></details>`;
}

function closeModal(){
 if(busy||!canLeave())return;
 ++requestId;
 setDirty(false);
 document.body.append($('#toast'));
 $('#card-modal').close();
 const card=$('#list [data-id="'+selected+'"]');
 if(card)card.focus({preventScroll:true});
}
$('#close-modal').onclick=closeModal;
$('#card-modal').addEventListener('cancel',e=>{e.preventDefault();closeModal();});
$('#card-modal').addEventListener('click',e=>{
 if(e.target!==$('#card-modal'))return;
 const r=e.target.getBoundingClientRect();
 if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)closeModal();
});
