// ══════════════════════════════════════════════════════════
//  Nexora Labs — Obsidian Horizon & Interactive Engine v5.0
// ══════════════════════════════════════════════════════════

// ── Scroll Progress & Navbar ───────────────────────────
const navbar = document.getElementById('navbar');
const scrollBar = document.getElementById('scroll-progress');

window.addEventListener('scroll', () => {
  const scrollY = window.scrollY;
  if (navbar) navbar.classList.toggle('scrolled', scrollY > 40);
  if (scrollBar) {
    const docH = document.documentElement.scrollHeight - window.innerHeight;
    scrollBar.style.width = docH > 0 ? `${(scrollY / docH) * 100}%` : '0%';
  }
  updateActiveNavLink();
}, { passive: true });

// ── Cursor Spotlight & Card Radial Glow ────────────────
const spotlight = document.getElementById('cursorSpotlight');
document.addEventListener('mousemove', (e) => {
  if (spotlight) {
    spotlight.style.setProperty('--mx', `${e.clientX}px`);
    spotlight.style.setProperty('--my', `${e.clientY}px`);
  }
}, { passive: true });

document.querySelectorAll('.spotlight-card').forEach((card) => {
  card.addEventListener('mousemove', (e) => {
    const r = card.getBoundingClientRect();
    card.style.setProperty('--cx', `${e.clientX - r.left}px`);
    card.style.setProperty('--cy', `${e.clientY - r.top}px`);
  }, { passive: true });
});

// ── Hamburger Menu ─────────────────────────────────────
const hamburger = document.getElementById('hamburger');
const navLinks = document.getElementById('navLinks');
if (hamburger && navLinks) {
  hamburger.addEventListener('click', () => {
    navLinks.classList.toggle('open');
    hamburger.classList.toggle('active');
  });
  navLinks.querySelectorAll('.nav-link').forEach((link) => {
    link.addEventListener('click', () => {
      navLinks.classList.remove('open');
      hamburger.classList.remove('active');
    });
  });
}

// ── Active Nav Link Highlight ──────────────────────────
function updateActiveNavLink() {
  const sections = document.querySelectorAll('section[id]');
  if (!sections.length) return;
  const scrollY = window.scrollY + 130;
  sections.forEach((sec) => {
    const top = sec.offsetTop;
    const bottom = top + sec.offsetHeight;
    const id = sec.getAttribute('id');
    const link = document.querySelector(`.nav-link[href="#${id}"]`);
    if (link && scrollY >= top && scrollY <= bottom) {
      document.querySelectorAll('.nav-link[href^="#"]').forEach((l) => l.classList.remove('active'));
      link.classList.add('active');
    }
  });
}

// ── AOS Scroll Observer ────────────────────────────────
function initAOS() {
  const els = document.querySelectorAll('[data-aos]');
  if (!els.length) return;
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        const delay = parseInt(entry.target.dataset.aosDelay || 0, 10);
        setTimeout(() => entry.target.classList.add('aos-animate'), delay);
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.08, rootMargin: '0px 0px -24px 0px' });
  els.forEach((el) => observer.observe(el));
}
initAOS();

