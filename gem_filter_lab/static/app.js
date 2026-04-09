import { alphamask, preload } from 'https://esm.sh/@imgly/background-removal@1.7.0?bundle';

const MAX_DIMENSION = 1600;
const FILTER_META = {
  crystal: {
    label: '水晶滤镜',
    palette: ['#dffcff', '#93d9ff', '#fadfff', '#82aefc'],
    accent: '#b6f8ff',
    backgroundGlow: ['rgba(108, 212, 255, 0.18)', 'rgba(255, 205, 244, 0.08)'],
  },
  diamond: {
    label: '钻石滤镜',
    palette: ['#ffffff', '#d5f4ff', '#d4d8ff', '#eff4ff'],
    accent: '#f8fdff',
    backgroundGlow: ['rgba(228, 244, 255, 0.18)', 'rgba(112, 165, 255, 0.08)'],
  },
  emerald: {
    label: '翡翠滤镜',
    palette: ['#c9ffe4', '#46d98c', '#08754f', '#ffd796'],
    accent: '#78f0ba',
    backgroundGlow: ['rgba(62, 224, 145, 0.18)', 'rgba(255, 198, 104, 0.08)'],
  },
};

const dom = {
  fileInput: document.getElementById('fileInput'),
  uploadDropzone: document.querySelector('.upload-dropzone'),
  filterGrid: document.getElementById('filterGrid'),
  previewCanvas: document.getElementById('previewCanvas'),
  maskCanvas: document.getElementById('maskCanvas'),
  emptyState: document.getElementById('emptyState'),
  rerunButton: document.getElementById('rerunButton'),
  downloadButton: document.getElementById('downloadButton'),
  modelStatus: document.getElementById('modelStatus'),
  coverageStat: document.getElementById('coverageStat'),
  dimensionStat: document.getElementById('dimensionStat'),
  statusTitle: document.getElementById('statusTitle'),
  statusMeta: document.getElementById('statusMeta'),
  statusText: document.getElementById('statusText'),
  progressBar: document.getElementById('progressBar'),
  activeFilterLabel: document.getElementById('activeFilterLabel'),
  intensityRange: document.getElementById('intensityRange'),
  sparkleRange: document.getElementById('sparkleRange'),
  glowRange: document.getElementById('glowRange'),
  backdropRange: document.getElementById('backdropRange'),
  intensityValue: document.getElementById('intensityValue'),
  sparkleValue: document.getElementById('sparkleValue'),
  glowValue: document.getElementById('glowValue'),
  backdropValue: document.getElementById('backdropValue'),
};

const state = {
  filter: 'crystal',
  intensity: Number(dom.intensityRange.value) / 100,
  sparkle: Number(dom.sparkleRange.value) / 100,
  glow: Number(dom.glowRange.value) / 100,
  backdrop: Number(dom.backdropRange.value) / 100,
  originalCanvas: null,
  maskCanvas: null,
  subjectCanvas: null,
  filteredCanvas: null,
  glowCanvas: null,
  backgroundCanvas: null,
  sparkleSeeds: [],
  bounds: null,
  coverage: 0,
  lastFile: null,
  busy: false,
  previewReady: false,
  preloadReady: false,
  animationFrame: null,
};

function setAppState(appState) {
  document.body.dataset.appState = appState;
}

function setStatus(title, text, meta = 'Gem engine ready') {
  dom.statusTitle.textContent = title;
  dom.statusText.textContent = text;
  dom.statusMeta.textContent = meta;
}

function setProgress(value) {
  const safeValue = Math.max(0, Math.min(1, value));
  dom.progressBar.style.width = `${Math.round(safeValue * 100)}%`;
}

function updateSliderValue(id, value) {
  dom[`${id}Value`].textContent = `${Math.round(value * 100)}%`;
}

function createCanvas(width, height) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  return canvas;
}

