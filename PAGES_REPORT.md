# Nexora Labs — Pages & Routes Audit Report (STEP 1)

**Codebase:** `C:\Users\mitta\OneDrive\Desktop\Innovatoin\Nexora\website`  
**Live Domain Checked:** `https://nexorainnovationslab.shop` (DNS did not resolve from local environment: `getaddrinfo failed`)  
**Audit Date:** 2026-12-01  

---

## 1. Existing Flask Routes in Codebase (`app.py`)

### Public HTML Pages
| Route | Methods | Handler | Notes |
|---|---|---|---|
| `/` | `GET` | `home()` | Single-page landing page (`templates/index.html`) containing `#home`, `#services`, `#estimator`, `#web-packages`, `#portfolio`, `#process`, `#about`, `#faq`. |
| `/enquiry` | `GET` | `enquiry()` | Enquiry form (`templates/enquiry.html`), pre-fills `?service=`. |
| `/order` | `GET` | `order()` | Project order form (`templates/order.html`), pre-fills `?service=`. |
| `/track` | `GET` | `track()` | Order ID + 30-min access link portal (`templates/track.html`). |
| `/thank-you` | `GET` | `thank_you()` | Post-submission confirmation (`templates/thank_you.html`). |
| `/google1213d62f2cebf45a.html` | `GET` | `google_verification()` | Search Console verification token. |
| `/google14106485b66bdfe6.html` | `GET` | `google_verification_2()` | Search Console verification token. |

### Error Handlers & Health
- `400`, `401`, `403`, `404`, `405`, `413`, `429`, `500`, `502`, `503`, `Exception` → `render_error_response()` (`templates/error.html` for HTML, JSON for `/api/*`).
- `/health`, `/api/health` (`GET`) → readiness/health JSON probe.

### Public & Customer APIs
- `/api/enquiry` (`POST`)
- `/api/order` (`POST`)
- `/api/order/track/<order_id>` (`GET`)
- `/api/orders/customer` (`GET`)
- `/api/orders/access-link` (`POST`)
- `/api/reviews` (`GET`, `POST`)

### Admin Auth & Console Routes (`app.py`)
- `/admin/login` (`GET`, `POST`), `/admin/logout` (`POST`), `/admin/reset-password` (`GET`), `/admin` (`GET`)
- `/api/admin/check`, `/api/admin/password-reset/request`, `/api/admin/password-reset/confirm`, `/api/admin/stats`, `/api/admin/enquiries`, `/api/admin/enquiry/<int:eid>`, `/api/admin/orders`, `/api/admin/order/<int:oid>`, `/api/admin/reviews`, `/api/admin/review/<int:rid>`, `/api/admin/clients`, `/api/admin/client/<int:cid>`, `/api/admin/leads`, `/api/admin/lead/<int:lid>`, `/api/admin/projects`, `/api/admin/project/<int:pid>`, `/api/admin/payments`, `/api/admin/payment/<int:pay_id>`, `/api/admin/settings`, `/api/admin/manage/list`, `/api/admin/manage/add`, `/api/admin/manage/delete`, `/api/admin/admins`, `/api/admin/admin/<int:aid>`, `/api/admin/monitoring`, `/api/admin/monitoring/test-alert`, `/api/admin/monitoring/alert/<int:aid>/ack`, `/api/admin/monitoring/drain`.

---

## 2. Target Pages Status & Navigation Reachability

| Page / Route | Status | Navbar / Footer Reachable? | Details |
|---|---|---|---|
| `/about` | **MISSING** | No | Only exists as `#about` section inside `index.html`; no dedicated `/about` route or navbar/footer link. |
| `/contact` | **MISSING** | No | No `/contact` route (only `/enquiry`); missing Greater Noida address, WhatsApp chat button, map embed, and working hours page. |
| `/privacy-policy` | **MISSING** | No | Route, template, and footer link do not exist. |
| `/terms` | **MISSING** | No | Route, template, and footer link do not exist. |
| `/disclaimer` | **MISSING** | No | Route, template, and footer link do not exist. |
| `/refund-policy` | **MISSING** | No | Route, template, and footer link do not exist. |
| `/services` | **MISSING** | Only `/#services` on Home & Enquiry | No dedicated `/services` overview route or Services dropdown in navbar. |
| `/services/web-development` | **MISSING** | No | Home card `Enquire Now →` links directly to `/enquiry?service=Web+Development`. |
| `/services/ui-ux-design` | **MISSING** | No | Home card `Enquire Now →` links directly to `/enquiry?service=UI%2FUX+Design`. |
| `/services/graphic-design` | **MISSING** | No | Home card `Enquire Now →` links directly to `/enquiry?service=Graphic+Design`. |
| `/services/ai-automation` | **MISSING** | No | Home card links to `/enquiry?service=AI+%26+Automation` (no dedicated waitlist service page). |
| `/portfolio` | **MISSING** | Only `/#portfolio` (`Showcase`) on Home navbar | Showcase lives inside `index.html#portfolio`; no standalone `/portfolio` route. |
| `/pricing` | **MISSING** | Only `/#web-packages` (`Packages`) on Home navbar | Packages/estimator live inside `index.html`; no standalone `/pricing` route. |
| `/faq` | **MISSING** | No | Only `#faq` section on Home; not linked in navbar or footer, and no standalone `/faq` route. |
| `404 page` | **EXISTS-BUT-NOT-LINKED** | Triggered on unknown routes | Rendered via `@app.errorhandler(404)` + `templates/error.html`; currently links to Home, Track Orders, Contact Support (`/enquiry`), missing `/contact` link. |
| `500 page` | **EXISTS-BUT-NOT-LINKED** | Triggered on server errors | Rendered via `@app.errorhandler(500)` & `Exception` + `templates/error.html`; currently links to Home, Track Orders, `/enquiry`, missing `/contact` link. |

---

## 3. Additional Issues Found During Audit

1. **Duplicate/Inconsistent Official Email:**
   - `nexorainnovationshub@gmail.com` is used in `app.py`, `monitoring.py`, `main.js`, `admin.html`, `enquiry.html`, `thank_you.html`, `track.html`, and `index.html` (About, CTA, Footer).
   - `nexorainnovationslab@gmail.com` appears once in `index.html` line 382 (`#web-packages` contact strip).
2. **Inconsistent Navbar & Minimal Footer on Inner Pages:**
   - `enquiry.html`, `order.html`, `track.html`, `thank_you.html`, and `error.html` omit several navbar links and render a single-line footer without full columns.
   - Public navbar across templates shows an `Admin` button (`/admin/login`) and `index.html` footer exposes `Admin Console`.
3. **Missing SEO & Discovery Assets:**
   - No `sitemap.xml` or `robots.txt` routes/files.
   - Inner templates lack Open Graph tags, `<link rel="canonical">`, and JSON-LD schema (`Organization`, `Service`, `ContactPage`).