// ── 3D Monochrome Grooved Horizon & Starlight Canvas ───
(function initHorizonCanvas() {
  const canvas = document.getElementById('bg-canvas');
  if (!canvas) return;

  const isHome = Boolean(document.querySelector('.hero'));
  let targetMouseX = 0;
  let targetMouseY = 0;
  let smoothMouseX = 0;
  let smoothMouseY = 0;

  window.addEventListener('mousemove', (e) => {
    targetMouseX = (e.clientX / window.innerWidth - 0.5) * 2;
    targetMouseY = (e.clientY / window.innerHeight - 0.5) * 2;
  }, { passive: true });

  const gl = canvas.getContext('webgl', { alpha: true, antialias: true, powerPreference: 'high-performance' })
          || canvas.getContext('experimental-webgl', { alpha: true, antialias: true });

  if (!gl) {
    initFallback2D(canvas, isHome);
    return;
  }

  function compileShader(type, source) {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, source);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      console.warn('[Horizon Shader]', gl.getShaderInfoLog(sh));
      gl.deleteShader(sh);
      return null;
    }
    return sh;
  }

  function createProgram(vsSource, fsSource) {
    const vs = compileShader(gl.VERTEX_SHADER, vsSource);
    const fs = compileShader(gl.FRAGMENT_SHADER, fsSource);
    if (!vs || !fs) return null;
    const prog = gl.createProgram();
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
      console.warn('[Horizon Program]', gl.getProgramInfoLog(prog));
      return null;
    }
    return prog;
  }

  // ── 1. Sky Streaks & Stars Program ──
  const streakVS = `
    attribute vec2 aPos;
    attribute float aAlpha;
    varying float vAlpha;
    void main() {
      vAlpha = aAlpha;
      gl_Position = vec4(aPos, 0.0, 1.0);
      gl_PointSize = 2.0;
    }
  `;
  const streakFS = `
    precision mediump float;
    uniform float uFade;
    varying float vAlpha;
    void main() {
      gl_FragColor = vec4(1.0, 1.0, 1.0, vAlpha * uFade);
    }
  `;

  // ── 2. 3D Sculpted Grooved Dune Horizon Program ──
  const terrainVS = `
    precision highp float;
    attribute vec2 aUV;
    uniform float uTime;
    uniform vec2 uMouse;
    uniform float uAspect;

    varying vec3 vWorldPos;
    varying vec3 vMacroNormal;
    varying float vHeight;
    varying float vEdge;

    float calcElevation(float wx, float z, float t) {
      float ax = abs(wx / (0.42 + 0.56 * z));
      float wing = smoothstep(0.18, 1.48, ax);
      float wall = pow(wing, 1.62) * 1.68;

      // Graceful undulating wave along the flanks
      float wave = 1.0 + 0.24 * sin(z * 0.52 - 0.65 + t * 0.22);

      // Subtle foreground/midground secondary mound on the right (echoes reference silhouette)
      float knoll = 0.25 * exp(-pow((ax - 0.56) / 0.22, 2.0))
                         * exp(-pow((z - 1.95) / 0.65, 2.0))
                         * smoothstep(0.0, 0.35, wx);

      // Gentle valley floor curve
      float floorBreath = 0.015 * sin(z * 1.1 - t * 0.35) * (1.0 - wing);
      return wall * wave + knoll + floorBreath;
    }

    void main() {
      float u = aUV.x;
      float v = aUV.y;
      float z = mix(0.95, 9.5, pow(v, 1.42));
      float spread = max(1.42, 1.15 * uAspect);
      float wx = u * z * spread;

      float wy = calcElevation(wx, z, uTime);

      // Macro surface normal via finite differences
      float eps = 0.045;
      float hx = calcElevation(wx + eps, z, uTime) - calcElevation(wx - eps, z, uTime);
      float hz = calcElevation(wx, z + eps, uTime) - calcElevation(wx, z - eps, uTime);
      vec3 macroN = normalize(vec3(-hx / (2.0 * eps), 1.0, -hz / (2.0 * eps)));

      vWorldPos = vec3(wx, wy, z);
      vMacroNormal = macroN;
      vHeight = wy;
      vEdge = abs(u);

      // Camera view transform
      float camX = uMouse.x * 0.09;
      float camY = 0.76 - uMouse.y * 0.04;
      vec3 rel = vec3(wx - camX, wy - camY, z);

      float focal = 1.38;
      float xClip = (rel.x * focal) / (rel.z * max(0.85, uAspect * 0.68));
      float yClip = (rel.y * focal) / rel.z + 0.06;
      float depthNdc = clamp((z - 0.9) / 8.8, 0.0, 1.0) * 2.0 - 1.0;

      gl_Position = vec4(xClip, yClip, depthNdc, 1.0);
    }
  `;

  const terrainFS = `
    precision highp float;
    uniform float uTime;
    uniform float uFade;

    varying vec3 vWorldPos;
    varying vec3 vMacroNormal;
    varying float vHeight;
    varying float vEdge;

    void main() {
      float wx = vWorldPos.x;
      float z = vWorldPos.z;
      vec3 macroN = normalize(vMacroNormal);

      // High-precision perspective longitudinal milled grooves
      float perspectiveCoord = (wx / (0.20 + 0.80 * z)) * 58.0;
      float contourBend = sign(wx) * vHeight * 2.15;
      float gCoord = perspectiveCoord + contourBend;

      float gWave = sin(gCoord);
      float gSlope = cos(gCoord);

      // Smooth mip attenuation at far horizon so grooves never shimmer
      float mip = exp(-z * 0.19);
      vec3 N = normalize(macroN + vec3(gSlope * 0.56 * mip, 0.0, 0.0));

      // View vector
      vec3 V = normalize(vec3(-wx * 0.25, 0.85 - vHeight, -z));

      // Center horizon light source behind the emblem
      vec3 L1 = normalize(vec3(-wx * 0.48, 1.15 - vHeight * 0.25, 4.4 - z * 0.35));
      vec3 H1 = normalize(L1 + V);

      float diff = max(dot(N, L1), 0.0);
      float spec = pow(max(dot(N, H1), 0.0), 22.0);

      // Grazing silver rim illumination along sweeping left & right dune ridges
      float fresnel = pow(1.0 - max(dot(macroN, V), 0.0), 2.3);
      float crestRim = fresnel * smoothstep(0.08, 1.4, vHeight) * 0.62;

      // Center floor radial spotlight under the vertical light beam
      float centerSpot = exp(-pow(wx / (0.55 + 0.22 * z), 2.0)) * exp(-pow((z - 3.6) / 2.8, 2.0));

      // Groove trough contrast
      float grooveContrast = mix(1.0, 0.46 + 0.54 * (gWave * 0.5 + 0.5), mip);

      // Monochrome luminance synthesis
      float baseAlbedo = 0.025;
      float lum = baseAlbedo
                + diff * 0.28 * grooveContrast
                + spec * 0.42 * mip
                + centerSpot * 0.26 * grooveContrast
                + crestRim * (0.65 + 0.35 * grooveContrast);

      // Atmospheric depth & vignette fade into pure obsidian #020203
      float distFog = exp(-max(0.0, z - 2.6) * 0.28);
      float nearVignette = smoothstep(0.85, 1.55, z);
      float sideVignette = 1.0 - smoothstep(0.82, 1.05, vEdge) * 0.48;

      lum *= distFog * (0.62 + 0.38 * nearVignette) * sideVignette;

      // Subtle horizon glow band where the vertical beam hits the floor
      float horizonGlow = exp(-pow(wx / 0.85, 2.0)) * exp(-pow((z - 6.8) / 2.2, 2.0)) * 0.12;
      lum += horizonGlow;

      vec3 col = mix(vec3(0.008, 0.008, 0.012), vec3(0.95, 0.96, 0.99), clamp(lum, 0.0, 1.0));
      gl_FragColor = vec4(col, uFade);
    }
  `;

  const streakProg = createProgram(streakVS, streakFS);
  const terrainProg = createProgram(terrainVS, terrainFS);
  if (!streakProg || !terrainProg) {
    initFallback2D(canvas, isHome);
    return;
  }

  // ── Build Terrain Mesh Buffers ──
  const COLS = 180;
  const ROWS = 58;
  const uvs = new Float32Array((COLS + 1) * (ROWS + 1) * 2);
  let ptr = 0;
  for (let r = 0; r <= ROWS; r++) {
    const v = r / ROWS;
    for (let c = 0; c <= COLS; c++) {
      const u = (c / COLS) * 2 - 1;
      uvs[ptr++] = u;
      uvs[ptr++] = v;
    }
  }
  const indices = new Uint16Array(COLS * ROWS * 6);
  let iPtr = 0;
  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      const i0 = r * (COLS + 1) + c;
      const i1 = i0 + 1;
      const i2 = i0 + (COLS + 1);
      const i3 = i2 + 1;
      indices[iPtr++] = i0; indices[iPtr++] = i2; indices[iPtr++] = i1;
      indices[iPtr++] = i1; indices[iPtr++] = i2; indices[iPtr++] = i3;
    }
  }

  const terrainVbo = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, terrainVbo);
  gl.bufferData(gl.ARRAY_BUFFER, uvs, gl.STATIC_DRAW);

  const terrainIbo = gl.createBuffer();
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, terrainIbo);
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, indices, gl.STATIC_DRAW);

  // ── Build Falling Vertical Light Streaks & Subtle Stars ──
  const STREAK_COUNT = 16;
  const streaks = Array.from({ length: STREAK_COUNT }, () => ({
    x: (Math.random() - 0.5) * 1.9,
    y: Math.random() * 1.15 - 0.05,
    len: 0.08 + Math.random() * 0.14,
    speed: 0.06 + Math.random() * 0.12,
    alpha: 0.16 + Math.random() * 0.34,
  }));

  const STAR_COUNT = 38;
  const stars = Array.from({ length: STAR_COUNT }, () => ({
    x: (Math.random() - 0.5) * 1.96,
    y: Math.random() * 0.96 - 0.02,
    alpha: 0.08 + Math.random() * 0.25,
    phase: Math.random() * Math.PI * 2,
  }));

  const streakPosData = new Float32Array(STREAK_COUNT * 4);
  const streakAlphaData = new Float32Array(STREAK_COUNT * 2);
  const starPosData = new Float32Array(STAR_COUNT * 2);
  const starAlphaData = new Float32Array(STAR_COUNT);

  const streakPosBuf = gl.createBuffer();
  const streakAlphaBuf = gl.createBuffer();
  const starPosBuf = gl.createBuffer();
  const starAlphaBuf = gl.createBuffer();

  // Attribute / Uniform Locations
  const sPosLoc = gl.getAttribLocation(streakProg, 'aPos');
  const sAlphaLoc = gl.getAttribLocation(streakProg, 'aAlpha');
  const sFadeLoc = gl.getUniformLocation(streakProg, 'uFade');

  const tUvLoc = gl.getAttribLocation(terrainProg, 'aUV');
  const tTimeLoc = gl.getUniformLocation(terrainProg, 'uTime');
  const tMouseLoc = gl.getUniformLocation(terrainProg, 'uMouse');
  const tAspectLoc = gl.getUniformLocation(terrainProg, 'uAspect');
  const tFadeLoc = gl.getUniformLocation(terrainProg, 'uFade');

  let width = 1, height = 1, aspect = 1.6;
  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    width = Math.max(1, Math.floor(window.innerWidth * dpr));
    height = Math.max(1, Math.floor(window.innerHeight * dpr));
    canvas.width = width;
    canvas.height = height;
    aspect = width / height;
    gl.viewport(0, 0, width, height);
  }
  resize();
  window.addEventListener('resize', resize, { passive: true });

  gl.enable(gl.BLEND);
  gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);

  let lastTime = performance.now();
  function render(now) {
    const dt = Math.min(0.05, (now - lastTime) / 1000);
    lastTime = now;
    const t = now * 0.001;

    smoothMouseX += (targetMouseX - smoothMouseX) * 0.04;
    smoothMouseY += (targetMouseY - smoothMouseY) * 0.04;

    const scrollRatio = Math.min(1, window.scrollY / Math.max(1, window.innerHeight * 0.85));
    const fade = isHome ? (1.0 - scrollRatio * 0.84) : 0.24;

    gl.clearColor(0.008, 0.008, 0.012, 1.0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

    // 1. Draw subtle stars & vertical falling light streaks in upper sky
    gl.disable(gl.DEPTH_TEST);
    gl.useProgram(streakProg);
    gl.uniform1f(sFadeLoc, Math.max(0.22, fade));

    for (let i = 0; i < STAR_COUNT; i++) {
      const st = stars[i];
      starPosData[i * 2] = st.x;
      starPosData[i * 2 + 1] = st.y;
      starAlphaData[i] = st.alpha * (0.65 + 0.35 * Math.sin(t * 1.4 + st.phase));
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, starPosBuf);
    gl.bufferData(gl.ARRAY_BUFFER, starPosData, gl.DYNAMIC_DRAW);
    gl.enableVertexAttribArray(sPosLoc);
    gl.vertexAttribPointer(sPosLoc, 2, gl.FLOAT, false, 0, 0);

    gl.bindBuffer(gl.ARRAY_BUFFER, starAlphaBuf);
    gl.bufferData(gl.ARRAY_BUFFER, starAlphaData, gl.DYNAMIC_DRAW);
    gl.enableVertexAttribArray(sAlphaLoc);
    gl.vertexAttribPointer(sAlphaLoc, 1, gl.FLOAT, false, 0, 0);
    gl.drawArrays(gl.POINTS, 0, STAR_COUNT);

    for (let i = 0; i < STREAK_COUNT; i++) {
      const s = streaks[i];
      s.y -= s.speed * dt;
      if (s.y < -0.25) {
        s.y = 1.08 + Math.random() * 0.25;
        s.x = (Math.random() - 0.5) * 1.9;
      }
      streakPosData[i * 4] = s.x;
      streakPosData[i * 4 + 1] = s.y + s.len;
      streakPosData[i * 4 + 2] = s.x;
      streakPosData[i * 4 + 3] = s.y;
      streakAlphaData[i * 2] = 0.0;
      streakAlphaData[i * 2 + 1] = s.alpha;
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, streakPosBuf);
    gl.bufferData(gl.ARRAY_BUFFER, streakPosData, gl.DYNAMIC_DRAW);
    gl.vertexAttribPointer(sPosLoc, 2, gl.FLOAT, false, 0, 0);

    gl.bindBuffer(gl.ARRAY_BUFFER, streakAlphaBuf);
    gl.bufferData(gl.ARRAY_BUFFER, streakAlphaData, gl.DYNAMIC_DRAW);
    gl.vertexAttribPointer(sAlphaLoc, 1, gl.FLOAT, false, 0, 0);
    gl.drawArrays(gl.LINES, 0, STREAK_COUNT * 2);

    // 2. Draw 3D Monochrome Grooved Horizon Mesh
    gl.enable(gl.DEPTH_TEST);
    gl.useProgram(terrainProg);
    gl.uniform1f(tTimeLoc, t);
    gl.uniform2f(tMouseLoc, smoothMouseX, smoothMouseY);
    gl.uniform1f(tAspectLoc, aspect);
    gl.uniform1f(tFadeLoc, fade);

    gl.bindBuffer(gl.ARRAY_BUFFER, terrainVbo);
    gl.enableVertexAttribArray(tUvLoc);
    gl.vertexAttribPointer(tUvLoc, 2, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, terrainIbo);
    gl.drawElements(gl.TRIANGLES, indices.length, gl.UNSIGNED_SHORT, 0);

    requestAnimationFrame(render);
  }
  requestAnimationFrame(render);
})();

