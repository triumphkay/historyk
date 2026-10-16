'use strict';
// 한 장씩 검토. 카드 내용은 바꾸지 않고 검토 상태와 메모만 최종본에 저장한다.
const $ = id => document.getElementById(id);
// 2026-10-16: 'needfix' 는 AI 판정, 'recheck' 는 내가 매긴 검토 상태(재검토)다.
// 이름이 둘 다 '수정 필요' 라 헷갈려서 AI 쪽을 'AI 수정 필요' 로 구분한다.
const BUCKETS = [
  ['unsure', '확정 불가'], ['needfix', 'AI 수정 필요'], ['recheck', '수정 필요'],
  ['hold', '보류'], ['todo', '미검토'], ['all', '전체'],
];
const STATUS_LABEL = { '확인 완료': '확인 완료', '재검토': '수정 필요', '보류': '보류', '미검토': '미검토' };
const UNSURE = ['조건 부족으로 확정 불가', '근거 충돌로 유보'];
let data = null, bucket = 'unsure', ids = [], at = 0, draft = { status: null, note: '' }, srcOpen = false;
// 참고 카드는 문제로 나가지 않으므로 기본은 필수만 본다 (K 결정 2026-10-15)
let mustOnly = true;
// 한 번 상태를 정한 카드는 묶음에서 숨긴다. 어디까지 봤는지 화면이 알려 주지 않으면
// 같은 카드를 또 보게 된다 (2026-10-15 실제로 5장을 세 번 저장했다).
let hideSeen = true;

function pool() {
  return data.cards.filter(c => (!mustOnly || c.tier === '필수') && (!hideSeen || c.status === '미검토'));
}

function buckets() {
  const cs = pool();
  const all = data.cards.filter(c => !mustOnly || c.tier === '필수');
  seenTotals = {
    unsure: all.filter(c => UNSURE.includes(c.verdict)).length,
    needfix: all.filter(c => c.verdict === '수정 필요').length,
    recheck: all.filter(c => c.status === '재검토').length,
    hold: all.filter(c => c.status === '보류').length,
    todo: all.filter(c => c.status === '미검토').length,
    all: all.length,
  };
  return {
    unsure: cs.filter(c => UNSURE.includes(c.verdict)).map(c => c.card_id),
    needfix: cs.filter(c => c.verdict === '수정 필요').map(c => c.card_id),
    // 재검토·보류는 '본 것' 이지만 다시 봐야 하는 묶음이라 숨기지 않는다
    recheck: data.cards.filter(c => (!mustOnly || c.tier === '필수') && c.status === '재검토').map(c => c.card_id),
    hold: data.cards.filter(c => (!mustOnly || c.tier === '필수') && c.status === '보류').map(c => c.card_id),
    todo: cs.filter(c => c.status === '미검토').map(c => c.card_id),
    all: cs.map(c => c.card_id),
  };
}
let seenTotals = {};

const fail = m => { $('err').textContent = m; $('err').hidden = false; };
const card = () => data.cards.find(c => c.card_id === ids[at]);

function tagClass(source) {
  const head = (source || '').split(' ·')[0].trim();
  return ['기출', '인접', '자동 후보', '지정', '풀', '보충', '손'].includes(head)
    ? 't-' + (head === '자동 후보' ? '자동' : head) : '';
}

function renderBuckets() {
  const counts = buckets();
  $('buckets').innerHTML = '';
  $('tier').setAttribute('aria-pressed', String(mustOnly));
  $('tier').textContent = mustOnly ? '필수만' : '필수+참고';
  $('seen').setAttribute('aria-pressed', String(hideSeen));
  $('seen').textContent = hideSeen ? '본 것 숨김' : '본 것 포함';
  for (const [key, label] of BUCKETS) {
    const n = (counts[key] || []).length;
    const total = seenTotals[key] || 0;
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = hideSeen && total !== n ? `${label} ${n} / ${total}` : `${label} ${n}`;
    b.setAttribute('aria-pressed', String(key === bucket));
    b.disabled = !n;
    b.onclick = () => { bucket = key; at = 0; srcOpen = false; render(); };
    $('buckets').append(b);
  }
}

