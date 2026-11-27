// ══════════════════════════════════════════════════════════
//  Nexora Labs — Main JS (Navbar, 3D Tilt, Forms, Tracker)
// ══════════════════════════════════════════════════════════

const navbar = document.getElementById('navbar');
if (navbar) {
  window.addEventListener('scroll', () => {
    navbar.classList.toggle('scrolled', window.scrollY > 50);
  });
}

const hamburger = document.getElementById('hamburger');
const navLinks = document.getElementById('navLinks');
if (hamburger && navLinks) {
  hamburger.addEventListener('click', () => {
    navLinks.classList.toggle('open');
    hamburger.classList.toggle('active');
  });
}

// 3D Card Tilt Effect
document.querySelectorAll('[data-tilt]').forEach((card) => {
  card.addEventListener('mousemove', (e) => {
    const rect = card.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    card.style.transform = `translateY(-6px) perspective(800px) rotateX(${-y * 10}deg) rotateY(${x * 10}deg)`;
  });
  card.addEventListener('mouseleave', () => {
    card.style.transform = '';
  });
});

// Pre-select service from URL query (?service=...)
const urlParams = new URLSearchParams(window.location.search);
const serviceParam = urlParams.get('service');
const serviceSelect = document.getElementById('service');
if (serviceParam && serviceSelect) {
  for (const opt of serviceSelect.options) {
    if (opt.value.toLowerCase() === serviceParam.toLowerCase()) {
      opt.selected = true;
      break;
    }
  }
}

// Generic AJAX Form Handler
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
  }
});

// Single Order ID Tracker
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

  // Auto-load if ?id=NL-XXXXXX is in URL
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

  const timelineHTML = isRejected
    ? `<p style="color:var(--accent-pink);margin-top:0.8rem;">❌ This order could not be accepted. Please contact us for details.</p>`
    : statuses.map((s, i) => `
      <div class="timeline-step">
        <div class="timeline-dot ${i < curIdx ? 'done' : i === curIdx ? 'active' : ''}"></div>
        <div>
          <h4 style="font-size:0.9rem;">${statusLabels[s]}</h4>
          <p style="font-size:0.8rem;color:var(--text-secondary);">${i < curIdx ? '✅ Done' : i === curIdx ? '🔄 Current Stage' : '⏳ Upcoming'}</p>
        </div>
      </div>
    `).join('');

  const dateStr = o.expected_completion_date
    ? new Date(o.expected_completion_date).toLocaleDateString('en-IN', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })
    : null;

  return `
    <div style="display:flex;justify-content:space-between;align-items:start;flex-wrap:wrap;gap:1rem;margin-bottom:1.2rem;">
      <div>
        <h3 style="font-size:1.1rem;">Order #${o.order_id}</h3>
        <p style="color:var(--text-secondary);font-size:0.88rem;">Customer: ${o.name} | Service: ${o.service}</p>
      </div>
      <span class="badge badge-${o.status}">${o.status.toUpperCase()}</span>
    </div>
    ${dateStr ? `
      <div style="background:rgba(0,255,136,0.08);border:1px solid rgba(0,255,136,0.25);border-radius:10px;padding:1rem;margin-bottom:1.2rem;">
        <p style="color:var(--accent-green);font-weight:600;font-size:0.85rem;">📅 Expected Project Completion Date</p>
        <p style="font-size:1.1rem;font-weight:700;margin-top:0.25rem;color:white;">${dateStr}</p>
      </div>
    ` : `<p style="color:var(--text-secondary);margin-bottom:1.2rem;font-size:0.88rem;">⏳ Expected completion date will appear here once Nexora Labs accepts your order.</p>`}
    ${o.admin_notes ? `
      <div style="background:rgba(0,212,255,0.06);border:1px solid rgba(0,212,255,0.22);border-radius:10px;padding:1rem;margin-bottom:1.2rem;">
        <p style="color:var(--accent-primary);font-size:0.82rem;font-weight:600;">📋 Team Notes</p>
        <p style="font-size:0.9rem;margin-top:0.25rem;">${o.admin_notes}</p>
      </div>
    ` : ''}
    <div class="timeline">${timelineHTML}</div>
  `;
}

function renderSingleOrder(json, resultEl) {
  resultEl.classList.add('show');
  if (!json.success) {
    resultEl.innerHTML = `<p style="color:var(--accent-pink);">❌ ${json.message}</p>`;
    return;
  }
  resultEl.innerHTML = buildOrderCardHTML(json.data);
}

// Customer Order List Lookup by Email
const emailTrackForm = document.getElementById('email-track-form');
if (emailTrackForm) {
  emailTrackForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = document.getElementById('customer-email').value.trim();
    const listEl = document.getElementById('customer-orders-list');
    if (!email || !listEl) return;

    listEl.style.display = 'block';
    listEl.innerHTML = '<p style="color:var(--text-secondary);">Loading your orders...</p>';

    try {
      const res = await fetch(`/api/orders/customer?email=${encodeURIComponent(email)}`);
      const json = await res.json();
      if (!json.success || !json.orders.length) {
        listEl.innerHTML = `<p style="color:var(--text-secondary);">No orders found for <b>${email}</b>.</p>`;
        return;
      }
      listEl.innerHTML = json.orders.map((o) => `
        <div style="margin-top:1.2rem;padding:1.5rem;background:rgba(0,212,255,0.04);border:1px solid var(--border-glow);border-radius:14px;">
          ${buildOrderCardHTML(o)}
        </div>
      `).join('');
    } catch {
      listEl.innerHTML = '<p style="color:var(--accent-pink);">Network error loading orders.</p>';
    }
  });
}