function initFallback2D(canvas, isHome) {
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  let W = (canvas.width = window.innerWidth);
  let H = (canvas.height = window.innerHeight);

  const streaks = Array.from({ length: 16 }, () => ({
    x: Math.random() * W,
    y: Math.random() * H * 0.65,
    len: 35 + Math.random() * 65,
    speed: 24 + Math.random() * 40,
    alpha: 0.14 + Math.random() * 0.3,
  }));

  window.addEventListener('resize', () => {
    W = canvas.width = window.innerWidth;
    H = canvas.height = window.innerHeight;
  }, { passive: true });

  let last = performance.now();
  function draw(now) {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    const scrollRatio = Math.min(1, window.scrollY / Math.max(1, window.innerHeight * 0.85));
    const fade = isHome ? (1 - scrollRatio * 0.82) : 0.25;

    ctx.fillStyle = '#020203';
    ctx.fillRect(0, 0, W, H);

    // Subtle vertical light streaks
    streaks.forEach((s) => {
      s.y += s.speed * dt;
      if (s.y - s.len > H * 0.72) {
        s.y = -10;
        s.x = Math.random() * W;
      }
      const g = ctx.createLinearGradient(s.x, s.y - s.len, s.x, s.y);
      g.addColorStop(0, 'rgba(255,255,255,0)');
      g.addColorStop(1, `rgba(255,255,255,${s.alpha * fade})`);
      ctx.strokeStyle = g;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(s.x, s.y - s.len);
      ctx.lineTo(s.x, s.y);
      ctx.stroke();
    });

    // Perspective horizon lines
    const horizonY = H * 0.56;
    const cx = W * 0.5;
    const glow = ctx.createRadialGradient(cx, horizonY, 10, cx, horizonY, W * 0.45);
    glow.addColorStop(0, `rgba(255,255,255,${0.16 * fade})`);
    glow.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = glow;
    ctx.fillRect(0, horizonY - W * 0.3, W, W * 0.6);

    ctx.strokeStyle = `rgba(255,255,255,${0.12 * fade})`;
    ctx.lineWidth = 1;
    for (let i = -24; i <= 24; i++) {
      ctx.beginPath();
      ctx.moveTo(cx + i * 6, horizonY + 18);
      ctx.lineTo(cx + i * (W / 24), H);
      ctx.stroke();
    }
    requestAnimationFrame(draw);
  }
  requestAnimationFrame(draw);
}