function render() {
  renderBuckets();
  ids = (buckets()[bucket] || []).slice();
  const has = ids.length > 0;
  $('main').hidden = !has; $('empty').hidden = has;
  if (!has) return;
  at = Math.min(at, ids.length - 1);
  const c = card();
  // 기존 메모는 위에 읽기 전용으로 보여주고 입력칸은 비워 둔다.
  // 미리 채우면 옛 메모가 네 메모로 다시 저장된다 (2026-10-15 실제로 그랬다).
  draft = { status: c.status === '미검토' ? null : c.status, note: '' };
  $('prevnote').hidden = !c.note;
  $('prevnotetext').textContent = c.note || '';

  $('keyword').textContent = c.keyword;
  $('act').textContent = c.act || ''; $('act').hidden = !c.act;
  $('req').textContent = `${c.req}${c.sub && c.sub !== '-' ? ' · ' + c.sub : ''}`;
  $('type').textContent = c.type || '';
  $('tier').textContent = c.tier || '';
  $('question').textContent = c.question || '';
  $('figure').hidden = !c.image;
  if (c.image) $('image').src = '/images/' + encodeURIComponent(c.image);
  $('answer').textContent = c.answer;
  $('date').textContent = c.date ? c.date : '';

  $('options').innerHTML = '';
  if (!c.options.length) {
    const li = document.createElement('li'); li.textContent = '등록된 오답 선택지가 없습니다.';
    $('options').append(li);
  }
  for (const o of c.options) {
    const li = document.createElement('li');
    const b = document.createElement('b'); b.textContent = o.option;
    const t = document.createElement('span');
    t.className = 'tag ' + tagClass(o.source);
    t.textContent = (o.source || '').split(' ·')[0];
    li.append(b, t); $('options').append(li);
  }

  const showAi = Boolean(c.verdict);
  $('aibox').hidden = !showAi;
  if (showAi) {
    $('verdict').textContent = c.verdict;
    $('finding').textContent = c.finding || '';
    $('proposal').hidden = !c.proposal;
    $('proposal').textContent = c.proposal ? '제안: ' + c.proposal : '';
  }

  $('srcsummary').textContent = c.sources.map(
    s => `${s.session}-${s.qnum}${s.slot ? '①②③④⑤'[s.slot - 1] : ' 지문'}${s.side === '오답' ? '(오답)' : ''}`
  ).join(' · ');
  $('srcbody').hidden = !srcOpen;
  $('srctoggle').textContent = srcOpen ? '원문 접기 ▴' : '원문 펼치기 ▾';
  if (srcOpen) loadSources(c.card_id);

  renderStatus();
  $('note').value = '';
  $('saved').textContent = c.status === '미검토' ? '' : `저장된 상태: ${STATUS_LABEL[c.status]}`;
  $('pos').textContent = `${at + 1} / ${ids.length}`;
  $('prev').disabled = at === 0;
  $('next').disabled = at >= ids.length - 1;
}

function renderStatus() {
  $('statusbtns').innerHTML = '';
  for (const s of ['확인 완료', '재검토', '보류']) {
    const b = document.createElement('button');
    b.type = 'button'; b.textContent = STATUS_LABEL[s];
    b.setAttribute('aria-pressed', String(draft.status === s));
    b.onclick = () => { draft.status = s; renderStatus(); };
    $('statusbtns').append(b);
  }
}

async function loadSources(id) {
  $('srcbody').textContent = '불러오는 중…';
  try {
    const res = await fetch('/api/source-questions?card_id=' + encodeURIComponent(id));
    if (!res.ok) throw new Error('원문 요청 실패');
    const body = await res.json();
    $('srcbody').innerHTML = '';
    for (const q of body.questions) {
      const wrap = document.createElement('div'); wrap.className = 'qn';
      const h = document.createElement('h3');
      h.textContent = `${q.session}회 ${q.qnum}번  (정답 ${q.answer})`;
      const qt = document.createElement('p'); qt.textContent = q.question || '';
      wrap.append(h, qt);
      if (q.passage && q.passage.length) {
        const p = document.createElement('div'); p.className = 'passage';
        p.textContent = (Array.isArray(q.passage) ? q.passage : [q.passage]).join('\n');
        wrap.append(p);
      }
      if (q.options && q.options.length) {
        const ol = document.createElement('ol');
        const hits = new Set(q.matches.map(m => m.slot));
        q.options.forEach((o, i) => {
          const li = document.createElement('li');
          li.textContent = typeof o === 'string' ? o : JSON.stringify(o);
          if (hits.has(i + 1)) li.className = 'hit';
          ol.append(li);
        });
        wrap.append(ol);
      }
      $('srcbody').append(wrap);
    }
    if (!body.questions.length) $('srcbody').textContent = '연결된 원문이 없습니다.';
  } catch (e) { $('srcbody').textContent = '원문을 불러오지 못했습니다: ' + e.message; }
}

async function save() {
  const c = card();
  if (!draft.status) { $('saved').textContent = '상태를 먼저 고르세요.'; return; }
  $('save').disabled = true;
  try {
    const res = await fetch('/api/review/save', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Historyk-CSRF': data.csrf },
      // 입력칸이 비어 있으면 기존 메모를 지우지 않고 그대로 둔다
      body: JSON.stringify({ card_id: c.card_id, status: draft.status,
        note: $('note').value.trim() ? $('note').value : (c.note || ''), revision: data.revision }),
    });
    const body = await res.json();
    if (!res.ok) throw new Error(body.error || '저장 실패');
    data.revision = body.revision;
    c.status = draft.status;
    if ($('note').value.trim()) c.note = $('note').value;
    $('saved').textContent = '저장했습니다.';
    // 본 것을 숨기면 지금 카드가 목록에서 빠지므로 자리를 그대로 두면 다음 카드가 온다
    if (!hideSeen && at < ids.length - 1) { at += 1; }
    srcOpen = false;
    render();
  } catch (e) { $('saved').textContent = ''; fail(e.message); }
  finally { $('save').disabled = false; }
}

(async function start() {
  try {
    const res = await fetch('/api/review-cards');
    if (!res.ok) throw new Error('데이터 요청 실패');
    data = await res.json();
    $('asof').textContent = `AI 판정 ${String(data.recorded_at).slice(0, 10)} · 최종본 revision ${data.revision}`;
    $('srctoggle').onclick = () => { srcOpen = !srcOpen; render(); };
    $('prev').onclick = () => { if (at > 0) { at -= 1; srcOpen = false; render(); } };
    $('next').onclick = () => { if (at < ids.length - 1) { at += 1; srcOpen = false; render(); } };
    $('save').onclick = save;
    $('tier').onclick = () => { mustOnly = !mustOnly; at = 0; srcOpen = false; render(); };
    $('seen').onclick = () => { hideSeen = !hideSeen; at = 0; srcOpen = false; render(); };
    $('note').oninput = () => { draft.note = $('note').value; };
    render();
  } catch (e) { fail('불러오지 못했습니다: ' + e.message); }
})();