async function preloadModel() {
  setAppState('preloading');
  dom.modelStatus.textContent = '下载模型中';
  setStatus('预热模型', '首次打开会下载前景分割模型，之后浏览器会缓存。', 'Loading assets');
  setProgress(0.08);
  try {
    await preload({
      model: 'isnet_fp16',
      progress: (key, current, total) => {
        const ratio = total ? current / total : 0;
        const bounded = Math.min(0.94, Math.max(0.08, ratio * 0.94));
        setProgress(bounded);
        dom.statusMeta.textContent = `下载资源: ${key}`;
      },
    });
    state.preloadReady = true;
    dom.modelStatus.textContent = '已就绪';
    setProgress(1);
    setStatus('模型就绪', '可以直接上传照片，开始自动识别主体。', 'IMG.LY foreground model ready');
    setAppState('model-ready');
  } catch (error) {
    console.error(error);
    dom.modelStatus.textContent = '预热失败';
    setProgress(0);
    setStatus('模型加载失败', '当前网络无法加载分割模型，请稍后刷新页面重试。', 'Model load failed');
    setAppState('model-error');
  }
}

function getImageScale(width, height) {
  const longestSide = Math.max(width, height);
  return longestSide > MAX_DIMENSION ? MAX_DIMENSION / longestSide : 1;
}

async function loadSourceCanvas(file) {
  const bitmap = await createImageBitmap(file);
  const scale = getImageScale(bitmap.width, bitmap.height);
  const width = Math.max(1, Math.round(bitmap.width * scale));
  const height = Math.max(1, Math.round(bitmap.height * scale));
  const canvas = createCanvas(width, height);
  const context = canvas.getContext('2d');
  context.drawImage(bitmap, 0, 0, width, height);
  bitmap.close();
  return canvas;
}

async function canvasToBlob(canvas, type = 'image/png', quality = 0.95) {
  return new Promise((resolve, reject) => {
    canvas.toBlob((blob) => {
      if (!blob) {
        reject(new Error('Canvas export failed'));
        return;
      }
      resolve(blob);
    }, type, quality);
  });
}

function convertMaskBitmapToAlphaCanvas(maskBitmap, width, height) {
  const canvas = createCanvas(width, height);
  const context = canvas.getContext('2d');
  context.drawImage(maskBitmap, 0, 0, width, height);
  const imageData = context.getImageData(0, 0, width, height);
  const data = imageData.data;
  let coveredPixels = 0;

  for (let index = 0; index < data.length; index += 4) {
    const luminance = Math.round(data[index] * 0.299 + data[index + 1] * 0.587 + data[index + 2] * 0.114);
    data[index] = 255;
    data[index + 1] = 255;
    data[index + 2] = 255;
    data[index + 3] = luminance;
    if (luminance > 20) {
      coveredPixels += 1;
    }
  }

  context.putImageData(imageData, 0, 0);
  state.coverage = coveredPixels / (width * height);
  return canvas;
}

function computeBounds(maskCanvas) {
  const context = maskCanvas.getContext('2d');
  const { width, height } = maskCanvas;
  const data = context.getImageData(0, 0, width, height).data;
  let minX = width;
  let minY = height;
  let maxX = 0;
  let maxY = 0;
  let found = false;

  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const alpha = data[(y * width + x) * 4 + 3];
      if (alpha > 26) {
        minX = Math.min(minX, x);
        minY = Math.min(minY, y);
        maxX = Math.max(maxX, x);
        maxY = Math.max(maxY, y);
        found = true;
      }
    }
  }

  if (!found) {
    return { left: 0, top: 0, right: width, bottom: height, width, height, cx: width / 2, cy: height / 2 };
  }

  return {
    left: minX,
    top: minY,
    right: maxX,
    bottom: maxY,
    width: maxX - minX,
    height: maxY - minY,
    cx: minX + (maxX - minX) / 2,
    cy: minY + (maxY - minY) / 2,
  };
}

function buildSubjectCanvas(originalCanvas, maskCanvas) {
  const canvas = createCanvas(originalCanvas.width, originalCanvas.height);
  const context = canvas.getContext('2d');
  context.drawImage(originalCanvas, 0, 0);
  context.globalCompositeOperation = 'destination-in';
  context.drawImage(maskCanvas, 0, 0);
  context.globalCompositeOperation = 'source-over';
  return canvas;
}