// ── Studio Command Console Tabs ────────────────────────
document.querySelectorAll('.console-tab').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.console-tab').forEach((b) => b.classList.remove('active'));
    document.querySelectorAll('.console-panel').forEach((p) => p.classList.remove('active'));
    btn.classList.add('active');
    const panel = document.getElementById('console-' + btn.dataset.console);
    if (panel) panel.classList.add('active');
  });
});

// ── Counter Animation ──────────────────────────────────
(function initCounters() {
  const counters = document.querySelectorAll('.counter');
  if (!counters.length) return;
  const obs = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        const el = entry.target;
        const target = parseInt(el.dataset.target, 10);
        let current = 0;
        const step = Math.max(1, target / 35);
        const timer = setInterval(() => {
          current += step;
          if (current >= target) {
            el.textContent = target;
            clearInterval(timer);
          } else {
            el.textContent = Math.floor(current);
          }
        }, 32);
        obs.unobserve(el);
      }
    });
  }, { threshold: 0.4 });
  counters.forEach((c) => obs.observe(c));
})();

// ── 3D Tilt Effect ─────────────────────────────────────
document.querySelectorAll('[data-tilt]').forEach((card) => {
  card.addEventListener('mousemove', (e) => {
    const r = card.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width - 0.5;
    const y = (e.clientY - r.top) / r.height - 0.5;
    card.style.transform = `translateY(-5px) perspective(900px) rotateX(${-y * 6}deg) rotateY(${x * 6}deg)`;
  });
  card.addEventListener('mouseleave', () => { card.style.transform = ''; });
});

