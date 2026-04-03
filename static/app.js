/* ═══════════════════════════════════════════════════
   CUPS v3.1 — app.js — Frontend Application Logic
   ═══════════════════════════════════════════════════ */

'use strict';

// ─── State ─────────────────────────────────────────────────────────────
const state = {
  userId: 'user_' + Math.random().toString(36).slice(2, 9),
  isLoading: false,
  radarChart: null,
  messageCount: 0,
};

// ─── DOM References ─────────────────────────────────────────────────────
const $ = (id) => document.getElementById(id);
const messagesWrap     = $('messagesWrap');
const messages         = $('messages');
const input            = $('messageInput');
const sendBtn          = $('sendButton');
const radarSection     = $('radarSection');
const radarPlaceholder = $('radarPlaceholder');
const tasteBarsSection = $('tasteBarsSection');
const tasteBarsList    = $('tasteBarsList');
const prefSection      = $('prefSection');
const prefList         = $('prefList');

// ─── Input Handlers ──────────────────────────────────────────────────────
input.addEventListener('input', () => {
  input.style.height = 'auto';
  input.style.height = Math.min(input.scrollHeight, 120) + 'px';
});

input.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});

function sendPrompt(text) {
  input.value = text;
  sendMessage();
}

function toggleSidebar() {
  document.querySelector('.sidebar').classList.toggle('open');
}

// ─── Main Send ───────────────────────────────────────────────────────────
async function sendMessage() {
  const text = input.value.trim();
  if (!text || state.isLoading) return;

  hideWelcome();
  addUserMessage(text);
  input.value = '';
  input.style.height = 'auto';
  setLoading(true);
  const typingId = addTyping();

  try {
    const res = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text, user_id: state.userId }),
    });
    const data = await res.json();
    removeTyping(typingId);
    setLoading(false);
    renderResponse(data);
  } catch (err) {
    removeTyping(typingId);
    setLoading(false);
    addErrorMessage('Connection issue — please try again. ☕');
  }
}

// ─── Feedback ───────────────────────────────────────────────────────────
async function sendFeedback(coffeeId, feedback, btn) {
  try {
    btn.disabled = true;
    const res = await fetch('/feedback', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: state.userId, coffee_id: coffeeId, feedback }),
    });
    if (res.ok) {
      btn.closest('.feedback-row').querySelectorAll('.feedback-btn').forEach(b => {
        b.disabled = true;
        b.style.opacity = '0.45';
      });
      btn.style.opacity = '1';
      btn.classList.add('active');
    }
  } catch { /* silent */ }
}

// ─── Response Renderer ───────────────────────────────────────────────────
function renderResponse(data) {
  // The API returns primary + exploration + taste_profile
  const primary     = data.primary;
  const exploration = data.exploration;
  const profile     = data.taste_profile || {};

  const row = create('div', 'msg-row');
  const avatar = create('div', 'msg-avatar avatar-ai');
  avatar.textContent = '☕';

  const wrap = create('div', 'ai-response-wrap');

  // Primary card
  if (primary) {
    wrap.appendChild(buildCoffeeCard(primary, false));
  }

  // Exploration card (always shown now)
  if (exploration) {
    wrap.appendChild(buildExplorationCard(exploration));
  }

  // Alternatives row at the bottom
  const alts = data.alternatives || [];
  if (alts.length) {
    const altsEl = buildAlternatives(alts);
    wrap.appendChild(altsEl);
  }

  row.appendChild(avatar);
  row.appendChild(wrap);
  messages.appendChild(row);
  scrollBottom();

  // Animate match bar after render
  if (primary) {
    requestAnimationFrame(() => {
      setTimeout(() => {
        const bar = $(`bar-${primary.id}`);
        const pct = $(`pct-${primary.id}`);
        if (bar) bar.style.width = (primary.match_pct || 70) + '%';
        if (pct) animateNumber(pct, 0, primary.match_pct || 70, 1300, '%');
      }, 80);
    });
  }

  // Update sidebar
  if (profile.radar) updateRadarChart(profile.radar);
  if (profile.bars)  updateTasteBars(profile.bars);
  if (data.top_preferences) updatePreferences(data.top_preferences);

  state.messageCount++;
}