function drawMaskPreview(maskCanvas) {
  const previewContext = dom.maskCanvas.getContext('2d');
  previewContext.clearRect(0, 0, dom.maskCanvas.width, dom.maskCanvas.height);
  const scale = Math.min(dom.maskCanvas.width / maskCanvas.width, dom.maskCanvas.height / maskCanvas.height);
  const drawWidth = maskCanvas.width * scale;
  const drawHeight = maskCanvas.height * scale;
  const offsetX = (dom.maskCanvas.width - drawWidth) / 2;
  const offsetY = (dom.maskCanvas.height - drawHeight) / 2;

  const background = previewContext.createLinearGradient(0, 0, dom.maskCanvas.width, dom.maskCanvas.height);
  background.addColorStop(0, 'rgba(5, 17, 28, 1)');
  background.addColorStop(1, 'rgba(12, 35, 51, 1)');
  previewContext.fillStyle = background;
  previewContext.fillRect(0, 0, dom.maskCanvas.width, dom.maskCanvas.height);
  previewContext.drawImage(maskCanvas, offsetX, offsetY, drawWidth, drawHeight);
}

function randomFactory(seed) {
  let current = seed % 2147483647;
  if (current <= 0) {
    current += 2147483646;
  }
  return () => {
    current = (current * 16807) % 2147483647;
    return (current - 1) / 2147483646;
  };
}

function buildSparkleSeeds(maskCanvas, bounds, amount) {
  const context = maskCanvas.getContext('2d');
  const { width, height } = maskCanvas;
  const data = context.getImageData(0, 0, width, height).data;
  const step = Math.max(5, Math.round(Math.min(width, height) / 120));
  const candidates = [];

  for (let y = Math.max(0, bounds.top); y < Math.min(height, bounds.bottom); y += step) {
    for (let x = Math.max(0, bounds.left); x < Math.min(width, bounds.right); x += step) {
      const alpha = data[(y * width + x) * 4 + 3];
      if (alpha > 100) {
        candidates.push({ x, y });
      }
    }
  }

  const generator = randomFactory(width * 97 + height * 31 + Math.round(state.intensity * 100));
  const sparkleSeeds = [];
  const total = Math.max(18, Math.min(amount, candidates.length));

  for (let index = 0; index < total; index += 1) {
    const point = candidates[Math.floor(generator() * candidates.length)] || { x: bounds.cx, y: bounds.cy };
    sparkleSeeds.push({
      x: point.x,
      y: point.y,
      size: 4 + generator() * 18,
      phase: generator() * Math.PI * 2,
      speed: 0.6 + generator() * 1.6,
      rotate: generator() * Math.PI,
      opacity: 0.32 + generator() * 0.68,
    });
  }

  return sparkleSeeds;
}

function buildBackgroundCanvas() {
  const canvas = createCanvas(state.originalCanvas.width, state.originalCanvas.height);
  const context = canvas.getContext('2d');
  const blur = 0.8 + state.backdrop * 4.8;
  const saturation = 1 - state.backdrop * 0.28;
  const brightness = 1 - state.backdrop * 0.18;
  const contrast = 1 + state.intensity * 0.08;

  context.save();
  context.filter = `blur(${blur}px) saturate(${saturation}) brightness(${brightness}) contrast(${contrast})`;
  context.drawImage(state.originalCanvas, 0, 0);
  context.restore();

  const meta = FILTER_META[state.filter];
  const halo = context.createRadialGradient(
    state.bounds.cx,
    state.bounds.cy,
    Math.max(20, Math.min(state.bounds.width, state.bounds.height) * 0.1),
    state.bounds.cx,
    state.bounds.cy,
    Math.max(state.bounds.width, state.bounds.height) * 1.15,
  );
  halo.addColorStop(0, meta.backgroundGlow[0]);
  halo.addColorStop(1, meta.backgroundGlow[1]);
  context.fillStyle = halo;
  context.fillRect(0, 0, canvas.width, canvas.height);

  const vignette = context.createRadialGradient(
    canvas.width * 0.5,
    canvas.height * 0.44,
    Math.min(canvas.width, canvas.height) * 0.18,
    canvas.width * 0.5,
    canvas.height * 0.5,
    Math.max(canvas.width, canvas.height) * 0.72,
  );
  vignette.addColorStop(0, 'rgba(5, 11, 17, 0)');
  vignette.addColorStop(1, `rgba(2, 6, 12, ${0.18 + state.backdrop * 0.32})`);
  context.fillStyle = vignette;
  context.fillRect(0, 0, canvas.width, canvas.height);

  return canvas;
}

