/* ============================================================
   OS Workbench — browser application
   Every Run button calls the local server, which runs a compiled
   C program and returns JSON. The visual models only redraw that
   real output, step by step.
   ============================================================ */
(() => {
  'use strict';

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const PALETTE = ['#0e5d57', '#b06a23', '#365f88', '#7b5b8c', '#5e8267', '#9a4a44'];
  const PLAYERS = {};
  const STATE = { module: 'p3', p8mode: 'two', resultP9: null, p9step: 0, p9timer: null };

  const esc = (value) => String(value)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');

  const ICONS = {
    restart: '<svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true"><path d="M3 8a5 5 0 1 0 1.7-3.8M3 2.6v2.9h2.9" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    prev: '<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><path d="M9.5 3.5 5 8l4.5 4.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    next: '<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><path d="M6.5 3.5 11 8l-4.5 4.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    play: '<svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true"><path d="M5 3.3v9.4L12.4 8z" fill="currentColor"/></svg>',
    pause: '<svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true"><path d="M4.6 3.2h2.3v9.6H4.6zM9.1 3.2h2.3v9.6H9.1z" fill="currentColor"/></svg>',
    folder: '<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><path d="M1.8 4.2c0-.6.5-1.1 1.1-1.1h3l1.4 1.5h5.8c.6 0 1.1.5 1.1 1.1v6.1c0 .6-.5 1.1-1.1 1.1H2.9c-.6 0-1.1-.5-1.1-1.1z" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/></svg>',
    file: '<svg viewBox="0 0 16 16" width="11" height="11" aria-hidden="true"><path d="M4 1.8h5l3 3v9.4H4zM9 1.8v3h3" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/></svg>',
    empty: '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h10" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/><circle cx="18" cy="17" r="2.2" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>',
  };

  /* ---------- Small helpers ---------- */

  function emptyState(title, text) {
    return `<div class="empty-state">
      <span class="empty-glyph">${ICONS.empty}</span>
      <h3>${esc(title)}</h3>
      <p>${esc(text)}</p>
    </div>`;
  }

  function metric(label, value, sub = '', cls = '', valueIsHtml = false) {
    return `<div class="metric ${cls}">
      <span class="metric-label">${esc(label)}</span>
      <span class="metric-value">${valueIsHtml ? value : esc(value)}</span>
      ${sub ? `<span class="metric-sub">${esc(sub)}</span>` : ''}
    </div>`;
  }

  function parseNumberList(text) {
    return String(text).split(',').map((s) => s.trim()).filter((s) => s.length > 0).map(Number);
  }

  function setStatus(mod, cls, label) {
    const el = document.getElementById(`status-${mod}`);
    if (!el) return;
    el.className = `stage-status ${cls}`;
    el.textContent = label;
  }

  function stopPlayer(mod) {
    if (PLAYERS[mod]) {
      PLAYERS[mod].destroy();
      delete PLAYERS[mod];
    }
    if (mod === 'p4' && STATE.p4Timer) { clearTimeout(STATE.p4Timer); STATE.p4Timer = null; }
    if (mod === 'p9' && STATE.p9timer) { clearTimeout(STATE.p9timer); STATE.p9timer = null; }
  }

  async function callApi(mod, payload) {
    let res;
    try {
      res = await fetch(`/api/run/${mod}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
    } catch (e) {
      throw new Error('The local server is not reachable. Start it with "node server.js" and try again.');
    }
    let data = null;
    try { data = await res.json(); } catch (e) { throw new Error('The server returned an unreadable response.'); }
    if (!res.ok) throw new Error((data && data.error) || 'The experiment could not run.');
    return data;
  }

  /* ---------- Playback controller ---------- */

  class Player {
    constructor(mount, { total, render, speed = 800, auto = true }) {
      this.total = total;
      this.render = render;
      this.speed = speed;
      this.current = 0;
      this.playing = false;
      this.timer = null;
      this.destroyed = false;
      this.mount = mount;
      mount.className = 'player';
      mount.innerHTML = `
        <div class="player-buttons">
          <button type="button" class="pl-btn" data-act="restart" title="Restart from the first step" aria-label="Restart">${ICONS.restart}</button>
          <button type="button" class="pl-btn" data-act="prev" title="Previous step" aria-label="Previous step">${ICONS.prev}</button>
          <button type="button" class="pl-btn play" data-act="play" aria-label="Play or pause"></button>
          <button type="button" class="pl-btn" data-act="next" title="Next step" aria-label="Next step">${ICONS.next}</button>
        </div>
        <span class="player-count"></span>
        <div class="player-track"><i class="player-fill"></i></div>`;
      this.countEl = $('.player-count', mount);
      this.fillEl = $('.player-fill', mount);
      this.playBtn = $('[data-act="play"]', mount);
      this.prevBtn = $('[data-act="prev"]', mount);
      this.nextBtn = $('[data-act="next"]', mount);
      $$('[data-act]', mount).forEach((btn) => {
        btn.addEventListener('click', () => this.action(btn.dataset.act));
      });
      this.set(0, null);
      if (auto) this.play();
    }

    set(index, prev) {
      const next = Math.max(0, Math.min(this.total, index));
      this.current = next;
      this.render(next, prev);
      this.updateUI();
    }

    updateUI() {
      if (this.destroyed) return;
      this.countEl.textContent = `Step ${this.current} of ${this.total}`;
      this.fillEl.style.width = `${this.total ? (this.current / this.total) * 100 : 0}%`;
      this.prevBtn.disabled = this.current <= 0;
      this.nextBtn.disabled = this.current >= this.total;
      const label = this.playing ? 'Pause' : (this.current >= this.total ? 'Replay' : 'Play');
      this.playBtn.innerHTML = `${this.playing ? ICONS.pause : ICONS.play}<span>${label}</span>`;
      this.playBtn.setAttribute('aria-label', label);
    }

    tick() {
      if (this.destroyed || !this.playing) return;
      this.timer = setTimeout(() => {
        if (this.destroyed || !this.playing) return;
        if (this.current >= this.total) { this.pause(); return; }
        const prev = this.current;
        this.set(prev + 1, prev);
        if (this.current >= this.total) { this.playing = false; this.updateUI(); return; }
        this.tick();
      }, this.speed);
    }

    play() {
      if (this.destroyed) return;
      if (this.current >= this.total) this.set(0, null);
      this.playing = true;
      this.updateUI();
      this.tick();
    }

    pause() {
      this.playing = false;
      clearTimeout(this.timer);
      this.timer = null;
      this.updateUI();
    }

    action(act) {
      if (act === 'restart') {
        this.pause();
        this.set(0, null);
        this.play();
      } else if (act === 'prev') {
        this.pause();
        if (this.current > 0) this.set(this.current - 1, this.current);
      } else if (act === 'next') {
        this.pause();
        if (this.current < this.total) this.set(this.current + 1, this.current);
      } else if (act === 'play') {
        if (this.playing) this.pause(); else this.play();
      }
    }

    destroy() {
      this.destroyed = true;
      this.playing = false;
      clearTimeout(this.timer);
    }
  }

  function startPlayer(mod, total, render, speed = 800, auto = true) {
    stopPlayer(mod);
    const mount = document.getElementById(`player-${mod}`);
    if (!mount) return null;
    const player = new Player(mount, { total, render, speed, auto });
    PLAYERS[mod] = player;
    return player;
  }

  /* ---------- Navigation ---------- */

  function activateModule(mod, updateHash = true) {
    const target = document.getElementById(mod);
    if (!target || !target.classList.contains('module')) mod = 'p3';
    STATE.module = mod;
    $$('.module').forEach((s) => s.classList.toggle('active', s.id === mod));
    $$('.nav-item').forEach((b) => b.classList.toggle('active', b.dataset.mod === mod));
    const t = document.getElementById(mod);
    $('#crumb-current').textContent = t.dataset.title || '';
    Object.keys(PLAYERS).forEach((k) => { if (k !== mod) PLAYERS[k].pause(); });
    if (updateHash && location.hash !== `#${mod}`) history.replaceState(null, '', `#${mod}`);
    closeSidebar();
    window.scrollTo({ top: 0, behavior: 'auto' });
  }

  function openSidebar() { $('#sidebar').classList.add('open'); $('#scrim').classList.add('show'); }
  function closeSidebar() { $('#sidebar').classList.remove('open'); $('#scrim').classList.remove('show'); }

  /* ============================================================
     01 — Process calls
     ============================================================ */

  function runP1() {
    runExperiment('p1', {}, (data) => {
      const events = data.events;
      const stage = $('#stage-p1');
      stage.innerHTML = `
        <div class="metric-grid">
          ${metric('Parent PID', data.parent_pid, 'The original process')}
          ${metric('Child PID', data.child_pid, 'Created by fork()', 'accent')}
          ${metric('Exec output', 'Verified', data.exec_output, '')}
          ${metric('Exit status', data.exit_status, 'wait() received this status')}
        </div>
        <div class="p1-grid">
          <div class="p1-left">
            <div class="proc-diagram">
              <div class="proc-card" id="p1-parent">
                <div class="proc-card-top"><span class="proc-role"><i></i>Parent</span><span class="state-tag" id="p1-parent-state">Running</span></div>
                <div class="proc-pid"><small>PID</small>${data.parent_pid}</div>
                <p id="p1-parent-note">Starts as a copy of the shell’s child process.</p>
              </div>
              <div class="fork-arrow">
                <span>fork()</span>
                <svg viewBox="0 0 58 18" width="58" height="18" aria-hidden="true"><path d="M2 9h40M36 4l7 5-7 5" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/><circle cx="50" cy="9" r="2" fill="currentColor"/></svg>
              </div>
              <div class="proc-card child" id="p1-child">
                <div class="proc-card-top"><span class="proc-role"><i></i>Child</span><span class="state-tag" id="p1-child-state">Not created</span></div>
                <div class="proc-pid"><small>PID</small><span id="p1-child-pid">—</span></div>
                <p id="p1-child-note">Appears after the parent calls fork().</p>
              </div>
            </div>
            <div class="console-box">
              <div class="console-head"><span><i></i>Terminal output collected by the parent</span><span>stdout</span></div>
              <div class="console-body" id="p1-console"></div>
            </div>
          </div>
          <div>
            <p class="section-label">Lifecycle events</p>
            <div class="event-rail" id="p1-rail">
              ${events.map((e, i) => `
                <div class="rail-item" data-i="${i + 1}">
                  <span class="rail-dot">${String(i + 1).padStart(2, '0')}</span>
                  <div class="rail-copy">
                    <div class="rail-top"><b>${esc(e.title)}</b><code>${esc(e.syscall)}</code><em>${esc(e.actor)}</em></div>
                    <p>${esc(e.detail)}</p>
                  </div>
                </div>`).join('')}
            </div>
          </div>
        </div>
        <div id="player-p1"></div>`;

      const consoleEl = $('#p1-console');
      const railItems = $$('.rail-item', $('#p1-rail'));
      const parentCard = $('#p1-parent');
      const childCard = $('#p1-child');

      const render = (step) => {
        const current = step > 0 ? events[step - 1] : null;
        const phase = current ? current.phase : 'start';

        railItems.forEach((item) => {
          const i = Number(item.dataset.i);
          item.classList.toggle('revealed', i <= step);
          item.classList.toggle('current', i === step);
        });

        // Parent state
        let pClass = 'proc-card';
        let pState = 'Running';
        let pNote = 'Starts as a copy of the shell’s child process.';
        if (!current) { pState = 'Running'; pNote = 'Waiting for the program to begin.'; }
        else if (phase === 'fork') { pClass += ' active'; pState = 'Forked'; pNote = `fork() returned ${data.child_pid}, the new child’s PID.`; }
        else if (phase === 'child' || phase === 'exec') { pClass += ' active'; pState = 'Waiting'; pNote = 'The parent is ready to call wait().'; }
        else if (phase === 'wait') { pClass += ' waiting'; pState = 'Waiting'; pNote = 'Blocked inside wait() until the child exits.'; }
        else if (phase === 'exit') { pClass += ' waiting'; pState = 'Waiting'; pNote = 'Still blocked in wait(); the child has just exited.'; }
        else if (phase === 'resume') { pClass += ' done'; pState = 'Finished'; pNote = `wait() returned ${data.waited_pid} with status ${data.exit_status}.`; }
        else { pClass += ' active'; pState = 'Running'; pNote = 'The program starts as a normal process.'; }
        parentCard.className = pClass;
        $('#p1-parent-state').textContent = pState;
        $('#p1-parent-note').textContent = pNote;

        // Child state
        let cClass = 'proc-card child';
        let cState = 'Not created';
        let cNote = 'Appears after the parent calls fork().';
        if (!current) { /* default */ }
        else if (phase === 'start') { /* not created yet */ }
        else if (phase === 'fork') { cClass += ' active'; cState = 'Created'; cNote = 'A copy of the parent with its own PID and memory.'; }
        else if (phase === 'child') { cClass += ' active'; cState = 'Running'; cNote = 'Running its own code and writing to the pipe.'; }
        else if (phase === 'exec') { cClass += ' active'; cState = 'Exec'; cNote = 'Same PID, but the program image is now /bin/echo.'; }
        else if (phase === 'wait') { cClass += ' active'; cState = 'Running'; cNote = 'echo is running while the parent waits.'; }
        else if (phase === 'exit') { cClass += ' done'; cState = 'Exited'; cNote = 'Finished. The kernel released its resources.'; }
        else if (phase === 'resume') { cClass += ' done'; cState = 'Exited'; cNote = 'The child is gone; its output was captured through the pipe.'; }
        childCard.className = cClass;
        $('#p1-child-state').textContent = cState;
        $('#p1-child-note').textContent = cNote;
        $('#p1-child-pid').textContent = step >= 2 ? data.child_pid : '—';

        // Console lines are revealed as the real steps occur.
        const lines = [];
        lines.push(`<span class="prompt">$</span> ./p1_process_calls`);
        if (step >= 2) lines.push(`<span class="dim">[parent]</span> fork() returned child PID ${data.child_pid}`);
        if (step >= 3) lines.push(`<span class="dim">[child]</span>  pid=${data.child_pid} ppid=${data.parent_pid}`);
        if (step >= 4) lines.push(`<span class="dim">[exec]</span>   ${esc(data.exec_output)}`);
        if (step >= events.length) lines.push(`<span class="dim">[parent]</span> wait() returned PID ${data.waited_pid}, status ${data.exit_status}`);
        if (step < 2) lines.push('<span class="dim">waiting for fork()...</span>');
        consoleEl.innerHTML = lines.join('\n');
      };

      startPlayer('p1', events.length, render, 760);
    });
  }

  /* ============================================================
     02 — CPU scheduling
     ============================================================ */

  const P2_DEFAULT = [
    { arrival: 0, burst: 5, priority: 2 },
    { arrival: 1, burst: 3, priority: 1 },
    { arrival: 2, burst: 8, priority: 4 },
    { arrival: 3, burst: 6, priority: 2 },
    { arrival: 4, burst: 4, priority: 3 },
  ];
  let p2rows = P2_DEFAULT.map((p) => ({ ...p }));

  function renderP2Rows() {
    const host = $('#p2-procs');
    host.innerHTML = `<div class="proc-head"><span>ID</span><span>Arr.</span><span>Burst</span><span>Pri.</span><span></span></div>` +
      p2rows.map((p, i) => `
        <div class="proc-row" data-i="${i}">
          <span class="proc-id">P${i + 1}</span>
          <input class="input" type="number" min="0" max="99" value="${p.arrival}" data-field="arrival" aria-label="P${i + 1} arrival time">
          <input class="input" type="number" min="1" max="30" value="${p.burst}" data-field="burst" aria-label="P${i + 1} burst time">
          <input class="input" type="number" min="1" max="20" value="${p.priority}" data-field="priority" aria-label="P${i + 1} priority">
          <button type="button" class="icon-btn" data-remove="${i}" title="Remove process" aria-label="Remove process P${i + 1}" ${p2rows.length <= 1 ? 'disabled' : ''}>×</button>
        </div>`).join('');
    $$('input', host).forEach((inp) => {
      inp.addEventListener('input', () => {
        const row = inp.closest('.proc-row');
        p2rows[Number(row.dataset.i)][inp.dataset.field] = Number(inp.value);
      });
    });
    $$('[data-remove]', host).forEach((btn) => {
      btn.addEventListener('click', () => {
        if (p2rows.length <= 1) return;
        p2rows.splice(Number(btn.dataset.remove), 1);
        renderP2Rows();
      });
    });
    $('#p2-add').disabled = p2rows.length >= 8;
    $('#p2-add').style.opacity = p2rows.length >= 8 ? '0.45' : '1';
  }

  function runP2() {
    const algorithm = $('#p2-algorithm').value;
    const payload = {
      algorithm,
      quantum: Number($('#p2-quantum').value),
      processes: p2rows.map((p) => ({ arrival: Number(p.arrival), burst: Number(p.burst), priority: Number(p.priority) })),
    };
    runExperiment('p2', payload, (data) => {
      const colors = {};
      data.processes.forEach((p, i) => { colors[p.id] = PALETTE[i % PALETTE.length]; });
      const total = data.total_time || 1;

      const ganttSegs = data.gantt.map((g, i) => {
        const dur = g.end - g.start;
        const bg = g.idle ? '' : `background:${colors[g.pid]};`;
        const minW = Math.max(30, Math.min(84, 22 + dur * 6));
        const hideLabel = dur <= 2 && !g.idle;
        return `<div class="gantt-seg ${g.idle ? 'idle' : ''}" style="flex:${dur} 1 0;min-width:${minW}px;${bg}animation-delay:${Math.min(i * 55, 660)}ms" title="${esc(g.pid)} · ${g.start} to ${g.end}">
          <span>${g.idle ? 'idle' : esc(g.pid)}${hideLabel ? '' : `<small style="opacity:.72;font-weight:400"> · ${dur}</small>`}</span>
          <span class="seg-start">${g.start}</span>
          <span class="seg-end">${g.end}</span>
        </div>`;
      }).join('');

      const legend = data.processes.map((p) => `<span><i style="background:${colors[p.id]}"></i>${esc(p.id)} · burst ${p.burst}</span>`).join('') +
        `<span><i style="background:#d9d3c6"></i>Idle</span>`;

      const rows = data.processes.map((p) => `<tr>
        <td class="id-cell"><span style="display:inline-block;width:7px;height:7px;border-radius:2px;background:${colors[p.id]};margin-right:6px"></span>${esc(p.id)}</td>
        <td>${p.arrival}</td><td>${p.burst}</td><td>${p.priority}</td>
        <td>${p.start}</td><td>${p.completion}</td><td>${p.turnaround}</td><td>${p.waiting}</td><td>${p.response}</td>
      </tr>`).join('');

      const label = `${data.algorithm}${data.mode === 'rr' ? ` · time quantum = ${data.quantum}` : ''}`;
      $('#stage-p2').innerHTML = `
        <div class="metric-grid">
          ${metric('Average turnaround', data.avg_turnaround.toFixed(2), 'Completion − arrival', 'accent')}
          ${metric('Average waiting', data.avg_waiting.toFixed(2), 'Turnaround − burst')}
          ${metric('Average response', data.avg_response.toFixed(2), 'First start − arrival')}
          ${metric('Schedule length', data.total_time, 'Time until the last process ends')}
        </div>
        <div>
          <div class="table-title"><h3>Gantt chart</h3><span>${esc(label)}</span></div>
          <div class="gantt-wrap">
            <div class="gantt">${ganttSegs}</div>
            <div class="gantt-legend">${legend}</div>
          </div>
        </div>
        <div>
          <div class="table-title"><h3>Process metrics</h3><span>All times in CPU time units</span></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Process</th><th>Arrival</th><th>Burst</th><th>Priority</th><th>Start</th><th>Completion</th><th>Turnaround</th><th>Waiting</th><th>Response</th></tr></thead>
              <tbody>${rows}</tbody>
            </table>
          </div>
        </div>`;
    });
  }

  /* ============================================================
     03 — Producer–consumer
     ============================================================ */

  function runP3() {
    const payload = {
      capacity: Number($('#p3-capacity').value),
      items: Number($('#p3-items').value),
      producerDelay: Number($('#p3-pdelay').value),
      consumerDelay: Number($('#p3-cdelay').value),
    };
    runExperiment('p3', payload, (data) => {
      const cap = data.capacity;
      const actorP = (state, task) => `
        <div class="actor producer" id="p3-actor-p">
          <span class="actor-icon"><svg viewBox="0 0 20 20" width="15" height="15" aria-hidden="true"><path d="M10 3v9M6 8l4 4 4-4M4 16h12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg></span>
          <div><h4>Producer</h4><span class="actor-state" id="p3-p-state">${esc(state)}</span></div>
          <p class="actor-task" id="p3-p-task">${esc(task)}</p>
        </div>`;
      $('#stage-p3').innerHTML = `
        <div class="sem-row">
          <div class="sem-card" id="p3-sem-empty"><div class="sem-card-top"><span class="sem-name">EMPTY</span><span class="sem-state">free slots</span></div><div class="sem-value" id="p3-v-empty">${cap}</div><div class="sem-foot">Producer waits when 0</div></div>
          <div class="sem-card" id="p3-sem-full"><div class="sem-card-top"><span class="sem-name">FULL</span><span class="sem-state">ready items</span></div><div class="sem-value" id="p3-v-full">0</div><div class="sem-foot">Consumer waits when 0</div></div>
          <div class="sem-card" id="p3-sem-mutex"><div class="sem-card-top"><span class="sem-name">MUTEX</span><span class="sem-state" id="p3-mutex-state">unlocked</span></div><div class="sem-value" id="p3-v-mutex">1</div><div class="sem-foot">One thread inside the buffer</div></div>
        </div>
        <div class="pc-flow">
          ${actorP('Ready', 'Waiting to start')}
          <div class="buffer-box">
            <div class="buffer-head"><b>Bounded buffer · capacity ${cap}</b><span id="p3-count">0 of ${cap} occupied</span></div>
            <div class="buffer-slots" id="p3-buffer"></div>
          </div>
          <div class="actor consumer" id="p3-actor-c">
            <span class="actor-icon"><svg viewBox="0 0 20 20" width="15" height="15" aria-hidden="true"><path d="M10 17V8M6 12l4-4 4 4M4 4h12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg></span>
            <div><h4>Consumer</h4><span class="actor-state" id="p3-c-state">Ready</span></div>
            <p class="actor-task" id="p3-c-task">Waiting to start</p>
          </div>
        </div>
        <div class="narration neutral" id="p3-narr"></div>
        <div id="player-p3"></div>
        <div>
          <p class="section-label">Event trace · recorded in the real thread order</p>
          <div class="event-log" id="p3-log"></div>
        </div>`;

      const render = (step) => {
        const ev = step > 0 ? data.events[step - 1] : null;
        const prevEv = step > 1 ? data.events[step - 2] : null;
        const empty = ev ? ev.empty : cap;
        const full = ev ? ev.full : 0;
        const mutex = ev ? ev.mutex : 1;
        const buf = ev ? ev.buffer : new Array(cap).fill(0);
        const count = ev ? ev.count : 0;

        // Semaphore cards
        $('#p3-v-empty').textContent = empty;
        $('#p3-v-full').textContent = full;
        $('#p3-v-mutex').textContent = mutex;
        $('#p3-mutex-state').textContent = mutex === 1 ? 'unlocked' : 'locked';
        const prevEmpty = prevEv ? prevEv.empty : cap;
        const prevFull = prevEv ? prevEv.full : 0;
        const prevMutex = prevEv ? prevEv.mutex : 1;
        $('#p3-sem-empty').className = `sem-card${empty === 0 ? ' zero' : ''}${empty !== prevEmpty ? ' changed' : ''}`;
        $('#p3-sem-full').className = `sem-card${full === 0 ? ' zero' : ''}${full !== prevFull ? ' changed' : ''}`;
        $('#p3-sem-mutex').className = `sem-card${mutex !== prevMutex ? ' changed' : ''}`;

        // Buffer slots
        const slots = [];
        for (let i = 0; i < cap; i++) {
          const filled = buf[i] > 0;
          const isTarget = ev && ev.slot === i && (ev.type === 'produce' || ev.type === 'consume');
          const cls = filled ? 'filled' : 'filled empty-dot';
          let pulse = '';
          if (isTarget && ev.type === 'produce') pulse = ' just';
          if (isTarget && ev.type === 'consume') pulse = ' consume-pulse';
          slots.push(`<div class="buf-slot ${cls}${pulse}" title="Slot ${i}${filled ? ` holds item ${buf[i]}` : ' is free'}">
            ${filled ? `<span class="slot-item">${buf[i]}</span>` : ''}
            <span class="slot-idx">slot ${i}</span>
          </div>`);
        }
        $('#p3-buffer').innerHTML = slots.join('');
        $('#p3-count').textContent = `${count} of ${cap} occupied`;

        // Actors
        const pCard = $('#p3-actor-p');
        const cCard = $('#p3-actor-c');
        pCard.className = 'actor producer';
        cCard.className = 'actor consumer';
        let pState = 'Ready', pTask = 'Waiting to start';
        let cState = 'Ready', cTask = 'Waiting to start';
        if (ev) {
          const producedSoFar = data.events.slice(0, step).filter((e) => e.type === 'produce').length;
          const nextItem = Math.min(data.items, producedSoFar + 1);
          pTask = `Next item: ${nextItem}`;
          cTask = 'Waiting for a full slot';
          if (ev.type === 'wait' && ev.actor === 'Producer') { pCard.classList.add('blocked'); pState = 'Blocked on EMPTY'; pTask = `Buffer is full (${cap}/${cap})`; }
          else if (ev.type === 'produce') { pCard.classList.add('active'); pState = 'Producing'; pTask = `Placed item ${ev.item} in slot ${ev.slot}`; }
          if (ev.actor === 'Consumer') { cCard.classList.add(ev.type === 'wait' ? 'blocked' : 'active'); }
          else if (data.events.slice(0, step).some((e) => e.actor === 'Consumer' && e.type === 'consume')) { cState = 'Idle'; }
          if (ev.type === 'wait' && ev.actor === 'Consumer') { cCard.classList.add('blocked'); cState = 'Blocked on FULL'; cTask = 'Buffer is empty (0 items)'; }
          else if (ev.type === 'consume') { cCard.classList.add('active'); cState = 'Consuming'; cTask = `Removed item ${ev.item} from slot ${ev.slot}`; }
          else if (ev.type === 'produce') {
            // latest consumer action before this step
            for (let k = step - 2; k >= 0; k--) {
              if (data.events[k].actor === 'Consumer' && data.events[k].type === 'consume') {
                cState = 'Idle'; cTask = `Last removed item ${data.events[k].item} from slot ${data.events[k].slot}`; break;
              }
              if (data.events[k].type === 'wait' && data.events[k].actor === 'Consumer') { cState = 'Waiting'; cTask = 'Waiting for the next item'; break; }
            }
          }
        }
        $('#p3-p-state').textContent = pState;
        $('#p3-p-task').textContent = pTask;
        $('#p3-c-state').textContent = cState;
        $('#p3-c-task').textContent = cTask;

        const narr = $('#p3-narr');
        if (!ev) {
          narr.className = 'narration neutral';
          narr.innerHTML = '<span class="narr-ico">i</span><span>Both threads are ready. EMPTY starts at the buffer capacity, FULL starts at 0 and MUTEX starts at 1. Press Play to replay the trace.</span>';
        } else {
          narr.className = `narration ${ev.type === 'wait' ? 'miss' : (ev.type === 'produce' ? 'hit' : 'neutral')}`;
          narr.innerHTML = `<span class="narr-ico">${ev.type === 'wait' ? '‖' : (ev.type === 'produce' ? '+' : '−')}</span><span><b>Event ${ev.seq} · ${esc(ev.actor)}:</b> ${esc(ev.message)}</span>`;
        }

        // Log
        const log = $('#p3-log');
        if (step === 0) {
          log.innerHTML = '<div class="log-row"><span class="log-seq">—</span><span class="log-kind">·</span><span class="log-msg">No events yet. The trace will appear here in recorded order.</span><span class="log-sems"></span></div>';
        } else {
          log.innerHTML = data.events.slice(0, step).map((e, i) => {
            const glyph = e.type === 'produce' ? '+' : (e.type === 'consume' ? '−' : '‖');
            return `<div class="log-row ${i === step - 1 ? 'latest' : ''}">
              <span class="log-seq">${String(e.seq).padStart(2, '0')}</span>
              <span class="log-kind ${e.type}">${glyph}</span>
              <span class="log-msg">${esc(e.message)}</span>
              <span class="log-sems">E ${e.empty} · F ${e.full}</span>
            </div>`;
          }).join('');
          log.scrollTop = log.scrollHeight;
        }
      };

      startPlayer('p3', data.events.length, render, 900);
    });
  }

  /* ============================================================
     04 — IPC with a FIFO
     ============================================================ */

  function runP4() {
    const messages = $('#p4-messages').value.split(/\r?\n/).map((s) => s.trim()).filter((s) => s.length > 0);
    runExperiment('p4', { messages }, (data) => {
      const n = data.messages_received.length;
      $('#stage-p4').innerHTML = `
        <div class="metric-grid">
          ${metric('Writer PID', data.writer_pid, 'Child process · open O_WRONLY')}
          ${metric('Reader PID', data.reader_pid, 'Parent process · open O_RDONLY')}
          ${metric('Transferred', `${data.bytes_read} B`, 'read() returned until EOF')}
          ${metric('Integrity', data.matched ? 'Matched' : 'Mismatch', data.matched ? 'Received bytes equal sent bytes' : 'Check the transcript', data.matched ? 'accent' : 'bad')}
        </div>
        <div class="ipc-stage">
          <div class="endpoint child" id="p4-writer">
            <div class="endpoint-head"><b>Writer</b><span class="endpoint-kind">child</span></div>
            <div class="endpoint-pid"><small>PID</small>${data.writer_pid}</div>
            <p id="p4-writer-state">Opens the FIFO with O_WRONLY and sends each line.</p>
          </div>
          <div class="pipe-box">
            <div class="pipe-label" title="${esc(data.fifo_path)}">${esc(data.fifo_path)}</div>
            <div class="pipe-track" id="p4-pipe"><span class="packet" id="p4-packet"></span></div>
            <div class="pipe-caption">mkfifo() · kernel pipe buffer · close() sends EOF</div>
          </div>
          <div class="endpoint" id="p4-reader">
            <div class="endpoint-head"><b>Reader</b><span class="endpoint-kind">parent</span></div>
            <div class="endpoint-pid"><small>PID</small>${data.reader_pid}</div>
            <p id="p4-reader-state">Opens the FIFO with O_RDONLY and reads until EOF.</p>
          </div>
        </div>
        <div class="narration neutral" id="p4-narr"></div>
        <div id="player-p4"></div>
        <div>
          <div class="table-title"><h3>Message transcript</h3><span>${n} message${n === 1 ? '' : 's'} · ${data.bytes_written} bytes written</span></div>
          <div class="ipc-transcript" id="p4-log"></div>
        </div>`;

      const pipe = $('#p4-pipe');
      const packet = $('#p4-packet');
      const writerEl = $('#p4-writer');
      const readerEl = $('#p4-reader');

      const render = (step, prev) => {
        const delivered = step;
        writerEl.className = `endpoint child${step > 0 && step < n ? ' active' : ''}`;
        readerEl.className = `endpoint${step > 0 ? ' active' : ''}`;
        $('#p4-writer-state').textContent = step === 0 ? 'Opens the FIFO with O_WRONLY and waits for the reader.' : (step < n ? `Sending message ${step + 1} of ${n} with write().` : 'All messages written. close() is called.');
        $('#p4-reader-state').textContent = step === 0 ? 'Opens the FIFO with O_RDONLY and waits for data.' : (step < n ? `read() collected ${step} message${step === 1 ? '' : 's'} so far.` : 'read() returned 0 (EOF). All data collected.');

        const rows = data.messages_sent.map((m, i) => {
          const isDone = i < delivered;
          const isCurrent = i === delivered - 1 && delivered > 0;
          return `<div class="ipc-msg${isDone ? ' delivered' : ''}${isCurrent ? ' current' : ''}">
            <span class="ipc-num">${String(i + 1).padStart(2, '0')}</span>
            <span class="ipc-text">${esc(m.text)}</span>
            <span class="ipc-status">${isDone ? 'read from pipe' : 'queued'}</span>
          </div>`;
        }).join('');
        $('#p4-log').innerHTML = rows;

        const narr = $('#p4-narr');
        if (step === 0) {
          narr.className = 'narration neutral';
          narr.innerHTML = '<span class="narr-ico">i</span><span>open() blocks on both ends until the reader and writer are connected to the same FIFO. Press Play to replay the transfer.</span>';
        } else if (step < n) {
          narr.className = 'narration hit';
          narr.innerHTML = `<span class="narr-ico">→</span><span><b>Message ${step} of ${n}</b> crossed the named pipe and was read by the parent: “${esc(data.messages_received[step - 1] ? data.messages_received[step - 1].text : '')}”.</span>`;
        } else {
          narr.className = `narration ${data.matched ? 'hit' : 'miss'}`;
          narr.innerHTML = `<span class="narr-ico">${data.matched ? '✓' : '!'}</span><span><b>Transfer complete.</b> The writer closed its end, so read() returned 0 (end-of-file). The reader received ${n} message${n === 1 ? '' : 's'} (${data.bytes_read} bytes). ${data.matched ? 'Sent and received data match.' : 'The received data does not match the sent data.'}</span>`;
        }

        // Packet travel, only when moving forward one step during playback.
        clearTimeout(STATE.p4Timer);
        const forward = prev !== null && step === prev + 1;
        if (!forward) {
          packet.classList.remove('visible', 'at-end');
          pipe.classList.remove('flowing');
          return;
        }
        const text = data.messages_received[step - 1] ? data.messages_received[step - 1].text : '';
        packet.textContent = `#${step} ${text}`;
        packet.classList.remove('visible', 'at-end');
        pipe.classList.add('flowing');
        // Force a reflow so the packet starts from the left on every delivery.
        void packet.offsetWidth;
        requestAnimationFrame(() => {
          packet.classList.add('visible');
          requestAnimationFrame(() => packet.classList.add('at-end'));
        });
        STATE.p4Timer = setTimeout(() => {
          pipe.classList.remove('flowing');
          packet.classList.remove('visible', 'at-end');
        }, 720);
      };

      startPlayer('p4', n, render, 1050);
    });
  }

  /* ============================================================
     05 — Banker’s algorithm
     ============================================================ */

  const P5_DEFAULT = {
    alloc: [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]],
    max: [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]],
    avail: [3, 3, 2],
  };

  function buildMatrix(container, rows, headers, rowLabels, cls = '') {
    container.innerHTML = `<table class="matrix ${cls}">
      <thead><tr><th></th>${headers.map((h) => `<th>${esc(h)}</th>`).join('')}</tr></thead>
      <tbody>${rows.map((row, i) => `<tr><td class="row-label">${esc(rowLabels[i])}</td>${row.map((v, j) => `<td><input class="cell-input" type="number" min="0" max="99" value="${v}" aria-label="${esc(rowLabels[i])} ${esc(headers[j] || '')}"></td>`).join('')}</tr>`).join('')}</tbody>
    </table>`;
  }

  function initP5() {
    buildMatrix($('#p5-alloc'), P5_DEFAULT.alloc, ['R1', 'R2', 'R3'], P5_DEFAULT.alloc.map((_, i) => `P${i + 1}`));
    buildMatrix($('#p5-max'), P5_DEFAULT.max, ['R1', 'R2', 'R3'], P5_DEFAULT.max.map((_, i) => `P${i + 1}`));
    buildMatrix($('#p5-avail'), [P5_DEFAULT.avail], ['R1', 'R2', 'R3'], ['Free']);
  }

  function readMatrix(container) {
    return $$('.cell-input', container).map((inp) => Number(inp.value));
  }

  function runP5() {
    const allocFlat = readMatrix($('#p5-alloc'));
    const maxFlat = readMatrix($('#p5-max'));
    const n = P5_DEFAULT.alloc.length;
    const m = P5_DEFAULT.alloc[0].length;
    const allocation = [];
    const max = [];
    for (let i = 0; i < n; i++) {
      allocation.push(allocFlat.slice(i * m, i * m + m));
      max.push(maxFlat.slice(i * m, i * m + m));
    }
    const available = readMatrix($('#p5-avail'));
    runExperiment('p5', { allocation, max, available }, (data) => {
      const steps = data.steps;
      const seq = data.sequence;
      const totalSteps = steps.length;

      $('#stage-p5').innerHTML = `
        <div class="verdict ${data.safe ? '' : 'unsafe'}">
          <span class="verdict-mark">${data.safe ? '✓' : '!'}</span>
          <div>
            <h3>${data.safe ? 'Safe state' : 'Unsafe state'}</h3>
            <p>${data.safe
              ? `All ${data.processes} processes can finish. One safe order is ${seq.map((i) => `P${i + 1}`).join(' → ')}.`
              : `No safe sequence exists. ${data.unfinished.length ? `${data.unfinished.join(', ')} cannot finish with the available resources and the resources released by the processes that can finish.` : 'The state is not safe.'}`}</p>
          </div>
        </div>
        <div>
          <p class="section-label">${data.safe ? 'Safe sequence' : 'Processes that could finish before the check stopped'}</p>
          <div id="p5-seq"></div>
        </div>
        <div class="banker-grid">
          <div>
            <p class="section-label">Need matrix = Maximum − Allocation</p>
            <div class="table-wrap"><table class="data-table need-table" id="p5-need"></table></div>
          </div>
          <div>
            <p class="section-label">Safety check step by step</p>
            <div id="p5-work"></div>
          </div>
        </div>
        <div id="player-p5"></div>`;

      const render = (step) => {
        // Sequence strip
        const seqHost = $('#p5-seq');
        if (seq.length === 0) {
          seqHost.innerHTML = `<div class="unsafe-seq"><span class="seq-pill missing">Stuck</span><span style="font-size:10.5px;color:var(--muted)">No process can satisfy its Need with Work = [${data.available.join(', ')}].</span></div>`;
        } else {
          const pills = seq.map((procIdx, k) => {
            const cls = k < step ? (k === step - 1 ? 'current' : 'on') : '';
            return `<span class="seq-pill ${cls}">P${procIdx + 1}</span>${k < seq.length - 1 ? '<span class="seq-arrow">→</span>' : ''}`;
          }).join('');
          const remaining = (!data.safe && step >= totalSteps) ? `<span class="seq-arrow">·</span><span class="seq-pill missing">${data.unfinished.join(', ')} stuck</span>` : '';
          seqHost.innerHTML = `<div class="sequence-row">${pills}${remaining}</div>`;
        }

        // Need table
        const activeIdx = step > 0 ? steps[step - 1].process : -1;
        const doneSet = new Set(seq.slice(0, Math.max(0, step - 1)));
        const rowsHtml = data.need.map((row, i) => {
          const rowCls = i === activeIdx ? 'active-row' : (doneSet.has(i) ? 'done-row' : '');
          return `<tr class="${rowCls}"><td class="id-cell">P${i + 1}</td>${row.map((v) => `<td>${v}</td>`).join('')}</tr>`;
        }).join('');
        $('#p5-need').innerHTML = `
          <thead><tr><th>Process</th>${data.need[0].map((_, j) => `<th>R${j + 1}</th>`).join('')}</tr></thead>
          <tbody>${rowsHtml}</tbody>`;

        // Work card
        const workHost = $('#p5-work');
        const vec = (label, arr, cls = '') => `<span class="vector ${cls}"><small>${esc(label)}</small>${arr.map((v) => `<i>${v}</i>`).join('')}</span>`;
        if (step === 0) {
          workHost.innerHTML = `<div class="work-card">
            <div class="work-card-top"><span class="work-proc">W</span><div><b>Work = Available</b><small>Before any process finishes</small></div></div>
            <div class="vector-eq">${vec('Work', data.available, 'accent-v')}</div>
            <p class="work-explain">Find a process whose Need vector is less than or equal to Work in every resource. That process can finish, return its allocation, and the check moves on.</p>
          </div>`;
        } else {
          const s = steps[step - 1];
          workHost.innerHTML = `<div class="work-card">
            <div class="work-card-top"><span class="work-proc">${esc(s.id)}</span><div><b>${esc(s.id)} can finish</b><small>Step ${s.step} of ${totalSteps} · Need ≤ Work</small></div></div>
            <div class="vector-eq">
              ${vec('Need', s.need, 'warn-v')}<span class="eq-op">≤</span>${vec('Work', s.work_before, 'accent-v')}
            </div>
            <div class="vector-eq">
              ${vec('Work', s.work_before)}<span class="eq-op">+</span>${vec('Alloc', s.allocated)}<span class="eq-op">=</span>${vec('New work', s.work_after, 'accent-v')}
            </div>
            <p class="work-explain">Every entry of ${esc(s.id)}’s Need is at most the current Work. ${esc(s.id)} runs to completion, releases its allocation, and the operating system adds that allocation to Work.</p>
          </div>`;
        }
      };

      startPlayer('p5', totalSteps, render, 1050);
    });
  }

  /* ============================================================
     06 — Memory placement
     ============================================================ */

  function runP6() {
    const payload = {
      algorithm: $('#p6-algorithm').value,
      blocks: parseNumberList($('#p6-blocks').value),
      processes: parseNumberList($('#p6-processes').value),
    };
    runExperiment('p6', payload, (data) => {
      const np = data.processes.length;
      const unalloc = data.unallocated.length;
      $('#stage-p6').innerHTML = `
        <div class="metric-grid">
          ${metric('Strategy', data.algorithm, 'Placement rule used', 'accent')}
          ${metric('Memory used', `${data.used_memory} KB`, `of ${data.total_memory} KB total`)}
          ${metric('Unused memory', `${data.free_memory} KB`, `Internal fragmentation: ${data.internal_fragmentation} KB`)}
          ${metric(unalloc ? 'Not allocated' : 'Processes placed', unalloc ? `${unalloc} waiting` : `${data.allocated_count} of ${np}`, unalloc ? data.unallocated.join(', ') : 'Every process found a block', unalloc ? 'bad' : '')}
        </div>
        <div>
          <p class="section-label">Allocation sequence</p>
          <div class="process-lane" id="p6-lane"></div>
        </div>
        <div>
          <p class="section-label">Memory map</p>
          <div class="mem-blocks" id="p6-mem"></div>
        </div>
        <div id="player-p6"></div>
        <div>
          <div class="table-title"><h3>Allocation table</h3><span>Block sizes in KB</span></div>
          <div class="table-wrap">
            <table class="data-table" id="p6-table"></table>
          </div>
        </div>`;

      const render = (step) => {
        const revealed = data.processes.slice(0, step);
        const currentIdx = step > 0 ? step - 1 : -1;

        // Process chips
        $('#p6-lane').innerHTML = data.processes.map((p, i) => {
          let cls = 'proc-chip';
          if (i > currentIdx) cls += ' pending';
          else if (i === currentIdx) cls += ' current';
          if (i <= currentIdx && !p.allocated) cls += ' failed';
          if (i < currentIdx && p.allocated) cls += ' done';
          const color = i === currentIdx ? '' : `style="background:${PALETTE[i % PALETTE.length]}"`;
          return `<span class="${cls}" title="${p.allocated ? `${p.id} placed in block ${p.block + 1}` : `${p.id} could not be placed`}"><i ${color}></i><b>${esc(p.id)}</b> ${p.size} KB${i <= currentIdx ? (p.allocated ? ` → B${p.block + 1}` : ' → wait') : ''}</span>`;
        }).join('');

        // Memory blocks
        $('#p6-mem').innerHTML = data.blocks.map((b, bi) => {
          const placed = revealed.filter((p) => p.allocated && p.block === bi);
          const used = placed.reduce((sum, p) => sum + p.size, 0);
          const rem = b.size - used;
          const parts = placed.map((p) => {
            const idx = data.processes.indexOf(p);
            const pct = (p.size / b.size) * 100;
            return `<span class="mem-part" style="width:${pct}%;background:${PALETTE[idx % PALETTE.length]}">${pct >= 13 ? esc(p.id) : ''}</span>`;
          }).join('');
          const freePart = rem > 0 ? `<span class="mem-free-label" style="width:${(rem / b.size) * 100}%">${(rem / b.size) * 100 >= 15 ? `${rem} KB free` : ''}</span>` : '';
          const isCurrent = currentIdx >= 0 && data.processes[currentIdx].allocated && data.processes[currentIdx].block === bi;
          return `<div class="mem-block${isCurrent ? ' current-step' : ''}">
            <div class="mem-block-head"><b>Block ${b.id}</b><span>${b.size} KB total · ${rem} KB free</span></div>
            <div class="mem-bar">${parts}${freePart}</div>
            <div class="mem-block-meta"><span>${placed.length ? placed.map((p) => `${p.id}: ${p.size} KB`).join(' · ') : 'No process placed'}</span><span>${used} KB used</span></div>
          </div>`;
        }).join('');

        // Table
        const rows = data.processes.map((p, i) => {
          const cls = i > currentIdx ? 'dimmed' : (i === currentIdx ? 'current' : '');
          return `<tr class="${cls}">
            <td class="id-cell">${esc(p.id)}</td>
            <td>${p.size}</td>
            <td>${p.allocated ? `Block ${p.block + 1}` : '—'}</td>
            <td>${p.allocated ? `${p.remaining_in_block} KB` : '—'}</td>
            <td style="color:${p.allocated ? 'inherit' : 'var(--red)'}">${p.allocated ? 'Allocated' : 'Not allocated'}</td>
          </tr>`;
        }).join('');
        $('#p6-table').innerHTML = `
          <thead><tr><th>Process</th><th>Size (KB)</th><th>Block</th><th>Space left in block</th><th>Status</th></tr></thead>
          <tbody>${rows}</tbody>`;
      };

      startPlayer('p6', np, render, 760);
    });
  }

  /* ============================================================
     07 — Page replacement
     ============================================================ */

  function runP7() {
    const payload = {
      algorithm: $('#p7-algorithm').value,
      frames: Number($('#p7-frames').value),
      references: parseNumberList($('#p7-references').value),
    };
    runExperiment('p7', payload, (data) => {
      const steps = data.steps;
      const n = steps.length;
      const f = data.frame_count;
      const hitsPct = Math.round(data.hit_ratio * 1000) / 10;
      const faultsPct = Math.round(data.fault_rate * 1000) / 10;
      $('#stage-p7').innerHTML = `
        <div class="metric-grid">
          ${metric('Page faults', data.faults, `of ${n} references`, 'warn')}
          ${metric('Hits', data.hits, `of ${n} references`, 'accent')}
          ${metric('Hit ratio', `${hitsPct}%`, `${data.hits} ÷ ${n}`)}
          ${metric('Fault rate', `${faultsPct}%`, `${data.faults} ÷ ${n}`)}
        </div>
        <div>
          <div class="table-title"><h3>Reference string</h3><span>${data.algorithm} · ${f} frame${f === 1 ? '' : 's'}</span></div>
          <div class="ref-strip" id="p7-refs">
            ${data.references.map((p, i) => `<div class="ref-cell future" data-i="${i}"><span class="ref-val">${p}</span><small>#${i + 1}</small></div>`).join('')}
          </div>
        </div>
        <div>
          <p class="section-label">Page frames in memory</p>
          <div class="frames-grid" id="p7-frame-grid">
            ${Array.from({ length: f }, (_, i) => `<div class="frame-col" data-f="${i}"><div class="frame-head"><span>Frame ${i}</span><span data-role="mark"></span></div><div class="frame-page empty">—</div></div>`).join('')}
          </div>
        </div>
        <div class="narration neutral" id="p7-narr"></div>
        <div id="player-p7"></div>
        <div class="p7-bottom">
          <div>
            <p class="section-label">Trace</p>
            <div class="log-mini" id="p7-log"></div>
          </div>
          <div class="work-card">
            <div class="work-card-top"><span class="work-proc">${data.algorithm}</span><div><b>Victim selection</b><small>How a page is evicted</small></div></div>
            <p class="work-explain">${data.mode === 'fifo'
              ? 'FIFO keeps a moving hand. The page that has been in memory the longest is evicted first, even if it was used again recently.'
              : 'LRU looks at the last use of every page. The page whose last use is furthest in the past is evicted first.'}</p>
            <div class="vector-eq"><span class="vector"><small>Run</small><i>${esc(data.algorithm)}</i><i>·</i><i>${f} frame${f === 1 ? '' : 's'}</i><i>·</i><i>${n} refs</i></span></div>
          </div>
        </div>`;

      const refCells = $$('.ref-cell', $('#p7-refs'));
      const frameCols = $$('.frame-col', $('#p7-frame-grid'));

      const render = (step) => {
        const last = step > 0 ? steps[step - 1] : null;
        const frames = last ? last.frames : new Array(f).fill(null);

        refCells.forEach((cell, i) => {
          let cls = 'ref-cell';
          if (i >= step) cls += ' future';
          else cls += steps[i].hit ? ' hit' : ' miss';
          if (i === step - 1) cls += ' current';
          cell.className = cls;
        });

        frameCols.forEach((col, i) => {
          const val = frames[i];
          let cls = 'frame-col';
          let mark = '';
          if (last && last.slot === i) {
            if (last.evicted !== null) { cls += ' evicted'; mark = 'replaced'; }
            else if (!last.hit) { cls += ' updated'; mark = 'loaded'; }
            else { cls += ' updated'; mark = 'hit'; }
          }
          col.className = cls;
          $('.frame-head [data-role="mark"]', col).textContent = mark;
          const pageEl = $('.frame-page', col);
          pageEl.className = `frame-page${val === null ? ' empty' : ''}`;
          pageEl.textContent = val === null ? '—' : val;
        });

        const narr = $('#p7-narr');
        if (!last) {
          narr.className = 'narration neutral';
          narr.innerHTML = `<span class="narr-ico">i</span><span>All ${f} frames are empty. Press Play to replay how ${data.algorithm} handles each page reference.</span>`;
        } else {
          narr.className = `narration ${last.hit ? 'hit' : 'miss'}`;
          narr.innerHTML = `<span class="narr-ico">${last.hit ? '✓' : '↓'}</span><span><b>Reference ${last.index}: page ${last.page}.</b> ${esc(last.note)} Faults so far: ${last.faults} · Hits so far: ${last.hits}.</span>`;
        }

        const log = $('#p7-log');
        if (!last) {
          log.innerHTML = '<div class="log-mini-row"><b>—</b><span>·</span><span>No references processed yet.</span></div>';
        } else {
          log.innerHTML = steps.slice(0, step).map((s, i) => `<div class="log-mini-row${i === step - 1 ? ' latest' : ''}">
            <b>${String(s.index).padStart(2, '0')}</b>
            <span class="tag ${s.hit ? 'hit' : 'miss'}">${s.hit ? 'hit' : 'miss'}</span>
            <span>page ${s.page}${s.hit ? ' already loaded' : (s.evicted !== null ? ` · evicts page ${s.evicted}` : ' · free frame')}</span>
          </div>`).join('');
          log.scrollTop = log.scrollHeight;
        }
      };

      startPlayer('p7', n, render, 860);
    });
  }

  /* ============================================================
     08 — Directory structures
     ============================================================ */

  function setP8Mode(mode) {
    STATE.p8mode = mode;
    $$('#p8-mode button').forEach((b) => b.classList.toggle('active', b.dataset.mode === mode));
    $('#p8-files-field').hidden = mode !== 'single';
    $('#p8-dirs-field').hidden = mode !== 'two';
    const q = $('#p8-query');
    if (mode === 'single') {
      q.value = 'lab1.c';
      q.placeholder = 'lab1.c';
    } else {
      q.value = 'CSE/notes.txt';
      q.placeholder = 'CSE/notes.txt';
    }
  }

  function runP8() {
    const mode = STATE.p8mode;
    let payload;
    if (mode === 'single') {
      const files = $('#p8-files').value.split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
      payload = { mode, files, query: $('#p8-query').value.trim() };
    } else {
      const lines = $('#p8-dirs').value.split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
      const directories = [];
      for (const line of lines) {
        const at = line.indexOf(':');
        if (at === -1) { showError('p8', 'Write each directory as "Name: file, file". For example, "CSE: notes.txt, lab1.c".'); setStatus('p8', 'error', 'Check input'); return; }
        const name = line.slice(0, at).trim();
        const files = line.slice(at + 1).split(',').map((s) => s.trim()).filter(Boolean);
        directories.push({ name, files });
      }
      payload = { mode, directories, query: $('#p8-query').value.trim() };
    }
    runExperiment('p8', payload, (data) => {
      const dirsHtml = data.directories.map((dir, di) => `
        <div class="dir-card" data-dir="${di}">
          <div class="dir-card-head">${ICONS.folder}<b>${esc(dir.name)}</b><span>${dir.files.length} file${dir.files.length === 1 ? '' : 's'}</span></div>
          <div class="dir-files">
            ${dir.files.length ? dir.files.map((file, fi) => `<div class="dir-file" data-dir="${di}" data-file="${fi}">${ICONS.file}<span>${esc(file)}</span></div>`).join('') : '<div class="dir-empty">empty directory</div>'}
          </div>
        </div>`).join('');

      const rootTitle = data.mode === 'single' ? 'Root directory' : 'Root directory /';
      const rootSub = data.mode === 'single' ? `Single-level · ${data.total_files} files in one list` : `Two-level · ${data.directories.length} director${data.directories.length === 1 ? 'y' : 'ies'}`;

      $('#stage-p8').innerHTML = `
        <div class="dir-layout">
          <div>
            <p class="section-label">Directory tree</p>
            <div class="dir-root">
              <div class="dir-root-head">${ICONS.folder}<b>${rootTitle}</b><span>${rootSub}</span></div>
              <div class="dir-branches${data.mode === 'single' ? ' single' : ''}">${dirsHtml}</div>
            </div>
          </div>
          <div class="lookup-panel">
            <p class="section-label">Lookup result</p>
            <div class="lookup-result" id="p8-result"><small>Waiting</small><b>Press Play to replay the lookup.</b></div>
            <p class="section-label" style="margin-top:2px">Lookup steps</p>
            <div class="lookup-steps" id="p8-steps"></div>
          </div>
        </div>
        <div id="player-p8"></div>`;

      const resultEl = $('#p8-result');
      const stepsEl = $('#p8-steps');
      const dirCards = $$('.dir-card', $('#stage-p8'));
      const fileEls = $$('.dir-file', $('#stage-p8'));
      const steps = data.lookup_steps;

      const render = (step) => {
        const shown = steps.slice(0, step);
        stepsEl.innerHTML = shown.map((s, i) => `<div class="lookup-step${i === step - 1 ? ' latest' : ''}"><span class="step-no">${String(i + 1).padStart(2, '0')}</span><span>${esc(s)}</span></div>`).join('');
        stepsEl.scrollTop = stepsEl.scrollHeight;

        const foundStep = steps.findIndex((s) => /Match found|found in/i.test(s));
        const foundRevealed = data.found && foundStep !== -1 && step >= foundStep + 1;
        const dirFoundStep = steps.findIndex((s) => /found\. Open it/i.test(s));
        const dirRevealed = data.matched_dir !== -1 && ((dirFoundStep !== -1 && step >= dirFoundStep + 1) || foundRevealed);

        dirCards.forEach((card) => {
          const di = Number(card.dataset.dir);
          card.classList.toggle('active', dirRevealed && di === data.matched_dir && !foundRevealed);
        });
        fileEls.forEach((el) => {
          const di = Number(el.dataset.dir);
          const fi = Number(el.dataset.file);
          el.classList.toggle('found', foundRevealed && di === data.matched_dir && fi === data.matched_file);
        });

        const finished = step >= steps.length;
        if (foundRevealed) {
          resultEl.className = 'lookup-result found';
          resultEl.innerHTML = `<small>Path resolved</small><b>${esc(data.path)}</b>`;
        } else if (finished && !data.found) {
          resultEl.className = 'lookup-result missing';
          resultEl.innerHTML = `<small>Not found</small><b>${esc(data.query)}</b>`;
        } else {
          resultEl.className = 'lookup-result';
          resultEl.innerHTML = `<small>${step === 0 ? 'Waiting' : 'Searching'}</small><b>${step === 0 ? 'Press Play to replay the lookup.' : `Looking for “${esc(data.query)}”…`}</b>`;
        }
      };

      startPlayer('p8', steps.length, render, 620);
    });
  }

  /* ============================================================
     09 — Linked allocation
     ============================================================ */

  let p9rows = [
    { name: 'report.txt', length: 3 },
    { name: 'notes.md', length: 2 },
    { name: 'data.bin', length: 4 },
  ];

  function renderP9Rows() {
    const host = $('#p9-files');
    host.innerHTML = p9rows.map((f, i) => `
      <div class="file-row" data-i="${i}">
        <input class="input" data-field="name" type="text" value="${esc(f.name)}" placeholder="file name" aria-label="File ${i + 1} name">
        <input class="input file-length" data-field="length" type="number" min="1" max="24" value="${f.length}" aria-label="File ${i + 1} block count">
        <button type="button" class="icon-btn" data-remove="${i}" title="Remove file" aria-label="Remove file ${i + 1}" ${p9rows.length <= 1 ? 'disabled' : ''}>×</button>
      </div>`).join('');
    $$('input', host).forEach((inp) => {
      inp.addEventListener('input', () => {
        const row = inp.closest('.file-row');
        const idx = Number(row.dataset.i);
        p9rows[idx][inp.dataset.field] = inp.dataset.field === 'length' ? Number(inp.value) : inp.value;
      });
    });
    $$('[data-remove]', host).forEach((btn) => {
      btn.addEventListener('click', () => {
        if (p9rows.length <= 1) return;
        p9rows.splice(Number(btn.dataset.remove), 1);
        renderP9Rows();
      });
    });
    $('#p9-add').disabled = p9rows.length >= 6;
    $('#p9-add').style.opacity = p9rows.length >= 6 ? '0.45' : '1';
  }

  function drawP9Arrows() {
    const data = STATE.resultP9;
    const wrap = $('.disk-wrap');
    const svg = $('#p9-arrows');
    if (!data || !wrap || !svg) return;
    const rect = wrap.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    svg.setAttribute('viewBox', `0 0 ${rect.width} ${rect.height}`);
    const cells = {};
    $$('.disk-cell', $('#p9-grid')).forEach((c) => { cells[Number(c.dataset.index)] = c; });
    let html = `<defs><marker id="p9-arrowhead" viewBox="0 0 8 8" refX="6.5" refY="4" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse"><path d="M0 1 L7 4 L0 7 z" fill="#17232c"/></marker></defs>`;
    const step = STATE.p9step;
    let count = 0;
    data.blocks.forEach((b) => {
      if (b.status !== 'used' || b.next === null || b.file_index >= step) return;
      const from = cells[b.index];
      const to = cells[b.next];
      if (!from || !to) return;
      const a = from.getBoundingClientRect();
      const c = to.getBoundingClientRect();
      const x1 = a.left - rect.left + a.width / 2;
      const y1 = a.top - rect.top + a.height / 2;
      const x2 = c.left - rect.left + c.width / 2;
      const y2 = c.top - rect.top + c.height / 2;
      const dx = x2 - x1;
      const dy = y2 - y1;
      const dist = Math.hypot(dx, dy) || 1;
      const ux = dx / dist, uy = dy / dist;
      // Stop each end at the cell border so labels stay readable.
      const edge = (w, h) => Math.min((w / 2) / Math.max(Math.abs(ux), 0.0001), (h / 2) / Math.max(Math.abs(uy), 0.0001));
      const t1 = edge(a.width, a.height) + 2;
      const t2 = edge(c.width, c.height) + 4;
      const sx = x1 + ux * t1, sy = y1 + uy * t1;
      const ex = x2 - ux * t2, ey = y2 - uy * t2;
      const bend = (count % 2 === 0 ? -1 : 1) * Math.min(28, 10 + dist * 0.1);
      const mx = (sx + ex) / 2 + (-uy) * bend;
      const my = (sy + ey) / 2 + (ux) * bend;
      html += `<path d="M ${sx.toFixed(1)} ${sy.toFixed(1)} Q ${mx.toFixed(1)} ${my.toFixed(1)} ${ex.toFixed(1)} ${ey.toFixed(1)}" fill="none" stroke="#17232c" stroke-width="1.25" stroke-dasharray="4 3" opacity="0.58" marker-end="url(#p9-arrowhead)"/>`;
      count++;
    });
    svg.innerHTML = html;
  }

  function runP9() {
    const payload = {
      blocks: Number($('#p9-blocks').value),
      files: p9rows.map((f) => ({ name: String(f.name).trim(), length: Number(f.length) })),
    };
    runExperiment('p9', payload, (data) => {
      STATE.resultP9 = data;
      STATE.p9step = 0;
      const nf = data.files.length;
      const colorFor = (idx) => PALETTE[idx % PALETTE.length];
      $('#stage-p9').innerHTML = `
        <div class="metric-grid">
          ${metric('Used blocks', data.used_blocks, `of ${data.total_blocks} blocks`, 'accent')}
          ${metric('Free blocks', data.free_blocks, 'Available for new files')}
          ${metric('Files stored', `${data.files.filter((f) => f.allocated).length} of ${nf}`, nf === 1 ? 'One directory entry' : 'Each entry stores a start block')}
          ${metric('Not allocated', data.unallocated.length, data.unallocated.length ? data.unallocated.join(', ') : 'Enough space for every file', data.unallocated.length ? 'bad' : '')}
        </div>
        <div class="disk-wrap">
          <p class="section-label">Disk blocks · arrows follow each next pointer</p>
          <div class="disk-grid" id="p9-grid">
            ${data.blocks.map((b) => `<div class="disk-cell free" data-index="${b.index}"></div>`).join('')}
          </div>
          <svg class="disk-arrows" id="p9-arrows" aria-hidden="true"></svg>
        </div>
        <div class="disk-cells-legend" id="p9-legend"></div>
        <div id="player-p9"></div>
        <div>
          <div class="table-title"><h3>Directory entries and block chains</h3><span>NULL marks the end of a chain</span></div>
          <div class="table-wrap"><table class="data-table" id="p9-table"></table></div>
        </div>`;

      const render = (step) => {
        STATE.p9step = step;
        // Disk cells
        data.blocks.forEach((b) => {
          const cell = $(`.disk-cell[data-index="${b.index}"]`);
          if (!cell) return;
          const active = b.status === 'used' && b.file_index < step;
          if (!active) {
            cell.className = 'disk-cell free';
            cell.innerHTML = '';
            cell.removeAttribute('style');
            return;
          }
          cell.className = 'disk-cell used';
          cell.style.setProperty('--cell-color', colorFor(b.file_index));
          cell.innerHTML = `<span class="cell-idx">B${b.index}</span><span class="cell-name" title="${esc(b.file)}">${esc(b.file)}</span><span class="cell-next">${b.next === null ? 'next → NULL' : `next → B${b.next}`}</span>`;
        });

        // Legend
        $('#p9-legend').innerHTML = data.files.map((f, i) => `<span class="legend-item" style="--cell-color:${colorFor(i)}"><i></i>${esc(f.name)}</span>`).join('') +
          `<span class="legend-item"><i style="background:repeating-linear-gradient(135deg,#f3efe6,#f3efe6 3px,#d9d3c6 3px,#d9d3c6 4px)"></i>Free</span>`;

        // Table
        const rows = data.files.map((f, i) => {
          const cls = i >= step ? 'dimmed' : (i === step - 1 ? 'current' : '');
          let chain = '—';
          if (i < step && f.allocated) chain = `${f.blocks.join(' → ')} → NULL`;
          return `<tr class="${cls}">
            <td class="id-cell"><span style="display:inline-block;width:7px;height:7px;border-radius:2px;background:${colorFor(i)};margin-right:6px"></span>${esc(f.name)}</td>
            <td>${f.length}</td>
            <td>${i < step && f.allocated ? `B${f.start}` : '—'}</td>
            <td class="left">${i < step ? chain : '—'}</td>
            <td style="color:${i < step && !f.allocated ? 'var(--red)' : 'inherit'}">${i < step ? (f.allocated ? 'Allocated' : 'Not allocated') : 'Pending'}</td>
          </tr>`;
        }).join('');
        $('#p9-table').innerHTML = `<thead><tr><th>File</th><th>Length</th><th>Start</th><th style="text-align:left">Linked chain</th><th>Status</th></tr></thead><tbody>${rows}</tbody>`;
        requestAnimationFrame(drawP9Arrows);
      };

      startPlayer('p9', nf, render, 800);
    });
  }

  /* ============================================================
     10 — SCAN disk scheduling
     ============================================================ */

  function runP10() {
    const payload = {
      maxCylinder: Number($('#p10-max').value),
      head: Number($('#p10-head').value),
      direction: $('#p10-direction').value,
      requests: parseNumberList($('#p10-requests').value),
    };
    runExperiment('p10', payload, (data) => {
      const steps = data.steps;
      const totalSteps = steps.length;
      const max = data.max_cylinder;
      const pct = (cyl) => `${(cyl / max) * 100}%`;
      const ticks = data.requests.map((r, i) => `<div class="req-tick${i % 2 ? ' alt' : ''}" data-req="${r}" style="left:${pct(r)}"><span>${r}</span></div>`).join('');

      const dirLabel = data.direction === 'up' ? 'Up · toward higher cylinders' : 'Down · toward cylinder 0';
      $('#stage-p10').innerHTML = `
        <div class="metric-grid">
          ${metric('Total head movement', `${data.total_seek} cyl`, 'Sum of every jump', 'accent')}
          ${metric('Requests served', data.service_order.length, `of ${data.requests.length} unique request${data.requests.length === 1 ? '' : 's'}`)}
          ${metric('Initial head', data.head, `Disk 0–${max}`, '')}
          ${metric('Direction', data.direction === 'up' ? 'Up' : 'Down', dirLabel)}
        </div>
        <div class="disk-board">
          <div class="track" id="p10-track">
            <div class="track-line"></div>
            ${ticks}
            <div class="head-marker" id="p10-marker" style="left:${pct(data.head)}"><span class="head-label" id="p10-head-label">${data.head}</span></div>
          </div>
          <div class="track-axis"><span>0</span><span>Cylinder</span><span>${max}</span></div>
          <svg class="seek-plot" id="p10-plot" viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true"></svg>
        </div>
        <div class="narration neutral" id="p10-narr"></div>
        <div id="player-p10"></div>
        <div class="p10-summary">
          <div>
            <p class="section-label">Service order</p>
            <div class="order-list" id="p10-order"></div>
          </div>
          <div>
            <p class="section-label">Head movement</p>
            <div class="jump-list" id="p10-jumps"></div>
          </div>
        </div>`;

      const tickEls = $$('.req-tick', $('#p10-track'));
      const marker = $('#p10-marker');
      const headLabel = $('#p10-head-label');
      const plot = $('#p10-plot');

      const render = (step) => {
        const done = steps.slice(0, step);
        const pos = step === 0 ? data.head : done[done.length - 1].to;
        marker.style.left = pct(pos);
        headLabel.textContent = pos;

        // Which service-order entries are complete? Include a request at the
        // initial head when it is the first entry; C serves it before moving.
        const servedCyls = new Set(done.filter((s) => s.served_request).map((s) => s.to));
        if (step >= 1 && data.service_order.length && data.service_order[0] === data.head) servedCyls.add(data.head);
        tickEls.forEach((tick) => tick.classList.toggle('served', servedCyls.has(Number(tick.dataset.req))));

        // Order chips
        const orderHost = $('#p10-order');
        if (data.service_order.length === 0) {
          orderHost.innerHTML = '<span style="font-size:10.5px;color:var(--muted)">No requests to serve.</span>';
        } else {
          orderHost.innerHTML = data.service_order.map((cyl, i) => `${i > 0 ? '<span class="order-arrow">→</span>' : ''}<span class="order-chip${servedCyls.has(cyl) ? ' on' : ''}">${cyl}</span>`).join('');
        }

        // Zig-zag seek plot
        const xs = (cyl) => 12 + (cyl / max) * 976;
        const ys = [26, 76];
        let pts = [[data.head, ys[0]]];
        done.forEach((s, i) => { pts.push([s.to, ys[(i + 1) % 2]]); });
        const linePoints = pts.map(([x, y]) => `${xs(x).toFixed(1)},${y}`).join(' ');
        const dots = pts.map(([x, y], i) => `<circle class="plot-dot${i === pts.length - 1 ? ' end' : ''}" cx="${xs(x).toFixed(1)}" cy="${y}" r="${i === pts.length - 1 ? 4.2 : 3.4}"/>`).join('');
        plot.innerHTML = `<line class="plot-guide" x1="12" y1="51" x2="988" y2="51"/><polyline class="plot-line" points="${linePoints}"/>${dots}`;

        // Narration
        const narr = $('#p10-narr');
        if (step === 0) {
          narr.className = 'narration neutral';
          narr.innerHTML = `<span class="narr-ico">i</span><span>The head starts at cylinder ${data.head} and moves ${data.direction}. Requests on the path are served on the way. Press Play to replay the movement.</span>`;
        } else {
          const s = done[done.length - 1];
          if (s.served_request) {
            narr.className = 'narration hit';
            narr.innerHTML = `<span class="narr-ico">✓</span><span><b>Step ${s.step}:</b> head moves from cylinder ${s.from} to ${s.to} (${s.distance} cylinders) and serves the request at ${s.to}.</span>`;
          } else {
            narr.className = 'narration miss';
            const edge = s.to === 0 ? 'cylinder 0' : `cylinder ${max}`;
            const turn = (data.direction === 'up' && s.to === max) || (data.direction === 'down' && s.to === 0);
            narr.innerHTML = `<span class="narr-ico">↺</span><span><b>Step ${s.step}:</b> head moves from cylinder ${s.from} to ${edge} (${s.distance} cylinders). ${turn ? 'It has reached the end of the disk and now reverses direction.' : 'This is the last request on this side of the disk.'}</span>`;
          }
        }

        // Movement list
        const jumps = $('#p10-jumps');
        if (!done.length) {
          jumps.innerHTML = '<div class="jump-row"><b>—</b><span>No head movement yet.</span><span></span></div>';
        } else {
          jumps.innerHTML = done.map((s, i) => `<div class="jump-row${i === done.length - 1 ? ' latest' : ''}">
            <b>${String(s.step).padStart(2, '0')}</b>
            <span>${s.from} → ${s.to}</span>
            <span>${s.distance} cyl${s.served_request ? ' <span class="served-mark">· served</span>' : ' · turn'}</span>
          </div>`).join('');
          jumps.scrollTop = jumps.scrollHeight;
        }
      };

      startPlayer('p10', totalSteps, render, 900);
    });
  }

  /* ---------- Run helper ---------- */

  function showError(mod, message) {
    const el = document.getElementById(`error-${mod}`);
    if (el) el.textContent = message;
  }

  async function runExperiment(mod, payload, onResult) {
    const btn = document.getElementById(`run-${mod}`);
    const errEl = document.getElementById(`error-${mod}`);
    if (errEl) errEl.textContent = '';
    stopPlayer(mod);
    if (btn) {
      if (!btn.dataset.label) btn.dataset.label = btn.innerHTML;
      btn.disabled = true;
      btn.innerHTML = 'Running C program…';
    }
    setStatus(mod, 'running', 'Running');
    try {
      const data = await callApi(mod, payload);
      onResult(data);
      setStatus(mod, 'done', 'Complete');
    } catch (err) {
      if (errEl) errEl.textContent = err.message;
      setStatus(mod, 'error', 'Error');
    } finally {
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = btn.dataset.label || 'Run experiment <span class="btn-arrow">→</span>';
      }
    }
  }

  /* ---------- Empty states ---------- */

  function resetEmptyStates() {
    const empties = {
      p1: ['Ready to create a process', 'Choose Run experiment to launch the parent, child and echo program on this machine.'],
      p2: ['Waiting for a schedule', 'Set the process table and choose Run experiment. The Gantt chart and metrics will appear here.'],
      p3: ['Waiting for both threads', 'Choose Run experiment. The real producer and consumer threads will record a semaphore trace for this screen.'],
      p4: ['No transfer yet', 'Choose Run experiment to create a FIFO and move the messages from the writer process to the reader process.'],
      p5: ['Waiting for the resource state', 'Edit the allocation, maximum and available values, then choose Run experiment to test whether the state is safe.'],
      p6: ['Memory is untouched', 'Choose a placement strategy and Run experiment to place each process and see the final memory map.'],
      p7: ['Frames are empty', 'Choose a policy and Run experiment to trace each page reference through memory.'],
      p8: ['No directory loaded', 'Choose a structure, enter files and a search value, then choose Run experiment to walk through the lookup.'],
      p9: ['Disk is empty', 'Set the disk size and file lengths, then choose Run experiment to allocate the linked block chains.'],
      p10: ['Head is parked', 'Enter the disk geometry and request queue, then choose Run experiment to watch the head sweep across the disk.'],
    };
    Object.entries(empties).forEach(([mod, [title, text]]) => {
      const host = document.getElementById(`stage-${mod}`);
      if (host) host.innerHTML = emptyState(title, text);
    });
  }

  /* ---------- Event wiring ---------- */

  function wireEvents() {
    $$('.nav-item').forEach((btn) => btn.addEventListener('click', () => activateModule(btn.dataset.mod)));
    $('#menu-btn').addEventListener('click', openSidebar);
    $('#scrim').addEventListener('click', closeSidebar);
    window.addEventListener('hashchange', () => {
      const mod = location.hash.replace('#', '');
      if (mod && mod !== STATE.module) activateModule(mod, false);
    });

    // P2 controls
    $('#p2-algorithm').addEventListener('change', (e) => {
      $('#p2-quantum-field').hidden = e.target.value !== 'rr';
    });
    $('#p2-add').addEventListener('click', () => {
      if (p2rows.length >= 8) return;
      const last = p2rows[p2rows.length - 1] || { arrival: 0, burst: 4, priority: 3 };
      p2rows.push({ arrival: Math.min(99, Number(last.arrival) + 1 || 0), burst: 4, priority: 3 });
      renderP2Rows();
    });

    // P8 segmented control
    $$('#p8-mode button').forEach((btn) => btn.addEventListener('click', () => setP8Mode(btn.dataset.mode)));

    // P9 file rows
    $('#p9-add').addEventListener('click', () => {
      if (p9rows.length >= 6) return;
      p9rows.push({ name: `file${p9rows.length + 1}.dat`, length: 2 });
      renderP9Rows();
    });

    // Run buttons
    $('#run-p1').addEventListener('click', runP1);
    $('#run-p2').addEventListener('click', runP2);
    $('#run-p3').addEventListener('click', runP3);
    $('#run-p4').addEventListener('click', runP4);
    $('#run-p5').addEventListener('click', runP5);
    $('#run-p6').addEventListener('click', runP6);
    $('#run-p7').addEventListener('click', runP7);
    $('#run-p8').addEventListener('click', runP8);
    $('#run-p9').addEventListener('click', runP9);
    $('#run-p10').addEventListener('click', runP10);

    // Enter key in a few single-line forms triggers the matching run.
    const enterMap = [['p6-blocks', 'run-p6'], ['p6-processes', 'run-p6'], ['p8-query', 'run-p8']];
    enterMap.forEach(([inputId, btnId]) => {
      const inp = document.getElementById(inputId);
      if (inp) inp.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); document.getElementById(btnId).click(); } });
    });

    window.addEventListener('resize', () => {
      if (STATE.module === 'p9' && STATE.resultP9) drawP9Arrows();
    });
  }

  async function checkHealth() {
    const box = $('#engine-state');
    const label = $('#engine-label');
    try {
      const res = await fetch('/api/health', { cache: 'no-store' });
      if (!res.ok) throw new Error('bad status');
      box.classList.add('online');
      box.classList.remove('offline');
      label.textContent = 'C engine online';
    } catch (e) {
      box.classList.add('offline');
      box.classList.remove('online');
      label.textContent = 'Server offline';
    }
  }

  function init() {
    resetEmptyStates();
    renderP2Rows();
    initP5();
    renderP9Rows();
    setP8Mode('two');
    wireEvents();
    const initial = location.hash.replace('#', '');
    activateModule(document.getElementById(initial) ? initial : 'p3', false);
    checkHealth();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