// ─── Coffee Card Builder ─────────────────────────────────────────────────
function buildCoffeeCard(item, isExploration = false) {
  const coffee   = item;
  const bean     = item.bean || {};
  const tags     = item.tags || item.flavor_notes || [];
  const match    = item.match || 'Medium';
  const matchPct = item.match_pct || 70;
  const coffeeId = item.id || '';
  const why      = item.why_this_recommendation || item.explanation || '';

  const card = create('div', isExploration ? 'result-card exploration-card' : 'result-card');
  card.id = `card-${coffeeId}`;

  // ── Hero ──
  const hero = create('div', 'card-hero');
  hero.innerHTML = `
    <div class="card-hero-top">
      <div class="coffee-emoji-wrap">${esc(item.emoji || '☕')}</div>
      <div class="coffee-main-info">
        <div class="coffee-name">${esc(item.name)}</div>
        <div class="coffee-category">${esc(item.category)}</div>
      </div>
      <div class="match-badge match-${match}">${esc(match)} Match</div>
    </div>
    ${!isExploration ? `
    <div class="match-bar-wrap">
      <div class="match-bar-label">
        <span class="match-bar-text">Compatibility</span>
        <span class="match-bar-pct" id="pct-${coffeeId}">0%</span>
      </div>
      <div class="match-bar-track">
        <div class="match-bar-fill" id="bar-${coffeeId}"></div>
      </div>
    </div>` : ''}
  `;
  card.appendChild(hero);

  // ── Body ──
  const body = create('div', 'card-body');

  // Flavor tags
  if (tags.length) {
    const tagWrap = create('div', 'flavor-tags');
    tags.slice(0, 5).forEach(t => {
      const tag = create('span', 'flavor-tag');
      tag.textContent = '✦ ' + t;
      tagWrap.appendChild(tag);
    });
    body.appendChild(tagWrap);
  }

  // Bean intelligence
  if (bean.type) {
    const beanPanel = buildBeanPanel(bean, isExploration);
    body.appendChild(beanPanel);
  }

  // Why this recommendation (primary only)
  if (!isExploration && why) {
    const whyBox = create('div', 'why-box');
    whyBox.innerHTML = `
      <div class="why-label">Why this recommendation</div>
      <div class="why-text">${markdownToHtml(esc(why))}</div>
    `;
    body.appendChild(whyBox);
  }

  // Meta + feedback
  const metaRow = create('div', 'card-meta-row');
  metaRow.innerHTML = `
    <div class="brew-time">⏱ ${esc(item.brew_time || '')}</div>
    ${coffeeId ? `
    <div class="feedback-row">
      <button class="feedback-btn love-btn" onclick="sendFeedback('${coffeeId}','love',this)">❤️ Love</button>
      <button class="feedback-btn like-btn" onclick="sendFeedback('${coffeeId}','like',this)">👍 Like</button>
      <button class="feedback-btn dislike-btn" onclick="sendFeedback('${coffeeId}','dislike',this)">👎 Pass</button>
    </div>` : ''}
  `;
  body.appendChild(metaRow);

  card.appendChild(body);
  return card;
}

// ─── Exploration Card Builder ────────────────────────────────────────────
function buildExplorationCard(item) {
  const card = buildCoffeeCard(item, true);

  // Insert exploration reason before body's last child (meta row)
  const body = card.querySelector('.card-body');
  if (body && item.exploration_reason) {
    const reasonBox = create('div', 'explore-reason-box');
    reasonBox.innerHTML = `
      <div class="explore-label">✨ Why Explore This</div>
      <div class="explore-text">${esc(item.exploration_reason)}</div>
    `;
    // Insert before the meta row (last child)
    const meta = body.querySelector('.card-meta-row');
    if (meta) body.insertBefore(reasonBox, meta);
    else body.appendChild(reasonBox);
  }

  return card;
}

// ─── Bean Panel Builder ──────────────────────────────────────────────────
function buildBeanPanel(bean, isExploration = false) {
  const panel = create('div', 'bean-panel');
  const beanNotesHtml = (bean.notes || []).map(n =>
    `<span class="bean-note-tag">${esc(n)}</span>`
  ).join('');

  panel.innerHTML = `
    <div class="bean-panel-header">🫘 Bean Intelligence</div>
    <div class="bean-panel-body">
      <div>
        <div class="bean-field-label">Type</div>
        <div class="bean-field-value">${esc(bean.type || '')}</div>
      </div>
      <div>
        <div class="bean-field-label">Roast</div>
        <div class="bean-field-value">${esc(bean.roast || '')}</div>
      </div>
      <div>
        <div class="bean-field-label">Origin</div>
        <div class="bean-field-value">${esc(bean.origin || '')}</div>
      </div>
      <div>
        <div class="bean-field-label">Process</div>
        <div class="bean-field-value">${esc(bean.process || '')}</div>
      </div>
      ${beanNotesHtml ? `
      <div class="bean-notes">
        <div class="bean-field-label">Tasting Notes</div>
        <div class="bean-notes-tags">${beanNotesHtml}</div>
      </div>` : ''}
    </div>
  `;
  return panel;
}