// ── Interactive Scope & Quote Estimator ────────────────
(function initEstimator() {
  const totalEl = document.getElementById('est-total');
  if (!totalEl) return;

  const state = {
    service: 'Web Development',
    base: 2999,
    tier: 'Starter',
    mult: 1,
    days: '5–7 Days',
    budget: 'Starter (From Rs. 2,999)',
    timeline: '1-2 weeks',
    addons: new Map(),
  };

  function renderEstimate() {
    let addonSum = 0;
    const addonNames = [];
    state.addons.forEach((cost, name) => {
      addonSum += cost;
      addonNames.push(name);
    });
    const total = Math.round(state.base * state.mult) + addonSum;
    totalEl.textContent = '₹' + total.toLocaleString('en-IN');
    document.getElementById('est-sum-service').textContent = state.service;
    document.getElementById('est-sum-tier').textContent = state.tier;
    document.getElementById('est-sum-time').textContent = state.days;
    document.getElementById('est-sum-addons').textContent = addonNames.length ? addonNames.join(', ') : 'None';

    const orderBtn = document.getElementById('est-order-btn');
    const summaryText = `Scope Estimate: ${state.service} (${state.tier} Tier)` +
      (addonNames.length ? ` + Add-ons: ${addonNames.join(', ')}` : '') +
      ` — Est. ₹${total.toLocaleString('en-IN')}`;
    const q = new URLSearchParams({
      service: state.service,
      budget: state.budget,
      timeline: state.timeline,
      details: summaryText,
    });
    orderBtn.href = `/order?${q.toString()}`;
  }

  document.querySelectorAll('#est-services .est-pill').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#est-services .est-pill').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      state.service = btn.dataset.service;
      state.base = parseInt(btn.dataset.base, 10);
      renderEstimate();
    });
  });

  document.querySelectorAll('#est-tiers .est-pill').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#est-tiers .est-pill').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      state.tier = btn.dataset.tier;
      state.mult = parseFloat(btn.dataset.mult);
      state.days = btn.dataset.days;
      state.budget = btn.dataset.budget;
      state.timeline = btn.dataset.timeline;
      renderEstimate();
    });
  });

  document.querySelectorAll('#est-addons .est-pill').forEach((btn) => {
    btn.addEventListener('click', () => {
      const name = btn.dataset.addon;
      const cost = parseInt(btn.dataset.cost, 10);
      btn.classList.toggle('active');
      if (state.addons.has(name)) state.addons.delete(name);
      else state.addons.set(name, cost);
      renderEstimate();
    });
  });

  renderEstimate();
})();

// ── Portfolio Filters & Demo Chatbot ───────────────────
document.querySelectorAll('.filter-tab').forEach((tab) => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.filter-tab').forEach((t) => t.classList.remove('active'));
    tab.classList.add('active');
    const f = tab.dataset.filter;
    document.querySelectorAll('.portfolio-card').forEach((card) => {
      card.classList.toggle('hidden', f !== 'all' && card.dataset.category !== f);
    });
  });
});

window.triggerDemoBot = function (topic) {
  const userEl = document.getElementById('demo-user-msg');
  const botEl = document.getElementById('demo-bot-reply');
  if (!userEl || !botEl) return;
  const responses = {
    leads: ['How do you capture leads?', 'Our AI bot qualifies visitor budget & service needs and saves them straight into your Admin Dashboard!'],
    whatsapp: ['Do you integrate WhatsApp?', 'Yes! Instant WhatsApp & Gmail alerts trigger whenever a customer submits an enquiry or order.'],
    pricing: ['How fast is delivery?', 'Most AI chatbots & landing pages launch within 5–10 days with live progress tracking.'],
  };
  const [q, a] = responses[topic] || responses.leads;
  userEl.textContent = q;
  botEl.textContent = a;
};

