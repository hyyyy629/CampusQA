/* 启明智答前端交互逻辑：纯原生 JS + fetch，负责参数校验、接口调用与结果渲染 */
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

const state = { token: localStorage.getItem('cqa_token') || '', user: null, page: 1, category: '' };

function toast(msg, isErr = false) {
  const el = $('#toast');
  el.textContent = msg;
  el.className = 'toast show' + (isErr ? ' err' : '');
  clearTimeout(el._t);
  el._t = setTimeout(() => (el.className = 'toast'), 2600);
}

async function api(path, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  if (state.token) headers.Authorization = 'Bearer ' + state.token;
  const resp = await fetch(path, { ...options, headers });
  if (!resp.ok) throw new Error('网络异常 HTTP ' + resp.status);
  return await resp.json();
}

function esc(s) {
  return String(s || '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
}

function highlight(text, terms) {
  let html = esc(text);
  (terms || []).filter((t) => t && t.length > 1).slice(0, 8).forEach((t) => {
    const safe = t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    html = html.replace(new RegExp(safe, 'gi'), (m) => `<mark>${m}</mark>`);
  });
  return html;
}

/* ---------- 标签页切换 ---------- */
$$('.nav-item').forEach((btn) => btn.addEventListener('click', () => {
  $$('.nav-item').forEach((b) => b.classList.remove('active'));
  btn.classList.add('active');
  $$('.panel').forEach((p) => p.classList.remove('active'));
  $('#panel-' + btn.dataset.tab).classList.add('active');
  if (btn.dataset.tab === 'corpus') loadCorpus();
  if (btn.dataset.tab === 'eval') loadLatestEval();
}));

/* ---------- 智能问答 ---------- */
const qaBadge = $('#qaModeBadge');
$('#qaTopK').addEventListener('input', (e) => ($('#qaTopKVal').textContent = e.target.value));
$('#temperature').addEventListener('input', (e) => ($('#tempVal').textContent = e.target.value));
$$('.chip').forEach((c) => c.addEventListener('click', () => { $('#question').value = c.dataset.q; }));

function renderAnswer(data) {
  const refused = data.refused;
  const modeTag = data.mode === 'llm'
    ? '<span class="tag llm">大模型生成</span>'
    : '<span class="tag ext">抽取式生成（本地兜底）</span>';
  const ansHtml = esc(data.answer).replace(/\[(\d+)\]/g, '<span class="cite">[$1]</span>');
  const cites = (data.citations || []).map((c) => `
    <div class="cite-item"><span class="cite-no">${c.index}</span>
      <span>《${esc(c.title)}》 · ${esc(c.category)} · ${c.doc_id} · 相关度 ${(c.score * 100).toFixed(1)}%</span></div>`).join('');
  const hits = (data.hits || []).map((h, i) => `
    <div class="result-card ${i === 0 ? 'top' : ''}">
      <div class="result-head"><span class="result-title">[${i + 1}] ${esc(h.title)}</span>
        <span class="result-score">融合分 ${h.score} · 置信度 ${h.confidence}</span></div>
      <div class="result-text">${esc(h.text).slice(0, 220)}…</div>
      <div class="score-bars">
        ${bar('BM25 相对分', h.score_detail.bm25)}${bar('TF-IDF 余弦', h.score_detail.tfidf)}
        ${bar('语义余弦', h.score_detail.svd)}${bar('词项覆盖', h.score_detail.coverage)}
      </div>
    </div>`).join('');
  $('#answerCard').innerHTML = `
    <div class="answer-head">
      ${modeTag}
      <span class="tag info">置信度 ${(data.confidence * 100).toFixed(1)}%</span>
      <span class="tag info">检索 ${data.retrieval_ms}ms · 生成 ${data.latency_ms}ms</span>
      ${refused ? '<span class="tag warn">超出知识库范围 · 已拒答</span>' : ''}
      ${data.llm_error ? `<span class="tag warn">大模型不可用，已回退</span>` : ''}
    </div>
    <div class="answer-text">${ansHtml}</div>
    ${cites ? `<div class="cite-list"><div class="muted" style="margin-bottom:6px">引用来源</div>${cites}</div>` : ''}
    ${hits ? `<div class="cite-list"><div class="muted" style="margin-bottom:8px">召回的知识块</div>${hits}</div>` : ''}`;
}

function bar(label, v) {
  return `<div class="bar"><span>${label} ${v}</span><i><b style="width:${Math.min(100, v * 100)}%"></b></i></div>`;
}

async function ask() {
  const question = $('#question').value.trim();
  if (!question) return toast('请输入问题', true);
  const btn = $('#askBtn');
  btn.disabled = true; btn.textContent = '检索生成中…';
  try {
    const res = await api('/api/qa', {
      method: 'POST',
      body: JSON.stringify({
        question,
        top_k: Number($('#qaTopK').value),
        mode: $('#qaRetrieveMode').value,
        use_llm: $('#useLLM').checked,
        temperature: Number($('#temperature').value),
      }),
    });
    if (res.code !== 0) return toast(res.message, true);
    renderAnswer(res.data);
    qaBadge.textContent = res.data.mode === 'llm' ? '大模型 RAG' : '抽取式 RAG';
    loadHistory();
  } catch (e) {
    toast('请求失败：' + e.message, true);
  } finally {
    btn.disabled = false; btn.textContent = '提问';
  }
}
$('#askBtn').addEventListener('click', ask);
$('#question').addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) ask();
});