// ─── Alternatives Row ────────────────────────────────────────────────────
function buildAlternatives(alts) {
  const wrap = create('div', 'alts-section');
  wrap.innerHTML = `<div class="alts-label">You might also like</div>`;
  const row = create('div', 'alts-row');
  alts.slice(0, 2).forEach(a => {
    const chip = create('div', 'alt-chip');
    chip.onclick = () => sendPrompt(`Tell me about ${a.name}`);
    chip.innerHTML = `
      <div class="alt-chip-name">${esc(a.emoji || '☕')} ${esc(a.name)}</div>
      <div class="alt-chip-pct">${a.match_pct}% · ${esc(a.category)}</div>
    `;
    row.appendChild(chip);
  });
  wrap.appendChild(row);
  return wrap;
}

// ─── Sidebar: Radar Chart ────────────────────────────────────────────────
function updateRadarChart(radarData) {
  if (!radarData) return;

  radarSection.style.display = 'block';
  radarSection.style.animation = 'fadeIn 0.5s ease';
  radarPlaceholder.style.display = 'none';

  const ctx = $('radarChart').getContext('2d');

  const chartData = {
    labels: radarData.labels,
    datasets: [
      {
        label: 'Coffee',
        data: radarData.coffee_values,
        borderColor: 'rgba(200,144,64,0.9)',
        backgroundColor: 'rgba(200,144,64,0.14)',
        borderWidth: 2,
        pointBackgroundColor: 'rgba(200,144,64,0.9)',
        pointRadius: 3,
      },
      {
        label: 'Your Profile',
        data: radarData.profile_values,
        borderColor: 'rgba(74,175,112,0.85)',
        backgroundColor: 'rgba(74,175,112,0.07)',
        borderWidth: 1.5,
        borderDash: [4, 4],
        pointBackgroundColor: 'rgba(74,175,112,0.85)',
        pointRadius: 3,
      },
    ],
  };

  const opts = {
    responsive: true,
    maintainAspectRatio: true,
    animation: { duration: 900, easing: 'easeOutCubic' },
    scales: {
      r: {
        min: 0, max: 1,
        ticks: { display: false, stepSize: 0.25 },
        grid: { color: 'rgba(255,255,255,0.05)', lineWidth: 1 },
        angleLines: { color: 'rgba(255,255,255,0.05)' },
        pointLabels: {
          color: 'rgba(160,130,90,0.75)',
          font: { family: 'Inter', size: 9, weight: '500' },
        },
      },
    },
    plugins: {
      legend: { display: false },
      tooltip: {
        backgroundColor: 'rgba(18,10,5,0.96)',
        borderColor: 'rgba(200,144,64,0.28)',
        borderWidth: 1,
        titleColor: '#e8aa55',
        bodyColor: '#a08860',
        padding: 8,
        callbacks: {
          label: (ctx) => ` ${ctx.dataset.label}: ${(ctx.raw * 100).toFixed(0)}%`,
        },
      },
    },
  };

  if (state.radarChart) {
    state.radarChart.data = chartData;
    state.radarChart.update('active');
  } else {
    state.radarChart = new Chart(ctx, { type: 'radar', data: chartData, options: opts });
  }
}

