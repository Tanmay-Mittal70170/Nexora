# Nexora Labs — Flask + PostgreSQL / SQLite Web Platform

**Tagline:** Building Digital Futures  
**Email:** nexorainnovationshub@gmail.com  
**Phone:** +91 7017096272 / +91 7015993958  
**Location:** Greater Noida, India  

---

## Project Structure

```text
website/
├── app.py                  # Flask backend + PostgreSQL/SQLite auto-init + REST APIs
├── security.py             # CSP headers, input sanitization, rate limiting, CSRF & CORS
├── monitoring.py           # Request telemetry, alerts, health & drain controls
├── schema.sql              # PostgreSQL schema reference
├── requirements.txt        # Python dependencies
├── Procfile                # Production WSGI entrypoint (Render / Railway)
├── render.yaml             # Blue-green deployment config
├── .env.example            # Environment variables template
├── static/
│   ├── css/style.css       # Cyberdeck Dual theme stylesheet (v6.0)
│   ├── docs/               # Downloadable Client PDF Portfolio Deck
│   ├── images/             # Logo, OG banner & 9 demo previews
│   ├── videos/             # 16:9 portfolio walkthrough reels
│   └── js/
│       ├── three-bg.js     # Optional Three.js 3D wireframe scene
│       └── main.js         # WebGL 3D terrain canvas, 3D tilt, AJAX forms & tracker
└── templates/
    ├── index.html          # Public 3D home page + top video reel + estimator + demos
    ├── portfolio.html      # Full Showcase page with search, filters, spotlight & PDF
    ├── pricing.html        # Basic / Pro / Premium packages + interactive quote estimator
    ├── services.html       # Core services hub & detail pages (/services/<slug>)
    ├── enquiry.html        # Enquiry form
    ├── order.html          # Project order application page (issues NL-XXXXXX ID)
    ├── track.html          # Customer Order List & Order ID tracker
    ├── admin_login.html    # Admin Auth Console (/admin/login)
    └── admin.html          # Private Admin Dashboard (/admin)
```

---

## Run Locally (Windows — SQLite or PostgreSQL)

1. **Install Python dependencies**:
   ```powershell
   cd "C:\Users\mitta\OneDrive\Desktop\Innovatoin\Nexora\website"
   pip install -r requirements.txt
   ```
2. **Configure `.env` (or use local SQLite)**:
   - For PostgreSQL / Supabase: copy `.env.example` to `.env` and set `DATABASE_URL`, `SECRET_KEY`, `DEFAULT_ADMIN_USER`, and `DEFAULT_ADMIN_PASS`.
   - For offline local SQLite testing:
     ```powershell
     $env:DB_ENGINE="sqlite"
     $env:APP_ENV="development"
     $env:DEFAULT_ADMIN_USER="Tanmay Mittal"
     $env:DEFAULT_ADMIN_PASS="CHANGE_ME_LOCAL_PASS"
     python app.py
     ```
3. **Open in Browser**:
   - Public Website: `http://localhost:5000`
   - Portfolio Showcase: `http://localhost:5000/portfolio`
   - Admin Login: `http://localhost:5000/admin/login`