async function loadHistory() {
  if (!state.token) return;
  const res = await api('/api/history?type=qa&limit=8');
  if (res.code !== 0) return;
  $('#qaHistory').innerHTML = res.data.length
    ? res.data.map((r) => `<div class="history-item" data-q="${esc(r.question)}">
        ${esc(r.question).slice(0, 22)}<div class="muted">${esc(r.created_at).slice(5, 16)}</div></div>`).join('')
    : '<p class="muted">暂无记录</p>';
  $$('.history-item').forEach((el) => el.addEventListener('click', () => {
    $('#question').value = el.dataset.q; ask();
  }));
}

/* ---------- 语义检索 ---------- */
async function doSearch() {
  const query = $('#searchInput').value.trim();
  if (!query) return toast('请输入检索词', true);
  const res = await api('/api/search', {
    method: 'POST',
    body: JSON.stringify({
      query, top_k: 8, mode: $('#searchMode').value,
      category: $('#searchCategory').value || null,
    }),
  });
  if (res.code !== 0) return toast(res.message, true);
  const d = res.data;
  $('#searchMeta').innerHTML = `共 ${d.candidate_count} 个知识块参与排序 · 模式 <b>${d.mode}</b> · 耗时 ${d.latency_ms}ms · 分词：${d.tokens.slice(0, 10).join(' / ')}`;
  $('#searchResults').innerHTML = d.hits.map((h, i) => `
    <div class="result-card ${i === 0 ? 'top' : ''}">
      <div class="result-head">
        <span class="result-title">${i + 1}. ${esc(h.title)}</span>
        <span class="result-score">${h.doc_id} · 融合分 ${h.score} · 置信度 ${h.confidence}</span>
      </div>
      <div class="result-text">${highlight(h.text.slice(0, 260), h.matched_terms)}…</div>
      <div class="score-bars">
        ${bar('BM25 相对分', h.score_detail.bm25)}${bar('TF-IDF 余弦', h.score_detail.tfidf)}
        ${bar('语义余弦', h.score_detail.svd)}${bar('词项覆盖', h.score_detail.coverage)}
      </div>
    </div>`).join('') || '<p class="muted">没有匹配结果，请调整关键词。</p>';
}
$('#searchBtn').addEventListener('click', doSearch);
$('#searchInput').addEventListener('keydown', (e) => { if (e.key === 'Enter') doSearch(); });

/* ---------- 语料库 ---------- */
async function loadStats() {
  const res = await api('/api/corpus/stats');
  if (res.code !== 0) return;
  const d = res.data;
  $('#kbStatus').textContent = d.online
    ? `知识库在线 · ${d.doc_count} 篇 / ${d.chunk_count} 块`
    : '知识库未构建';
  $('#statGrid').innerHTML = [
    ['文档数', d.doc_count], ['知识块', d.chunk_count],
    ['总字数', (d.char_count || 0).toLocaleString()], ['BM25 词表', d.vocab_size],
    ['TF-IDF 维度', d.tfidf_dim || '—'], ['LSA 维度', d.svd_dim || '—'],
    ['问答次数', d.qa_count], ['检索次数', d.search_count],
  ].map(([k, v]) => `<div class="stat-card"><b>${v ?? '—'}</b><span>${k}</span></div>`).join('');
  const cats = d.categories || [];
  $('#searchCategory').innerHTML = '<option value="">全部类别</option>' +
    cats.map((c) => `<option value="${c.category}">${c.category}（${c.count}）</option>`).join('');
  return d;
}