function drawFacets(targetContext, palette, seedOffset) {
  const random = randomFactory(
    seedOffset + state.originalCanvas.width * 13 + state.originalCanvas.height * 17 + Math.round(state.sparkle * 100),
  );
  const count = Math.round(22 + state.intensity * 22);
  const span = Math.max(state.bounds.width, state.bounds.height);

  for (let index = 0; index < count; index += 1) {
    const cx = state.bounds.left + random() * Math.max(1, state.bounds.width);
    const cy = state.bounds.top + random() * Math.max(1, state.bounds.height);
    const radius = 24 + random() * span * 0.16;
    const sides = 3 + Math.floor(random() * 3);
    const angle = random() * Math.PI * 2;
    targetContext.beginPath();
    for (let side = 0; side < sides; side += 1) {
      const theta = angle + (Math.PI * 2 * side) / sides;
      const variance = 0.48 + random() * 0.72;
      const px = cx + Math.cos(theta) * radius * variance;
      const py = cy + Math.sin(theta) * radius * variance;
      if (side === 0) {
        targetContext.moveTo(px, py);
      } else {
        targetContext.lineTo(px, py);
      }
    }
    targetContext.closePath();
    const gradient = targetContext.createLinearGradient(cx - radius, cy - radius, cx + radius, cy + radius);
    gradient.addColorStop(0, appendAlpha(palette[Math.floor(random() * palette.length)], 0.08 + random() * 0.22));
    gradient.addColorStop(1, appendAlpha(palette[Math.floor(random() * palette.length)], 0.18 + random() * 0.28));
    targetContext.fillStyle = gradient;
    targetContext.fill();
  }
}

