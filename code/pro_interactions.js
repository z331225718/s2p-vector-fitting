(function () {
  'use strict';

  const W = 1400;
  const H = 380;
  const labs = [];
  const $ = (id) => document.getElementById(id);
  const clamp = (v, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const ease = (t) => t * t * (3 - 2 * t);
  const clock = () => performance.now();
  let frameId = 0;
  let generation = 0;
  let paused = false;
  let pausedAt = 0;
  let booted = false;

  function text(el, value) {
    if (el && el.textContent !== value) el.textContent = value;
  }

  function prepareCanvas(canvas, label) {
    canvas.width = W;
    canvas.height = H;
    canvas.style.width = '100%';
    canvas.style.height = 'auto';
    canvas.style.maxHeight = '100%';
    canvas.style.aspectRatio = W + ' / ' + H;
    canvas.style.display = 'block';
    canvas.setAttribute('role', 'img');
    canvas.setAttribute('aria-label', label);
    return canvas.getContext('2d');
  }

  function bindButton(el, handler) {
    if (!el) return;
    el.addEventListener('pointerdown', (event) => event.stopPropagation());
    el.addEventListener('keydown', (event) => {
      if (event.key === ' ' || event.key === 'Enter' || event.key.indexOf('Arrow') === 0) event.stopPropagation();
    });
    el.addEventListener('click', (event) => {
      event.stopPropagation();
      event.preventDefault();
      handler(event);
    });
  }

  function markButtons(selector, key, index) {
    document.querySelectorAll(selector).forEach((button) => {
      const active = Number(button.dataset[key]) === index;
      button.classList.toggle('active', active);
      button.setAttribute('aria-pressed', String(active));
    });
  }

  function requestFrame() {
    if (frameId || paused || document.hidden) return;
    const token = generation;
    frameId = requestAnimationFrame((now) => {
      if (token !== generation) return;
      frameId = 0;
      frame(now);
    });
  }

  function cancelFrame() {
    generation += 1;
    if (frameId) cancelAnimationFrame(frameId);
    frameId = 0;
  }

  function frame(now) {
    if (paused || document.hidden) return;
    let active = false;
    labs.forEach((lab) => { active = lab.tick(now) || active; });
    if (active) requestFrame();
  }

  function pauseClock() {
    if (paused) return;
    paused = true;
    pausedAt = clock();
    cancelFrame();
  }

  function resumeClock() {
    if (!paused) return;
    const delta = Math.max(0, clock() - pausedAt);
    paused = false;
    labs.forEach((lab) => lab.shift && lab.shift(delta));
    requestFrame();
  }

  function panel(ctx, x, y, w, h, title) {
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(x, y, w, h);
    ctx.strokeStyle = '#cbd5e1';
    ctx.lineWidth = 1.2;
    ctx.strokeRect(x, y, w, h);
    ctx.font = '700 18px "Microsoft YaHei", "PingFang SC", sans-serif';
    ctx.fillStyle = '#0f172a';
    ctx.fillText(title, x, 32);
  }

  function line(ctx, x1, y1, x2, y2, color, width, dash) {
    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = width || 1;
    if (dash) ctx.setLineDash(dash);
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
    ctx.restore();
  }

  function path(ctx, points, color, width, dash) {
    if (!points.length) return;
    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
    if (dash) ctx.setLineDash(dash);
    ctx.beginPath();
    points.forEach((p, i) => {
      if (i) ctx.lineTo(p[0], p[1]);
      else ctx.moveTo(p[0], p[1]);
    });
    ctx.stroke();
    ctx.restore();
  }

  function initSPlane() {
    const canvas = $('sp-canvas');
    if (!canvas) return null;
    const ctx = prepareCanvas(canvas, '可拖动极点与对应时域脉冲响应');
    if (!ctx) return null;
    canvas.style.touchAction = 'none';
    canvas.style.cursor = 'grab';
    canvas.tabIndex = 0;
    const badge = $('sp-badge');
    const readout = $('sp-readout');
    const play = $('sp-play');
    const presets = [
      { a: -1.6, b: 0, label: '负实极点 · 指数衰减' },
      { a: -0.45, b: 5.5, label: '轻阻尼共轭对 · 阻尼振荡' },
      { a: -1.8, b: 4, label: '较强阻尼共轭对 · 快速衰减' },
      { a: 0.55, b: 4.8, label: '右半平面共轭对 · 幅值增长' }
    ];
    const box = { x: 48, y: 52, w: 560, h: 264 };
    const wave = { x: 700, y: 52, w: 652, h: 264 };
    let state = { a: presets[0].a, b: presets[0].b };
    let transition = null;
    let index = 0;
    let label = presets[0].label;
    let playing = false;
    let nextAt = 0;
    let dragPointer = null;

    const sx = (a) => box.x + ((a + 2.8) / 4.3) * box.w;
    const sy = (b) => box.y + box.h / 2 - (b / 7.5) * (box.h / 2 - 12);

    function sample(now) {
      if (!transition) return { a: state.a, b: state.b };
      const q = ease(clamp((now - transition.start) / transition.duration));
      return {
        a: lerp(transition.from.a, transition.to.a, q),
        b: lerp(transition.from.b, transition.to.b, q)
      };
    }

    function cross(x, y, color) {
      line(ctx, x - 10, y - 10, x + 10, y + 10, color, 3.4);
      line(ctx, x + 10, y - 10, x - 10, y + 10, color, 3.4);
    }

    function draw(s) {
      ctx.clearRect(0, 0, W, H);
      const unstable = s.a > 0;
      const real = Math.abs(s.b) < 0.25;
      const color = unstable ? '#dc2626' : real ? '#2563eb' : '#059669';
      panel(ctx, box.x, box.y, box.w, box.h, 'a) s 平面 · 拖动 × 改变极点');
      const zeroX = sx(0);
      ctx.fillStyle = '#ecfdf5';
      ctx.fillRect(box.x + 1, box.y + 1, zeroX - box.x - 1, box.h - 2);
      ctx.fillStyle = '#fef2f2';
      ctx.fillRect(zeroX, box.y + 1, box.x + box.w - zeroX - 1, box.h - 2);
      for (let a = -2; a <= 1; a += 1) {
        const x = sx(a);
        line(ctx, x, box.y, x, box.y + box.h, a === 0 ? '#64748b' : '#dbe4ee', a === 0 ? 1.8 : 1, a === 0 ? null : [3, 5]);
        ctx.font = '14px Consolas, monospace';
        ctx.fillStyle = '#64748b';
        ctx.fillText(String(a), x - 5, box.y + box.h + 22);
      }
      for (let b = -6; b <= 6; b += 3) {
        const y = sy(b);
        line(ctx, box.x, y, box.x + box.w, y, b === 0 ? '#64748b' : '#dbe4ee', b === 0 ? 1.8 : 1, b === 0 ? null : [3, 5]);
      }
      line(ctx, zeroX, box.y, zeroX, box.y + box.h, '#475569', 2);
      ctx.font = '700 15px "Microsoft YaHei", sans-serif';
      ctx.fillStyle = '#047857';
      ctx.fillText('稳定区  Re(s) < 0', box.x + 18, box.y + 27);
      ctx.fillStyle = '#b91c1c';
      ctx.fillText('发散区  Re(s) > 0', zeroX + 16, box.y + 27);
      ctx.fillStyle = '#475569';
      ctx.fillText('Re(s) = α', box.x + box.w - 100, box.y + box.h - 14);
      ctx.fillText('Im(s) = β', zeroX + 10, box.y + 52);
      const x = sx(s.a);
      if (real) {
        cross(x, sy(0), color);
      } else {
        line(ctx, x, sy(s.b), x, sy(-s.b), color, 1.5, [5, 5]);
        cross(x, sy(s.b), color);
        cross(x, sy(-s.b), color);
      }
      if (dragPointer !== null) {
        ctx.strokeStyle = color;
        ctx.globalAlpha = 0.25;
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.arc(x, sy(s.b), 23, 0, Math.PI * 2);
        ctx.stroke();
        ctx.globalAlpha = 1;
      }
      ctx.font = '700 16px Consolas, monospace';
      ctx.fillStyle = color;
      ctx.fillText('α = ' + s.a.toFixed(2) + '   β = ±' + Math.abs(s.b).toFixed(2), box.x + 18, box.y + box.h - 18);

      panel(ctx, wave.x, wave.y, wave.w, wave.h, 'b) 时域脉冲响应 h(t) · 实线响应 / 虚线包络');
      const mid = wave.y + wave.h / 2;
      const T = 5;
      const peak = Math.max(1, Math.exp(Math.max(0, s.a) * T));
      const yScale = (wave.h / 2 - 24) / peak;
      for (let t = 0; t <= T; t += 1) {
        const px = wave.x + (t / T) * wave.w;
        line(ctx, px, wave.y, px, wave.y + wave.h, '#e2e8f0', 1, [3, 5]);
        ctx.font = '14px Consolas, monospace';
        ctx.fillStyle = '#64748b';
        ctx.fillText(String(t), px - 4, wave.y + wave.h + 22);
      }
      line(ctx, wave.x, mid, wave.x + wave.w, mid, '#94a3b8', 1.2);
      ctx.fillStyle = '#64748b';
      ctx.fillText('t [ns]', wave.x + wave.w - 52, wave.y + wave.h + 22);
      ctx.fillText('+' + peak.toFixed(1), wave.x + 7, wave.y + 22);
      ctx.fillText('−' + peak.toFixed(1), wave.x + 7, wave.y + wave.h - 10);
      ctx.save();
      ctx.beginPath();
      ctx.rect(wave.x, wave.y, wave.w, wave.h);
      ctx.clip();
      const upper = [];
      const lower = [];
      const response = [];
      for (let i = 0; i <= 360; i += 1) {
        const t = (i / 360) * T;
        const px = wave.x + (i / 360) * wave.w;
        const envelope = Math.exp(s.a * t);
        const h = real ? envelope : envelope * Math.cos(s.b * t);
        upper.push([px, mid - envelope * yScale]);
        lower.push([px, mid + envelope * yScale]);
        response.push([px, mid - h * yScale]);
      }
      path(ctx, upper, '#94a3b8', 1.3, [6, 5]);
      if (!real) path(ctx, lower, '#94a3b8', 1.3, [6, 5]);
      path(ctx, response, color, 3);
      ctx.restore();
      text(badge, (unstable ? '发散' : '稳定') + ' · ' + label);
      if (badge) badge.style.color = unstable ? '#b91c1c' : '#047857';
      const formula = real
        ? 'h(t) = exp(' + s.a.toFixed(2) + ' t)'
        : 'h(t) = exp(' + s.a.toFixed(2) + ' t) · cos(' + Math.abs(s.b).toFixed(2) + ' t)';
      text(readout, 's = ' + s.a.toFixed(2) + (real ? '' : ' ± j' + Math.abs(s.b).toFixed(2)) + '   |   ' + formula);
    }

    function stopPlay() {
      playing = false;
      nextAt = 0;
      text(play, '▶ 自动循环');
      if (play) play.setAttribute('aria-pressed', 'false');
    }

    function goTo(next, at) {
      const now = at === undefined ? clock() : at;
      const current = sample(now);
      index = (next + presets.length) % presets.length;
      const target = presets[index];
      state = current;
      label = target.label;
      transition = { start: now, duration: 720, from: current, to: { a: target.a, b: target.b } };
      nextAt = now + 2500;
      markButtons('[data-sp]', 'sp', index);
      requestFrame();
    }

    function setPlaying(value) {
      if (!value) {
        stopPlay();
        return;
      }
      playing = true;
      text(play, '⏸ 暂停循环');
      if (play) play.setAttribute('aria-pressed', 'true');
      goTo(index + 1);
    }

    function position(event) {
      const r = canvas.getBoundingClientRect();
      return {
        x: (event.clientX - r.left) * W / r.width,
        y: (event.clientY - r.top) * H / r.height
      };
    }

    function movePole(event) {
      const p = position(event);
      state = {
        a: clamp(-2.8 + ((p.x - box.x) / box.w) * 4.3, -2.8, 1.5),
        b: clamp(((box.y + box.h / 2 - p.y) / (box.h / 2 - 12)) * 7.5, -7.5, 7.5)
      };
      if (Math.abs(state.b) < 0.3) state.b = 0;
      index = -1;
      label = '自由拖动 · 虚轴决定稳定性';
      markButtons('[data-sp]', 'sp', -1);
      draw(state);
    }

    canvas.addEventListener('pointerdown', (event) => {
      event.stopPropagation();
      event.preventDefault();
      const p = position(event);
      if (p.x < box.x || p.x > box.x + box.w || p.y < box.y || p.y > box.y + box.h) return;
      stopPlay();
      transition = null;
      dragPointer = event.pointerId;
      canvas.style.cursor = 'grabbing';
      if (canvas.setPointerCapture) canvas.setPointerCapture(event.pointerId);
      movePole(event);
    }, { passive: false });
    canvas.addEventListener('pointermove', (event) => {
      event.stopPropagation();
      if (dragPointer !== event.pointerId) return;
      event.preventDefault();
      movePole(event);
    }, { passive: false });
    function endDrag(event, applyPosition) {
      event.stopPropagation();
      if (dragPointer !== event.pointerId) return;
      event.preventDefault();
      if (applyPosition) movePole(event);
      if (canvas.hasPointerCapture && canvas.hasPointerCapture(event.pointerId)) canvas.releasePointerCapture(event.pointerId);
      dragPointer = null;
      canvas.style.cursor = 'grab';
    }
    canvas.addEventListener('pointerup', (event) => endDrag(event, true), { passive: false });
    canvas.addEventListener('pointercancel', (event) => endDrag(event, false), { passive: false });
    canvas.addEventListener('lostpointercapture', (event) => {
      event.stopPropagation();
      if (dragPointer === event.pointerId) dragPointer = null;
      canvas.style.cursor = 'grab';
    });
    canvas.addEventListener('keydown', (event) => {
      const keys = ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'];
      if (!keys.includes(event.key)) return;
      event.stopPropagation();
      event.preventDefault();
      stopPlay();
      transition = null;
      const step = event.shiftKey ? 0.25 : 0.08;
      if (event.key === 'ArrowLeft') state.a = clamp(state.a - step, -2.8, 1.5);
      if (event.key === 'ArrowRight') state.a = clamp(state.a + step, -2.8, 1.5);
      if (event.key === 'ArrowUp') state.b = clamp(state.b + step * 4, -7.5, 7.5);
      if (event.key === 'ArrowDown') state.b = clamp(state.b - step * 4, -7.5, 7.5);
      index = -1;
      label = '方向键调节 · Shift 加速';
      markButtons('[data-sp]', 'sp', -1);
      draw(state);
    });
    document.querySelectorAll('[data-sp]').forEach((button) => {
      bindButton(button, () => { stopPlay(); goTo(Number(button.dataset.sp)); });
    });
    bindButton(play, () => setPlaying(!playing));
    markButtons('[data-sp]', 'sp', 0);
    draw(state);

    return {
      redraw: () => draw(sample(clock())),
      tick(now) {
        if (transition) {
          state = sample(now);
          if (now >= transition.start + transition.duration) transition = null;
          draw(state);
        }
        if (playing && now >= nextAt) goTo(index + 1, now);
        return Boolean(transition || playing);
      },
      shift(delta) {
        if (transition) transition.start += delta;
        if (playing) nextAt += delta;
      },
      stop() {
        stopPlay();
        state = sample(clock());
        transition = null;
        dragPointer = null;
        canvas.style.cursor = 'grab';
        draw(state);
      }
    };
  }

  function readVFModel() {
    const data = window.VF_DATA;
    if (!data || !Array.isArray(data.history) || !Array.isArray(data.f_ghz) || !Array.isArray(data.true_mag_db)) return null;
    const history = data.history.slice(0, 4).filter((h) => h && Array.isArray(h.poles_re) && Array.isArray(h.poles_im) && Array.isArray(h.mag_db));
    if (!history.length) return null;
    function poles(h) {
      const re = [];
      const fq = [];
      for (let i = 0; i < h.poles_re.length; i += 1) {
        if (h.poles_im[i] > 0) {
          re.push(h.poles_re[i]);
          fq.push(h.poles_im[i] / (2 * Math.PI));
        }
      }
      return { re, fq };
    }
    const trueRe = [];
    const trueF = [];
    (data.true_poles_re || []).forEach((re, i) => {
      if ((data.true_poles_im || [])[i] > 0) {
        trueRe.push(re);
        trueF.push(data.true_poles_im[i] / (2 * Math.PI));
      }
    });
    const allPoles = history.map(poles);
    const allRe = allPoles.flatMap((p) => p.re).concat(trueRe);
    const allF = allPoles.flatMap((p) => p.fq).concat(trueF);
    const allDb = history.flatMap((h) => h.mag_db).concat(data.true_mag_db).filter(Number.isFinite);
    const dbLo = Math.min.apply(null, allDb);
    const dbHi = Math.max.apply(null, allDb);
    return {
      data,
      history,
      poles,
      trueRe,
      trueF,
      reLo: Math.min(-0.1, Math.min.apply(null, allRe)) - 0.05,
      reHi: Math.max(0.02, Math.max.apply(null, allRe)) + 0.03,
      fHi: Math.max(1, Math.max.apply(null, allF)) * 1.12,
      dbLo: dbLo - 3,
      dbHi: dbHi + 3
    };
  }

  function initVF() {
    const canvas = $('vf-canvas');
    if (!canvas) return null;
    const ctx = prepareCanvas(canvas, '矢量拟合前四次迭代的极点迁移与频响变化');
    if (!ctx) return null;
    const badge = $('vf-badge');
    const progress = $('vf-progress');
    const play = $('vf-play');
    const previous = $('vf-prev');
    const next = $('vf-next');
    const colors = ['#d97706', '#2563eb', '#059669', '#0f766e'];
    const plane = { x: 48, y: 52, w: 500, h: 264 };
    const freq = { x: 650, y: 52, w: 702, h: 264 };
    let model = readVFModel();
    let index = 0;
    let state = null;
    let transition = null;
    let playing = false;
    let nextAt = 0;

    function initialState(m, i) {
      const h = m.history[i];
      const p = m.poles(h);
      return { re: p.re.slice(), fq: p.fq.slice(), db: h.mag_db.slice(), rms: Number(h.rel_rms) || 0, pos: i };
    }
    if (model) state = initialState(model, 0);

    function sample(now) {
      if (!transition) return state;
      const q = ease(clamp((now - transition.start) / transition.duration));
      const a = transition.from;
      const b = transition.to;
      return {
        re: b.re.map((v, i) => lerp(a.re[i], v, q)),
        fq: b.fq.map((v, i) => lerp(a.fq[i], v, q)),
        db: b.db.map((v, i) => lerp(a.db[i], v, q)),
        rms: lerp(a.rms, b.rms, q),
        pos: lerp(a.pos, b.pos, q)
      };
    }

    function updateProgress(pos) {
      if (!progress || !model) return;
      const fraction = model.history.length > 1 ? clamp(pos / (model.history.length - 1)) : 1;
      if (progress.tagName === 'PROGRESS') {
        progress.max = 1;
        progress.value = fraction;
      } else {
        text(progress, '迭代 ' + (index + 1) + ' / ' + model.history.length + ' · ' + Math.round(fraction * 100) + '%');
        progress.style.setProperty('--progress', (fraction * 100).toFixed(1) + '%');
      }
      progress.setAttribute('aria-label', '迭代进度 ' + Math.round(fraction * 100) + '%');
    }

    function draw(s) {
      ctx.clearRect(0, 0, W, H);
      if (!model || !s) {
        panel(ctx, 48, 52, W - 96, 264, '矢量拟合迭代');
        ctx.font = '700 22px "Microsoft YaHei", sans-serif';
        ctx.fillStyle = '#64748b';
        ctx.fillText('等待 VF_DATA 数据', 80, 190);
        text(badge, '等待迭代数据');
        return;
      }
      const h = model.history[index];
      const color = colors[index] || '#2563eb';
      const px = (re) => plane.x + ((re - model.reLo) / (model.reHi - model.reLo)) * plane.w;
      const py = (f) => plane.y + plane.h - (f / model.fHi) * plane.h;
      const fx = (f) => freq.x + ((f - model.data.f_ghz[0]) / (model.data.f_ghz[model.data.f_ghz.length - 1] - model.data.f_ghz[0])) * freq.w;
      const fy = (db) => freq.y + freq.h - ((db - model.dbLo) / (model.dbHi - model.dbLo)) * freq.h;
      panel(ctx, plane.x, plane.y, plane.w, plane.h, 'a) 极点迁移 · ＋ 真实值 / ● 当前迭代');
      for (let i = 0; i <= 5; i += 1) {
        const f = (model.fHi * i) / 5;
        const y = py(f);
        line(ctx, plane.x, y, plane.x + plane.w, y, '#e2e8f0', 1);
        ctx.font = '13px Consolas, monospace';
        ctx.fillStyle = '#64748b';
        ctx.fillText(f.toFixed(1), plane.x + 6, y - 5);
      }
      for (let i = 0; i <= 4; i += 1) {
        const re = lerp(model.reLo, model.reHi, i / 4);
        const x = px(re);
        line(ctx, x, plane.y, x, plane.y + plane.h, '#e2e8f0', 1);
        ctx.fillStyle = '#64748b';
        ctx.fillText(re.toFixed(1), x - 15, plane.y + plane.h + 21);
      }
      line(ctx, px(0), plane.y, px(0), plane.y + plane.h, '#dc2626', 1.5, [5, 5]);
      model.history.forEach((item, i) => {
        if (i >= index) return;
        const p0 = model.poles(item);
        const p1 = model.poles(model.history[i + 1]);
        p0.re.forEach((re, k) => line(ctx, px(re), py(p0.fq[k]), px(p1.re[k]), py(p1.fq[k]), '#cbd5e1', 1.4, [3, 4]));
      });
      model.trueRe.forEach((re, i) => {
        const x = px(re);
        const y = py(model.trueF[i]);
        line(ctx, x - 9, y, x + 9, y, '#0f172a', 2.6);
        line(ctx, x, y - 9, x, y + 9, '#0f172a', 2.6);
      });
      if (transition) {
        transition.from.re.forEach((re, i) => line(ctx, px(re), py(transition.from.fq[i]), px(s.re[i]), py(s.fq[i]), '#d97706', 1.8, [5, 4]));
      }
      s.re.forEach((re, i) => {
        const x = px(re);
        const y = py(s.fq[i]);
        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.arc(x, y, 8, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.font = '700 14px Consolas, monospace';
        ctx.fillText('p' + (i + 1), x + 12, y - 10);
      });
      ctx.font = '15px "Microsoft YaHei", sans-serif';
      ctx.fillStyle = '#475569';
      ctx.fillText('实部 α', plane.x + plane.w - 70, plane.y + plane.h - 14);
      ctx.fillText('虚部频率 [GHz]', plane.x + 12, plane.y + 24);

      panel(ctx, freq.x, freq.y, freq.w, freq.h, 'b) 幅度响应 |H(f)| · 黑线目标 / 彩线当前拟合');
      for (let i = 0; i <= 5; i += 1) {
        const x = freq.x + (i / 5) * freq.w;
        line(ctx, x, freq.y, x, freq.y + freq.h, '#e2e8f0', 1);
        ctx.font = '13px Consolas, monospace';
        ctx.fillStyle = '#64748b';
        ctx.fillText(lerp(model.data.f_ghz[0], model.data.f_ghz[model.data.f_ghz.length - 1], i / 5).toFixed(1), x - 12, freq.y + freq.h + 21);
      }
      for (let i = 0; i <= 4; i += 1) {
        const db = lerp(model.dbLo, model.dbHi, i / 4);
        const y = fy(db);
        line(ctx, freq.x, y, freq.x + freq.w, y, '#e2e8f0', 1);
        ctx.fillStyle = '#64748b';
        ctx.fillText(db.toFixed(0), freq.x + 6, y - 5);
      }
      ctx.save();
      ctx.beginPath();
      ctx.rect(freq.x, freq.y, freq.w, freq.h);
      ctx.clip();
      s.fq.forEach((f) => line(ctx, fx(f), freq.y, fx(f), freq.y + freq.h, color, 1.2, [5, 5]));
      path(ctx, model.data.f_ghz.map((f, i) => [fx(f), fy(model.data.true_mag_db[i])]), '#0f172a', 2.3);
      path(ctx, model.data.f_ghz.map((f, i) => [fx(f), fy(s.db[i])]), color, 2.8, [8, 4]);
      ctx.restore();
      ctx.font = '15px "Microsoft YaHei", sans-serif';
      ctx.fillStyle = '#475569';
      ctx.fillText('频率 [GHz]', freq.x + freq.w - 100, freq.y + freq.h - 14);
      ctx.fillText('dB', freq.x + 12, freq.y + 23);
      ctx.font = '14px "Microsoft YaHei", sans-serif';
      ctx.fillStyle = '#64748b';
      ctx.fillText('端点间平滑过渡 · 数据来自本地计算结果', freq.x, 366);
      const iter = h.iter === undefined ? index : h.iter;
      text(badge, 'Iter ' + iter + ' · 相对 RMS 误差 ' + (s.rms * 100).toFixed(3) + '%');
      if (badge) badge.style.color = s.rms < 0.02 ? '#047857' : '#475569';
      updateProgress(s.pos);
    }

    function updateButtons() {
      markButtons('[data-vf]', 'vf', index);
      if (previous) previous.disabled = index <= 0;
      if (next) next.disabled = !model || index >= model.history.length - 1;
    }

    function stopPlay() {
      playing = false;
      nextAt = 0;
      text(play, '▶ 播放迭代');
      if (play) play.setAttribute('aria-pressed', 'false');
    }

    function goTo(nextIndex, at) {
      if (!model) return;
      const now = at === undefined ? clock() : at;
      const current = sample(now) || initialState(model, index);
      index = clamp(Math.round(nextIndex), 0, model.history.length - 1);
      state = current;
      transition = { start: now, duration: 880, from: current, to: initialState(model, index) };
      nextAt = now + 2250;
      updateButtons();
      requestFrame();
    }

    function setPlaying(value) {
      if (!model) return;
      if (!value) {
        stopPlay();
        return;
      }
      playing = true;
      text(play, '⏸ 暂停播放');
      if (play) play.setAttribute('aria-pressed', 'true');
      goTo(index >= model.history.length - 1 ? 0 : index + 1);
    }

    document.querySelectorAll('[data-vf]').forEach((button) => {
      bindButton(button, () => { stopPlay(); goTo(Number(button.dataset.vf)); });
    });
    bindButton(previous, () => { stopPlay(); goTo(index - 1); });
    bindButton(next, () => { stopPlay(); goTo(index + 1); });
    bindButton(play, () => setPlaying(!playing));
    updateButtons();
    draw(state);

    return {
      redraw() {
        if (!model) {
          model = readVFModel();
          if (model) {
            state = initialState(model, 0);
            index = 0;
            updateButtons();
          }
        }
        draw(sample(clock()));
      },
      tick(now) {
        if (!model) return false;
        if (transition) {
          state = sample(now);
          if (now >= transition.start + transition.duration) transition = null;
          draw(state);
        }
        if (playing && now >= nextAt) goTo(index >= model.history.length - 1 ? 0 : index + 1, now);
        return Boolean(transition || playing);
      },
      shift(delta) {
        if (transition) transition.start += delta;
        if (playing) nextAt += delta;
      },
      stop() {
        stopPlay();
        if (model) state = sample(clock());
        transition = null;
        draw(state);
      }
    };
  }

  function initAssembly() {
    const canvas = $('asm-canvas');
    if (!canvas) return null;
    const ctx = prepareCanvas(canvas, '导纳公式各分项与并联支路的同步装配');
    if (!ctx) return null;
    const badge = $('asm-badge');
    const play = $('asm-play');
    const previous = $('asm-prev');
    const next = $('asm-next');
    const messages = [
      '起点 · 母线 A 与 B，导纳分项对应并联支路',
      '常数项 d · 接入电阻 R₀ = 1/d',
      '一次项 s·e · 接入电容 C₀ = e',
      '实极点分项 · 接入串联 RL 支路',
      '共轭极点分项 · 接入四元件 RLC 支路',
      '装配完成 · 所有支路直接并联'
    ];
    const yTop = 66;
    const yBottom = 286;
    let stage = 0;
    let reveal = [0, 0, 0, 0, 0];
    let transition = null;
    let playing = false;
    let nextAt = 0;

    function sample(now) {
      if (!transition) return reveal.slice();
      return transition.to.map((target, i) => {
        const q = ease(clamp((now - transition.start - i * 75) / transition.duration));
        return lerp(transition.from[i], target, q);
      });
    }

    function dot(x, y, color, open) {
      ctx.beginPath();
      ctx.arc(x, y, open ? 7 : 5, 0, Math.PI * 2);
      ctx.fillStyle = open ? '#ffffff' : color;
      ctx.fill();
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      ctx.stroke();
    }

    function resistor(x, y1, y2, color, labelText) {
      const mid = (y1 + y2) / 2;
      const h = Math.min(48, (y2 - y1) * 0.55);
      line(ctx, x, y1, x, mid - h / 2, color, 2.6);
      line(ctx, x, mid + h / 2, x, y2, color, 2.6);
      ctx.fillStyle = '#ffffff';
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.6;
      ctx.fillRect(x - 12, mid - h / 2, 24, h);
      ctx.strokeRect(x - 12, mid - h / 2, 24, h);
      if (labelText) {
        ctx.font = '700 17px Consolas, "Microsoft YaHei", monospace';
        ctx.fillStyle = color;
        ctx.fillText(labelText, x + 22, mid + 5);
      }
    }

    function capacitor(x, y1, y2, color, labelText) {
      const mid = (y1 + y2) / 2;
      line(ctx, x, y1, x, mid - 7, color, 2.6);
      line(ctx, x, mid + 7, x, y2, color, 2.6);
      line(ctx, x - 21, mid - 7, x + 21, mid - 7, color, 3.2);
      line(ctx, x - 21, mid + 7, x + 21, mid + 7, color, 3.2);
      if (labelText) {
        ctx.font = '700 17px Consolas, "Microsoft YaHei", monospace';
        ctx.fillStyle = color;
        ctx.fillText(labelText, x + 28, mid + 5);
      }
    }

    function inductor(x, y1, y2, color) {
      const n = 4;
      const r = Math.min(8, (y2 - y1) / (2 * n));
      const start = (y1 + y2) / 2 - n * r;
      line(ctx, x, y1, x, start, color, 2.4);
      line(ctx, x, start + 2 * n * r, x, y2, color, 2.4);
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.4;
      for (let i = 0; i < n; i += 1) {
        ctx.beginPath();
        ctx.arc(x, start + (2 * i + 1) * r, r, -Math.PI / 2, Math.PI / 2);
        ctx.stroke();
      }
    }

    function group(amount, color, drawGroup) {
      if (amount <= 0.001) return;
      const q = 1 - Math.pow(1 - amount, 3);
      ctx.save();
      ctx.globalAlpha = clamp(amount * 1.4);
      ctx.translate(0, -52 * (1 - q));
      ctx.shadowColor = color;
      ctx.shadowBlur = 22 * Math.sin(Math.PI * amount);
      drawGroup();
      ctx.restore();
    }

    function branchDots(x, color) {
      dot(x, yTop, color, false);
      dot(x, yBottom, color, false);
    }

    function branchLabel(x, labelText, color) {
      ctx.font = '700 16px Consolas, "Microsoft YaHei", monospace';
      ctx.fillStyle = color;
      ctx.fillText(labelText, x - 20, 326);
    }

    function updateFormula(values) {
      for (let i = 1; i <= 4; i += 1) {
        const el = $('asm-t' + i);
        if (!el) continue;
        const amount = values[i - 1];
        const now = stage === i || (amount > 0.02 && amount < 0.98);
        el.classList.toggle('on', amount > 0.02 || stage > i);
        el.classList.toggle('now', now);
        if (now) el.setAttribute('aria-current', 'step');
        else el.removeAttribute('aria-current');
      }
    }

    function draw(values) {
      ctx.clearRect(0, 0, W, H);
      updateFormula(values);
      text(badge, messages[stage]);
      if (badge) badge.style.color = stage === 5 ? '#047857' : '#475569';
      ctx.font = '700 18px "Microsoft YaHei", sans-serif';
      ctx.fillStyle = '#0f172a';
      ctx.fillText('Y(s) 的分项逐项映射为并联电路', 48, 32);
      line(ctx, 80, yTop, 1320, yTop, '#0f172a', 3);
      line(ctx, 80, yBottom, 1320, yBottom, '#0f172a', 3);
      dot(80, yTop, '#0f172a', true);
      dot(80, yBottom, '#0f172a', true);
      ctx.font = '700 21px Consolas, monospace';
      ctx.fillStyle = '#0f172a';
      ctx.fillText('A', 42, yTop + 7);
      ctx.fillText('B', 42, yBottom + 7);

      group(values[0], '#2563eb', () => {
        branchDots(220, '#2563eb');
        resistor(220, yTop, yBottom, '#2563eb', 'R₀ = 1/d');
      });
      group(values[1], '#059669', () => {
        branchDots(450, '#059669');
        capacitor(450, yTop, yBottom, '#059669', 'C₀ = e');
      });
      group(values[2], '#d97706', () => {
        [[680, 'RL₁'], [800, 'RLₘ']].forEach(([x, name]) => {
          branchDots(x, '#d97706');
          resistor(x, yTop, 166, '#d97706', '');
          inductor(x, 166, yBottom, '#d97706');
          branchLabel(x, name, '#d97706');
        });
        ctx.font = '700 25px sans-serif';
        ctx.fillStyle = '#d97706';
        ctx.fillText('···', 728, 186);
      });
      group(values[3], '#dc2626', () => {
        [[1030, 'RLC₁'], [1200, 'RLCₖ']].forEach(([x, name]) => {
          const color = '#dc2626';
          branchDots(x, color);
          resistor(x, yTop, 130, color, '');
          inductor(x, 130, 186, color);
          line(ctx, x - 35, 186, x + 35, 186, color, 2.4);
          line(ctx, x - 35, 238, x + 35, 238, color, 2.4);
          line(ctx, x, 238, x, yBottom, color, 2.4);
          resistor(x - 35, 186, 238, color, '');
          capacitor(x + 35, 186, 238, color, '');
          branchLabel(x, name, color);
        });
        ctx.font = '700 25px sans-serif';
        ctx.fillStyle = '#dc2626';
        ctx.fillText('···', 1102, 186);
      });
      if (values[4] > 0.001) {
        ctx.save();
        ctx.globalAlpha = values[4];
        ctx.fillStyle = '#ecfdf5';
        ctx.strokeStyle = '#059669';
        ctx.lineWidth = 1.5;
        ctx.fillRect(400, 344, 600, 28);
        ctx.strokeRect(400, 344, 600, 28);
        ctx.font = '700 16px "Microsoft YaHei", sans-serif';
        ctx.fillStyle = '#047857';
        ctx.fillText('各分项已汇合为同一个并联导纳网络', 530, 364);
        ctx.restore();
      }
    }

    function updateButtons() {
      markButtons('[data-asm]', 'asm', stage);
      if (previous) previous.disabled = stage <= 0;
      if (next) next.disabled = stage >= 5;
    }

    function stopPlay() {
      playing = false;
      nextAt = 0;
      text(play, '▶ 自动装配');
      if (play) play.setAttribute('aria-pressed', 'false');
    }

    function goTo(nextStage, at) {
      const now = at === undefined ? clock() : at;
      const current = sample(now);
      stage = clamp(Math.round(nextStage), 0, 5);
      reveal = current;
      transition = {
        start: now,
        duration: 640,
        from: current,
        to: [1, 2, 3, 4].map((n) => stage >= n ? 1 : 0).concat(stage === 5 ? 1 : 0)
      };
      nextAt = now + 1850;
      updateButtons();
      requestFrame();
    }

    function setPlaying(value) {
      if (!value) {
        stopPlay();
        return;
      }
      playing = true;
      text(play, '⏸ 暂停装配');
      if (play) play.setAttribute('aria-pressed', 'true');
      goTo(stage >= 5 ? 0 : stage + 1);
    }

    document.querySelectorAll('[data-asm]').forEach((button) => {
      bindButton(button, () => { stopPlay(); goTo(Number(button.dataset.asm)); });
    });
    bindButton(previous, () => { stopPlay(); goTo(stage - 1); });
    bindButton(next, () => { stopPlay(); goTo(stage + 1); });
    bindButton(play, () => setPlaying(!playing));
    updateButtons();
    draw(reveal);

    return {
      redraw: () => draw(sample(clock())),
      tick(now) {
        if (transition) {
          reveal = sample(now);
          if (now >= transition.start + transition.duration + 4 * 75) transition = null;
          draw(reveal);
        }
        if (playing && now >= nextAt) goTo(stage >= 5 ? 0 : stage + 1, now);
        return Boolean(transition || playing);
      },
      shift(delta) {
        if (transition) transition.start += delta;
        if (playing) nextAt += delta;
      },
      stop() {
        stopPlay();
        reveal = sample(clock());
        transition = null;
        draw(reveal);
      }
    };
  }

  function boot() {
    if (booted) return;
    booted = true;
    [initSPlane, initVF, initAssembly].forEach((init) => {
      const lab = init();
      if (lab) labs.push(lab);
    });
    requestFrame();
  }

  window.ProLabs = {
    redrawAll() {
      labs.forEach((lab) => lab.redraw());
      requestFrame();
    },
    stopAll() {
      labs.forEach((lab) => lab.stop());
      cancelFrame();
    }
  };

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) pauseClock();
    else resumeClock();
  });
  window.addEventListener('pagehide', pauseClock);
  window.addEventListener('pageshow', resumeClock);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot, { once: true });
  else boot();
}());