// ── Portfolio Blueprint Specs Modal ────────────────────
const DEMO_SPECS = {
  coaching: {
    tag: 'WEB PLATFORM BLUEPRINT',
    title: 'Coaching Institute Portal',
    desc: 'Built for coaching centers & academies looking to convert online traffic into batch admissions.',
    features: [
      'Dynamic Course & Batch Schedule Showcase',
      'Instant Admission Enquiry & Callback Form',
      'Mobile-First Student Portal & Notes Section',
      'Admin Management Panel with Lead Alerts'
    ],
    eta: 'Typical Delivery: 7–12 Days',
    service: 'Web Development',
  },
  ecom: {
    tag: 'COMMERCE BLUEPRINT',
    title: 'Modern E-Commerce Store',
    desc: 'Fast, responsive storefront engineered for product discovery, smooth checkout, and customer order tracking.',
    features: [
      'Category Filtering & Live Product Search',
      'Persistent Cart & Streamlined Order Flow',
      'Real-Time Order Tracking Portal (NL-ID)',
      'Inventory & Payment Status Admin Table'
    ],
    eta: 'Typical Delivery: 10–18 Days',
    service: 'Web Development',
  },
  ai: {
    tag: 'AI AUTOMATION BLUEPRINT',
    title: 'AI Chatbot & Lead Engine',
    desc: '24/7 conversational AI trained on your business knowledge to capture qualified leads automatically.',
    features: [
      'Custom Branded Chat Widget for Any Website',
      'Automated Lead Qualification & CRM Sync',
      'Instant Email & WhatsApp Notifications',
      'Analytics Dashboard for Query Insights'
    ],
    eta: 'Typical Delivery: 5–10 Days',
    service: 'AI & Automation',
  },
  dash: {
    tag: 'CONTROL CENTER BLUEPRINT',
    title: 'Executive Business Dashboard',
    desc: 'Private role-based SaaS control room for orders, projects, client records, and monthly revenue.',
    features: [
      'Multi-Admin Authentication & Shared Data',
      'Interactive Revenue Charts & KPI Rings',
      'Kanban Project Board & Work List Timers',
      'One-Click CSV Export & Settings Console'
    ],
    eta: 'Typical Delivery: 12–21 Days',
    service: 'AI & Automation',
  },
};

window.openDemoModal = function (key) {
  const d = DEMO_SPECS[key];
  const overlay = document.getElementById('demoModalOverlay');
  if (!d || !overlay) return;
  document.getElementById('dm-tag').textContent = d.tag;
  document.getElementById('dm-title').textContent = d.title;
  document.getElementById('dm-desc').textContent = d.desc;
  document.getElementById('dm-eta').textContent = d.eta;
  document.getElementById('dm-order').href = `/order?service=${encodeURIComponent(d.service)}`;
  document.getElementById('dm-features').innerHTML = d.features
    .map((f) => `<li style="display:flex;gap:0.5rem;align-items:center;"><span style="color:#ffffff;">✓</span><span>${f}</span></li>`)
    .join('');
  overlay.classList.add('open');
};

window.closeDemoModal = function () {
  const overlay = document.getElementById('demoModalOverlay');
  if (overlay) overlay.classList.remove('open');
};

const demoOverlay = document.getElementById('demoModalOverlay');
if (demoOverlay) {
  demoOverlay.addEventListener('click', (e) => {
    if (e.target === demoOverlay) closeDemoModal();
  });
}

// ── Interactive 5-Step Process Switcher ────────────────
const PROCESS_DETAILS = [
  { tag: 'STAGE 01 • ENQUIRY & DISCOVERY', title: 'Consultation within 24 Hours', desc: 'Send your project requirements via our Enquiry portal. Our team reviews scope, suggests the ideal stack, and connects with you by email or phone.', cta: 'Open Enquiry →', href: '/enquiry' },
  { tag: 'STAGE 02 • ORDER APPLICATION', title: 'Instant Order ID Generation', desc: 'Apply in the Order Portal with budget and timeline preferences. You get a unique tracking ID (e.g. NL-842190) immediately.', cta: 'Place Order →', href: '/order' },
  { tag: 'STAGE 03 • APPROVAL & ETA', title: 'Confirmed Delivery Timeline', desc: 'Once approved, your project enters our active Work List and receives an official Expected Completion Date visible in My Orders.', cta: 'View My Orders →', href: '/track' },
  { tag: 'STAGE 04 • SPRINT BUILD', title: 'Live Build & Team Notes', desc: 'We engineer, test, and push milestone updates directly to your tracker card with transparent team notes.', cta: 'Track Progress →', href: '/track' },
  { tag: 'STAGE 05 • PRODUCTION LAUNCH', title: 'Deployment & Ongoing Support', desc: 'Final QA checks, live deployment, handover of source/assets, and continued technical support.', cta: 'Launch With Us →', href: '/order' },
];

document.querySelectorAll('.process-step[data-step]').forEach((stepEl) => {
  stepEl.addEventListener('click', () => {
    const d = PROCESS_DETAILS[parseInt(stepEl.dataset.step, 10)];
    if (!d) return;
    document.querySelectorAll('.process-step').forEach((s) => s.classList.remove('active'));
    stepEl.classList.add('active');
    document.getElementById('pd-tag').textContent = d.tag;
    document.getElementById('pd-title').textContent = d.title;
    document.getElementById('pd-desc').textContent = d.desc;
    const cta = document.getElementById('pd-cta');
    cta.textContent = d.cta;
    cta.href = d.href;
  });
});

