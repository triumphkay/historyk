'use strict';
const $ = id => document.getElementById(id);
const escapeHTML = value => String(value ?? '').replace(/[&<>"']/g, s => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]));
const states = ['미확인', '현행 유지', '수정 승인', '보류'];
const logicLabels={pass:'논리 이상 없음',needs_review:'논리 재검토',ambiguous:'논리 맥락 확인'};
$('ai').insertAdjacentHTML('beforeend','<option value="logic_attention">최신 논리 재검토 · 맥락 확인</option><option value="logic_learning">학습 대상 · 최신 논리 재검토</option><option value="logic_pass">최신 논리 이상 없음</option>');
const storageKey = 'historyk-fact-review-drafts-v1';
$('ai').insertAdjacentHTML('beforeend','<option value="logic_final">최종 수정 후보만 · 학습 대상</option>');
const finalReviewLink=document.createElement('a');
finalReviewLink.href='/?review=final';
finalReviewLink.textContent='최종 수정 후보만 보기';
finalReviewLink.style.cssText='display:inline-block;margin:8px 12px;font-weight:600';
$('scope').parentElement.append(finalReviewLink);
$('ai').insertAdjacentHTML('beforeend','<option value="logic_ambiguous">모호한 카드 · 최충헌 비교</option>');
const ambiguousReviewLink=document.createElement('a');
ambiguousReviewLink.href='/?review=ambiguous';
ambiguousReviewLink.textContent='모호한 카드·최충헌 확인';
ambiguousReviewLink.style.cssText=finalReviewLink.style.cssText;
$('scope').parentElement.append(ambiguousReviewLink);
let cards = [], filtered = [], page = 0, drafts = {}, storageAvailable = true, expanded = new Set(), searchTimer, toastTimer;
try { const stored = JSON.parse(localStorage.getItem(storageKey) || '{}'); if (stored && typeof stored === 'object' && !Array.isArray(stored)) drafts = stored; }
catch { storageAvailable = false; }
const snapshot = c => Object.fromEntries(['card_id','keyword','act','req','sub','answer'].map(k => [k,c[k]]));
const draftMatches = (c, d) => d?.snapshot && JSON.stringify(d.snapshot) === JSON.stringify(snapshot(c));
const draft = c => draftMatches(c, drafts[c.card_id]) ? drafts[c.card_id] : {};
const verdict = c => c.snapshot_matches && c.ai ? c.ai.verdict : '변경 후 재확인';
const personalStatus = c => states.includes(draft(c).status) ? draft(c).status : '미확인';
const number = n => n.toLocaleString('ko-KR');
const pageSize = () => $('page-size').value === 'all' ? Math.max(filtered.length,1) : Number($('page-size').value);
const tone = v => ({'정답 타당':'valid','수정 필요':'fix','조건 부족으로 확정 불가':'hold','근거 충돌로 유보':'conflict','변경 후 재확인':'error'}[v] || 'hold');
const shortVerdict = v => ({'조건 부족으로 확정 불가':'조건 부족','근거 충돌로 유보':'근거 충돌','정답 타당':'타당'}[v] || v);
function toast(message) { $('toast').textContent = message; $('toast').style.display = 'block'; clearTimeout(toastTimer); toastTimer = setTimeout(() => $('toast').style.display = 'none', 2500); }
function warn(message) { $('warning').hidden = false; $('warning').textContent = message; }
function saveDraft(c, field, value) {
  const previous = draft(c);
  drafts[c.card_id] = {...previous, snapshot:snapshot(c), [field]:value, updated_at:new Date().toISOString()};
  try { localStorage.setItem(storageKey, JSON.stringify(drafts)); storageAvailable = true; $('save-state').textContent = '✓ 이 브라우저에 저장됨 · 원본 미변경'; }
  catch { storageAvailable = false; $('save-state').textContent = '⚠ 브라우저 저장 실패 · 내보내기로 보관하세요'; warn('브라우저 저장을 사용할 수 없습니다. 현재 입력은 화면에 유지되지만 창을 닫기 전에 검토 기록을 내보내 주세요.'); }
  updatePersonal();
}
function updatePersonal() {
  const count = cards.filter(c => ['현행 유지','수정 승인'].includes(personalStatus(c))).length;
  $('reviewed').textContent = number(count);
  $('personal-progress').textContent = `미확인 ${number(cards.filter(c => personalStatus(c) === '미확인').length)}장 · 보류 ${number(cards.filter(c => personalStatus(c) === '보류').length)}장`;
}
function detailHTML(c) {
  const ai = c.ai || {};
  const urls = (Array.isArray(ai.sources) ? ai.sources : []).filter(url => /^https?:\/\//.test(url));
  return `<tr class="detail-row"><td colspan="12"><div class="detail-grid"><div><h3>현재 카드 · 전체 내용</h3><p class="full-clue">${escapeHTML(c.keyword)} ${escapeHTML(c.act || '')} → ${escapeHTML(c.req)} ${escapeHTML(c.sub === '-' ? '' : c.sub)} → ${escapeHTML(c.answer)}</p><h3>AI 판정 사유</h3><p>${escapeHTML(ai.finding || '검토 기록이 없습니다.')}</p>${!c.snapshot_matches ? '<p class="badge error">카드가 검토 당시 값과 다릅니다. 이전 판정을 그대로 적용하지 마세요.</p>' : ''}<div class="card-id">ID ${escapeHTML(c.card_id)} · ${escapeHTML(c.type || '')}${c.type_sub ? ' › '+escapeHTML(c.type_sub) : ''}</div></div><div><h3>수정·확인 제안 · 아직 적용되지 않음</h3><p>${escapeHTML(ai.proposed_resolution || '별도 수정 제안 없음')}</p><h3>근거 대조 내용</h3><p>${escapeHTML(ai.evidence_detail || '—')}</p>${ai.photo_review ? `<h3>실제 사진 관찰</h3><p class="photo-evidence">${escapeHTML(ai.photo_review.visual_observations)}</p>`:''}</div><div><h3>확인한 근거 자료</h3><ul>${urls.map((url,i) => `<li><a href="${escapeHTML(url)}" target="_blank" rel="noopener noreferrer">${i+1}. ${escapeHTML(new URL(url).hostname)} ↗</a></li>`).join('') || '<li>등록된 링크 없음</li>'}</ul><details><summary>질문 보기 · AI 판정 대상 아님</summary><p>텍스트: ${escapeHTML(c.question || '—')}<br>사진: ${escapeHTML(c.question_image || '—')}</p></details><details><summary>기존 검토 상태·메모 보기</summary><p>${escapeHTML(c.existing_status)}<br>${escapeHTML(c.existing_note || '기존 메모 없음')}</p></details>${drafts[c.card_id] && !draftMatches(c,drafts[c.card_id]) ? '<p class="badge error">이전 카드 값에 작성한 브라우저 기록이 있습니다. 내보내기 파일에서 확인하세요.</p>' : ''}</div></div></td></tr>`;
}
function rowHTML(c, i) {
  const v = verdict(c), d = draft(c), status = personalStatus(c);
  return `<tr class="card-row" data-id="${escapeHTML(c.card_id)}"><td class="num">${number(i+1)}</td><td>${c.image_file ? `<button class="thumb" data-photo="${escapeHTML(c.card_id)}" aria-label="${escapeHTML(c.keyword)} 사진 확대"><img loading="lazy" src="/images/${encodeURIComponent(c.image_file)}" alt="${escapeHTML(c.keyword)}"></button>` : '<span class="muted">—</span>'}</td><td><div class="cell-text keyword" title="${escapeHTML(c.keyword)}">${escapeHTML(c.keyword)}</div></td><td class="act"><div class="cell-text" title="${escapeHTML(c.act)}">${escapeHTML(c.act || '—')}</div></td><td><div class="cell-text" title="${escapeHTML(c.req)}">${escapeHTML(c.req)}</div></td><td class="sub"><div class="cell-text" title="${escapeHTML(c.sub)}">${escapeHTML(c.sub || '—')}</div></td><td><div class="cell-text answer" title="${escapeHTML(c.answer)}">${escapeHTML(c.answer)}</div></td><td class="ai-cell"><span class="badge ${tone(v)}" title="${escapeHTML(c.ai?.finding || v)}">${shortVerdict(v)}</span>${c.ai?.answer_value_error_confirmed && c.snapshot_matches ? '<span class="alert-dot">● 답값 오류 확인</span>':''}</td><td><select class="review-select ${status !== '미확인' ? 'decided':''}" data-status="${escapeHTML(c.card_id)}" aria-label="${escapeHTML(c.keyword)} 내 확인 상태">${states.map(s => `<option${s === status ? ' selected':''}>${s}</option>`).join('')}</select></td><td><textarea class="memo" rows="1" data-note="${escapeHTML(c.card_id)}" aria-label="${escapeHTML(c.keyword)} 검토 메모" placeholder="메모 입력…" maxlength="5000">${escapeHTML(d.note || '')}</textarea></td><td><button class="detail-toggle" data-detail="${escapeHTML(c.card_id)}" aria-expanded="${expanded.has(c.card_id)}">${expanded.has(c.card_id) ? '접기':'보기'}</button></td><td><button class="source-toggle" data-source="${escapeHTML(c.card_id)}" aria-label="${escapeHTML(c.keyword)} 출처 문항">문항</button></td></tr>${expanded.has(c.card_id) ? detailHTML(c):''}`;
}
function render() {
  const size = pageSize(), totalPages = Math.max(1, Math.ceil(filtered.length/size));
  page = Math.max(0,Math.min(page,totalPages-1));
  const start = page*size, visible = filtered.slice(start,start+size);
  $('rows').innerHTML = visible.map((c,i) => rowHTML(c,start+i)).join('');
  document.querySelectorAll('tr.card-row').forEach((row,i)=>{const r=visible[i].logic;if(!r)return;const cell=row.querySelector('.ai-cell');const old=cell.querySelector('.badge');if(old)old.textContent='기존 사실: '+old.textContent;const badge=document.createElement('span');badge.className='badge '+(r.verdict==='pass'?'valid':'fix');badge.textContent=logicLabels[r.verdict];badge.title=r.reason;cell.prepend(badge);const reason=document.createElement('div');reason.textContent=r.reason;reason.style.cssText='font-size:11px;max-width:220px;white-space:normal';cell.append(reason);});
  if($('ai').value==='logic_ambiguous')document.querySelectorAll('tr.card-row').forEach((row,i)=>{
    const c=visible[i],cell=row.querySelector('.ai-cell');
    if(['3165a45f810c','28b1c97f67fb'].includes(c.card_id)){
      const label=document.createElement('div');label.textContent=c.card_id==='3165a45f810c'?'최충헌 통합 검토 대상':'비교용 · 기존 최충헌 집권 카드';cell.prepend(label);
    }
    const note=c.prior_comment||c.existing_note;
    if(note){const p=document.createElement('div');p.style.cssText='white-space:normal;font-size:12px;margin-top:6px';p.textContent='기존 코멘트'+(c.prior_comment&&!c.prior_comment_snapshot_matches?' (수정 전 카드 기준)':'')+': '+note;row.querySelector('[data-note]').parentElement.append(p);}
  });
  $('filtered-count').textContent = `${number(filtered.length)}장`;
  $('empty').hidden = filtered.length !== 0;
  $('range').textContent = filtered.length ? `${number(start+1)}–${number(start+visible.length)} / ${number(filtered.length)}장` : '0장';
  $('page-indicator').textContent = `${page+1} / ${totalPages}`;
  $('first').disabled = $('prev').disabled = page===0;
  $('last').disabled = $('next').disabled = page>=totalPages-1;
  document.querySelectorAll('[data-ai]').forEach(b => b.classList.toggle('active',b.dataset.ai === $('ai').value));
}
function applyFilters(resetPage=true) {
  const query = $('search').value.trim().toLocaleLowerCase(), ai = $('ai').value;
  filtered = cards.filter(c => {
    const v = verdict(c);
    if(ai==='logic_ambiguous'){
      if(c.final_logic_resolved&&c.final_logic_status!=='held')return false;
      if(!(c.tier==='필수'&&c.logic?.verdict==='ambiguous')&&!['3165a45f810c','28b1c97f67fb'].includes(c.card_id))return false;
    }else if(ai.startsWith('logic_')){
      if(!c.logic)return false;
      if(ai==='logic_pass'&&c.logic.verdict!=='pass')return false;
      if(ai!=='logic_pass'&&c.logic.verdict==='pass')return false;
      if(ai==='logic_learning'&&c.tier!=='필수')return false;
      if(ai==='logic_final'&&(c.tier!=='필수'||c.logic.verdict!=='needs_review'||c.final_logic_resolved))return false;
    }
    if (ai === 'attention' && v === '정답 타당') return false;
    if (ai === 'error' && !(c.snapshot_matches && c.ai?.answer_value_error_confirmed)) return false;
    if (ai && !ai.startsWith('logic_') && !['attention','error'].includes(ai) && v !== ai) return false;
    if ($('user-status').value && personalStatus(c) !== $('user-status').value) return false;
    if ($('req').value && c.req !== $('req').value) return false;
    if ($('photo-only').checked && !c.image_file) return false;
    return !query || [c.keyword,c.act,c.req,c.sub,c.answer,c.card_id,c.ai?.finding,c.ai?.proposed_resolution,c.existing_note,draft(c).note].join(' ').toLocaleLowerCase().includes(query);
  });
  const sorting = $('sort').value;
  filtered.sort((a,b) => {
    if(ai==='logic_ambiguous'){
      const priority=c=>c.card_id==='3165a45f810c'?0:c.card_id==='28b1c97f67fb'?1:2;
      const delta=priority(a)-priority(b);if(delta)return delta;
    }
    if (sorting === 'keyword') return a.keyword.localeCompare(b.keyword,'ko') || a.card_id.localeCompare(b.card_id);
    if (sorting === 'importance') return (b.importance || 0)-(a.importance || 0) || a.card_id.localeCompare(b.card_id);
    if (sorting === 'attention') {
      const rank = c => !c.snapshot_matches ? 0 : c.ai?.answer_value_error_confirmed ? 1 : ({'수정 필요':2,'근거 충돌로 유보':3,'조건 부족으로 확정 불가':4,'정답 타당':5}[verdict(c)] ?? 0);
      const delta = rank(a)-rank(b); if (delta) return delta;
    }
    return a.position-b.position;
  });
  if (resetPage) page=0;
  $('scope').textContent=ai==='logic_final'?'학습 대상의 수정 후보만 · 모호한 49장 및 보류 카드 제외 · 원본 미변경': '전체 활성 카드 · 학습 제외 카드 제외';
  if(ai==='logic_ambiguous')$('scope').textContent='모호한 카드·최충헌 검토 중 보류·미처리 항목 · 반영 완료 항목 제외';
  render();
}
function resetFilters() { ['search','ai','user-status','req'].forEach(id => $(id).value=''); $('photo-only').checked=false; applyFilters(); }
$('search').addEventListener('input',() => { clearTimeout(searchTimer); searchTimer=setTimeout(applyFilters,160); });
['ai','user-status','req','photo-only','sort','page-size'].forEach(id => $(id).addEventListener('change',() => applyFilters()));
$('expanded-lines').addEventListener('change',() => document.body.classList.toggle('wrap',$('expanded-lines').checked));
$('reset').onclick = $('clear-empty').onclick = resetFilters;
document.querySelectorAll('button[data-ai]').forEach(b => b.onclick = () => { $('ai').value=b.dataset.ai; applyFilters(); });
['first','prev','next','last'].forEach(id => $(id).onclick = () => { const last=Math.max(0,Math.ceil(filtered.length/pageSize())-1); page=({first:0,prev:page-1,next:page+1,last})[id]; render(); $('table-scroll').scrollTop=0; });
$('rows').addEventListener('click',e => {
  const source = e.target.closest('[data-source]');
  if (source) showSources(source.dataset.source);
  const detail = e.target.closest('[data-detail]'), photo = e.target.closest('[data-photo]');
  if (detail) { const id=detail.dataset.detail; expanded.has(id) ? expanded.delete(id) : expanded.add(id); render(); }
  if (photo) { const c=cards.find(c => c.card_id===photo.dataset.photo); $('photo-title').textContent=`${c.keyword} → ${c.answer}`; $('large-photo').src='/images/'+encodeURIComponent(c.image_file); $('photo-dialog').showModal(); }
});
$('rows').addEventListener('change',e => {
  if (!e.target.matches('[data-status]')) return;
  const c=cards.find(c => c.card_id===e.target.dataset.status);
  saveDraft(c,'status',e.target.value);
  e.target.classList.toggle('decided',e.target.value!=='미확인');
  // Preserve focus and row position while reviewing filtered lists.
  $('scope').textContent='상태 변경됨 · 필터 재선택 시 목록에 반영';
});
$('rows').addEventListener('input',e => { if (e.target.matches('[data-note]')) saveDraft(cards.find(c => c.card_id===e.target.dataset.note),'note',e.target.value); });
$('close-photo').onclick=() => $('photo-dialog').close();
$('photo-dialog').addEventListener('click',e => { if (e.target===$('photo-dialog')) { const r=e.target.getBoundingClientRect(); if(e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom) e.target.close(); } });
$('export').onclick=() => {
  const payload={format:'historyk-fact-review-drafts-v1',exported_at:new Date().toISOString(),original_data_changed:false,records:Object.entries(drafts).map(([card_id,d]) => ({card_id,...d}))};
  const url=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'}));
  const a=document.createElement('a'); a.href=url; a.download='historyk-review-notes-'+new Date().toISOString().slice(0,10)+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
  toast(`${payload.records.length}건의 브라우저 검토 기록을 내보냈습니다.`);
};
document.addEventListener('keydown',e => { if(e.key==='/' && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) { e.preventDefault();$('search').focus(); } });
async function init() {
  try {
    const response=await fetch('/api/facts'); if(!response.ok) throw new Error('데이터 요청 실패');
    const data=await response.json(); cards=data.cards.map((c,i)=>({...c,position:i}));
    $('total').textContent=number(cards.length);
    $('valid').textContent=number(cards.filter(c=>verdict(c)==='정답 타당').length);
    $('attention').textContent=number(cards.filter(c=>verdict(c)!=='정답 타당').length);
    $('report-date').textContent=`근거 기록 ${new Date(data.recorded_at).toLocaleDateString('ko-KR',{timeZone:'Asia/Seoul'})} 기준`;
    if(data.logic_summary?.complete){const s=data.logic_summary.scopes.learning;$('report-date').textContent+=` · 최신 논리 검토 ${data.logic_summary.reviewed}장 완료 · 학습 대상: 이상 없음 ${s.pass||0}, 재검토 ${s.needs_review||0}, 맥락 확인 ${s.ambiguous||0} (사실 검증과 별개)`;}
    const requested=new URLSearchParams(location.search).get('review');if(requested==='logic')$('ai').value='logic_learning';
    if(requested==='final')$('ai').value='logic_final';
    if(requested==='ambiguous')$('ai').value='logic_ambiguous';
    $('req').insertAdjacentHTML('beforeend',[...new Set(cards.map(c=>c.req))].sort((a,b)=>a.localeCompare(b,'ko')).map(v=>`<option>${escapeHTML(v)}</option>`).join(''));
    $('loading').hidden=true; updatePersonal(); applyFilters();
    if(data.mismatches) warn(`${data.mismatches}장의 카드가 AI 검토 당시 값과 다릅니다. ‘변경 후 재확인’으로 표시했습니다.`);
    if(!storageAvailable) warn('브라우저 저장을 읽을 수 없습니다. 작성 후 내보내기로 별도 보관하세요.');
  } catch(error) { $('loading').textContent='검토 데이터를 불러오지 못했습니다. '+error.message; $('filtered-count').textContent='불러오기 실패'; }
}
init();

const sourceDialog = document.createElement('dialog');
sourceDialog.id = 'source-dialog';
sourceDialog.innerHTML = '<div class="photo-heading"><strong id="source-title">출처 문항</strong><button id="source-close">닫기 ×</button></div><div id="source-content"></div>';
document.body.append(sourceDialog);
$('source-close').onclick = () => sourceDialog.close();
const sourceCache = new Map();
let sourceRequest = 0;
const sourceText = value => Array.isArray(value) ? value.map(sourceText).join('\n') : value && typeof value === 'object' ? Object.entries(value).map(([k,v])=>k+': '+sourceText(v)).join('\n') : String(value ?? '');
async function showSources(id) {
  const request = ++sourceRequest;
  const c = cards.find(c=>c.card_id===id);
  $('source-title').textContent = c.keyword+' · 출처 문항';
  $('source-content').textContent = '출처 문항을 불러오는 중…';
  sourceDialog.showModal();
  try {
    if (!sourceCache.has(id)) {
      const response = await fetch('/api/source-questions?card_id='+encodeURIComponent(id));
      if (!response.ok) throw new Error('출처 문항 요청 실패');
      sourceCache.set(id,(await response.json()).questions);
    }
    if (request !== sourceRequest) return;
    const questions = sourceCache.get(id);
    $('source-content').innerHTML = questions.map(q=>`<details class="source-question"${questions.length===1?' open':''}><summary>${escapeHTML(q.session)}회 · ${escapeHTML(q.qnum)}번 — ${escapeHTML(q.question || '문항 원문 없음')}</summary><p class="source-match">${q.matches.map(m=>escapeHTML((m.slot===0?'지문':'선택지 '+m.slot)+' · '+m.side+' · '+(m.hint||''))).join('<br>')}</p><h3>질문</h3><p>${escapeHTML(q.question)}</p><h3>지문</h3><p class="source-text">${escapeHTML(sourceText(q.passage)) || '등록된 지문 없음'}</p>${q.statements?.length?'<h3>보기·자료</h3><p class="source-text">'+escapeHTML(sourceText(q.statements))+'</p>':''}${q.timeline?.length?'<h3>연표</h3><p class="source-text">'+escapeHTML(q.timeline.map(sourceText).join(' → '))+'</p>':''}<h3>선택지</h3><ol>${q.options.map((o,i)=>'<li class="'+(i+1===q.answer?'correct-option':'')+'">'+escapeHTML(sourceText(o))+(i+1===q.answer?' ✓ 정답':'')+'</li>').join('')}</ol><p><strong>원문 정답: ${escapeHTML(q.answer ?? '미등록')}번</strong></p></details>`).join('') || '연결된 출처 문항이 없습니다.';
  } catch(error) { if(request===sourceRequest) $('source-content').textContent=error.message; }
}
const headerRow = document.querySelector('thead tr');
headerRow.insertAdjacentHTML('beforeend','<th scope="col">출처</th>');
document.querySelector('colgroup').insertAdjacentHTML('beforeend','<col class="c-source">');
