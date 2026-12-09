/**
 * film.js — 135 底片数据与渲染（真实规格）
 * v3：底片改为 18 格（3 条 × 6 格），同步更新占位图数量与片边字
 * 纯数据 + DOM 生成，不处理交互
 */

(function (global) {
  'use strict';

  // ── 135 胶片物理规格（mm）──
  const FILM = {
    width:        35,      // 片宽
    gateW:        36,      // 画面宽
    gateH:        24,      // 画面高
    pitch:        38,      // 帧距（画面中心到中心）
    perfPitch:    4.75,    // 齿孔间距
    perfW:        1.98,    // 齿孔宽
    perfH:        2.80,    // 齿孔高
    perfEdge:     2.00,    // 齿孔到片边距离
    perfR:        0.50,    // 齿孔圆角半径
    marginTop:    2.5,     // 画面上方片边
    marginBottom: 2.5,     // 画面下方片边
    marginSide:   3.5,     // 画面两侧到片边
  };

  // ── 6 张底片本地图片 ──
  const LOCAL_IMAGES = [
    'photos/01.jpg',
    'photos/04.jpg',
    'photos/07.jpg',
    'photos/08.jpg',
    'photos/09.jpg',
    'photos/10.jpg',
  ];

  // 竖拍照片的索引（2:3 竖版照片，在 3:2 横版底片格中旋转90度显示）
  const VERTICAL_FRAMES = new Set([0, 2]);  // 01.jpg, 07.jpg

  // ── 生成图片 URL（本地图片）──
  function imageUrl(index) {
    return LOCAL_IMAGES[index % LOCAL_IMAGES.length];
  }

  // ── 离线占位图：程序生成的 SVG 场景（无网络时自动回退）──
  // 6 组胶片调色板 × 3 种构图，按索引循环，保证 24 格各不相同
  const FALLBACK_PALETTES = [
    { sky: '#e8b04b', sun: '#f6e3b1', hill1: '#7a4a26', hill2: '#3d2417' },  // 黄昏
    { sky: '#d99a5b', sun: '#f3dcae', hill1: '#6b5638', hill2: '#2f2a1c' },  // 暖午后
    { sky: '#c9d4c5', sun: '#f0ede0', hill1: '#5c6b57', hill2: '#2b3328' },  // 灰绿晨雾
    { sky: '#b7c5d9', sun: '#e8ecf2', hill1: '#4d5a6e', hill2: '#232a36' },  // 冷蓝山色
    { sky: '#d4b483', sun: '#f2e2c4', hill1: '#8a6034', hill2: '#40281a' },  // 沙丘
    { sky: '#e5c1a0', sun: '#f7e7d3', hill1: '#6e4f3a', hill2: '#332218' },  // 蜜色
  ];

  function fallbackSvg(index) {
    const p = FALLBACK_PALETTES[index % FALLBACK_PALETTES.length];
    const variant = Math.floor(index / FALLBACK_PALETTES.length) % 3;
    const w = 400, h = 267;
    const horizon = h * (0.55 + 0.08 * variant);
    const sunX = 60 + (index * 61 % 280);
    const sunY = horizon - 50 - (index * 37 % 60);
    const sunR = 26 + (index * 13 % 18);

    const hills1 = `M0,${horizon + 18} Q ${w * 0.2},${horizon - 26} ${w * 0.45},${horizon + 6} T ${w},${horizon - 8} L ${w},${h} L 0,${h} Z`;
    const hills2 = `M0,${horizon + 34} Q ${w * 0.3},${horizon + 4} ${w * 0.6},${horizon + 26} T ${w},${horizon + 12} L ${w},${h} L 0,${h} Z`;

    const svg =
      `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}">` +
      `<defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1">` +
      `<stop offset="0" stop-color="${p.sky}"/><stop offset="1" stop-color="${p.sun}"/></linearGradient></defs>` +
      `<rect width="${w}" height="${h}" fill="url(#s)"/>` +
      `<circle cx="${sunX}" cy="${sunY}" r="${sunR}" fill="${p.sun}" opacity="0.9"/>` +
      `<path d="${hills1}" fill="${p.hill1}"/>` +
      `<path d="${hills2}" fill="${p.hill2}"/>` +
      `<rect width="${w}" height="${h}" fill="none" stroke="rgba(0,0,0,0.25)" stroke-width="8"/>` +
      `</svg>`;
    return 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
  }

  // ── 创建单个画面格 ──
  function createFrame(index) {
    const frame = document.createElement('div');
    frame.className = 'frame';
    frame.dataset.frameIndex = index;

    // 图片（本地照片）
    const img = document.createElement('img');
    img.alt = `底片 ${index + 1}`;
    img.loading = 'lazy';
    img.src = imageUrl(index);
    img.addEventListener('error', function onErr() {
      img.removeEventListener('error', onErr);
      img.src = fallbackSvg(index);
    });
    // 竖拍照片：在横版底片格中旋转90度显示，避免硬裁切
    if (VERTICAL_FRAMES.has(index)) {
      img.classList.add('vertical');
    }
    frame.appendChild(img);

    // 负片罩色层
    const negTint = document.createElement('div');
    negTint.className = 'neg-tint';
    frame.appendChild(negTint);

    // 选中标记（红笔圈）
    const selMark = document.createElement('div');
    selMark.className = 'sel-mark';
    frame.appendChild(selMark);

    return frame;
  }

  // ── 创建单条底片（横向，3 格画面）──
  function createStrip(stripIndex, totalFrames) {
    const strip = document.createElement('div');
    strip.className = 'film-strip';
    strip.dataset.stripIndex = stripIndex;

    const framesPerStrip = 3;
    const startFrame = stripIndex * framesPerStrip;
    const endFrame = Math.min(startFrame + framesPerStrip, totalFrames);
    const frameCount = endFrame - startFrame;

    // 片基表面
    const surface = document.createElement('div');
    surface.className = 'film-surface';
    strip.appendChild(surface);

    // 齿孔行（上下各一行）
    const perfTop = document.createElement('div');
    perfTop.className = 'perf perf-top';
    strip.appendChild(perfTop);

    const perfBottom = document.createElement('div');
    perfBottom.className = 'perf perf-bottom';
    strip.appendChild(perfBottom);

    // 画面格
    for (let i = 0; i < frameCount; i++) {
      const globalIndex = startFrame + i;
      const frame = createFrame(globalIndex);
      // 设置画面格在条带中的位置（毫米坐标）
      const fx = 3.5 + i * 38;  // 每格画面中心距 38mm
      frame.style.setProperty('--fx', fx);
      strip.appendChild(frame);
    }

    // 片边字（上排：每格格号；下排：品牌 + DX 编码）
    for (let i = 0; i < frameCount; i++) {
      const globalIndex = startFrame + i;
      const num = document.createElement('span');
      num.className = 'edgeprint ep-top';
      num.textContent = String(globalIndex + 1);
      num.style.setProperty('--ex', (3.5 + i * 38 + 18).toFixed(1));  // 格中心
      strip.appendChild(num);
    }

    const brand = document.createElement('span');
    brand.className = 'edgeprint ep-bottom';
    brand.textContent = 'BROMO \u25B8 400';
    brand.style.setProperty('--ex', '25');
    strip.appendChild(brand);

    const dx = document.createElement('span');
    dx.className = 'edgeprint ep-bottom';
    dx.innerHTML = 'DX 135-24<span class="barcode"></span>';
    dx.style.setProperty('--ex', '70');
    strip.appendChild(dx);

    return strip;
  }

  // ── 创建所有底片条带 ──
  function createAllStrips(totalFrames, container) {
    const framesPerStrip = 3;
    const stripCount = Math.ceil(totalFrames / framesPerStrip);
    const strips = [];

    for (let i = 0; i < stripCount; i++) {
      const strip = createStrip(i, totalFrames);
      strips.push(strip);
      if (container) container.appendChild(strip);
    }

    return strips;
  }

  // ── 导出 ──
  global.Film = {
    specs: FILM,
    createStrip,
    createAllStrips,
    imageUrl,
    isVertical: (index) => VERTICAL_FRAMES.has(index),
  };

})(window);