// ─── Sidebar: Taste Bars ─────────────────────────────────────────────────
function updateTasteBars(bars) {
  if (!bars || !bars.length) return;

  tasteBarsSection.style.display = 'block';
  tasteBarsList.innerHTML = '';

  // Only show dimensions with signal > 0.1 in coffee or profile
  const active = bars.filter(b => b.coffee_value > 0.1 || b.profile_value > 0.1);
  if (!active.length) return;

  active.forEach(b => {
    const item = create('div', 'taste-bar-item');
    const pct = Math.round(b.coffee_value * 100);
    const profilePct = Math.round(b.profile_value * 100);

    item.innerHTML = `
      <div class="taste-bar-header">
        <span class="taste-bar-label">${esc(b.label)}</span>
        <div class="taste-bar-values">
          <span style="color:${esc(b.color)}">${pct}%</span>
          ${profilePct > 0 ? `<span>·</span><span style="color:var(--green)">${profilePct}%</span>` : ''}
        </div>
      </div>
      <div class="taste-bar-track">
        <div class="taste-bar-fill" id="tbar-${b.dimension}"
          style="background:${esc(b.color)};opacity:0.85;width:0%"></div>
      </div>
    `;
    tasteBarsList.appendChild(item);

    // Animate bar in
    requestAnimationFrame(() => {
      setTimeout(() => {
        const fill = $(`tbar-${b.dimension}`);
        if (fill) fill.style.width = pct + '%';
      }, 100 + active.indexOf(b) * 50);
    });
  });
}

// ─── Sidebar: Learned Preferences ───────────────────────────────────────
function updatePreferences(prefs) {
  if (!prefs || !prefs.length) return;
  prefSection.style.display = 'block';
  prefList.innerHTML = prefs.map(p => `
    <div class="pref-item">
      <span class="pref-label">${esc(p.dimension)}</span>
      <div class="pref-bar-track">
        <div class="pref-bar-fill" style="width:${Math.round(p.value * 100)}%"></div>
      </div>
      <span style="font-size:9px;color:var(--text-muted);width:28px;text-align:right;font-family:'JetBrains Mono',monospace">${Math.round(p.value * 100)}%</span>
    </div>
  `).join('');
}

// ─── Typing / Loading ─────────────────────────────────────────────────────
function addTyping() {
  const id = 'typing_' + Date.now();
  const row = create('div', 'typing-row');
  row.id = id;

  const labels = [
    'Analysing taste signals…',
    'Consulting flavour memory…',
    'Running recommendation engine…',
    'Checking bean intelligence…',
  ];
  const label = labels[Math.floor(Math.random() * labels.length)];

  row.innerHTML = `
    <div class="msg-avatar avatar-ai">☕</div>
    <div class="typing-card">
      <div class="typing-dots"><span></span><span></span><span></span></div>
      <div class="typing-label">${label}</div>
    </div>
  `;
  messages.appendChild(row);
  scrollBottom();
  return id;
}

function removeTyping(id) {
  const el = $(id);
  if (el) {
    el.style.opacity = '0';
    el.style.transition = 'opacity 0.2s';
    setTimeout(() => el?.remove(), 200);
  }
}

function addUserMessage(text) {
  const row = create('div', 'msg-row user');
  row.innerHTML = `
    <div class="msg-avatar avatar-user">👤</div>
    <div class="user-bubble">${esc(text)}</div>
  `;
  messages.appendChild(row);
  scrollBottom();
}

function addErrorMessage(msg) {
  const row = create('div', 'msg-row');
  row.innerHTML = `
    <div class="msg-avatar avatar-ai">☕</div>
    <div class="user-bubble" style="max-width:400px;color:var(--text-secondary)">${esc(msg)}</div>
  `;
  messages.appendChild(row);
  scrollBottom();
}

function hideWelcome() {
  const w = $('welcomeScreen');
  if (w) {
    w.style.opacity = '0';
    w.style.transform = 'translateY(-10px)';
    w.style.transition = 'opacity 0.3s, transform 0.3s';
    setTimeout(() => w?.remove(), 300);
  }
}

// ─── Utilities ───────────────────────────────────────────────────────────
function create(tag, cls) {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  return el;
}

function esc(str) {
  if (str == null) return '';
  return String(str)
    .replace(/&/g,'&amp;')
    .replace(/</g,'&lt;')
    .replace(/>/g,'&gt;')
    .replace(/"/g,'&quot;');
}

function markdownToHtml(text) {
  // text is already escaped — just convert **bold** safely
  return text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
}

function scrollBottom() {
  messagesWrap.scrollTo({ top: messagesWrap.scrollHeight, behavior: 'smooth' });
}

function setLoading(val) {
  state.isLoading = val;
  sendBtn.disabled = val;
}

function animateNumber(el, from, to, duration, suffix = '') {
  const start = performance.now();
  function step(now) {
    const p = Math.min((now - start) / duration, 1);
    const eased = 1 - Math.pow(1 - p, 3);
    el.textContent = Math.round(from + (to - from) * eased) + suffix;
    if (p < 1) requestAnimationFrame(step);
  }
  requestAnimationFrame(step);
}
