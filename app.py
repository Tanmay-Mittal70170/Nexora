"""
╔══════════════════════════════════════════════════════════════╗
║          NEXORA LABS — Flask Backend (app.py)                ║
║          Tagline : Building Digital Futures                  ║
║          Database: MySQL (XAMPP / phpMyAdmin / Cloud MySQL)  ║
║          Contact : nexorainnovationshub@gmail.com            ║
║          Phone   : 7017096272 / 7015993958                   ║
╚══════════════════════════════════════════════════════════════╝
"""

import os
import random
import string
import smtplib
import threading
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, jsonify
)
from werkzeug.security import generate_password_hash, check_password_hash
import psycopg2
import psycopg2.extras
import psycopg2.pool
from psycopg2 import Error
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ─────────────────────────────────────────────
#  App Configuration
# ─────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'nexora-labs-secret-key-2026-change-in-prod')
app.config['SESSION_PERMANENT'] = False

# ─────────────────────────────────────────────
#  PostgreSQL Configuration (Supabase / .env override)
# ─────────────────────────────────────────────
DB_HOST = os.environ.get('DB_HOST', 'localhost')
DB_PORT = int(os.environ.get('DB_PORT', 5432))
DB_USER = os.environ.get('DB_USER', 'postgres')
DB_PASS = os.environ.get('DB_PASS', '')
DB_NAME = os.environ.get('DB_NAME', 'postgres')

# ─────────────────────────────────────────────
#  Email Configuration
# ─────────────────────────────────────────────
EMAIL_ADDRESS  = os.environ.get('EMAIL_ADDRESS', 'nexorainnovationshub@gmail.com')
EMAIL_PASSWORD = os.environ.get('EMAIL_PASSWORD', '')  # Gmail App Password in .env
ADMIN_EMAIL    = os.environ.get('ADMIN_EMAIL', 'nexorainnovationshub@gmail.com')

DEFAULT_ADMIN_USER = 'Tanmay Mittal'
DEFAULT_ADMIN_PASS = 'Tanmay@123'


# ═════════════════════════════════════════════
#  DATABASE HELPERS  (psycopg2 connection pool)
# ═════════════════════════════════════════════
LAST_DB_ERROR = ""
_db_pool = None          # ThreadedConnectionPool — created on first use
_pool_lock = threading.Lock()


def _build_pool():
    """Create a ThreadedConnectionPool (min=1, max=5) using DATABASE_URL or individual params."""
    global LAST_DB_ERROR
    try:
        db_url = os.environ.get('DATABASE_URL', '').strip()
        if db_url and DB_HOST == 'localhost':
            pool = psycopg2.pool.ThreadedConnectionPool(1, 5, db_url, connect_timeout=10)
        else:
            pool = psycopg2.pool.ThreadedConnectionPool(
                1, 5,
                host=DB_HOST, port=DB_PORT,
                user=DB_USER, password=DB_PASS,
                dbname=DB_NAME, connect_timeout=10,
            )
        LAST_DB_ERROR = ""
        print("[DB] Connection pool ready ✓")
        return pool
    except Exception as e:
        LAST_DB_ERROR = str(e)
        print(f"[DB ERROR] Cannot create pool: {e}")
        return None


def get_db():
    """Borrow a connection from the pool (creates pool on first call)."""
    global _db_pool, LAST_DB_ERROR
    with _pool_lock:
        if _db_pool is None:
            _db_pool = _build_pool()
        if _db_pool is None:
            return None
    try:
        conn = _db_pool.getconn()
        if conn.closed:
            # Connection went stale — reset pool
            with _pool_lock:
                try:
                    _db_pool.closeall()
                except Exception:
                    pass
                _db_pool = _build_pool()
            conn = _db_pool.getconn() if _db_pool else None
        return conn
    except Exception as e:
        LAST_DB_ERROR = str(e)
        print(f"[DB ERROR] getconn: {e}")
        return None


def release_db(conn):
    """Return a connection back to the pool."""
    global _db_pool
    if conn and _db_pool:
        try:
            _db_pool.putconn(conn)
        except Exception:
            try:
                conn.close()
            except Exception:
                pass


def query_db(sql, args=(), one=False, commit=False):
    """Execute a parameterized query and return results (uses pool)."""
    conn = get_db()
    if not conn:
        print(f"[QUERY ERROR] DB connection failed — cannot execute: {sql[:60]}")
        return None
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(sql, args)
        if commit:
            try:
                row = cur.fetchone() if cur.description else None
            except Exception:
                row = None
            conn.commit()
            if row is not None:
                return dict(row).get('id') or cur.rowcount or True
            return cur.rowcount or True
        return cur.fetchone() if one else cur.fetchall()
    except Error as e:
        print(f"[QUERY ERROR] {e}")
        try:
            conn.rollback()
        except Exception:
            pass
        return None
    except Exception as e:
        print(f"[QUERY ERROR] Unexpected: {e}")
        try:
            conn.rollback()
        except Exception:
            pass
        return None
    finally:
        release_db(conn)