async function loadCorpus() {
  await loadStats();
  const q = $('#docSearch').value.trim();
  const res = await api(`/api/corpus/docs?page=${state.page}&size=8&q=${encodeURIComponent(q)}`);
  if (res.code !== 0) return toast(res.message, true);
  const d = res.data;
  $('#docList').innerHTML = d.items.map((x) => `
    <div class="doc-row" data-id="${x.doc_id}">
      <span class="did">${x.doc_id}</span>
      <span class="dt">${esc(x.title)}</span>
      <span class="dc">${esc(x.category)} · ${x.char_count} 字</span>
    </div>`).join('') || '<p class="muted">没有匹配文档</p>';
  $$('.doc-row').forEach((el) => el.addEventListener('click', () => showDoc(el.dataset.id)));
  const totalPage = Math.max(1, Math.ceil(d.total / d.size));
  $('#docPager').innerHTML = `<button id="prevPage" ${state.page <= 1 ? 'disabled' : ''}>上一页</button>
    <span class="muted" style="padding:4px">${state.page}/${totalPage}</span>
    <button id="nextPage" ${state.page >= totalPage ? 'disabled' : ''}>下一页</button>`;
  $('#prevPage').onclick = () => { state.page--; loadCorpus(); };
  $('#nextPage').onclick = () => { state.page++; loadCorpus(); };
}

async function showDoc(docId) {
  const res = await api('/api/corpus/docs/' + docId);
  if (res.code !== 0) return toast(res.message, true);
  const d = res.data;
  $('#docModalTitle').textContent = `《${d.title}》`;
  $('#docModalBody').innerHTML = `<div class="meta">${d.doc_id} · ${d.category} · ${d.unit} · ${d.pub_date} · ${d.char_count} 字 · 切分为 ${d.chunks.length} 个知识块</div>${esc(d.content)}`;
  $('#docModal').classList.add('show');
}
$('#closeDocModal').onclick = () => $('#docModal').classList.remove('show');

$('#docSearch').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') { state.page = 1; loadCorpus(); }
});

$('#rebuildBtn').addEventListener('click', async () => {
  const btn = $('#rebuildBtn');
  btn.disabled = true; btn.textContent = '重建中…';
  try {
    const res = await api('/api/corpus/rebuild', { method: 'POST' });
    if (res.code !== 0) return toast(res.message, true);
    toast(`重建完成：${res.data.doc_count} 篇 / ${res.data.chunk_count} 块，耗时 ${res.data.elapsed_ms}ms`);
    loadCorpus();
  } finally {
    btn.disabled = false; btn.textContent = '重建索引';
  }
});

$('#tokBtn').addEventListener('click', async () => {
  const text = $('#tokText').value.trim();
  if (!text) return toast('请输入待分词文本', true);
  const res = await api('/api/corpus/tokenize', { method: 'POST', body: JSON.stringify({ text }) });
  if (res.code !== 0) return toast(res.message, true);
  $('#tokResult').innerHTML = res.data.pos
    .map((p) => `<span class="tok">${esc(p.word)}<em>${p.flag}</em></span>`).join('');
});

$('#uploadBtn').addEventListener('click', async () => {
  const file = $('#uploadFile').files[0];
  if (!file) return toast('请选择 .txt 文件', true);
  const fd = new FormData();
  fd.append('file', file);
  fd.append('category', $('#uploadCategory').value);
  const resp = await fetch('/api/corpus/upload', { method: 'POST', body: fd });
  const res = await resp.json();
  if (res.code !== 0) return toast(res.message, true);
  $('#uploadHint').textContent = `已上传 ${res.data.doc_id}（${res.data.chars} 字），请点击“重建索引”生效。`;
  toast('上传成功');
});

/* ---------- 评测 ---------- */
async function runEval() {
  const btn = $('#evalBtn');
  btn.disabled = true; btn.textContent = '评测中…';
  try {
    const res = await api('/api/eval/run', { method: 'POST', body: JSON.stringify({ modes: ['keyword', 'vector', 'hybrid'] }) });
    if (res.code !== 0) return toast(res.message, true);
    renderEval(res.data);
  } finally {
    btn.disabled = false; btn.textContent = '运行评测';
  }
}

