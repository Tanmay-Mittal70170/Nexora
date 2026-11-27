# Nexora Labs — Flask + MySQL 3D Animated Website

**Tagline:** Building Digital Futures  
**Email:** nexorainnovationshub@gmail.com  
**Phone:** +91 7017096272 / +91 7015993958  
**Location:** India  

---

## Project Structure

```text
nexora-flask/
├── app.py                  # Flask backend + MySQL auto-init + REST APIs
├── schema.sql              # Optional manual MySQL schema
├── requirements.txt        # Python dependencies
├── Procfile                # For 24/7 cloud hosting (Render / Railway)
├── .env.example            # Environment variables template
├── static/
│   ├── css/style.css       # 3D animated dark theme stylesheet
│   └── js/
│       ├── three-bg.js     # Three.js 3D wireframe & particle background
│       └── main.js         # Navbar, 3D tilt, AJAX forms, Order tracker
└── templates/
    ├── index.html          # Public 3D home page + services + demo showcase
    ├── enquiry.html        # Enquiry form (Service basis + Email + Phone)
    ├── order.html          # Separate project order application page
    ├── track.html          # Customer Order List & Order ID tracker
    ├── admin_login.html    # Admin login page
    └── admin.html          # Private Admin Dashboard (Orders, Work List, Enquiries)
```

---

## Run Locally (Windows + XAMPP MySQL)

1. **Install & Start MySQL** (via XAMPP Control Panel → Start **MySQL**).
2. **Install Python dependencies**:
   ```powershell
   cd "C:\Users\mitta\.gemini\antigravity\scratch\nexora-flask"
   pip install -r requirements.txt
   ```
3. **Run Flask app**:
   ```powershell
   python app.py
   ```
   `app.py` automatically creates `nexora_db`, the tables (`admin`, `enquiries`, `orders`), and the default admin account.
4. **Open in Browser**:
   - Public Website: `http://localhost:5000`
   - Admin Login: `http://localhost:5000/admin/login`
   - Default Admin Username: `Tanmay Mittal`
   - Default Admin Password: `Tanmay@123`

---

## Email Notifications (Optional)

1. Copy `.env.example` to `.env`.
2. Enable 2-Step Verification on `nexorainnovationshub@gmail.com` and create a Gmail **App Password**.
3. Set `EMAIL_PASSWORD=<your-16-char-app-password>` inside `.env`.

---

## Keep Website Running 24/7 (Even When Code/PC Is Closed)

To keep the website live 24/7 when your computer is turned off or editor is closed, host it on a cloud server with a cloud MySQL database:

1. **PythonAnywhere (Easiest for Flask + Built-in MySQL)**
   - Upload `nexora-flask` files, create a free MySQL database in PythonAnywhere's Databases tab, put the DB credentials in `.env`, and configure the Web tab WSGI file to import `app` from `app.py`.
2. **Render / Railway + Free Cloud MySQL (Aiven / TiDB Cloud / Clever Cloud)**
   - Push `nexora-flask` to GitHub, connect to Render/Railway (`Procfile` uses `gunicorn app:app`), and set `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASS`, `DB_NAME`, `SECRET_KEY`, `EMAIL_PASSWORD` in environment variables.
