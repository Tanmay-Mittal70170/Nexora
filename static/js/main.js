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

// ── Hamburger Menu & Services Dropdown ─────────────────
const hamburger = document.getElementById('hamburger');
const navLinks = document.getElementById('navLinks');
const servicesDropdown = document.getElementById('navServicesDropdown');
const servicesToggle = document.getElementById('navServicesBtn');

if (servicesDropdown && servicesToggle) {
  servicesToggle.addEventListener('click', (e) => {
    e.preventDefault();
    e.stopPropagation();
    const isOpen = servicesDropdown.classList.toggle('open');
    servicesToggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
  });
  document.addEventListener('click', (e) => {
    if (!servicesDropdown.contains(e.target)) {
      servicesDropdown.classList.remove('open');
      servicesToggle.setAttribute('aria-expanded', 'false');
    }
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      servicesDropdown.classList.remove('open');
      servicesToggle.setAttribute('aria-expanded', 'false');
    }
  });
}

if (hamburger && navLinks) {
  hamburger.addEventListener('click', () => {
    const isOpen = navLinks.classList.toggle('open');
    hamburger.classList.toggle('active', isOpen);
    hamburger.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
  });
  navLinks.querySelectorAll('a.nav-link, .nav-dropdown-item').forEach((link) => {
    link.addEventListener('click', () => {
      navLinks.classList.remove('open');
      hamburger.classList.remove('active');
      hamburger.setAttribute('aria-expanded', 'false');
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

// ── 3D Cyberdeck Dual Grooved Horizon & Starlight Canvas ───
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
    varying float vX;
    void main() {
      vAlpha = aAlpha;
      vX = aPos.x;
      gl_Position = vec4(aPos, 0.0, 1.0);
      gl_PointSize = 2.0;
    }
  `;
  const streakFS = `
    precision mediump float;
    uniform float uFade;
    varying float vAlpha;
    varying float vX;
    void main() {
      vec3 cyanCol = vec3(0.220, 0.741, 0.973);
      vec3 limeCol = vec3(0.984, 0.749, 0.141);
      vec3 tint = mix(cyanCol, limeCol, smoothstep(-0.75, 0.75, vX) * 0.65);
      gl_FragColor = vec4(tint, vAlpha * uFade);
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

      // Atmospheric depth & vignette fade into Cyber Void #040711
      float distFog = exp(-max(0.0, z - 2.6) * 0.28);
      float nearVignette = smoothstep(0.85, 1.55, z);
      float sideVignette = 1.0 - smoothstep(0.82, 1.05, vEdge) * 0.48;

      lum *= distFog * (0.62 + 0.38 * nearVignette) * sideVignette;

      // Subtle horizon glow band where the vertical beam hits the floor
      float horizonGlow = exp(-pow(wx / 0.85, 2.0)) * exp(-pow((z - 6.8) / 2.2, 2.0)) * 0.14;
      lum += horizonGlow;

      vec3 voidCol = vec3(0.016, 0.027, 0.067);
      vec3 cyanDeep = vec3(0.015, 0.260, 0.520);
      vec3 cyanBright = vec3(0.220, 0.741, 0.973);
      vec3 limeRim = vec3(0.984, 0.749, 0.141);

      float rimBlend = clamp(crestRim * 1.45 + smoothstep(0.35, 1.35, abs(wx)) * 0.22, 0.0, 0.62);
      vec3 ridgeCol = mix(cyanDeep, cyanBright, smoothstep(0.14, 0.72, lum));
      ridgeCol = mix(ridgeCol, limeRim, rimBlend * smoothstep(0.12, 0.65, lum));
      vec3 col = mix(voidCol, ridgeCol, clamp(lum * 1.18, 0.0, 1.0));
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

    gl.clearColor(0.016, 0.027, 0.067, 1.0);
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

    ctx.fillStyle = '#040711';
    ctx.fillRect(0, 0, W, H);

    // Subtle vertical light streaks (Cyberdeck Dual cyan/lime)
    streaks.forEach((s, idx) => {
      s.y += s.speed * dt;
      if (s.y - s.len > H * 0.72) {
        s.y = -10;
        s.x = Math.random() * W;
      }
      const g = ctx.createLinearGradient(s.x, s.y - s.len, s.x, s.y);
      const isLime = idx % 3 === 0;
      g.addColorStop(0, isLime ? 'rgba(251,191,36,0)' : 'rgba(14,165,233,0)');
      g.addColorStop(1, isLime ? `rgba(251,191,36,${s.alpha * fade})` : `rgba(56,189,248,${s.alpha * fade})`);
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
    glow.addColorStop(0, `rgba(14,165,233,${0.2 * fade})`);
    glow.addColorStop(0.6, `rgba(251,191,36,${0.08 * fade})`);
    glow.addColorStop(1, 'rgba(14,165,233,0)');
    ctx.fillStyle = glow;
    ctx.fillRect(0, horizonY - W * 0.3, W, W * 0.6);

    ctx.strokeStyle = `rgba(14,165,233,${0.16 * fade})`;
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
    base: 7999,
    tier: 'Starter',
    mult: 1,
    days: '5–7 Days',
    timeline: '1-2 weeks',
    addons: new Map(),
  };

  function resolveBudgetOption(total) {
    if (total <= 4999) return 'Graphic / Starter (From ₹4,999)';
    if (total <= 5999) return 'UI/UX Design (From ₹5,999)';
    if (total <= 12999) return 'Web Development (From ₹7,999)';
    return 'Pro / Full Custom (₹14,999+)';
  }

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
      budget: resolveBudgetOption(total),
      timeline: state.timeline,
      details: summaryText,
    });
    orderBtn.href = `/order?${q.toString()}`;
  }

  document.querySelectorAll('#est-services .est-pill').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (btn.disabled || btn.classList.contains('is-soon')) return;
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

// ── Portfolio Filters, Search & Demo Chatbot ───────────
(function () {
  const filterTabs = document.querySelectorAll('.filter-tab');
  const searchInput = document.getElementById('portfolioSearch');
  const countPill = document.getElementById('portfolioCountPill');
  const emptyState = document.getElementById('portfolioEmptyState');
  const resetBtn = document.getElementById('portfolioResetBtn');
  let activeFilter = 'all';

  function applyPortfolioFilters() {
    const query = (searchInput ? searchInput.value : '').trim().toLowerCase();
    const cards = document.querySelectorAll('.portfolio-card');
    let visibleCount = 0;

    cards.forEach((card) => {
      const catOk = activeFilter === 'all' || card.dataset.category === activeFilter;
      const haystack = card.dataset.search || card.textContent.toLowerCase();
      const searchOk = !query || haystack.includes(query);
      const show = catOk && searchOk;
      card.classList.toggle('hidden', !show);
      if (show) visibleCount += 1;
    });

    if (countPill) {
      countPill.textContent = `${visibleCount} shown`;
    }
    if (emptyState) {
      emptyState.classList.toggle('hidden', visibleCount > 0);
    }
  }

  filterTabs.forEach((tab) => {
    tab.addEventListener('click', () => {
      filterTabs.forEach((t) => t.classList.remove('active'));
      tab.classList.add('active');
      activeFilter = tab.dataset.filter || 'all';
      applyPortfolioFilters();
    });
  });

  if (searchInput) {
    searchInput.addEventListener('input', applyPortfolioFilters);
  }

  if (resetBtn) {
    resetBtn.addEventListener('click', () => {
      activeFilter = 'all';
      if (searchInput) searchInput.value = '';
      filterTabs.forEach((t) => t.classList.toggle('active', t.dataset.filter === 'all'));
      applyPortfolioFilters();
    });
  }
})();

// ── Always-Playing Portfolio Video Reel Controller ─────
(function () {
  const video = document.getElementById('portfolioShowcaseVideo');
  const muteBtn = document.getElementById('portfolioReelMuteBtn');
  const soundCta = document.getElementById('portfolioReelSoundCta');
  const captionEl = document.getElementById('portfolioReelCaption');
  const switchBtns = document.querySelectorAll('.reel-switch-btn');
  if (!video) return;

  let userExplicitlyMuted = false;

  function syncAudioUI() {
    const isMuted = video.muted;
    if (muteBtn) {
      muteBtn.classList.toggle('unmuted', !isMuted);
      muteBtn.classList.toggle('needs-unmute', isMuted);
      const label = muteBtn.querySelector('span');
      if (label) label.textContent = isMuted ? 'Tap for Sound' : 'Sound On';
    }
    if (soundCta) {
      soundCta.textContent = isMuted ? '🔊 Enable Audio' : '🔇 Mute Audio';
    }
  }

  function tryPlay(preferUnmuted) {
    if (preferUnmuted && !userExplicitlyMuted) {
      video.muted = false;
      video.volume = 0.85;
    }
    const p = video.play();
    if (p && typeof p.then === 'function') {
      p.then(() => {
        syncAudioUI();
      }).catch(() => {
        // Browser autoplay policy blocked unmuted audio; play muted & unmute on first tap
        video.muted = true;
        const p2 = video.play();
        if (p2 && typeof p2.catch === 'function') p2.catch(() => {});
        syncAudioUI();
      });
    } else {
      syncAudioUI();
    }
  }

  function toggleAudio() {
    if (video.muted) {
      userExplicitlyMuted = false;
      video.muted = false;
      video.volume = 0.85;
      tryPlay(true);
    } else {
      userExplicitlyMuted = true;
      video.muted = true;
      syncAudioUI();
    }
  }

  // Start playing immediately (attempt with sound, cleanly fall back to muted if browser blocks)
  tryPlay(true);

  // Automatically enable sound on first non-navigation interaction if not muted by user
  const unlockAudioOnce = (e) => {
    if (e.target && (e.target.closest('a[href]') || e.target.closest('#portfolioReelMuteBtn') || e.target.closest('#portfolioReelSoundCta'))) {
      return;
    }
    if (video.muted && !userExplicitlyMuted) {
      video.muted = false;
      video.volume = 0.85;
      tryPlay(true);
    }
    window.removeEventListener('pointerdown', unlockAudioOnce);
    window.removeEventListener('keydown', unlockAudioOnce);
  };
  window.addEventListener('pointerdown', unlockAudioOnce, { passive: true });
  window.addEventListener('keydown', unlockAudioOnce, { passive: true });

  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && video.paused) {
      tryPlay(!userExplicitlyMuted);
    }
  });

  if (muteBtn) muteBtn.addEventListener('click', toggleAudio);
  if (soundCta) soundCta.addEventListener('click', toggleAudio);
  video.addEventListener('click', toggleAudio);

  switchBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      const src = btn.dataset.src;
      const cap = btn.dataset.caption;
      if (!src) return;
      switchBtns.forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      const sourceEl = video.querySelector('source');
      if (sourceEl) {
        sourceEl.setAttribute('src', src);
      } else {
        video.src = src;
      }
      if (captionEl && cap) captionEl.textContent = cap;
      video.load();
      tryPlay(!userExplicitlyMuted);
    });
  });
})();