function renderEval(data) {
  const m = data.metrics;
  const rows = Object.entries(m).map(([k, v]) => {
    const best = k === 'hybrid';
    return `<tr>
      <td class="${best ? 'hi' : ''}">${k === 'keyword' ? 'BM25 关键词' : k === 'vector' ? 'LSA 语义' : '混合融合'}</td>
      <td class="${best ? 'hi' : ''}">${v['recall@1']}</td><td>${v['recall@3']}</td><td>${v['recall@5']}</td>
      <td>${v.mrr}</td><td>${v['hit_rate@5']}</td><td>${v.refuse_acc ?? '—'}</td><td>${v.avg_latency_ms} ms</td></tr>`;
  }).join('');
  const detail = (data.details || []).filter((d) => d.mode === 'hybrid').map((d) => {
    const ok = !d.gold.length ? 'ok' : (d.top5_docs[0] === d.gold[0] ? 'ok' : 'bad');
    return `<div class="row"><span class="${ok}">${ok === 'ok' ? '✓' : '×'}</span>
      <span style="width:52px">${d.qid}</span><span style="flex:1">${esc(d.question)}</span>
      <span class="muted">Top1: ${d.top5_docs[0] || '—'} / 标注: ${d.gold[0] || '域外'}</span></div>`;
  }).join('');
  $('#evalResult').innerHTML = `
    <table class="metric-table">
      <thead><tr><th>检索模式</th><th>Recall@1</th><th>Recall@3</th><th>Recall@5</th><th>MRR</th><th>命中率@5</th><th>拒答准确率</th><th>平均延迟</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
    <div class="eval-detail"><div class="muted" style="margin-bottom:8px">逐条结果（混合检索）</div>${detail}</div>`;
}

async function loadLatestEval() {
  const res = await api('/api/eval/latest');
  if (res.code === 0 && res.data) renderEval(res.data);
}

$('#evalBtn').addEventListener('click', runEval);

/* ---------- 登录注册 ---------- */
let authMode = 'login';
$('#loginBtn').addEventListener('click', () => {
  if (state.user) {
    state.token = ''; state.user = null; localStorage.removeItem('cqa_token');
    $('#loginBtn').textContent = '登录 / 注册'; $('#qaHistory').innerHTML = '<p class="muted">登录后可查看历史记录</p>';
    toast('已退出登录'); return;
  }
  $('#loginModal').classList.add('show');
});
$('#closeModal').onclick = () => $('#loginModal').classList.remove('show');
$$('.tab').forEach((t) => t.addEventListener('click', () => {
  $$('.tab').forEach((x) => x.classList.remove('active'));
  t.classList.add('active');
  authMode = t.dataset.auth;
  $$('.reg-only').forEach((el) => el.classList.toggle('hidden', authMode === 'login'));
  $('#modalTitle').textContent = authMode === 'login' ? '登录' : '注册';
  $('#authSubmit').textContent = authMode === 'login' ? '登录' : '注册';
}));

$('#authSubmit').addEventListener('click', async () => {
  const username = $('#authUser').value.trim();
  const password = $('#authPwd').value.trim();
  if (username.length < 3) return toast('用户名至少 3 位', true);
  if (password.length < 6) return toast('密码至少 6 位', true);
  const body = authMode === 'login' ? { username, password } : {
    username, password, name: $('#authName').value.trim(), student_no: $('#authNo').value.trim(),
  };
  const res = await api('/api/auth/' + authMode, { method: 'POST', body: JSON.stringify(body) });
  if (res.code !== 0) return toast(res.message, true);
  state.token = res.data.token;
  localStorage.setItem('cqa_token', state.token);
  $('#loginModal').classList.remove('show');
  await loadMe();
  loadHistory();
  toast(authMode === 'login' ? '登录成功' : '注册成功，已自动登录');
});

async function loadMe() {
  if (!state.token) return;
  const res = await api('/api/auth/me');
  if (res.code !== 0) { state.token = ''; localStorage.removeItem('cqa_token'); return; }
  state.user = res.data;
  $('#loginBtn').textContent = '退出（' + (res.data.name || res.data.username) + '）';
}

/* ---------- 启动 ---------- */
(async function init() {
  await loadMe();
  await loadStats();
  loadHistory();
})();