// ── FAQ Accordion ──────────────────────────────────────
document.querySelectorAll('.faq-question').forEach((btn) => {
  btn.addEventListener('click', () => {
    const item = btn.closest('.faq-item');
    const wasOpen = item.classList.contains('open');
    document.querySelectorAll('.faq-item').forEach((i) => i.classList.remove('open'));
    if (!wasOpen) item.classList.add('open');
  });
});

// ── Floating Quick Assistant ───────────────────────────
window.toggleNxDrawer = function () {
  const drawer = document.getElementById('nxDrawer');
  if (drawer) drawer.classList.toggle('open');
};

const fabTrackForm = document.getElementById('fab-track-form');
if (fabTrackForm) {
  fabTrackForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const val = document.getElementById('fab-track-id').value.trim().toUpperCase();
    if (val) window.location.href = `/track?id=${encodeURIComponent(val)}`;
  });
}

// ── Pre-fill Forms from URL Query Params ───────────────
const urlParams = new URLSearchParams(window.location.search);

function preselectByValue(elId, val) {
  const sel = document.getElementById(elId);
  if (!sel || !val) return;
  for (const opt of sel.options) {
    if (opt.value.toLowerCase() === val.toLowerCase()) {
      opt.selected = true;
      break;
    }
  }
}

preselectByValue('service', urlParams.get('service'));
preselectByValue('budget', urlParams.get('budget'));
preselectByValue('timeline', urlParams.get('timeline'));

const detailsParam = urlParams.get('details');
const detailsBox = document.getElementById('projectDetails');
if (detailsParam && detailsBox && !detailsBox.value) {
  detailsBox.value = detailsParam + '\n\nAdditional Requirements:\n';
}

// ── Generic AJAX Form Handler ──────────────────────────
function initAjaxForm(formId, endpoint, onSuccess) {
  const form = document.getElementById(formId);
  if (!form) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = form.querySelector('button[type="submit"]');
    const alertEl = form.querySelector('.alert');
    const origLabel = btn.dataset.label || btn.innerHTML;

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Submitting...';

    const payload = Object.fromEntries(new FormData(form));

    try {
      const res = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const json = await res.json();

      if (alertEl) {
        alertEl.style.display = 'block';
        alertEl.className = 'alert ' + (json.success ? 'success' : 'error');
        alertEl.textContent = json.message;
        alertEl.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }

      if (json.success) {
        form.reset();
        if (onSuccess) onSuccess(json);
      }
    } catch {
      if (alertEl) {
        alertEl.style.display = 'block';
        alertEl.className = 'alert error';
        alertEl.textContent = 'Network error. Please try again.';
      }
    } finally {
      btn.disabled = false;
      btn.innerHTML = origLabel;
    }
  });
}

initAjaxForm('enquiry-form', '/api/enquiry');
initAjaxForm('order-form', '/api/order', (json) => {
  const orderResult = document.getElementById('order-result');
  if (orderResult && json.orderId) {
    orderResult.style.display = 'block';
    document.getElementById('result-order-id').textContent = json.orderId;
    const trackLink = document.getElementById('result-track-link');
    if (trackLink) trackLink.href = `/track?id=${encodeURIComponent(json.orderId)}`;
    orderResult.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }
});

// ── Copy Helper for Subpages ───────────────────────────
window.copyText = function (text, btnEl) {
  navigator.clipboard?.writeText(text).then(() => {
    if (!btnEl) return;
    const orig = btnEl.textContent;
    btnEl.textContent = 'Copied ✓';
    setTimeout(() => { btnEl.textContent = orig; }, 1600);
  });
};

// ── Order Tracker ──────────────────────────────────────
const trackForm = document.getElementById('track-form');
async function fetchOrderById(orderId) {
  const resultEl = document.getElementById('track-result');
  if (!resultEl || !orderId) return;
  try {
    const res = await fetch(`/api/order/track/${encodeURIComponent(orderId)}`);
    const json = await res.json();
    renderSingleOrder(json, resultEl);
  } catch {
    renderSingleOrder({ success: false, message: 'Network error fetching order.' }, resultEl);
  }
}

if (trackForm) {
  trackForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const orderId = document.getElementById('track-id').value.trim().toUpperCase();
    if (!orderId) return;
    const btn = trackForm.querySelector('button');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>';
    await fetchOrderById(orderId);
    btn.disabled = false;
    btn.textContent = 'Track Order';
  });

  const idParam = urlParams.get('id');
  if (idParam) {
    document.getElementById('track-id').value = idParam.toUpperCase();
    fetchOrderById(idParam.toUpperCase());
  }
}