function appendAlpha(hex, alpha) {
  const normalized = hex.replace('#', '');
  const r = parseInt(normalized.slice(0, 2), 16);
  const g = parseInt(normalized.slice(2, 4), 16);
  const b = parseInt(normalized.slice(4, 6), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

function buildFilteredCanvas() {
  const canvas = createCanvas(state.subjectCanvas.width, state.subjectCanvas.height);
  const context = canvas.getContext('2d');
  const meta = FILTER_META[state.filter];

  context.drawImage(state.subjectCanvas, 0, 0);
  context.globalCompositeOperation = 'screen';
  const wash = context.createLinearGradient(state.bounds.left, state.bounds.top, state.bounds.right, state.bounds.bottom);
  wash.addColorStop(0, appendAlpha(meta.palette[0], 0.16 + state.intensity * 0.14));
  wash.addColorStop(0.5, appendAlpha(meta.palette[1], 0.22 + state.intensity * 0.24));
  wash.addColorStop(1, appendAlpha(meta.palette[2], 0.12 + state.intensity * 0.14));
  context.fillStyle = wash;
  context.fillRect(0, 0, canvas.width, canvas.height);

  context.globalCompositeOperation = 'overlay';
  drawFacets(context, meta.palette, 17);
  context.globalCompositeOperation = 'soft-light';
  drawFacets(context, [...meta.palette].reverse(), 71);

  context.globalCompositeOperation = 'lighter';
  const beamCount = Math.round(8 + state.intensity * 10);
  for (let index = 0; index < beamCount; index += 1) {
    const progress = index / Math.max(1, beamCount - 1);
    const beam = context.createLinearGradient(0, state.bounds.top + progress * state.bounds.height, canvas.width, state.bounds.top + progress * state.bounds.height + 80);
    beam.addColorStop(0.12, 'rgba(255, 255, 255, 0)');
    beam.addColorStop(0.42, appendAlpha(meta.accent, 0.05 + state.intensity * 0.12));
    beam.addColorStop(0.52, appendAlpha('#ffffff', 0.07 + state.intensity * 0.14));
    beam.addColorStop(0.72, 'rgba(255, 255, 255, 0)');
    context.fillStyle = beam;
    context.fillRect(0, 0, canvas.width, canvas.height);
  }

  context.globalCompositeOperation = 'destination-in';
  context.drawImage(state.maskCanvas, 0, 0);
  context.globalCompositeOperation = 'source-over';

  return canvas;
}

function buildGlowCanvas() {
  const canvas = createCanvas(state.maskCanvas.width, state.maskCanvas.height);
  const context = canvas.getContext('2d');
  const meta = FILTER_META[state.filter];
  const blur = 18 + state.glow * 42;
  const alpha = 0.16 + state.glow * 0.32;

  context.save();
  context.filter = `blur(${blur}px)`;
  context.globalAlpha = alpha;
  context.drawImage(state.maskCanvas, 0, 0);
  context.restore();

  context.globalCompositeOperation = 'source-in';
  const fill = context.createLinearGradient(state.bounds.left, state.bounds.top, state.bounds.right, state.bounds.bottom);
  fill.addColorStop(0, appendAlpha(meta.palette[0], 1));
  fill.addColorStop(0.48, appendAlpha(meta.accent, 1));
  fill.addColorStop(1, appendAlpha(meta.palette[2], 1));
  context.fillStyle = fill;
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.globalCompositeOperation = 'source-over';

  return canvas;
}

function rebuildRenderAssets() {
  if (!state.originalCanvas || !state.maskCanvas) {
    return;
  }
  state.subjectCanvas = buildSubjectCanvas(state.originalCanvas, state.maskCanvas);
  state.backgroundCanvas = buildBackgroundCanvas();
  state.filteredCanvas = buildFilteredCanvas();
  state.glowCanvas = buildGlowCanvas();
  const sparkleAmount = Math.round(22 + state.sparkle * 56 + state.coverage * 10);
  state.sparkleSeeds = buildSparkleSeeds(state.maskCanvas, state.bounds, sparkleAmount);
  state.previewReady = true;
  dom.emptyState.hidden = true;
  dom.downloadButton.disabled = false;
  dom.rerunButton.disabled = false;
  drawMaskPreview(state.maskCanvas);
}

function renderSweep(context, time) {
  const meta = FILTER_META[state.filter];
  const canvas = createCanvas(state.maskCanvas.width, state.maskCanvas.height);
  const fx = canvas.getContext('2d');
  const sweep = (time * 0.08) % 1;
  const startX = state.bounds.left - state.bounds.width * 0.5 + sweep * state.bounds.width * 1.8;
  const beam = fx.createLinearGradient(startX, state.bounds.top, startX + state.bounds.width * 0.45, state.bounds.bottom);
  beam.addColorStop(0, 'rgba(255, 255, 255, 0)');
  beam.addColorStop(0.42, appendAlpha(meta.accent, 0.04 + state.intensity * 0.12));
  beam.addColorStop(0.5, appendAlpha('#ffffff', 0.08 + state.intensity * 0.16));
  beam.addColorStop(0.62, 'rgba(255, 255, 255, 0)');
  fx.fillStyle = beam;
  fx.fillRect(0, 0, canvas.width, canvas.height);
  fx.globalCompositeOperation = 'destination-in';
  fx.drawImage(state.maskCanvas, 0, 0);
  fx.globalCompositeOperation = 'source-over';
  context.drawImage(canvas, 0, 0);
}

function drawSparkle(context, seed, time) {
  const pulse = (Math.sin(time * seed.speed + seed.phase) + 1) / 2;
  const size = seed.size * (0.58 + pulse * 0.88) * (0.6 + state.sparkle * 0.9);
  const alpha = seed.opacity * (0.22 + pulse * 0.58);
  context.save();
  context.translate(seed.x, seed.y);
  context.rotate(seed.rotate + time * 0.14);
  context.strokeStyle = `rgba(255, 255, 255, ${alpha})`;
  context.lineWidth = Math.max(1.2, size * 0.12);
  context.beginPath();
  context.moveTo(-size, 0);
  context.lineTo(size, 0);
  context.moveTo(0, -size);
  context.lineTo(0, size);
  context.stroke();
  context.globalAlpha = alpha * 0.55;
  context.beginPath();
  context.arc(0, 0, size * 0.2, 0, Math.PI * 2);
  context.fillStyle = '#ffffff';
  context.fill();
  context.restore();
}

function renderPreview(timeMs = 0) {
  const context = dom.previewCanvas.getContext('2d');
  const time = timeMs * 0.001;
  context.clearRect(0, 0, dom.previewCanvas.width, dom.previewCanvas.height);

  if (!state.previewReady || !state.backgroundCanvas || !state.filteredCanvas) {
    drawPlaceholder(context);
    return;
  }

  dom.previewCanvas.width = state.originalCanvas.width;
  dom.previewCanvas.height = state.originalCanvas.height;
  context.drawImage(state.backgroundCanvas, 0, 0);
  context.globalCompositeOperation = 'lighter';
  context.drawImage(state.glowCanvas, 0, 0);
  context.globalCompositeOperation = 'source-over';
  context.drawImage(state.filteredCanvas, 0, 0);
  context.globalCompositeOperation = 'screen';
  renderSweep(context, time);
  state.sparkleSeeds.forEach((seed) => drawSparkle(context, seed, time));
  context.globalCompositeOperation = 'source-over';
}

function drawPlaceholder(context) {
  const gradient = context.createLinearGradient(0, 0, dom.previewCanvas.width, dom.previewCanvas.height);
  gradient.addColorStop(0, 'rgba(12, 33, 48, 1)');
  gradient.addColorStop(1, 'rgba(8, 16, 26, 1)');
  context.fillStyle = gradient;
  context.fillRect(0, 0, dom.previewCanvas.width, dom.previewCanvas.height);

  const ring = context.createRadialGradient(
    dom.previewCanvas.width * 0.5,
    dom.previewCanvas.height * 0.48,
    10,
    dom.previewCanvas.width * 0.5,
    dom.previewCanvas.height * 0.48,
    dom.previewCanvas.width * 0.35,
  );
  ring.addColorStop(0, 'rgba(150, 224, 255, 0.18)');
  ring.addColorStop(1, 'rgba(150, 224, 255, 0)');
  context.fillStyle = ring;
  context.fillRect(0, 0, dom.previewCanvas.width, dom.previewCanvas.height);
}

function animationLoop(time) {
  renderPreview(time);
  state.animationFrame = requestAnimationFrame(animationLoop);
}

async function segmentSubject(sourceCanvas) {
  const inputBlob = await canvasToBlob(sourceCanvas, 'image/png', 0.96);
  const maskBlob = await alphamask(inputBlob, {
    model: 'isnet_fp16',
    output: {
      format: 'image/png',
      quality: 0.92,
    },
    progress: (key, current, total) => {
      const ratio = total ? current / total : 0;
      const progress = total ? 0.18 + ratio * 0.78 : 0.35;
      setProgress(progress);
      dom.statusMeta.textContent = `处理中: ${key}`;
    },
  });

  const maskBitmap = await createImageBitmap(maskBlob);
  const maskCanvas = convertMaskBitmapToAlphaCanvas(maskBitmap, sourceCanvas.width, sourceCanvas.height);
  maskBitmap.close();
  return maskCanvas;
}

async function processFile(file) {
  if (!file || state.busy) {
    return;
  }

  setAppState('processing');
  state.busy = true;
  state.lastFile = file;
  dom.downloadButton.disabled = true;
  dom.rerunButton.disabled = true;
  setProgress(0.12);
  setStatus('读取照片', '正在准备图像与预览画布。', 'Preparing canvas');

  try {
    state.originalCanvas = await loadSourceCanvas(file);
    dom.dimensionStat.textContent = `${state.originalCanvas.width} × ${state.originalCanvas.height}`;
    dom.previewCanvas.width = state.originalCanvas.width;
    dom.previewCanvas.height = state.originalCanvas.height;

    setProgress(0.2);
    setStatus('自动识别主体', '正在提取照片主体，请稍等几秒。', 'Running segmentation');
    state.maskCanvas = await segmentSubject(state.originalCanvas);
    state.bounds = computeBounds(state.maskCanvas);
    dom.coverageStat.textContent = `${Math.round(state.coverage * 100)}%`;

    setProgress(0.96);
    rebuildRenderAssets();
    dom.activeFilterLabel.textContent = FILTER_META[state.filter].label;
    setStatus('宝石滤镜完成', '你可以继续切换滤镜和调节参数，然后导出图片。', 'Preview live');
    setProgress(1);
    setAppState('ready');
  } catch (error) {
    console.error(error);
    state.previewReady = false;
    setProgress(0);
    setStatus('处理失败', '图片处理失败，请换一张照片或刷新后再试。', 'Pipeline error');
    setAppState('error');
  } finally {
    state.busy = false;
  }
}

function syncControlLabels() {
  updateSliderValue('intensity', state.intensity);
  updateSliderValue('sparkle', state.sparkle);
  updateSliderValue('glow', state.glow);
  updateSliderValue('backdrop', state.backdrop);
  dom.activeFilterLabel.textContent = FILTER_META[state.filter].label;
}

function refreshFilterButtons() {
  Array.from(dom.filterGrid.querySelectorAll('[data-filter]')).forEach((button) => {
    button.classList.toggle('is-active', button.dataset.filter === state.filter);
  });
}

function handleControlChange() {
  syncControlLabels();
  refreshFilterButtons();
  if (state.previewReady) {
    rebuildRenderAssets();
    setStatus('滤镜已更新', '当前参数已经应用到实时预览。', 'Preview refreshed');
  }
}

function bindControls() {
  dom.fileInput.addEventListener('change', (event) => {
    const [file] = event.target.files || [];
    processFile(file);
  });

  ['dragenter', 'dragover'].forEach((eventName) => {
    dom.uploadDropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dom.uploadDropzone.classList.add('is-dragover');
    });
  });

  ['dragleave', 'drop'].forEach((eventName) => {
    dom.uploadDropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dom.uploadDropzone.classList.remove('is-dragover');
    });
  });

  dom.uploadDropzone.addEventListener('drop', (event) => {
    const [file] = event.dataTransfer?.files || [];
    if (file) {
      dom.fileInput.files = event.dataTransfer.files;
      processFile(file);
    }
  });

  dom.filterGrid.addEventListener('click', (event) => {
    const button = event.target.closest('[data-filter]');
    if (!button) {
      return;
    }
    state.filter = button.dataset.filter;
    handleControlChange();
  });

  dom.intensityRange.addEventListener('input', () => {
    state.intensity = Number(dom.intensityRange.value) / 100;
    handleControlChange();
  });

  dom.sparkleRange.addEventListener('input', () => {
    state.sparkle = Number(dom.sparkleRange.value) / 100;
    handleControlChange();
  });

  dom.glowRange.addEventListener('input', () => {
    state.glow = Number(dom.glowRange.value) / 100;
    handleControlChange();
  });

  dom.backdropRange.addEventListener('input', () => {
    state.backdrop = Number(dom.backdropRange.value) / 100;
    handleControlChange();
  });

  dom.rerunButton.addEventListener('click', () => {
    if (state.lastFile) {
      processFile(state.lastFile);
    }
  });

  dom.downloadButton.addEventListener('click', async () => {
    if (!state.previewReady) {
      return;
    }
    renderPreview(performance.now());
    const blob = await canvasToBlob(dom.previewCanvas, 'image/png', 0.96);
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `gem-filter-${state.filter}.png`;
    link.click();
    URL.revokeObjectURL(url);
  });
}

function bootstrap() {
  setAppState('booting');
  syncControlLabels();
  refreshFilterButtons();
  drawPlaceholder(dom.previewCanvas.getContext('2d'));
  drawPlaceholder(dom.maskCanvas.getContext('2d'));
  dom.modelStatus.textContent = '连接引擎中';
  bindControls();
  preloadModel();
  state.animationFrame = requestAnimationFrame(animationLoop);
}

bootstrap();
