/**
 * app.js — Bromo 观片台交互控制器 (v3)
 * 灯亮起（JS 时间线驱动 --lamp/--warm）→ 摆卷 → 看图选图 → 拖动旋转 → 环境声
 *
 * v3 变更：
 * - 工具栏四键紧凑一排，居中于台面下方（不再左右分组）
 * - 底片改为单列 3 条横排（3 条 × 6 格 = 18 格），上下均布
 * - 移除台面四角铭牌刻印文字
 *
 * v2 变更：
 * - 打开即灯灭状态，UI 常显；灯开关入口 = 工具栏左组 / L 键
 * - 台面固定 4:3（560 × 420 mm），底片 2 列 × 3 行分布
 * - 移除放大镜（按产品意见暂时下线）
 * - lampCurve 五阶段灯光时间线完全保留（灵魂时刻）
 */

(function () {
  'use strict';

  // ══════════════════════════════════════════════
  // DOM 引用
  // ══════════════════════════════════════════════
  const table   = document.getElementById('table');
  const stage   = document.getElementById('stage');
  /* v12: 状态栏已移除，注释掉相关引用 */
  /* const sbMode  = document.getElementById('sb-mode'); */
  /* const sbCount = document.getElementById('sb-count'); */
  /* const sbHover = document.getElementById('sb-hover'); */

  const btnLamp  = document.getElementById('btn-lamp');
  const btnReset = document.getElementById('btn-reset');
  const btnClear = document.getElementById('btn-clear');
  const btnSound = document.getElementById('btn-sound');
  const btnPrint = document.getElementById('btn-print');
  const printedPhoto = document.getElementById('printed-photo');

  // ══════════════════════════════════════════════
  // 常量
  // ══════════════════════════════════════════════
  const TOTAL_FRAMES   = 6;
  const FRAMES_PER     = 3;      // 每条 3 格
  const FIXED_SCALE    = 2.8;    // 固定最大档，禁用滚轮缩放
  const DRAG_THRESHOLD = 5;     // 点击 vs 拖拽判定阈值 px

  // 台面：固定 4:3 横向（mm）
  const TABLE_W = 560;
  const TABLE_H = 420;

  // 底片布局（mm，源坐标）：2 条 × 3 格
  // 注意：stage 固定 scale 2.8（origin 0 0），视觉 mm = 源 mm × 2.8
  const STRIP_LEN = 120;        // 3 格底片长度（源 mm）→ 视觉 336mm
  const STRIP_H   = 35;         // 135 片宽（源 mm）→ 视觉 98mm
  // 水平：视觉居中 → 源 x = (560 - 336) / 2 / 2.8 = 40
  const COL_X = [40];
  // 垂直：两条视觉边距 82mm、间隙 60mm → 源 y1 = 82/2.8 ≈ 29, y2 = 240/2.8 ≈ 86
  const ROW_Y = [29, 86];

  // ══════════════════════════════════════════════
  // 状态
  // ══════════════════════════════════════════════
  const state = {
    lampOn: false,          // 灯是否点亮（逻辑态）
    lampPhase: 'off',       // off | on | turning-off
    everLit: false,         // 是否曾点亮过（首次点亮触发摆卷落位动画）
    soundOn: true,
    selected: null,         // 当前选中的画面格编号（1~6），null 表示未选（单选）
    scale: FIXED_SCALE, panX: 0, panY: 0,
    // 拖拽
    drag: null,             // { strip, x0, y0, mmX, mmY, rot, center, ang0, moved }
    panning: false, lastX: 0, lastY: 0,
    suppressClick: false,
    altPressed: false,
    strips: [],
    // 灯光时间线
    lampT0: 0, lampRaf: null, lampLevel: 0, lampWarm: 1,
    offT0: 0, offRaf: null, offFrom: 0,
    photosLoaded: false,    // 底片是否已从相机传输到观片台
    // 视口（固定最大档，禁用缩放）
    k: 1,
  };

  // ══════════════════════════════════════════════
  // 环境声（WebAudio 合成，无音频文件）
  // ══════════════════════════════════════════════
  const Sound = {
    ctx: null, master: null, humGain: null,

    // 惰性初始化（必须在用户手势中调用）
    init() {
      if (this.ctx) return true;
      try {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) return false;
        this.ctx = new AC();

        // 主增益
        this.master = this.ctx.createGain();
        this.master.gain.value = state.soundOn ? 1 : 0;
        this.master.connect(this.ctx.destination);

        // 灯箱持续低鸣：100Hz + 200Hz 叠加，极低音量
        this.humGain = this.ctx.createGain();
        this.humGain.gain.value = 0;
        this.humGain.connect(this.master);

        const o1 = this.ctx.createOscillator();
        o1.type = 'sine'; o1.frequency.value = 100;
        const g1 = this.ctx.createGain(); g1.gain.value = 0.6;
        o1.connect(g1); g1.connect(this.humGain);
        o1.start();

        const o2 = this.ctx.createOscillator();
        o2.type = 'sine'; o2.frequency.value = 200;
        const g2 = this.ctx.createGain(); g2.gain.value = 0.22;
        o2.connect(g2); g2.connect(this.humGain);
        o2.start();

        return true;
      } catch (e) {
        return false;
      }
    },

    // 电源继电器「嗒」声：短噪声脉冲 + 低频顿感
    click() {
      if (!this.init() || !state.soundOn) return;
      const ctx = this.ctx, t = ctx.currentTime;

      // 噪声脉冲（继电器触点）
      const len = Math.floor(ctx.sampleRate * 0.028);
      const buf = ctx.createBuffer(1, len, ctx.sampleRate);
      const data = buf.getChannelData(0);
      for (let i = 0; i < len; i++) {
        data[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 3);
      }
      const noise = ctx.createBufferSource();
      noise.buffer = buf;
      const nGain = ctx.createGain();
      nGain.gain.setValueAtTime(0.16, t);
      nGain.gain.exponentialRampToValueAtTime(0.001, t + 0.06);
      noise.connect(nGain); nGain.connect(this.master);
      noise.start(t);

      // 低频「顿」感
      const osc = ctx.createOscillator();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(170, t);
      osc.frequency.exponentialRampToValueAtTime(70, t + 0.07);
      const oGain = ctx.createGain();
      oGain.gain.setValueAtTime(0.10, t);
      oGain.gain.exponentialRampToValueAtTime(0.001, t + 0.09);
      osc.connect(oGain); oGain.connect(this.master);
      osc.start(t);
      osc.stop(t + 0.1);
    },

    // 灯亮期间的低鸣音量（随灯光亮度）
    setHum(level) {
      if (!this.humGain || !this.ctx) return;
      const target = level * 0.014;
      // 平滑过渡，避免 zipper noise
      this.humGain.gain.setTargetAtTime(target, this.ctx.currentTime, 0.08);
    },

    // 静音开关
    toggle() {
      state.soundOn = !state.soundOn;
      if (this.master && this.ctx) {
        this.master.gain.setTargetAtTime(state.soundOn ? 1 : 0, this.ctx.currentTime, 0.03);
      }
      return state.soundOn;
    },
  };

  // ══════════════════════════════════════════════
  // 灯光时间线（核心仪式，五阶段，完全保留）
  // ══════════════════════════════════════════════
  // 阶段：阴极预热(0-90ms) → 预闪回暗(90-130ms) → 主点亮+灯管微颤(130-330ms)
  //       → 暖白定色(330-1900ms) → 常亮呼吸(∞)
  function lampCurve(t) {
    const T = 1900;
    if (t < 90) {
      const p = t / 90;
      return { level: 0.12 * p * p, warm: 1 };              // 阴极辉光缓起
    }
    if (t < 130) {
      return { level: 0.07, warm: 1 };                       // 预闪后微暗
    }
    if (t < 330) {
      const p = (t - 130) / 200;                             // 主点亮
      const flick = 1 + 0.09 * Math.sin(p * Math.PI * 6.5);  // 灯管微颤
      return { level: 0.82 * easeOutQuad(p) * flick, warm: 1 - 0.45 * p };
    }
    if (t < T) {
      const p = (t - 330) / (T - 330);                       // 暖白定色
      return { level: 0.82 + 0.18 * easeOutCubic(p), warm: 0.55 * (1 - p) };
    }
    // 常亮呼吸（约 5.8s 周期，±1.2%）
    const b = 1 + 0.012 * Math.sin((t - T) / 5800 * Math.PI * 2);
    return { level: b, warm: 0 };
  }

  function lampLoop(now) {
    if (state.lampPhase !== 'on') return;
    const t = now - state.lampT0;
    const c = lampCurve(t);
    applyLamp(c.level, c.warm);
    state.lampRaf = requestAnimationFrame(lampLoop);
  }

  function applyLamp(level, warm) {
    state.lampLevel = level;
    state.lampWarm = warm;
    const root = document.documentElement.style;
    root.setProperty('--lamp', clamp01(level).toFixed(4));
    root.setProperty('--warm', clamp01(warm).toFixed(4));
    Sound.setHum(level);
  }

  // 关灯动画：当前亮度 → 0（约 700ms）
  function offLoop(now) {
    if (state.lampPhase !== 'turning-off') return;
    const t = (now - state.offT0) / 700;
    if (t >= 1) {
      state.lampPhase = 'off';
      applyLamp(0, 1);
      Sound.setHum(0);
      return;
    }
    const level = state.offFrom * (1 - easeInQuad(t));
    applyLamp(Math.max(level, 0), 1);
    state.offRaf = requestAnimationFrame(offLoop);
  }

  // ── 点亮 ──
  function lampOn() {
    if (state.lampPhase === 'on') return;
    if (state.lampPhase === 'turning-off' && state.offRaf) cancelAnimationFrame(state.offRaf);

    state.lampPhase = 'on';
    state.lampOn = true;
    state.lampT0 = performance.now();
    state.lampRaf = requestAnimationFrame(lampLoop);
    Sound.click();

    btnLamp.classList.add('active');
    /* sbMode.textContent = '观片模式'; */

    // 首次点亮：摆卷落位动画（每条底片依次细微弹跳）
    if (!state.everLit) {
      state.everLit = true;
      state.strips.forEach((s, i) => {
        setTimeout(() => {
          s.classList.add('settling');
          setTimeout(() => s.classList.remove('settling'), 700);
        }, 900 + i * 110);
      });
    }
  }

  // ── 熄灭 ──
  function lampOff() {
    if (state.lampPhase === 'off' || state.lampPhase === 'turning-off') return;
    if (state.lampRaf) cancelAnimationFrame(state.lampRaf);
    state.lampPhase = 'turning-off';
    state.lampOn = false;
    state.offFrom = state.lampLevel;
    state.offT0 = performance.now();
    state.offRaf = requestAnimationFrame(offLoop);
    Sound.click();
    btnLamp.classList.remove('active');
    /* sbMode.textContent = '灯灭'; */
  }

  function toggleLamp() {
    if (state.lampPhase === 'off') lampOn();
    else if (state.lampPhase === 'on') lampOff();
    else lampOn();   // turning-off 期间点击：直接重新点亮
  }

  // ══════════════════════════════════════════════
  // 视口 / 毫米比例（4:3 台面）
  // ══════════════════════════════════════════════
  function computeViewport() {
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    // 台面固定 4:3，按视口取约束边——宽高均收紧为 62%：
    // 台面回正中后，左右两侧各留空间给散落照片（左）与打印机（右）
    let k = Math.min(vw * 0.62 / TABLE_W, vh * 0.62 / TABLE_H);
    k = Math.max(0.9, Math.min(4.2, k));
    state.k = k;
    document.documentElement.style.setProperty('--k', k.toFixed(3) + 'px');
    // 台面像素尺寸由 CSS calc(var(--k)) 计算，无需内联覆盖
  }

  // ══════════════════════════════════════════════
  // 摆卷布局（毫米坐标，4:3 台面内单列 4 条横排）
  // ══════════════════════════════════════════════
  function layoutStrips() {
    const strips = state.strips;
    if (!strips.length) return;

    // 固定的偏移量（2 条底片的位置微差）
    const jitters = [
      { x: -2, y:  1, r:  1.2 },
      { x:  1, y: -1, r: -1.5 },
    ];

    strips.forEach((strip, i) => {
      const x = COL_X[0] + jitters[i].x;
      const y = ROW_Y[i] + jitters[i].y;

      strip.style.setProperty('--x', x.toFixed(2));
      strip.style.setProperty('--y', y.toFixed(2));
      strip.style.setProperty('--rot', jitters[i].r.toFixed(2) + 'deg');
      strip.style.setProperty('--len', STRIP_LEN);
    });
  }

  // ══════════════════════════════════════════════
  // 相机交互（点击切换图片 + 底片滑入滑出）
  // ══════════════════════════════════════════════
  function toggleCamera() {
    if (state.photosLoaded) {
      // 关机：图片切回闭合状态，底片一起滑出
      state.strips.forEach(s => s.classList.remove('visible'));
      state.photosLoaded = false;
    } else {
      // 开机：图片切换到打开状态，底片依次从左往右滑入
      state.strips.forEach((s, i) => {
        setTimeout(() => {
          s.classList.add('visible');
        }, i * 250);
      });
      state.photosLoaded = true;
    }
  }

  // ══════════════════════════════════════════════
  // 初始化
  // ══════════════════════════════════════════════
  function init() {
    computeViewport();
    state.strips = Film.createAllStrips(TOTAL_FRAMES, stage);
    layoutStrips();
    bindEvents();
    updateStatus();          // 初始化打印按钮禁用态
    updateStageTransform();  // 应用固定最大档 scale
    /* sbMode.textContent = '灯灭'; */
  }

  // ══════════════════════════════════════════════
  // 事件绑定
  // ══════════════════════════════════════════════
  function bindEvents() {
    btnLamp.addEventListener('click', toggleLamp);
    btnReset.addEventListener('click', resetLayout);
    btnClear.addEventListener('click', clearSelection);
    btnPrint.addEventListener('click', printSelected);
    btnSound.addEventListener('click', () => {
      const on = Sound.toggle();
      btnSound.classList.toggle('active', on);
    });
    btnSound.classList.toggle('active', state.soundOn);

    // 相机点击事件

    document.addEventListener('keydown', onKeyDown);
    document.addEventListener('keyup', onKeyUp);

    // 缩放与平移
    table.addEventListener('contextmenu', e => e.preventDefault());
    table.addEventListener('mousedown', onMouseDown);
    document.addEventListener('mousemove', onMouseMove);
    document.addEventListener('mouseup', onMouseUp);

    // 底片交互（事件委托）
    stage.addEventListener('click', onStageClick);
    stage.addEventListener('mouseover', onFrameHover);
    stage.addEventListener('mouseout', onFrameOut);

    window.addEventListener('resize', debounce(computeViewport, 200));
  }

  // ══════════════════════════════════════════════
  // 键盘
  // ══════════════════════════════════════════════
  function onKeyDown(e) {
    if (e.key === 'Alt') { state.altPressed = true; e.preventDefault(); }
    if (e.repeat) return;
    switch (e.key.toLowerCase()) {
      case 'l': toggleLamp(); break;
      case 'r': resetLayout(); break;
      case 's': { const on = Sound.toggle(); btnSound.classList.toggle('active', on); break; }
      case 'escape': clearSelection(); break;
      case 'p': printSelected(); break;
      case '0': state.scale = FIXED_SCALE; state.panX = 0; state.panY = 0; updateStageTransform(); break;
    }
  }

  function onKeyUp(e) {
    if (e.key === 'Alt') state.altPressed = false;
  }

  // ══════════════════════════════════════════════
  // 鼠标交互（拖拽 / 旋转 / 平移 / 缩放）
  // ══════════════════════════════════════════════
  function onMouseDown(e) {
    if (e.button !== 0) return;

    const strip = e.target.closest('.film-strip');
    if (strip) {
      // 记录起始状态（毫米坐标 + 当前角度）
      const mmX = parseFloat(strip.style.getPropertyValue('--x')) || 0;
      const mmY = parseFloat(strip.style.getPropertyValue('--y')) || 0;
      const rot = parseFloat(strip.style.getPropertyValue('--rot')) || 0;
      // 条带中心（屏幕坐标，用于 Alt 旋转的角度计算）
      const r = strip.getBoundingClientRect();
      const center = { x: r.left + r.width / 2, y: r.top + r.height / 2 };

      state.drag = {
        strip, mmX, mmY, rot,
        x0: e.clientX, y0: e.clientY,
        center,
        ang0: Math.atan2(e.clientY - center.y, e.clientX - center.x),
        moved: false,
      };
      strip.classList.add('dragging');
      document.body.classList.add('drag-active');
      e.preventDefault();
      return;
    }

    // 空白处：平移
    state.panning = true;
    state.lastX = e.clientX;
    state.lastY = e.clientY;
  }

  function onMouseMove(e) {
    const d = state.drag;
    if (d) {
      const dxPx = e.clientX - d.x0;
      const dyPx = e.clientY - d.y0;

      if (!d.moved && Math.hypot(dxPx, dyPx) > DRAG_THRESHOLD) {
        d.moved = true;
      }

      if (d.moved) {
        if (state.altPressed) {
          // Alt+拖拽：绕条带中心旋转
          const ang = Math.atan2(e.clientY - d.center.y, e.clientX - d.center.x);
          let dRot = (ang - d.ang0) * 180 / Math.PI;
          dRot = clamp(dRot, -180, 180);
          d.strip.style.setProperty('--rot', (d.rot + dRot).toFixed(2) + 'deg');
        } else {
          // 常规拖拽：移动（px → mm）
          const mmX = d.mmX + dxPx / state.scale / state.k;
          const mmY = d.mmY + dyPx / state.scale / state.k;
          d.strip.style.setProperty('--x', mmX.toFixed(2));
          d.strip.style.setProperty('--y', mmY.toFixed(2));
        }
      }
      return;
    }

    if (state.panning) {
      state.panX += e.clientX - state.lastX;
      state.panY += e.clientY - state.lastY;
      state.lastX = e.clientX;
      state.lastY = e.clientY;
      updateStageTransform();
    }
  }

  function onMouseUp() {
    const d = state.drag;
    if (d) {
      d.strip.classList.remove('dragging');
      // 拖拽超过阈值后释放：抑制随后的 click（避免误选）
      if (d.moved) state.suppressClick = true;
    }
    document.body.classList.remove('drag-active');
    state.drag = null;
    state.panning = false;
  }

  function onStageClick(e) {
    if (!state.lampOn) return;   // 灯灭时不选片（看不清）
    // 拖拽后的第一次 click 被抑制
    if (state.suppressClick) {
      state.suppressClick = false;
      return;
    }
    const frame = e.target.closest('.frame');
    if (!frame) return;

    const no = parseInt(frame.dataset.frameIndex, 10) + 1;
    // 单选：点已选中的则取消，点别的则换选（清除其他选中）
    if (state.selected === no) {
      frame.classList.remove('selected');
      state.selected = null;
    } else {
      document.querySelectorAll('.frame.selected').forEach(f => f.classList.remove('selected'));
      frame.classList.add('selected');
      state.selected = no;
    }
    updateStatus();
  }

  function onFrameHover(e) {
    if (!state.lampOn) return;
    const frame = e.target.closest('.frame');
    if (frame) {
      const no = parseInt(frame.dataset.frameIndex, 10) + 1;
      const stripNo = Math.floor((no - 1) / 3) + 1;
      /* sbHover.textContent = `第 ${no} 格（条带 ${stripNo}）`; */
    }
  }

  function onFrameOut() {
    /* sbHover.textContent = '—'; */
  }

  function onWheel(e) {
    e.preventDefault();
  }

  // ══════════════════════════════════════════════
  // 工具动作
  // ══════════════════════════════════════════════
  function resetLayout() {
    layoutStrips();
    state.scale = FIXED_SCALE;
    state.panX = 0; state.panY = 0;
    updateStageTransform();
  }

  function clearSelection() {
    state.selected = null;
    document.querySelectorAll('.frame.selected').forEach(f => f.classList.remove('selected'));
    updateStatus();
  }

  // ── 打印选中照片：相纸从打印机上方缓缓吐出 ──
  function printSelected() {
    if (state.selected === null) return;
    const index = state.selected - 1;   // 画面格编号 → 图片索引
    const img = printedPhoto.querySelector('img');
    img.src = Film.imageUrl(index);
    printedPhoto.classList.toggle('vertical', Film.isVertical(index));
    // 重置动画后重新触发（每次点击都重新吐纸）
    printedPhoto.classList.remove('printing');
    void printedPhoto.offsetWidth;
    printedPhoto.classList.add('printing');
  }

  function updateStageTransform() {
    stage.style.transform = `translate(${state.panX}px, ${state.panY}px) scale(${FIXED_SCALE})`;
  }

  function updateStatus() {
    // 打印按钮：未选中时禁用，选中时高亮可用
    const hasSelection = state.selected !== null;
    btnPrint.disabled = !hasSelection;
    btnPrint.classList.toggle('ready', hasSelection);
  }

  // ══════════════════════════════════════════════
  // 工具函数
  // ══════════════════════════════════════════════
  function clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); }
  function clamp01(v) { return clamp(v, 0, 1); }
  function easeOutQuad(t) { return 1 - (1 - t) * (1 - t); }
  function easeInQuad(t) { return t * t; }
  function easeOutCubic(t) { return 1 - Math.pow(1 - t, 3); }

  function debounce(fn, wait) {
    let t;
    return (...args) => {
      clearTimeout(t);
      t = setTimeout(() => fn(...args), wait);
    };
  }

  // ══════════════════════════════════════════════
  // 启动
  // ══════════════════════════════════════════════
  init();

})();