function buildOrderCardHTML(o) {
  const statuses = ['pending', 'accepted', 'inprogress', 'completed'];
  const statusLabels = {
    pending: 'Order Submitted (Pending Review)',
    accepted: 'Accepted & Added to Work List',
    inprogress: 'Development In Progress',
    completed: 'Project Completed'
  };
  const isRejected = o.status === 'rejected';
  const curIdx = statuses.indexOf(o.status);
  const progressPct = isRejected ? 0 : Math.max(25, (curIdx + 1) * 25);

  const timelineHTML = isRejected
    ? `<p style="color:var(--red);margin-top:0.8rem;">This order could not be accepted. Please contact our team for details.</p>`
    : statuses.map((s, i) => `
      <div class="timeline-step">
        <div class="timeline-dot ${i < curIdx ? 'done' : i === curIdx ? 'active' : ''}"></div>
        <div>
          <h4 style="font-size:0.9rem;color:var(--text-primary);">${statusLabels[s]}</h4>
          <p style="font-size:0.8rem;color:var(--text-secondary);">${i < curIdx ? 'Completed ✓' : i === curIdx ? 'Current Stage' : 'Upcoming'}</p>
        </div>
      </div>
    `).join('');

  const dateStr = o.expected_completion_date
    ? new Date(o.expected_completion_date).toLocaleDateString('en-IN', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })
    : null;

  return `
    <div style="display:flex;justify-content:space-between;align-items:start;flex-wrap:wrap;gap:1rem;margin-bottom:1rem;">
      <div>
        <h3 class="mono" style="font-size:1.08rem;color:#ffffff;">Order #${o.order_id}</h3>
        <p style="color:var(--text-secondary);font-size:0.86rem;margin-top:0.2rem;">Customer: <strong style="color:var(--text-primary);">${o.name}</strong> • Service: <strong style="color:var(--text-primary);">${o.service}</strong></p>
      </div>
      <span class="badge badge-${o.status}">${o.status.toUpperCase()}</span>
    </div>

    ${!isRejected ? `
      <div style="margin-bottom:1.15rem;">
        <div style="display:flex;justify-content:space-between;font-size:0.75rem;color:var(--text-muted);margin-bottom:0.35rem;">
          <span>Delivery Progress</span>
          <span class="mono" style="color:#ffffff;">${progressPct}%</span>
        </div>
        <div style="height:6px;background:rgba(255,255,255,0.08);border-radius:99px;overflow:hidden;">
          <div style="height:100%;width:${progressPct}%;background:linear-gradient(90deg,#a1a1aa,#ffffff);border-radius:99px;"></div>
        </div>
      </div>
    ` : ''}

    ${dateStr ? `
      <div style="background:rgba(52,211,153,0.08);border:1px solid rgba(52,211,153,0.28);border-radius:10px;padding:1rem;margin-bottom:1.1rem;">
        <p style="color:var(--green);font-weight:600;font-size:0.82rem;text-transform:uppercase;letter-spacing:0.05em;">Expected Project Completion Date</p>
        <p style="font-size:1.05rem;font-weight:700;margin-top:0.25rem;color:var(--text-primary);">${dateStr}</p>
      </div>
    ` : `<p style="color:var(--text-secondary);margin-bottom:1.1rem;font-size:0.86rem;">Expected completion date will appear here once Nexora Labs accepts your order.</p>`}

    ${o.admin_notes ? `
      <div style="background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.16);border-radius:10px;padding:1rem;margin-bottom:1.1rem;">
        <p style="color:#ffffff;font-size:0.8rem;font-weight:700;text-transform:uppercase;letter-spacing:0.05em;">Team Notes</p>
        <p style="font-size:0.88rem;margin-top:0.25rem;color:var(--text-primary);">${o.admin_notes}</p>
      </div>
    ` : ''}

    <div class="timeline">${timelineHTML}</div>
  `;
}

function renderSingleOrder(json, resultEl) {
  resultEl.classList.add('show');
  if (!json.success) {
    resultEl.innerHTML = `<p style="color:var(--red);">${json.message}</p>`;
    return;
  }
  resultEl.innerHTML = buildOrderCardHTML(json.data);
}

// ── Customer Order List Lookup by Email ────────────────
const emailTrackForm = document.getElementById('email-track-form');
if (emailTrackForm) {
  emailTrackForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = document.getElementById('customer-email').value.trim();
    const listEl = document.getElementById('customer-orders-list');
    if (!email || !listEl) return;

    const btn = emailTrackForm.querySelector('button');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>';

    listEl.style.display = 'block';
    listEl.innerHTML = '<p style="color:var(--text-secondary);">Loading your orders...</p>';

    try {
      const res = await fetch(`/api/orders/customer?email=${encodeURIComponent(email)}`);
      const json = await res.json();
      if (!json.success || !json.orders.length) {
        listEl.innerHTML = `<p style="color:var(--text-secondary);">No orders found for <strong style="color:#ffffff;">${email}</strong>.</p>`;
      } else {
        listEl.innerHTML = json.orders.map((o) => `
          <div style="margin-top:1.2rem;padding:1.5rem;background:rgba(12,12,15,0.88);border:1px solid var(--glass-border);border-radius:12px;">
            ${buildOrderCardHTML(o)}
          </div>
        `).join('');
      }
    } catch {
      listEl.innerHTML = '<p style="color:var(--red);">Network error loading orders.</p>';
    } finally {
      btn.disabled = false;
      btn.textContent = 'Load My Orders';
    }
  });
}

// ── Smooth Anchor Scroll ───────────────────────────────
document.querySelectorAll('a[href^="#"]').forEach((a) => {
  a.addEventListener('click', (e) => {
    const target = document.querySelector(a.getAttribute('href'));
    if (target) {
      e.preventDefault();
      window.scrollTo({ top: target.getBoundingClientRect().top + window.scrollY - 76, behavior: 'smooth' });
    }
  });
});