window.triggerDemoBot = function (topic) {
  const userEl = document.getElementById('demo-user-msg');
  const botEl = document.getElementById('demo-bot-reply');
  if (!userEl || !botEl) return;
  const responses = {
    leads: ['How do you capture leads?', 'Our upcoming AI bot qualifies visitor budget & service needs and saves them straight into your Admin Dashboard!'],
    whatsapp: ['Do you integrate WhatsApp?', 'Planned for launch: instant WhatsApp & Gmail routing whenever a customer books a table or submits an order.'],
    pricing: ['When does AI & Automation launch?', 'AI & Automation is currently marked Coming Soon (est. from ₹7,999). You can join early access via Enquiry!'],
  };
  const [q, a] = responses[topic] || responses.leads;
  userEl.textContent = q;
  botEl.textContent = a;
};

// ── Portfolio Blueprint Specs Modal ────────────────────
const DEMO_SPECS = {
  restaurant: {
    tag: 'RESTAURANT & HOSPITALITY BLUEPRINT',
    title: 'Restaurant Ordering & Table Hub',
    desc: 'Designed for restaurants, cafes, and cloud kitchens to manage digital menus, QR table bookings, and direct customer orders.',
    features: [
      'Mobile-First Digital Menu & Veg / Course Filters',
      'Instant Table Reservation & Dining Slots',
      'Direct Cart Checkout, Promo Codes & Kitchen Token Tracker',
      'Admin Order Dashboard with Final ₹ & ETA Controls'
    ],
    eta: 'Typical Delivery: 7–14 Days',
    service: 'Web Development',
    demoUrl: 'https://restaurantbynexora.ai.studio/',
  },
  ecom: {
    tag: 'COMMERCE BLUEPRINT',
    title: 'Modern E-Commerce Store',
    desc: 'Fast, responsive storefront engineered for product discovery, smooth checkout, and customer order tracking.',
    features: [
      'Category Filtering, Live Search & Price Sorting',
      'Variant Swatches, Slide-Over Bag & Coupon Checkout',
      'Real-Time Order Shipment Tracker (ID Lookup)',
      'Inventory & Payment Status Admin Table'
    ],
    eta: 'Typical Delivery: 10–18 Days',
    service: 'Web Development',
    demoUrl: 'https://ecombynexo.ai.studio/',
  },
  clinic: {
    tag: 'HEALTHCARE & CLINIC BLUEPRINT',
    title: 'Clinic & Healthcare Portal',
    desc: 'Built for clinics, dental practices, and diagnostic centers needing doctor directories, slot booking, and lab package cards.',
    features: [
      'Department Filtering & Specialist Directory',
      'Live Date & Appointment Slot Selection',
      'Preventive Health & Diagnostic Lab Packages',
      'Instant Confirmation Slip & Email Notifications'
    ],
    eta: 'Typical Delivery: 7–12 Days',
    service: 'Web Development',
    demoUrl: 'https://healthbynexora.ai.studio/',
  },
  salon: {
    tag: 'SALON, SPA & LOCAL BUSINESS BLUEPRINT',
    title: 'Salon, Spa & Local Business Site',
    desc: 'Built for salons, grooming studios, spas, and local brands with transparent rate cards, combo builders, and stylist booking.',
    features: [
      'Categorized Service Menu & Duration Display',
      'Interactive Multi-Service Combo Discount Builder',
      'Stylist / Specialist Selection & Time Slots',
      'Mobile-Responsive Booking Pass Flow'
    ],
    eta: 'Typical Delivery: 5–10 Days',
    service: 'Web Development',
    demoUrl: 'https://salonbynexora.ai.studio/',
  },
  coaching: {
    tag: 'EDUCATION & INSTITUTES BLUEPRINT',
    title: 'Coaching Institute Platform',
    desc: 'Built for coaching centers & academies looking to convert online traffic into batch admissions.',
    features: [
      'Dynamic Course & Batch Schedule Showcase (Offline & Hybrid)',
      'Interactive Scholarship & Fee Estimator',
      'Instant Demo Class & Admission Registration Slip',
      'Student Portal Preview for Mock Tests & Notes'
    ],
    eta: 'Typical Delivery: 7–12 Days',
    service: 'Web Development',
    demoUrl: 'https://coachingbynexora.ai.studio/',
  },
  startup: {
    tag: 'STARTUPS & SAAS BLUEPRINT',
    title: 'Startup & SaaS Launch Site',
    desc: 'Conversion-focused product site for SaaS tools and startups featuring interactive tours, pricing toggles, and ROI calculators.',
    features: [
      'Interactive Multi-Tab Product Architecture Tour',
      'Monthly / Annual Dynamic Pricing Toggle',
      'Team Seats & Ops ROI Hours Calculator',
      'Demo Request & Lead Capture Pipeline'
    ],
    eta: 'Typical Delivery: 7–14 Days',
    service: 'Web Development',
    demoUrl: 'https://saasbynexora.ai.studio/',
  },
  realestate: {
    tag: 'REAL ESTATE & BUILDERS BLUEPRINT',
    title: 'Real Estate & Property Portal',
    desc: 'High-trust property showcase for developers and realtors with RERA listings, budget filters, EMI planner, and site visits.',
    features: [
      'Type, Configuration (BHK) & Budget Slider Filters',
      'Shortlist / Saved Properties Counter',
      'Interactive Home Loan EMI Calculator',
      'In-Person or Video Site Visit Booking Form'
    ],
    eta: 'Typical Delivery: 10–16 Days',
    service: 'Web Development',
    demoUrl: 'https://estatebynexora.ai.studio/',
  },
  dash: {
    tag: 'CONTROL CENTER BLUEPRINT',
    title: 'Business Admin Dashboard',
    desc: 'Private role-based SaaS control room for orders, projects, client records, final ₹ quotes, and monthly revenue.',
    features: [
      'Multi-Admin Authentication & Shared Data',
      'Interactive Revenue Charts & Timeframe Toggles',
      'Kanban Project Board & Stage Controls',
      'Final Amount (₹) & Delivery ETA Assignment'
    ],
    eta: 'Typical Delivery: 12–21 Days',
    service: 'Custom Solution',
    demoUrl: '/demo/dashboard',
  },
  ai: {
    tag: 'COMING SOON • AI AUTOMATION',
    title: 'AI Chatbot & Lead Engine (Coming Soon)',
    desc: '24/7 conversational AI currently in release preparation—designed to qualify leads automatically for restaurants, stores, and service brands.',
    features: [
      'Multi-Industry Branded Chat Widget',
      'Automated Lead Qualification & Intent Extraction',
      'Live CRM & WhatsApp Webhook Payload Routing',
      'Early-Access Beta Waitlist Open'
    ],
    eta: 'Status: Coming Soon (Est. from ₹7,999)',
    service: 'AI & Automation',
    isComingSoon: true,
    demoUrl: '/demo/ai-automation',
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
  const liveLink = document.getElementById('dm-live');
  if (liveLink && d.demoUrl) {
    liveLink.href = d.demoUrl;
    if (/^https?:\/\//i.test(d.demoUrl)) {
      liveLink.target = '_blank';
      liveLink.rel = 'noopener noreferrer';
    } else {
      liveLink.removeAttribute('target');
      liveLink.removeAttribute('rel');
    }
  }
  const orderLink = document.getElementById('dm-order');
  if (d.isComingSoon) {
    orderLink.href = `/services/ai-automation#waitlist`;
    orderLink.textContent = 'Join Waitlist →';
  } else {
    orderLink.href = `/order?service=${encodeURIComponent(d.service)}`;
    orderLink.textContent = 'Order This Architecture →';
  }
  document.getElementById('dm-features').innerHTML = d.features
    .map((f) => `<li style="display:flex;gap:0.5rem;align-items:center;"><span style="color:var(--lime-bright);">✓</span><span>${escHtml(f)}</span></li>`)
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

// ── HTML Escaping & Currency Helpers ───────────────────
function escHtml(str) {
  return String(str ?? '').replace(/[&<>"']/g, (s) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[s]));
}

function formatFinalAmountDisplay(val) {
  const clean = String(val || '').trim();
  if (!clean) return '';
  return clean.startsWith('₹') || /^rs\.?/i.test(clean) ? clean : `₹${clean}`;
}

// ── FAQ Accordion ──────────────────────────────────────
document.querySelectorAll('.faq-question').forEach((btn) => {
  btn.addEventListener('click', () => {
    const item = btn.closest('.faq-item');
    const wasOpen = item.classList.contains('open');
    document.querySelectorAll('.faq-item').forEach((i) => i.classList.remove('open'));
    if (!wasOpen) item.classList.add('open');
  });
});

// ── FAQ AI Bot Assistant ───────────────────────────────
const FAQ_BOT_KB = {
  pricing: {
    question: 'What are your service prices?',
    answer: 'Our starting packages are: Graphic Design from ₹4,999, UI/UX Design from ₹5,999, and Web Development from ₹7,999. AI & Automation (est. from ₹7,999) is currently Coming Soon.',
    links: [{ label: 'Scope Estimator', href: '#estimator' }, { label: 'Place Order →', href: '/order' }],
  },
  custom: {
    question: 'How does Custom Order Final Amount (₹) work?',
    answer: 'Select "Custom Solution" on the Place Order page. After reviewing your brief, our team defines the confirmed Final Amount (₹) and Expected Completion Date—both visible live inside My Orders.',
    links: [{ label: 'Place Custom Order →', href: '/order?service=Custom+Solution' }],
  },
  industries: {
    question: 'Do you build for restaurants and other businesses?',
    answer: 'Yes! Beyond coaching institutes, we build ordering & table-booking websites for restaurants & cafes, e-commerce stores, clinics, salons, startups, and custom admin dashboards.',
    links: [{ label: 'View Showcase', href: '#portfolio' }, { label: 'Enquire Now →', href: '/enquiry' }],
  },
  ai: {
    question: 'What is the status of AI & Automation?',
    answer: 'AI & Automation is currently marked Coming Soon in our Services section. You can submit an early-access enquiry and we will notify you as soon as slots open!',
    links: [{ label: 'Join Early Access →', href: '/enquiry?service=AI+%26+Automation' }],
  },
  track: {
    question: 'How do I track my order & final amount?',
    answer: 'Enter your NL-XXXXXX Order ID or your registered email on the My Orders page to view your live status, admin-confirmed Final Amount (₹), team notes, and completion ETA.',
    links: [{ label: 'Open My Orders →', href: '/track' }],
  },
  contact: {
    question: 'How can I contact the Nexora Labs team?',
    answer: 'Email nexorainnovationshub@gmail.com or call +91 7017096272 / +91 7015993958. Enquiries receive a response within 24 hours.',
    links: [{ label: 'Send Enquiry →', href: '/enquiry' }],
  },
  services: {
    question: 'What services do you offer right now?',
    answer: 'We currently build Web Development (from ₹7,999), UI/UX Design (from ₹5,999), Graphic Design (from ₹4,999), and Custom Solutions (Final ₹ set by our team). AI & Automation is Coming Soon.',
    links: [{ label: 'Explore Services', href: '#services' }, { label: 'Place Order →', href: '/order' }],
  },
  reviews: {
    question: 'How do client reviews work?',
    answer: 'Clients can submit a review anytime from the website or My Orders page. Reviews stay hidden by default until verified and published by the Nexora Labs admin team.',
    links: [{ label: 'Share a Review →', href: '#share-review' }],
  },
};

function appendFaqBotMsg(role, text, links = []) {
  const box = document.getElementById('faq-bot-messages');
  if (!box) return;
  const div = document.createElement('div');
  div.className = `bot-msg ${role}`;
  let html = `<div>${escHtml(text)}</div>`;
  if (links && links.length) {
    html += `<div class="bot-msg-actions">${links.map((l) => {
      const clickAttr = l.href === '#share-review' ? ' onclick="event.preventDefault();openReviewModal();"' : '';
      return `<a class="bot-msg-link" href="${escHtml(l.href)}"${clickAttr}>${escHtml(l.label)}</a>`;
    }).join('')}</div>`;
  }
  div.innerHTML = html;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

window.askFaqBot = function (topicKey) {
  const entry = FAQ_BOT_KB[topicKey];
  if (!entry) return;
  appendFaqBotMsg('user', entry.question);
  setTimeout(() => appendFaqBotMsg('assistant', entry.answer, entry.links), 160);
};

const faqBotForm = document.getElementById('faq-bot-form');
if (faqBotForm) {
  faqBotForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const inp = document.getElementById('faq-bot-input');
    const q = (inp?.value || '').trim();
    if (!q) return;
    inp.value = '';
    appendFaqBotMsg('user', q);

    const low = q.toLowerCase();
    let topic = 'contact';
    if (/(price|cost|rate|amount|rupee|₹|budget|charge|kitna|paisa|fee)/.test(low)) {
      topic = /(custom|final|quote)/.test(low) ? 'custom' : 'pricing';
    } else if (/(custom|final)/.test(low)) {
      topic = 'custom';
    } else if (/(restaurant|cafe|food|hotel|ecom|shop|store|clinic|salon|business|coaching|industry)/.test(low)) {
      topic = 'industries';
    } else if (/(ai|bot|automation|coming soon)/.test(low)) {
      topic = 'ai';
    } else if (/(track|order|status|eta|date|nl-|delivery|time)/.test(low)) {
      topic = 'track';
    } else if (/(review|feedback|rating|testimonial)/.test(low)) {
      topic = 'reviews';
    } else if (/(web|ui|ux|graphic|logo|design|service|hi|hello|hey)/.test(low)) {
      topic = 'services';
    }

    const reply = FAQ_BOT_KB[topic];
    setTimeout(() => appendFaqBotMsg('assistant', reply.answer, reply.links), 180);
  });
}

// ── Public Reviews Loader (Hidden By Default When Empty) ─
(async function loadPublicReviews() {
  const section = document.getElementById('client-reviews-section');
  const grid = document.getElementById('public-reviews-grid');
  if (!section || !grid) return;

  try {
    const res = await fetch('/api/reviews');
    if (!res.ok) return;
    const reviews = await res.json();
    if (!Array.isArray(reviews) || reviews.length === 0) {
      section.style.display = 'none';
      return;
    }
    grid.innerHTML = reviews.map((r, idx) => {
      const stars = '★'.repeat(Math.max(1, Math.min(5, Number(r.rating) || 5))) +
                    '☆'.repeat(Math.max(0, 5 - (Number(r.rating) || 5)));
      const initials = (r.name || 'CL').trim().split(/\s+/).slice(0, 2).map((w) => w[0]?.toUpperCase() || '').join('') || 'CL';
      return `
        <div class="testimonial-card spotlight-card aos-animate" data-aos="fade-up" data-aos-delay="${(idx % 3) * 90}">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;margin-bottom:0.85rem;">
            <div class="testimonial-stars" style="margin-bottom:0;">${stars}</div>
            <span class="demo-badge" style="margin-bottom:0;">${escHtml(r.category || 'Client')}</span>
          </div>
          <p>"${escHtml(r.review_text)}"</p>
          <div class="testimonial-author">
            <div class="testimonial-avatar">${escHtml(initials)}</div>
            <div>
              <div class="testimonial-name">${escHtml(r.name)}</div>
              <div class="testimonial-role">${escHtml(r.business_role)}</div>
            </div>
          </div>
        </div>
      `;
    }).join('');
    section.style.display = 'block';
  } catch {
    section.style.display = 'none';
  }
})();

window.openReviewModal = function () {
  const overlay = document.getElementById('reviewModalOverlay');
  if (overlay) overlay.classList.add('open');
};

window.closeReviewModal = function () {
  const overlay = document.getElementById('reviewModalOverlay');
  if (overlay) overlay.classList.remove('open');
};

const reviewOverlay = document.getElementById('reviewModalOverlay');
if (reviewOverlay) {
  reviewOverlay.addEventListener('click', (e) => {
    if (e.target === reviewOverlay) closeReviewModal();
  });
}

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

const serviceSelect = document.getElementById('service');
const budgetSelect = document.getElementById('budget');
if (serviceSelect && budgetSelect) {
  const syncCustomBudget = () => {
    if (serviceSelect.value === 'Custom Solution' && budgetSelect.value === 'To be discussed') {
      preselectByValue('budget', 'Custom Quote (Final ₹ by Admin)');
    }
  };
  serviceSelect.addEventListener('change', syncCustomBudget);
  syncCustomBudget();
}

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

    const showAlert = (ok, msg) => {
      if (!alertEl) return;
      alertEl.style.display = 'block';
      alertEl.className = 'alert ' + (ok ? 'success' : 'error');
      alertEl.textContent = msg;
      alertEl.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    };

    if (window.location.protocol === 'file:') {
      showAlert(false, 'Website file directly open hai. Terminal mein server run karke http://localhost:5000 open karein.');
      return;
    }

    const requiredFields = Array.from(form.querySelectorAll('[required]'));
    for (const field of requiredFields) {
      if (!String(field.value || '').trim()) {
        const lbl = form.querySelector(`label[for="${field.id}"]`)?.textContent?.trim() || field.name || 'required field';
        showAlert(false, `Please fill ${lbl}.`);
        field.focus();
        return;
      }
    }

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Submitting...';

    const payload = Object.fromEntries(new FormData(form));

    const postOnce = async () => {
      const res = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const raw = await res.text();
      let json = null;
      try { json = raw ? JSON.parse(raw) : null; } catch {}
      return { res, json };
    };

    try {
      let { res, json } = await postOnce();
      if (!json && [502, 503, 504].includes(res.status)) {
        await new Promise((r) => setTimeout(r, 1500));
        ({ res, json } = await postOnce());
      }

      if (!json) {
        const msg = [502, 503, 504].includes(res.status)
          ? `Server is waking up or timed out (HTTP ${res.status}). Please click Submit again in a few seconds.`
          : `Server returned an unexpected response (HTTP ${res.status}). Ensure Flask backend is running.`;
        showAlert(false, msg);
        return;
      }

      showAlert(Boolean(json.success), json.message || (json.success ? 'Submitted!' : 'Submission failed.'));

      if (json.success) {
        form.reset();
        if (onSuccess) onSuccess(json, payload);
      }
    } catch {
      showAlert(false, 'Cannot reach the server. Please check your internet connection or ensure the Flask server is running.');
    } finally {
      btn.disabled = false;
      btn.innerHTML = origLabel;
    }
  });
}

