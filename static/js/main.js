// ══════════════════════════════════════════════════════════
//  Nexora Labs — Interactive Engine v4.0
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
  }, { threshold: 0.1, rootMargin: '0px 0px -30px 0px' });
  els.forEach((el) => observer.observe(el));
}
initAOS();

// ── Cyber Neural Particle Network Canvas ───────────────
(function initNeuralCanvas() {
  const canvas = document.getElementById('bg-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  let W = (canvas.width = window.innerWidth);
  let H = (canvas.height = window.innerHeight);
  const mouse = { x: -9999, y: -9999 };

  const count = Math.min(72, Math.max(36, Math.floor(W / 22)));
  const nodes = Array.from({ length: count }, () => ({
    x: Math.random() * W,
    y: Math.random() * H,
    vx: (Math.random() - 0.5) * 0.42,
    vy: (Math.random() - 0.5) * 0.42,
    r: Math.random() * 1.8 + 1.1,
    cyan: Math.random() > 0.35,
  }));

  window.addEventListener('resize', () => {
    W = canvas.width = window.innerWidth;
    H = canvas.height = window.innerHeight;
  }, { passive: true });

  window.addEventListener('mousemove', (e) => {
    mouse.x = e.clientX;
    mouse.y = e.clientY;
  }, { passive: true });

  window.addEventListener('mouseleave', () => {
    mouse.x = -9999;
    mouse.y = -9999;
  }, { passive: true });

  function animate() {
    ctx.clearRect(0, 0, W, H);
    const maxDist = 145;

    for (let i = 0; i < nodes.length; i++) {
      const p = nodes[i];
      p.x += p.vx;
      p.y += p.vy;
      if (p.x < 0 || p.x > W) p.vx *= -1;
      if (p.y < 0 || p.y > H) p.vy *= -1;

      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = p.cyan ? 'rgba(0, 229, 255, 0.55)' : 'rgba(96, 165, 250, 0.45)';
      ctx.fill();

      for (let j = i + 1; j < nodes.length; j++) {
        const q = nodes[j];
        const dx = p.x - q.x;
        const dy = p.y - q.y;
        const dist = Math.hypot(dx, dy);
        if (dist < maxDist) {
          const alpha = (1 - dist / maxDist) * 0.2;
          ctx.strokeStyle = `rgba(0, 229, 255, ${alpha})`;
          ctx.lineWidth = 0.8;
          ctx.beginPath();
          ctx.moveTo(p.x, p.y);
          ctx.lineTo(q.x, q.y);
          ctx.stroke();
        }
      }

      const md = Math.hypot(p.x - mouse.x, p.y - mouse.y);
      if (md < 160) {
        const alpha = (1 - md / 160) * 0.45;
        ctx.strokeStyle = `rgba(0, 229, 255, ${alpha})`;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(p.x, p.y);
        ctx.lineTo(mouse.x, mouse.y);
        ctx.stroke();
      }
    }
    requestAnimationFrame(animate);
  }
  animate();
})();

// ── Rotating Typewriter Phrase in Hero ─────────────────
(function initRotatingText() {
  const el = document.getElementById('rotating-phrase');
  if (!el) return;
  const phrases = [
    'For Modern Startups',
    'For Coaching Institutes',
    'With Smart AI Workflows',
    'At Enterprise Speed'
  ];
  let idx = 0;
  let charIdx = phrases[0].length;
  let deleting = true;

  setTimeout(() => {
    setInterval(() => {
      const target = phrases[idx];
      if (deleting) {
        charIdx--;
        el.textContent = target.slice(0, Math.max(0, charIdx));
        if (charIdx <= 0) {
          deleting = false;
          idx = (idx + 1) % phrases.length;
        }
      } else {
        charIdx++;
        el.textContent = phrases[idx].slice(0, charIdx);
        if (charIdx >= phrases[idx].length) {
          deleting = true;
        }
      }
    }, 85);
  }, 1800);
})();

// ── Hero Command Console Tabs ──────────────────────────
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
    card.style.transform = `translateY(-6px) perspective(900px) rotateX(${-y * 7}deg) rotateY(${x * 7}deg)`;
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
    .map((f) => `<li style="display:flex;gap:0.5rem;align-items:center;"><span style="color:var(--green);">✓</span><span>${f}</span></li>`)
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
        <h3 class="mono" style="font-size:1.08rem;color:var(--aqua);">Order #${o.order_id}</h3>
        <p style="color:var(--text-secondary);font-size:0.86rem;margin-top:0.2rem;">Customer: <strong style="color:var(--text-primary);">${o.name}</strong> • Service: <strong style="color:var(--text-primary);">${o.service}</strong></p>
      </div>
      <span class="badge badge-${o.status}">${o.status.toUpperCase()}</span>
    </div>

    ${!isRejected ? `
      <div style="margin-bottom:1.15rem;">
        <div style="display:flex;justify-content:space-between;font-size:0.75rem;color:var(--text-muted);margin-bottom:0.35rem;">
          <span>Delivery Progress</span>
          <span class="mono" style="color:var(--aqua);">${progressPct}%</span>
        </div>
        <div style="height:6px;background:rgba(255,255,255,0.06);border-radius:99px;overflow:hidden;">
          <div style="height:100%;width:${progressPct}%;background:linear-gradient(90deg,var(--blue),var(--aqua));border-radius:99px;"></div>
        </div>
      </div>
    ` : ''}

    ${dateStr ? `
      <div style="background:rgba(16,185,129,0.08);border:1px solid rgba(16,185,129,0.28);border-radius:10px;padding:1rem;margin-bottom:1.1rem;">
        <p style="color:var(--green);font-weight:600;font-size:0.82rem;text-transform:uppercase;letter-spacing:0.05em;">Expected Project Completion Date</p>
        <p style="font-size:1.05rem;font-weight:700;margin-top:0.25rem;color:var(--text-primary);">${dateStr}</p>
      </div>
    ` : `<p style="color:var(--text-secondary);margin-bottom:1.1rem;font-size:0.86rem;">Expected completion date will appear here once Nexora Labs accepts your order.</p>`}

    ${o.admin_notes ? `
      <div style="background:rgba(0,229,255,0.07);border:1px solid rgba(0,229,255,0.22);border-radius:10px;padding:1rem;margin-bottom:1.1rem;">
        <p style="color:var(--aqua);font-size:0.8rem;font-weight:700;text-transform:uppercase;letter-spacing:0.05em;">Team Notes</p>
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
        listEl.innerHTML = `<p style="color:var(--text-secondary);">No orders found for <strong style="color:var(--aqua);">${email}</strong>.</p>`;
      } else {
        listEl.innerHTML = json.orders.map((o) => `
          <div style="margin-top:1.2rem;padding:1.5rem;background:rgba(2,8,20,0.75);border:1px solid var(--glass-border);border-radius:12px;">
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
