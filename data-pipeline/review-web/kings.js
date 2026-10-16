'use strict';
// 왕대 순서표 검토 화면. 배열 순서가 곧 재위 순서다 — 오답을 앞뒤 왕에서 뽑을 때 이 순서를 쓴다.
let data = null, dirty = false;
const $ = id => document.getElementById(id);
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

async function load() {
  const r = await fetch('/api/kings');
  data = await r.json();
  if (data.error) { $('main').textContent = data.error; return; }
  dirty = false;
  draw();
}

function move(dyn, i, d) {
  const ks = data.dynasties.find(x => x.name === dyn).kings;
  const j = i + d;
  if (j < 0 || j >= ks.length) return;
  [ks[i], ks[j]] = [ks[j], ks[i]];
  dirty = true; draw();
}

function toggle(dyn, i) {
  const k = data.dynasties.find(x => x.name === dyn).kings[i];
  k.dropped = !k.dropped;
  dirty = true; draw();
}

function draw() {
  const total = data.dynasties.reduce((n, d) => n + d.kings.filter(k => !k.dropped).length, 0);
  $('bar').innerHTML =
    `<button class="pri" id="save">저장</button>` +
    `<button id="reload">되돌리기</button>` +
    `<span id="msg">왕 ${total}명 · 왕조 ${data.dynasties.length}개${dirty ? ' · <b>저장 안 된 변경이 있다</b>' : ''}</span>`;
  $('save').onclick = save;
  $('reload').onclick = () => { if (!dirty || confirm('고친 것을 버리고 다시 불러온다.')) load(); };

  let h = '';
  // 순서가 대수(代數)와 어긋나면 먼저 알려 준다 — 내가 넣은 초안이 틀렸을 수 있다
  const bad = [];
  for (const d of data.dynasties) {
    const live = d.kings.filter(k => !k.dropped);
    for (let i = 1; i < live.length; i++)
      if (live[i].no <= live[i - 1].no) bad.push(`${d.name}: ${live[i - 1].name}(${live[i - 1].no}대) 뒤에 ${live[i].name}(${live[i].no}대)`);
  }
  h += bad.length
    ? `<div class="flag"><b>순서가 대수와 어긋난 자리 ${bad.length}곳</b><ul>${bad.map(b => `<li>${esc(b)}</li>`).join('')}</ul></div>`
    : `<div class="flag good">모든 왕조에서 순서가 대수와 맞다. 그래도 대수 자체가 틀렸을 수 있으니 눈으로 한 번 확인해 달라.</div>`;

  if (data.same_person.length)
    h += `<div class="flag"><b>같은 사람인데 이름이 두 가지로 쓰인다 — 서로 오답이 되면 안 된다</b><ul>` +
      data.same_person.map(p => `<li>${esc(p.a)} (${p.a_cards}장) = ${esc(p.b)} (${p.b_cards}장)</li>`).join('') +
      `</ul>다만 <b>조선 고종 = 대한제국 고종</b> 은 사람은 같아도 카드가 쓰는 건 시기 라벨이라(1863~1897 / 1897~1907) 서로 오답으로 둔다.</div>`;

  if (data.unmatched.length)
    h += `<div class="flag"><b>왕조 이름이 붙었지만 왕이 아닌 정답 ${data.unmatched.length}개 — 표에 넣지 않았다</b><ul>` +
      data.unmatched.map(u => `<li>${esc(u.name)} (${u.cards}장)</li>`).join('') + `</ul></div>`;

  for (const d of data.dynasties) {
    h += `<section><h2>${esc(d.name)} <span>${d.kings.filter(k => !k.dropped).length}명</span></h2><ol>`;
    d.kings.forEach((k, i) => {
      h += `<li class="${k.dropped ? 'out' : ''}">` +
        `<span class="pos">${k.dropped ? '—' : i + 1}</span>` +
        `<span class="nm">${esc(k.name)}<small>${k.no}대</small></span>` +
        `<span class="rg"><input data-dyn="${esc(d.name)}" data-i="${i}" value="${esc(k.reign)}"></span>` +
        `<span class="ct">${k.cards ? `${k.must}장 필수${k.cards > k.must ? ` / ${k.cards}장` : ''}` : '<i>오답 전용</i>'}</span>` +
        `<span class="btns">` +
        `<button class="mini" data-mv="-1" data-dyn="${esc(d.name)}" data-i="${i}">↑</button>` +
        `<button class="mini" data-mv="1" data-dyn="${esc(d.name)}" data-i="${i}">↓</button>` +
        `<button class="mini" data-tg="1" data-dyn="${esc(d.name)}" data-i="${i}">${k.dropped ? '되돌리기' : '빼기'}</button>` +
        `</span></li>`;
    });
    h += `</ol></section>`;
  }

  h += `<section><h2>시대 라벨 <span>${data.eras.length}개 · 왕이 아니라 따로 쓴다</span></h2>` +
    `<div class="eras">${data.eras.map(e => `<span>${esc(e.label)} <b>${e.cards}</b></span>`).join('')}</div></section>`;

  $('main').innerHTML = h;
  $('main').querySelectorAll('[data-mv]').forEach(b =>
    b.onclick = () => move(b.dataset.dyn, +b.dataset.i, +b.dataset.mv));
  $('main').querySelectorAll('[data-tg]').forEach(b =>
    b.onclick = () => toggle(b.dataset.dyn, +b.dataset.i));
  $('main').querySelectorAll('.rg input').forEach(inp =>
    inp.onchange = () => {
      data.dynasties.find(x => x.name === inp.dataset.dyn).kings[+inp.dataset.i].reign = inp.value.trim();
      dirty = true; draw();
    });
}

async function save() {
  $('save').disabled = true;
  try {
    const r = await fetch('/api/kings/save', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Historyk-CSRF': data.csrf },
      body: JSON.stringify({ dynasties: data.dynasties, eras: data.eras, csrf: data.csrf }),
    });
    const out = await r.json();
    if (out.error) { alert(out.error); return; }
    dirty = false;
    $('msg').innerHTML = esc(out.message || '저장했다.');
    await load();
  } catch (e) {
    alert('저장하지 못했다: ' + e);
  } finally {
    $('save').disabled = false;
  }
}

addEventListener('beforeunload', e => { if (dirty) e.preventDefault(); });
load();