initAjaxForm('enquiry-form', '/api/enquiry', (json, payload) => {
  const q = new URLSearchParams({
    type: 'enquiry',
    name: json.name || payload.name || '',
    service: json.service || payload.service || '',
  });
  window.location.href = `/thank-you?${q.toString()}`;
});

initAjaxForm('contact-form', '/api/enquiry', (json, payload) => {
  const q = new URLSearchParams({
    type: 'enquiry',
    name: json.name || payload.name || '',
    service: json.service || payload.service || '',
  });
  window.location.href = `/thank-you?${q.toString()}`;
});

initAjaxForm('waitlist-form', '/api/enquiry', (json, payload) => {
  const q = new URLSearchParams({
    type: 'enquiry',
    name: json.name || payload.name || '',
    service: json.service || payload.service || 'AI & Automation',
  });
  window.location.href = `/thank-you?${q.toString()}`;
});

initAjaxForm('order-form', '/api/order', (json, payload) => {
  const q = new URLSearchParams({
    type: 'order',
    id: json.orderId || '',
    key: json.accessUuid || '',
    name: json.name || payload.name || '',
    service: json.service || payload.service || '',
  });
  window.location.href = `/thank-you?${q.toString()}`;
});

initAjaxForm('customer-review-form', '/api/reviews', (json, payload) => {
  const q = new URLSearchParams({
    type: 'review',
    name: payload.name || '',
  });
  window.location.href = `/thank-you?${q.toString()}`;
});
initAjaxForm('modal-review-form', '/api/reviews', (json, payload) => {
  const q = new URLSearchParams({
    type: 'review',
    name: payload.name || '',
  });
  window.location.href = `/thank-you?${q.toString()}`;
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
async function fetchOrderById(orderId, accessKey = '') {
  const resultEl = document.getElementById('track-result');
  if (!resultEl || !orderId) return;
  try {
    const keyVal = (accessKey || document.getElementById('track-key')?.value || urlParams.get('key') || '').trim();
    const qs = keyVal ? `?key=${encodeURIComponent(keyVal)}` : '';
    const res = await fetch(`/api/order/track/${encodeURIComponent(orderId)}${qs}`);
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
    const accessKey = (document.getElementById('track-key')?.value || '').trim();
    if (!orderId) return;
    const btn = trackForm.querySelector('button');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>';
    await fetchOrderById(orderId, accessKey);
    btn.disabled = false;
    btn.textContent = 'Track Order';
  });

  const idParam = urlParams.get('id');
  const keyParam = urlParams.get('key') || '';
  const keyInput = document.getElementById('track-key');
  if (keyParam && keyInput) keyInput.value = keyParam;
  if (idParam) {
    document.getElementById('track-id').value = idParam.toUpperCase();
    fetchOrderById(idParam.toUpperCase(), keyParam);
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
  const finalAmtDisplay = formatFinalAmountDisplay(o.final_amount);

  return `
    <div style="display:flex;justify-content:space-between;align-items:start;flex-wrap:wrap;gap:1rem;margin-bottom:1rem;">
      <div>
        <h3 class="mono" style="font-size:1.08rem;color:var(--blue);">Order #${escHtml(o.order_id)}</h3>
        <p style="color:var(--text-secondary);font-size:0.86rem;margin-top:0.2rem;">Customer: <strong style="color:var(--text-primary);">${escHtml(o.name)}</strong> • Service: <strong style="color:var(--text-primary);">${escHtml(o.service)}</strong></p>
        ${o.budget ? `<p style="color:var(--text-muted);font-size:0.78rem;margin-top:0.2rem;">Requested Budget: <span style="color:var(--silver);">${escHtml(o.budget)}</span></p>` : ''}
      </div>
      <span class="badge badge-${escHtml(o.status)}">${escHtml(o.status).toUpperCase()}</span>
    </div>

    ${!isRejected ? `
      <div style="margin-bottom:1.15rem;">
        <div style="display:flex;justify-content:space-between;font-size:0.75rem;color:var(--text-muted);margin-bottom:0.35rem;">
          <span>Delivery Progress</span>
          <span class="mono" style="color:var(--lime-bright);">${progressPct}%</span>
        </div>
        <div style="height:6px;background:rgba(14,165,233,0.12);border-radius:99px;overflow:hidden;">
          <div style="height:100%;width:${progressPct}%;background:linear-gradient(90deg,var(--aqua),var(--lime));border-radius:99px;"></div>
        </div>
      </div>
    ` : ''}

    ${finalAmtDisplay ? `
      <div style="background:rgba(14,165,233,0.06);border:1px solid var(--aqua-border);border-radius:10px;padding:1rem;margin-bottom:1.1rem;display:flex;justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap;">
        <div>
          <p style="color:var(--silver);font-weight:600;font-size:0.76rem;text-transform:uppercase;letter-spacing:0.06em;">Confirmed Final Amount</p>
          <p class="mono" style="font-size:1.22rem;font-weight:700;margin-top:0.2rem;color:var(--lime-bright);">${escHtml(finalAmtDisplay)}</p>
        </div>
        <span class="mono" style="font-size:0.68rem;padding:0.24rem 0.65rem;border-radius:999px;border:1px solid var(--lime-border);color:var(--lime-bright);background:rgba(251,191,36,0.1);">DEFINED BY NEXORA LABS</span>
      </div>
    ` : `<p style="color:var(--text-muted);margin-bottom:0.85rem;font-size:0.82rem;">Final Amount (₹) will be confirmed and displayed here once reviewed by our team.</p>`}

    ${dateStr ? `
      <div style="background:rgba(52,211,153,0.08);border:1px solid rgba(52,211,153,0.28);border-radius:10px;padding:1rem;margin-bottom:1.1rem;">
        <p style="color:var(--green);font-weight:600;font-size:0.82rem;text-transform:uppercase;letter-spacing:0.05em;">Expected Project Completion Date</p>
        <p style="font-size:1.05rem;font-weight:700;margin-top:0.25rem;color:var(--text-primary);">${escHtml(dateStr)}</p>
      </div>
    ` : `<p style="color:var(--text-secondary);margin-bottom:1.1rem;font-size:0.86rem;">Expected completion date will appear here once Nexora Labs accepts your order.</p>`}

    ${o.admin_notes ? `
      <div style="background:rgba(14,165,233,0.05);border:1px solid var(--aqua-border);border-radius:10px;padding:1rem;margin-bottom:1.1rem;">
        <p style="color:var(--blue);font-size:0.8rem;font-weight:700;text-transform:uppercase;letter-spacing:0.05em;">Team Notes</p>
        <p style="font-size:0.88rem;margin-top:0.25rem;color:var(--text-primary);">${escHtml(o.admin_notes)}</p>
      </div>
    ` : ''}

    <div class="timeline">${timelineHTML}</div>
  `;
}

function renderSingleOrder(json, resultEl) {
  resultEl.classList.add('show');
  if (!json.success) {
    resultEl.innerHTML = `<p style="color:var(--red);">${escHtml(json.message || 'Unable to load order.')}</p>`;
    return;
  }
  resultEl.innerHTML = buildOrderCardHTML(json.data);
}

// ── Customer Order List (Session UUID + 30-Min Access Link) ──
async function loadSessionCustomerOrders(accessKey = '') {
  const listEl = document.getElementById('customer-orders-list');
  if (!listEl) return;
  listEl.style.display = 'block';
  listEl.innerHTML = '<p style="color:var(--text-secondary);">Loading your unlocked orders...</p>';
  try {
    const qs = accessKey ? `?key=${encodeURIComponent(accessKey)}` : '';
    const res = await fetch(`/api/orders/customer${qs}`);
    const json = await res.json();
    if (!res.ok || !json.success) {
      listEl.innerHTML = `<p style="color:var(--text-secondary);">${escHtml(json.message || 'Verify with your private access link to view orders.')}</p>`;
      return;
    }
    if (!json.orders || !json.orders.length) {
      listEl.innerHTML = '<p style="color:var(--text-secondary);">No orders found for this verified customer UUID.</p>';
      return;
    }
    listEl.innerHTML = json.orders.map((o) => `
      <div style="margin-top:1.2rem;padding:1.5rem;background:rgba(12,9,26,0.9);border:1px solid var(--glass-border);border-radius:12px;">
        ${buildOrderCardHTML(o)}
      </div>
    `).join('');
  } catch {
    listEl.innerHTML = '<p style="color:var(--red);">Network error loading orders.</p>';
  }
}

const custSection = document.getElementById('customer-orders-section');
if (custSection && custSection.dataset.sessionUnlocked === '1') {
  loadSessionCustomerOrders();
} else if (urlParams.get('key') && document.getElementById('customer-orders-list')) {
  loadSessionCustomerOrders(urlParams.get('key'));
}

const emailTrackForm = document.getElementById('email-track-form');
if (emailTrackForm) {
  emailTrackForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = document.getElementById('customer-email').value.trim();
    const listEl = document.getElementById('customer-orders-list');
    if (!email || !listEl) return;

    const btn = emailTrackForm.querySelector('button');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Sending...';

    listEl.style.display = 'block';
    listEl.innerHTML = '<p style="color:var(--text-secondary);">Generating a 30-minute private access link...</p>';

    try {
      const res = await fetch('/api/orders/access-link', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email })
      });
      const json = await res.json();
      if (res.ok && json.success) {
        listEl.innerHTML = `<div style="padding:1rem 1.2rem;background:rgba(52,211,153,0.08);border:1px solid rgba(52,211,153,0.3);border-radius:10px;color:#6ee7b7;font-size:0.9rem;">${escHtml(json.message)}</div>`;
      } else {
        listEl.innerHTML = `<p style="color:var(--red);">${escHtml(json.message || 'Could not send access link.')}</p>`;
      }
    } catch {
      listEl.innerHTML = '<p style="color:var(--red);">Network error requesting access link.</p>';
    } finally {
      btn.disabled = false;
      btn.textContent = 'Send 30-Min Access Link';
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