# ═════════════════════════════════════════════
#  INIT DATABASE ON STARTUP
# ═════════════════════════════════════════════
def init_db():
    """Auto-create tables and default admin if missing."""
    conn = get_db()
    if not conn:
        print("[WARNING] Cannot connect to PostgreSQL. Check DB_CONFIG!")
        return
    try:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS admin (
                id SERIAL PRIMARY KEY,
                username VARCHAR(100) NOT NULL UNIQUE,
                password VARCHAR(255) NOT NULL,
                full_name VARCHAR(150) DEFAULT '',
                email VARCHAR(200) DEFAULT '',
                phone VARCHAR(30) DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        for col_name, col_def in [
            ('full_name', "VARCHAR(150) DEFAULT ''"),
            ('email', "VARCHAR(200) DEFAULT ''"),
            ('phone', "VARCHAR(30) DEFAULT ''"),
        ]:
            cur.execute("""
                SELECT column_name FROM information_schema.columns
                WHERE table_name='admin' AND column_name=%s
            """, (col_name,))
            if not cur.fetchone():
                cur.execute(f"ALTER TABLE admin ADD COLUMN {col_name} {col_def}")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS enquiries (
                id SERIAL PRIMARY KEY,
                name VARCHAR(150) NOT NULL,
                email VARCHAR(200) NOT NULL,
                phone VARCHAR(20) NOT NULL,
                service VARCHAR(100) DEFAULT 'General',
                subject VARCHAR(255) DEFAULT '',
                message TEXT NOT NULL,
                status VARCHAR(10) DEFAULT 'new' CHECK (status IN ('new','read','replied')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id SERIAL PRIMARY KEY,
                order_id VARCHAR(20) NOT NULL UNIQUE,
                name VARCHAR(150) NOT NULL,
                email VARCHAR(200) NOT NULL,
                phone VARCHAR(20) NOT NULL,
                service VARCHAR(100) NOT NULL,
                project_details TEXT NOT NULL,
                budget VARCHAR(100) DEFAULT 'To be discussed',
                final_amount VARCHAR(100) DEFAULT '',
                timeline VARCHAR(100) DEFAULT 'To be discussed',
                status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending','accepted','inprogress','completed','rejected')),
                expected_completion_date DATE DEFAULT NULL,
                admin_notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cur.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_name='orders' AND column_name='final_amount'
        """)
        if not cur.fetchone():
            cur.execute("ALTER TABLE orders ADD COLUMN final_amount VARCHAR(100) DEFAULT ''")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS clients (
                id SERIAL PRIMARY KEY,
                institute_name VARCHAR(200) NOT NULL,
                owner_name VARCHAR(150) NOT NULL,
                email VARCHAR(200) DEFAULT '',
                phone VARCHAR(30) DEFAULT '',
                location VARCHAR(150) DEFAULT '',
                projects_count INT DEFAULT 1,
                status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active','onboarding','completed','paused')),
                joined_date DATE DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS leads (
                id SERIAL PRIMARY KEY,
                institute_name VARCHAR(200) NOT NULL,
                owner_name VARCHAR(150) NOT NULL,
                phone VARCHAR(30) NOT NULL,
                location VARCHAR(150) DEFAULT '',
                source VARCHAR(100) DEFAULT 'Website',
                status VARCHAR(20) DEFAULT 'new' CHECK (status IN ('new','contacted','proposal','converted','lost')),
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id SERIAL PRIMARY KEY,
                title VARCHAR(200) NOT NULL,
                client_name VARCHAR(150) NOT NULL,
                service VARCHAR(100) DEFAULT 'Web Development',
                stage VARCHAR(20) DEFAULT 'design' CHECK (stage IN ('design','development','testing','delivered')),
                due_date DATE DEFAULT NULL,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                id SERIAL PRIMARY KEY,
                invoice_no VARCHAR(40) NOT NULL UNIQUE,
                client_name VARCHAR(150) NOT NULL,
                project_name VARCHAR(200) DEFAULT '',
                amount DECIMAL(12,2) NOT NULL DEFAULT 0.00,
                payment_date DATE DEFAULT NULL,
                method VARCHAR(60) DEFAULT 'UPI',
                status VARCHAR(10) DEFAULT 'paid' CHECK (status IN ('paid','pending','overdue')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                id SERIAL PRIMARY KEY,
                name VARCHAR(150) NOT NULL,
                business_role VARCHAR(200) NOT NULL,
                category VARCHAR(80) DEFAULT 'Business',
                rating INT DEFAULT 5 CHECK (rating >= 1 AND rating <= 5),
                review_text TEXT NOT NULL,
                order_id VARCHAR(20) DEFAULT '',
                is_visible SMALLINT DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS admin_settings (
                id INT PRIMARY KEY,
                full_name VARCHAR(150) DEFAULT 'Nexora Admin',
                email VARCHAR(200) DEFAULT 'nexorainnovationshub@gmail.com',
                phone VARCHAR(30) DEFAULT '+91 7017096272',
                email_notifications SMALLINT DEFAULT 1,
                whatsapp_alerts SMALLINT DEFAULT 0,
                two_factor_auth SMALLINT DEFAULT 0,
                new_lead_alerts SMALLINT DEFAULT 1,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cur.execute("""
            INSERT INTO admin_settings (id, full_name, email, phone)
            VALUES (1, 'Nexora Admin', 'nexorainnovationshub@gmail.com', '+91 7017096272')
            ON CONFLICT (id) DO NOTHING
        """)
        conn.commit()

        cur.execute("DELETE FROM admin WHERE username = %s", ('NexoraWebDev',))
        conn.commit()

        cur.execute("SELECT id, password, full_name FROM admin WHERE username = %s", (DEFAULT_ADMIN_USER,))
        row = cur.fetchone()
        if not row:
            hashed = generate_password_hash(DEFAULT_ADMIN_PASS, method='pbkdf2:sha256')
            cur.execute(
                "INSERT INTO admin (username, password, full_name, email, phone) VALUES (%s, %s, %s, %s, %s)",
                (DEFAULT_ADMIN_USER, hashed, DEFAULT_ADMIN_USER, EMAIL_ADDRESS, '+91 7017096272'),
            )
            conn.commit()
            print(f"[✓] Default admin created: {DEFAULT_ADMIN_USER}")
        else:
            if not row[1].startswith(('scrypt:', 'pbkdf2:')) or row[1].endswith('$placeholder'):
                hashed = generate_password_hash(DEFAULT_ADMIN_PASS, method='pbkdf2:sha256')
                cur.execute("UPDATE admin SET password = %s WHERE id = %s", (hashed, row[0]))
            if not (row[2] or '').strip():
                cur.execute("UPDATE admin SET full_name = %s WHERE id = %s", (DEFAULT_ADMIN_USER, row[0]))
            conn.commit()

        print("[✓] PostgreSQL database & tables ready!")
    except Error as e:
        print(f"[DB INIT ERROR] {e}")
        try:
            conn.rollback()
        except Exception:
            pass
    finally:
        release_db(conn)


# ═════════════════════════════════════════════
#  HELPERS
# ═════════════════════════════════════════════
def generate_order_id():
    """Generate unique order ID like NL-XXXXXX."""
    suffix = ''.join(random.choices(string.digits, k=6))
    return f"NL-{suffix}"


def send_email(to_email, subject, body_html):
    """Send email via Gmail SMTP in a background thread so API requests never block or time out."""
    if not EMAIL_PASSWORD or EMAIL_PASSWORD == 'YOUR_GMAIL_APP_PASSWORD':
        return False

    def _deliver():
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From']    = EMAIL_ADDRESS
            msg['To']      = to_email
            msg.attach(MIMEText(body_html, 'html'))

            with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=10) as server:
                server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
                server.sendmail(EMAIL_ADDRESS, to_email, msg.as_string())
        except Exception as e:
            print(f"[EMAIL ERROR] {e}")

    threading.Thread(target=_deliver, daemon=True).start()
    return True


def admin_required(f):
    """Decorator: protect admin pages & APIs."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('is_admin'):
            if request.path.startswith('/api/'):
                return jsonify({'success': False, 'message': 'Unauthorized'}), 401
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated


# ═════════════════════════════════════════════
#  PUBLIC VISITOR ROUTES
# ═════════════════════════════════════════════
@app.route('/')
def home():
    return render_template('index.html')


@app.route('/enquiry')
def enquiry():
    service = request.args.get('service', '')
    return render_template('enquiry.html', preselect_service=service)


@app.route('/order')
def order():
    service = request.args.get('service', '')
    return render_template('order.html', preselect_service=service)


@app.route('/track')
def track():
    return render_template('track.html')


@app.route('/thank-you')
def thank_you():
    return render_template(
        'thank_you.html',
        sub_type=request.args.get('type', 'enquiry'),
        order_id=request.args.get('id', ''),
        name=request.args.get('name', ''),
        service=request.args.get('service', ''),
    )


@app.route('/google1213d62f2cebf45a.html')
def google_verification():
    return 'google-site-verification: google1213d62f2cebf45a.html'


@app.route('/google14106485b66bdfe6.html')
def google_verification_2():
    return 'google-site-verification: google14106485b66bdfe6.html'


# ═════════════════════════════════════════════
#  ENQUIRY API
# ═════════════════════════════════════════════
@app.route('/api/enquiry', methods=['POST'])
def submit_enquiry():
    data = request.get_json(silent=True) or request.form or {}
    name    = (data.get('name') or '').strip()
    email   = (data.get('email') or '').strip()
    phone   = (data.get('phone') or '').strip()
    service = (data.get('service') or 'General').strip()
    subject = (data.get('subject') or '').strip()
    message = (data.get('message') or '').strip()

    if not all([name, email, phone, message]):
        return jsonify({'success': False, 'message': 'Please fill all required fields (Name, Email, Phone, Message).'}), 400

    # Check DB connectivity upfront
    _test_conn = get_db()
    if _test_conn is None:
        return jsonify({'success': False, 'message': 'Database unreachable right now. Please try again in a moment.'}), 503
    _test_conn.close()

    res = query_db(
        "INSERT INTO enquiries (name,email,phone,service,subject,message) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",
        (name, email, phone, service, subject, message),
        commit=True
    )
    if res is None:
        init_db()
        res = query_db(
            "INSERT INTO enquiries (name,email,phone,service,subject,message) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",
            (name, email, phone, service, subject, message),
            commit=True
        )
    if res is None:
        return jsonify({'success': False, 'message': 'Database error while saving enquiry. Please try again shortly.'}), 500

    send_email(
        ADMIN_EMAIL,
        f"New Enquiry: {subject or service} from {name}",
        f"""
        <h2 style="color:#00d4ff">New Enquiry — Nexora Labs</h2>
        <p><b>Name:</b> {name}</p>
        <p><b>Email:</b> {email}</p>
        <p><b>Phone:</b> {phone}</p>
        <p><b>Enquiry For:</b> {service}</p>
        <p><b>Subject:</b> {subject}</p>
        <p><b>Message:</b><br>{message}</p>
        """
    )
    return jsonify({
        'success': True,
        'message': 'Enquiry submitted successfully! We will contact you via email or phone soon.',
        'name': name,
        'service': service,
    })


# ═════════════════════════════════════════════
#  ORDER API
# ═════════════════════════════════════════════
@app.route('/api/order', methods=['POST'])
def submit_order():
    data = request.get_json(silent=True) or request.form or {}
    name            = (data.get('name') or '').strip()
    email           = (data.get('email') or '').strip()
    phone           = (data.get('phone') or '').strip()
    service         = (data.get('service') or '').strip()
    project_details = (data.get('projectDetails') or '').strip()
    budget          = (data.get('budget') or 'To be discussed').strip()
    timeline        = (data.get('timeline') or 'To be discussed').strip()

    if not all([name, email, phone, service, project_details]):
        return jsonify({'success': False, 'message': 'Please fill all required fields (Name, Email, Phone, Service, Requirements).'}), 400

    # Check DB connectivity upfront — give clear error instead of silent timeout
    _test_conn = get_db()
    if _test_conn is None:
        return jsonify({'success': False, 'message': f'Database unreachable right now. Please try again in a moment. (Tip: If testing locally, ensure PostgreSQL is running and .env has DATABASE_URL)'}), 503
    _test_conn.close()

    order_id = generate_order_id()
    # Avoid duplicate order IDs (max 5 tries)
    for _ in range(5):
        if not query_db("SELECT id FROM orders WHERE order_id=%s", (order_id,), one=True):
            break
        order_id = generate_order_id()

    res = query_db(
        """INSERT INTO orders
           (order_id,name,email,phone,service,project_details,budget,timeline)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
        (order_id, name, email, phone, service, project_details, budget, timeline),
        commit=True
    )
    if res is None:
        # Maybe table missing — auto-create and retry once
        init_db()
        res = query_db(
            """INSERT INTO orders
               (order_id,name,email,phone,service,project_details,budget,timeline)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
            (order_id, name, email, phone, service, project_details, budget, timeline),
            commit=True
        )
    if res is None:
        return jsonify({'success': False, 'message': 'Database error while saving order. Please try again shortly.'}), 500

    send_email(
        ADMIN_EMAIL,
        f"New Project Order #{order_id} from {name}",
        f"""
        <h2 style="color:#7b2fff">New Order Received — Nexora Labs</h2>
        <p><b>Order ID:</b> {order_id}</p>
        <p><b>Name:</b> {name}</p>
        <p><b>Email:</b> {email}</p>
        <p><b>Phone:</b> {phone}</p>
        <p><b>Service:</b> {service}</p>
        <p><b>Budget:</b> {budget}</p>
        <p><b>Timeline:</b> {timeline}</p>
        <p><b>Details:</b><br>{project_details}</p>
        """
    )

    return jsonify({
        'success': True,
        'message': 'Order submitted successfully! Save your Order ID to track status & completion date.',
        'orderId': order_id,
        'name': name,
        'service': service,
    })


# ═════════════════════════════════════════════
#  ORDER TRACKING API (Customer View)
# ═════════════════════════════════════════════
@app.route('/api/order/track/<order_id>')
def track_order(order_id):
    row = query_db(
        """SELECT order_id, name, service, budget, final_amount, status,
                  expected_completion_date, admin_notes, created_at
           FROM orders WHERE order_id=%s""",
        (order_id.strip().upper(),), one=True
    )
    if not row:
        return jsonify({'success': False, 'message': 'Order not found. Please check your Order ID.'})

    ecd = row['expected_completion_date']
    row['expected_completion_date'] = ecd.strftime('%Y-%m-%d') if ecd else None
    row['created_at'] = row['created_at'].strftime('%Y-%m-%d %H:%M:%S')
    return jsonify({'success': True, 'data': row})


@app.route('/api/orders/customer')
def customer_orders():
    """Allow a customer to view their own orders by email."""
    email = request.args.get('email', '').strip().lower()
    if not email:
        return jsonify({'success': False, 'message': 'Please enter your email address.'}), 400

    rows = query_db(
        """SELECT order_id, name, service, budget, final_amount, status,
                  expected_completion_date, admin_notes, created_at
           FROM orders WHERE LOWER(email)=%s ORDER BY created_at DESC""",
        (email,)
    )
    if rows is None:
        return jsonify({'success': False, 'message': 'Database error.'}), 500

    for r in rows:
        ecd = r.get('expected_completion_date')
        r['expected_completion_date'] = ecd.strftime('%Y-%m-%d') if ecd else None
        r['created_at'] = r['created_at'].strftime('%Y-%m-%d %H:%M:%S')

    return jsonify({'success': True, 'orders': rows})


# ═════════════════════════════════════════════
#  ADMIN — LOGIN / LOGOUT
# ═════════════════════════════════════════════
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        data     = request.get_json(silent=True) or request.form
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()

        conn = get_db()
        if not conn:
            init_db()
            conn = get_db()
        if not conn:
            return jsonify({
                'success': False,
                'message': f'MySQL database se connect nahi ho paa raha! Error: {LAST_DB_ERROR}'
            }), 500
        conn.close()

        admin = query_db("SELECT * FROM admin WHERE username=%s", (username,), one=True)
        if admin is None:
            # Table might not exist yet if DB was created manually empty
            init_db()
            admin = query_db("SELECT * FROM admin WHERE username=%s", (username,), one=True)

        if not admin:
            print(f"[LOGIN] Username '{username}' not found in admin table.")
            return jsonify({'success': False, 'message': 'Invalid username or password!'})

        stored_hash = admin.get('password', '')
        valid = False
        try:
            valid = check_password_hash(stored_hash, password)
        except Exception as exc:
            print(f"[LOGIN] Hash check error for '{username}': {exc}")

        if valid:
            session.permanent     = False
            session['is_admin']   = True
            session['admin_user'] = admin['username']
            session['admin_id']   = admin['id']
            return jsonify({'success': True, 'message': 'Login successful!', 'username': admin['username']})

        print(f"[LOGIN] Password mismatch for '{username}' (stored prefix: {stored_hash[:18]}...)")
        return jsonify({'success': False, 'message': 'Invalid username or password!'})

    return render_template('admin_login.html')


@app.route('/admin/logout', methods=['POST'])
def admin_logout():
    session.clear()
    return jsonify({'success': True})


@app.route('/api/admin/check')
def admin_check():
    return jsonify({'isAdmin': bool(session.get('is_admin'))})


# ═════════════════════════════════════════════
#  ADMIN — DASHBOARD PAGE
# ═════════════════════════════════════════════
@app.route('/admin')
@admin_required
def admin_dashboard():
    return render_template('admin.html')


# ═════════════════════════════════════════════
#  ADMIN — DATA APIs
# ═════════════════════════════════════════════
@app.route('/api/admin/stats')
@admin_required
def admin_stats():
    def count_val(sql):
        res = query_db(sql, one=True)
        return res['c'] if res else 0

    return jsonify({
        'total_orders':    count_val("SELECT COUNT(*) as c FROM orders"),
        'pending_orders':  count_val("SELECT COUNT(*) as c FROM orders WHERE status='pending'"),
        'active_orders':   count_val("SELECT COUNT(*) as c FROM orders WHERE status IN ('accepted','inprogress')"),
        'total_enquiries': count_val("SELECT COUNT(*) as c FROM enquiries"),
        'new_enquiries':   count_val("SELECT COUNT(*) as c FROM enquiries WHERE status='new'"),
    })


@app.route('/api/admin/enquiries')
@admin_required
def get_enquiries():
    rows = query_db("SELECT * FROM enquiries ORDER BY created_at DESC") or []
    for r in rows:
        r['created_at'] = r['created_at'].strftime('%Y-%m-%d %H:%M')
    return jsonify(rows)


@app.route('/api/admin/enquiry/<int:eid>', methods=['PATCH', 'DELETE'])
@admin_required
def manage_enquiry(eid):
    if request.method == 'PATCH':
        data   = request.get_json(silent=True) or {}
        status = data.get('status', 'read')
        query_db("UPDATE enquiries SET status=%s WHERE id=%s", (status, eid), commit=True)
        return jsonify({'success': True})
    if request.method == 'DELETE':
        query_db("DELETE FROM enquiries WHERE id=%s", (eid,), commit=True)
        return jsonify({'success': True})


@app.route('/api/admin/orders')
@admin_required
def get_orders():
    rows = query_db("SELECT * FROM orders ORDER BY created_at DESC") or []
    for r in rows:
        r['created_at'] = r['created_at'].strftime('%Y-%m-%d %H:%M')
        r['updated_at'] = r['updated_at'].strftime('%Y-%m-%d %H:%M')
        ecd = r.get('expected_completion_date')
        r['expected_completion_date'] = ecd.strftime('%Y-%m-%d') if ecd else None
    return jsonify(rows)


@app.route('/api/admin/order/<int:oid>', methods=['PATCH', 'DELETE'])
@admin_required
def manage_order(oid):
    if request.method == 'PATCH':
        data = request.get_json(silent=True) or {}
        existing = query_db("SELECT status, expected_completion_date, final_amount, admin_notes FROM orders WHERE id=%s", (oid,), one=True) or {}
        status = data['status'] if 'status' in data and data['status'] is not None else existing.get('status', 'pending')
        ecd = (data['expected_completion_date'] or None) if 'expected_completion_date' in data else existing.get('expected_completion_date')
        final_amount = (data.get('final_amount') or '').strip() if 'final_amount' in data else (existing.get('final_amount') or '')
        notes = data.get('admin_notes', '') if 'admin_notes' in data else (existing.get('admin_notes') or '')
        query_db(
            "UPDATE orders SET status=%s, expected_completion_date=%s, final_amount=%s, admin_notes=%s, updated_at=CURRENT_TIMESTAMP WHERE id=%s",
            (status, ecd, final_amount, notes, oid), commit=True
        )
        return jsonify({'success': True})
    if request.method == 'DELETE':
        query_db("DELETE FROM orders WHERE id=%s", (oid,), commit=True)
        return jsonify({'success': True})


# ═════════════════════════════════════════════
#  REVIEWS API (Hidden/Empty by Default Until Approved)
# ═════════════════════════════════════════════
@app.route('/api/reviews', methods=['GET', 'POST'])
def public_reviews():
    if request.method == 'GET':
        rows = query_db(
            """SELECT id, name, business_role, category, rating, review_text, created_at
               FROM reviews WHERE is_visible = 1 ORDER BY created_at DESC"""
        )
        if rows is None:
            return jsonify([])
        for r in rows:
            r['created_at'] = r['created_at'].strftime('%Y-%m-%d')
        return jsonify(rows)

    data = request.get_json(silent=True) or request.form
    name = (data.get('name') or '').strip()
    business_role = (data.get('business_role') or '').strip()
    category = (data.get('category') or 'Business').strip()
    review_text = (data.get('review_text') or '').strip()
    order_id = (data.get('order_id') or '').strip().upper()
    try:
        rating = max(1, min(5, int(data.get('rating') or 5)))
    except (TypeError, ValueError):
        rating = 5

    if not all([name, business_role, review_text]):
        return jsonify({'success': False, 'message': 'Please fill your name, business/role, and review text.'}), 400

    rid = query_db(
        """INSERT INTO reviews (name, business_role, category, rating, review_text, order_id, is_visible)
           VALUES (%s,%s,%s,%s,%s,%s,0) RETURNING id""",
        (name, business_role, category, rating, review_text, order_id),
        commit=True
    )
    if rid is None:
        return jsonify({'success': False, 'message': 'Could not save review right now.'}), 500
    return jsonify({
        'success': True,
        'message': 'Thank you! Your review has been submitted and is pending admin approval before appearing on the website.'
    })


@app.route('/api/admin/reviews', methods=['GET', 'POST'])
@admin_required
def admin_reviews():
    if request.method == 'GET':
        rows = query_db("SELECT * FROM reviews ORDER BY created_at DESC") or []
        for r in rows:
            r['created_at'] = r['created_at'].strftime('%Y-%m-%d %H:%M')
        return jsonify(rows)

    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    business_role = (data.get('business_role') or '').strip()
    category = (data.get('category') or 'Business').strip()
    review_text = (data.get('review_text') or '').strip()
    order_id = (data.get('order_id') or '').strip().upper()
    is_visible = 1 if data.get('is_visible', True) else 0
    try:
        rating = max(1, min(5, int(data.get('rating') or 5)))
    except (TypeError, ValueError):
        rating = 5

    if not all([name, business_role, review_text]):
        return jsonify({'success': False, 'message': 'Name, business/role, and review are required.'}), 400

    rid = query_db(
        """INSERT INTO reviews (name, business_role, category, rating, review_text, order_id, is_visible)
           VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
        (name, business_role, category, rating, review_text, order_id, is_visible),
        commit=True
    )
    return jsonify({'success': rid is not None, 'id': rid})


@app.route('/api/admin/review/<int:rid>', methods=['PATCH', 'DELETE'])
@admin_required
def manage_review(rid):
    if request.method == 'PATCH':
        data = request.get_json(silent=True) or {}
        is_visible = 1 if data.get('is_visible') else 0
        query_db("UPDATE reviews SET is_visible=%s WHERE id=%s", (is_visible, rid), commit=True)
        return jsonify({'success': True})
    query_db("DELETE FROM reviews WHERE id=%s", (rid,), commit=True)
    return jsonify({'success': True})


# ─────────────────────────────────────────────
#  ADMIN — CLIENTS, LEADS, PROJECTS, PAYMENTS, SETTINGS APIs
# ─────────────────────────────────────────────
@app.route('/api/admin/clients', methods=['GET', 'POST'])
@admin_required
def admin_clients():
    if request.method == 'GET':
        rows = query_db("SELECT * FROM clients ORDER BY created_at DESC") or []
        for r in rows:
            jd = r.get('joined_date')
            r['joined_date'] = jd.strftime('%Y-%m-%d') if jd else r['created_at'].strftime('%Y-%m-%d')
            r['created_at'] = r['created_at'].strftime('%Y-%m-%d %H:%M')
        return jsonify(rows)

    data = request.get_json(silent=True) or {}
    institute_name = data.get('institute_name', '').strip()
    owner_name = data.get('owner_name', '').strip()
    if not institute_name or not owner_name:
        return jsonify({'success': False, 'message': 'Institute name and owner name are required.'}), 400
    cid = query_db(
        """INSERT INTO clients (institute_name, owner_name, email, phone, location, projects_count, status, joined_date)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
        (
            institute_name,
            owner_name,
            data.get('email', '').strip(),
            data.get('phone', '').strip(),
            data.get('location', '').strip(),
            int(data.get('projects_count') or 1),
            data.get('status', 'active'),
            data.get('joined_date') or None,
        ),
        commit=True
    )
    return jsonify({'success': cid is not None, 'id': cid})


@app.route('/api/admin/client/<int:cid>', methods=['PATCH', 'DELETE'])
@admin_required
def manage_client(cid):
    if request.method == 'PATCH':
        data = request.get_json(silent=True) or {}
        query_db(
            "UPDATE clients SET status=%s, projects_count=%s WHERE id=%s",
            (data.get('status', 'active'), int(data.get('projects_count') or 1), cid),
            commit=True
        )
        return jsonify({'success': True})
    query_db("DELETE FROM clients WHERE id=%s", (cid,), commit=True)
    return jsonify({'success': True})


@app.route('/api/admin/leads', methods=['GET', 'POST'])
@admin_required
def admin_leads():
    if request.method == 'GET':
        rows = query_db("SELECT * FROM leads ORDER BY created_at DESC") or []
        for r in rows:
            r['created_at'] = r['created_at'].strftime('%Y-%m-%d %H:%M')
        return jsonify(rows)

    data = request.get_json(silent=True) or {}
    institute_name = data.get('institute_name', '').strip()
    owner_name = data.get('owner_name', '').strip()
    phone = data.get('phone', '').strip()
    if not all([institute_name, owner_name, phone]):
        return jsonify({'success': False, 'message': 'Institute name, owner name, and phone are required.'}), 400
    lid = query_db(
        """INSERT INTO leads (institute_name, owner_name, phone, location, source, status, notes)
           VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
        (
            institute_name,
            owner_name,
            phone,
            data.get('location', '').strip(),
            data.get('source', 'Website').strip(),
            data.get('status', 'new'),
            data.get('notes', '').strip(),
        ),
        commit=True
    )
    return jsonify({'success': lid is not None, 'id': lid})


@app.route('/api/admin/lead/<int:lid>', methods=['PATCH', 'DELETE'])
@admin_required
def manage_lead(lid):
    if request.method == 'PATCH':
        data = request.get_json(silent=True) or {}
        query_db("UPDATE leads SET status=%s WHERE id=%s", (data.get('status', 'contacted'), lid), commit=True)
        return jsonify({'success': True})
    query_db("DELETE FROM leads WHERE id=%s", (lid,), commit=True)
    return jsonify({'success': True})


@app.route('/api/admin/projects', methods=['GET', 'POST'])
@admin_required
def admin_projects():
    if request.method == 'GET':
        rows = query_db("SELECT * FROM projects ORDER BY created_at DESC") or []
        for r in rows:
            dd = r.get('due_date')
            r['due_date'] = dd.strftime('%Y-%m-%d') if dd else None
            r['created_at'] = r['created_at'].strftime('%Y-%m-%d %H:%M')
        return jsonify(rows)

    data = request.get_json(silent=True) or {}
    title = data.get('title', '').strip()
    client_name = data.get('client_name', '').strip()
    if not title or not client_name:
        return jsonify({'success': False, 'message': 'Project title and client name are required.'}), 400
    pid = query_db(
        """INSERT INTO projects (title, client_name, service, stage, due_date, notes)
           VALUES (%s,%s,%s,%s,%s,%s) RETURNING id""",
        (
            title,
            client_name,
            data.get('service', 'Web Development').strip(),
            data.get('stage', 'design'),
            data.get('due_date') or None,
            data.get('notes', '').strip(),
        ),
        commit=True
    )
    return jsonify({'success': pid is not None, 'id': pid})


@app.route('/api/admin/project/<int:pid>', methods=['PATCH', 'DELETE'])
@admin_required
def manage_project(pid):
    if request.method == 'PATCH':
        data = request.get_json(silent=True) or {}
        query_db("UPDATE projects SET stage=%s WHERE id=%s", (data.get('stage', 'design'), pid), commit=True)
        return jsonify({'success': True})
    query_db("DELETE FROM projects WHERE id=%s", (pid,), commit=True)
    return jsonify({'success': True})


@app.route('/api/admin/payments', methods=['GET', 'POST'])
@admin_required
def admin_payments():
    if request.method == 'GET':
        rows = query_db("SELECT * FROM payments ORDER BY COALESCE(payment_date, DATE(created_at)) DESC, id DESC") or []
        for r in rows:
            r['amount'] = float(r.get('amount') or 0)
            pd = r.get('payment_date')
            r['payment_date'] = pd.strftime('%Y-%m-%d') if pd else r['created_at'].strftime('%Y-%m-%d')
            r['created_at'] = r['created_at'].strftime('%Y-%m-%d %H:%M')
        return jsonify(rows)

    data = request.get_json(silent=True) or {}
    client_name = data.get('client_name', '').strip()
    try:
        amount = float(data.get('amount') or 0)
    except (TypeError, ValueError):
        amount = 0
    if not client_name or amount <= 0:
        return jsonify({'success': False, 'message': 'Client name and valid amount are required.'}), 400

    invoice_no = data.get('invoice_no', '').strip() or f"INV-{''.join(random.choices(string.digits, k=5))}"
    pay_id = query_db(
        """INSERT INTO payments (invoice_no, client_name, project_name, amount, payment_date, method, status)
           VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
        (
            invoice_no,
            client_name,
            data.get('project_name', '').strip(),
            amount,
            data.get('payment_date') or None,
            data.get('method', 'UPI').strip(),
            data.get('status', 'paid'),
        ),
        commit=True
    )
    if pay_id is None:
        return jsonify({'success': False, 'message': 'Could not save payment (duplicate invoice number?).'}), 400
    return jsonify({'success': True, 'id': pay_id})


@app.route('/api/admin/payment/<int:pay_id>', methods=['PATCH', 'DELETE'])
@admin_required
def manage_payment(pay_id):
    if request.method == 'PATCH':
        data = request.get_json(silent=True) or {}
        query_db("UPDATE payments SET status=%s WHERE id=%s", (data.get('status', 'paid'), pay_id), commit=True)
        return jsonify({'success': True})
    query_db("DELETE FROM payments WHERE id=%s", (pay_id,), commit=True)
    return jsonify({'success': True})


def _verify_admin_credentials(username, password):
    """Return admin row if username and password match, else None."""
    if not username or not password:
        return None
    admin = query_db("SELECT * FROM admin WHERE username=%s", (username,), one=True)
    if not admin:
        return None
    try:
        if check_password_hash(admin.get('password', ''), password):
            return admin
    except Exception:
        pass
    return None


@app.route('/api/admin/settings', methods=['GET', 'POST'])
@admin_required
def admin_settings_api():
    current_user = session.get('admin_user') or DEFAULT_ADMIN_USER
    if request.method == 'GET':
        admin_row = query_db(
            "SELECT username, full_name, email, phone FROM admin WHERE username=%s",
            (current_user,), one=True
        ) or {}
        toggles = query_db(
            "SELECT email_notifications, whatsapp_alerts, two_factor_auth, new_lead_alerts FROM admin_settings WHERE id=1",
            one=True
        ) or {}
        return jsonify({
            'username': admin_row.get('username') or current_user,
            'full_name': (admin_row.get('full_name') or '').strip() or current_user,
            'email': (admin_row.get('email') or '').strip() or EMAIL_ADDRESS,
            'phone': (admin_row.get('phone') or '').strip(),
            'email_notifications': toggles.get('email_notifications', 1),
            'whatsapp_alerts': toggles.get('whatsapp_alerts', 0),
            'two_factor_auth': toggles.get('two_factor_auth', 0),
            'new_lead_alerts': toggles.get('new_lead_alerts', 1),
        })

    data = request.get_json(silent=True) or {}
    full_name = (data.get('full_name') or '').strip() or current_user
    email = (data.get('email') or '').strip()
    phone = (data.get('phone') or '').strip()

    res_admin = query_db(
        "UPDATE admin SET full_name=%s, email=%s, phone=%s WHERE username=%s",
        (full_name, email, phone, current_user),
        commit=True
    )
    res_toggles = query_db(
        """INSERT INTO admin_settings
               (id, full_name, email, phone, email_notifications, whatsapp_alerts, two_factor_auth, new_lead_alerts)
           VALUES (1, %s, %s, %s, %s, %s, %s, %s)
           ON CONFLICT (id) DO UPDATE SET
               full_name=EXCLUDED.full_name,
               email=EXCLUDED.email,
               phone=EXCLUDED.phone,
               email_notifications=EXCLUDED.email_notifications,
               whatsapp_alerts=EXCLUDED.whatsapp_alerts,
               two_factor_auth=EXCLUDED.two_factor_auth,
               new_lead_alerts=EXCLUDED.new_lead_alerts""",
        (
            full_name,
            email,
            phone,
            1 if data.get('email_notifications') else 0,
            1 if data.get('whatsapp_alerts') else 0,
            1 if data.get('two_factor_auth') else 0,
            1 if data.get('new_lead_alerts') else 0,
        ),
        commit=True
    )
    if res_admin is None or res_toggles is None:
        return jsonify({'success': False, 'message': 'Database error while saving settings.'}), 500

    new_pwd = (data.get('new_password') or '').strip()
    if new_pwd:
        if len(new_pwd) < 6:
            return jsonify({'success': False, 'message': 'New password must be at least 6 characters.'}), 400
        hashed = generate_password_hash(new_pwd, method='pbkdf2:sha256')
        query_db("UPDATE admin SET password=%s WHERE username=%s", (hashed, current_user), commit=True)

    return jsonify({
        'success': True,
        'message': 'Settings saved successfully!',
        'username': current_user,
        'full_name': full_name,
        'email': email,
        'phone': phone,
    })


@app.route('/api/admin/manage/list', methods=['POST'])
def admin_manage_list():
    data = request.get_json(silent=True) or {}
    auth = _verify_admin_credentials(
        (data.get('auth_username') or '').strip(),
        (data.get('auth_password') or '').strip()
    )
    if not auth:
        return jsonify({'success': False, 'message': 'Invalid authorizing admin username or password.'}), 401
    rows = query_db("SELECT id, username, full_name, created_at FROM admin ORDER BY id ASC") or []
    for r in rows:
        r['created_at'] = r['created_at'].strftime('%Y-%m-%d %H:%M')
    return jsonify({'success': True, 'admins': rows})


@app.route('/api/admin/manage/add', methods=['POST'])
def admin_manage_add():
    data = request.get_json(silent=True) or {}
    auth = _verify_admin_credentials(
        (data.get('auth_username') or '').strip(),
        (data.get('auth_password') or '').strip()
    )
    if not auth:
        return jsonify({'success': False, 'message': 'Invalid existing admin username or password.'}), 401

    new_user = (data.get('new_username') or '').strip()
    new_pass = (data.get('new_password') or '').strip()
    if len(new_user) < 3:
        return jsonify({'success': False, 'message': 'New admin username must be at least 3 characters.'}), 400
    if len(new_pass) < 6:
        return jsonify({'success': False, 'message': 'New admin password must be at least 6 characters.'}), 400
    if query_db("SELECT id FROM admin WHERE username=%s", (new_user,), one=True):
        return jsonify({'success': False, 'message': f"Admin '{new_user}' already exists."}), 409

    hashed = generate_password_hash(new_pass, method='pbkdf2:sha256')
    aid = query_db(
        "INSERT INTO admin (username, password, full_name, email, phone) VALUES (%s, %s, %s, %s, %s) RETURNING id",
        (new_user, hashed, new_user, EMAIL_ADDRESS, ''),
        commit=True
    )
    if aid is None:
        return jsonify({'success': False, 'message': 'Database error while adding admin.'}), 500
    return jsonify({'success': True, 'id': aid, 'message': f"Admin '{new_user}' added! You can now sign in with it."})


@app.route('/api/admin/manage/delete', methods=['POST'])
def admin_manage_delete():
    data = request.get_json(silent=True) or {}
    auth = _verify_admin_credentials(
        (data.get('auth_username') or '').strip(),
        (data.get('auth_password') or '').strip()
    )
    if not auth:
        return jsonify({'success': False, 'message': 'Invalid existing admin username or password.'}), 401

    target_user = (data.get('target_username') or '').strip()
    if not target_user:
        return jsonify({'success': False, 'message': 'Please enter the admin username to delete.'}), 400
    target = query_db("SELECT id, username FROM admin WHERE username=%s", (target_user,), one=True)
    if not target:
        return jsonify({'success': False, 'message': f"Admin '{target_user}' not found."}), 404

    total_row = query_db("SELECT COUNT(*) as c FROM admin", one=True)
    if not total_row or total_row['c'] <= 1:
        return jsonify({'success': False, 'message': 'At least one admin account must remain.'}), 400
    if target['username'] == auth['username']:
        return jsonify({'success': False, 'message': 'Authorize using the other admin to delete this account.'}), 400

    query_db("DELETE FROM admin WHERE id=%s", (target['id'],), commit=True)
    if session.get('admin_user') == target['username']:
        session.clear()
    return jsonify({'success': True, 'message': f"Admin '{target_user}' deleted successfully."})


@app.route('/api/admin/admins', methods=['GET', 'POST'])
@admin_required
def admin_accounts_api():
    if request.method == 'GET':
        rows = query_db("SELECT id, username, created_at FROM admin ORDER BY id ASC") or []
        for r in rows:
            r['created_at'] = r['created_at'].strftime('%Y-%m-%d %H:%M')
            r['is_current'] = (r['username'] == session.get('admin_user'))
        return jsonify(rows)

    data = request.get_json(silent=True) or {}
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    if len(username) < 3:
        return jsonify({'success': False, 'message': 'Username must be at least 3 characters.'}), 400
    if len(password) < 6:
        return jsonify({'success': False, 'message': 'Password must be at least 6 characters.'}), 400
    if query_db("SELECT id FROM admin WHERE username=%s", (username,), one=True):
        return jsonify({'success': False, 'message': f"Admin '{username}' already exists."}), 409

    hashed = generate_password_hash(password, method='pbkdf2:sha256')
    aid = query_db(
        "INSERT INTO admin (username, password, full_name, email, phone) VALUES (%s, %s, %s, %s, %s) RETURNING id",
        (username, hashed, username, EMAIL_ADDRESS, ''),
        commit=True
    )
    if aid is None:
        return jsonify({'success': False, 'message': 'Could not create admin account.'}), 500
    return jsonify({'success': True, 'id': aid, 'message': f"Admin '{username}' added!"})


@app.route('/api/admin/admin/<int:aid>', methods=['DELETE'])
@admin_required
def delete_admin_account(aid):
    target = query_db("SELECT id, username FROM admin WHERE id=%s", (aid,), one=True)
    if not target:
        return jsonify({'success': False, 'message': 'Admin not found.'}), 404
    if target['username'] == session.get('admin_user'):
        return jsonify({'success': False, 'message': 'You cannot remove your currently logged-in admin account.'}), 400
    total_row = query_db("SELECT COUNT(*) as c FROM admin", one=True)
    if not total_row or total_row['c'] <= 1:
        return jsonify({'success': False, 'message': 'At least one admin account must remain.'}), 400
    query_db("DELETE FROM admin WHERE id=%s", (aid,), commit=True)
    return jsonify({'success': True})


# ═════════════════════════════════════════════
#  RUN
# ═════════════════════════════════════════════
def reset_default_admin():
    """Ensure default admin exists with a fresh pbkdf2:sha256 hash."""
    init_db()
    hashed = generate_password_hash(DEFAULT_ADMIN_PASS, method='pbkdf2:sha256')
    existing = query_db("SELECT id FROM admin WHERE username=%s", (DEFAULT_ADMIN_USER,), one=True)
    if existing:
        query_db("UPDATE admin SET password=%s WHERE id=%s", (hashed, existing['id']), commit=True)
    else:
        query_db("INSERT INTO admin (username, password) VALUES (%s, %s) RETURNING id", (DEFAULT_ADMIN_USER, hashed), commit=True)
    print(f"[✓] Admin '{DEFAULT_ADMIN_USER}' reset with password '{DEFAULT_ADMIN_PASS}'")


init_db()

if __name__ == '__main__':
    import sys
    if '--reset-admin' in sys.argv:
        reset_default_admin()
        sys.exit(0)
    print("\n" + "═"*55)
    print("   NEXORA LABS — Building Digital Futures")
    print("   Contact: nexorainnovationshub@gmail.com")
    print("   Phone  : +91 7017096272 / +91 7015993958")
    print("═"*55)
    print("\n🚀 Server: http://localhost:5000")
    print("🔑 Admin : http://localhost:5000/admin/login")
    print(f"   Default Admin: {DEFAULT_ADMIN_USER}")
    print("═"*55 + "\n")
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)
