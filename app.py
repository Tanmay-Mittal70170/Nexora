"""
╔══════════════════════════════════════════════════════════════╗
║          NEXORA LABS — Flask Backend (app.py)                ║
║          Tagline : Building Digital Futures                  ║
║          Database: PostgreSQL (Supabase / .env override)     ║
║          Contact : nexorainnovationshub@gmail.com            ║
║          Phone   : 7017096272 / 7015993958                   ║
╚══════════════════════════════════════════════════════════════╝
"""

import gzip
import json
import os
import random
import re
import secrets
import signal
import smtplib
import sqlite3
import string
import threading
import time
import traceback
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from functools import wraps

try:
    import psycopg2
    import psycopg2.extras
    import psycopg2.pool
    from psycopg2 import Error as PgError
    _HAS_PSYCOPG2 = True
except ImportError:
    psycopg2 = None
    _HAS_PSYCOPG2 = False
    class PgError(Exception):
        pass

from flask import (
    Flask, Response, g, jsonify, make_response, redirect,
    render_template, request, session, url_for
)
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

try:
    import sentry_sdk
    from sentry_sdk.integrations.flask import FlaskIntegration
    _SENTRY_DSN = (os.environ.get("SENTRY_DSN") or "").strip()
    if _SENTRY_DSN:
        sentry_sdk.init(
            dsn=_SENTRY_DSN,
            integrations=[FlaskIntegration()],
            traces_sample_rate=float(os.environ.get("SENTRY_TRACES_RATE", "0.1")),
            environment=os.environ.get("APP_ENV", "production"),
        )
except ImportError:
    pass

from monitoring import MonitoringManager, START_TIME
from security import (
    CUSTOMER_LINK_TTL_MINUTES,
    FailedAuthTracker,
    RateLimiter,
    RESET_LINK_TTL_MINUTES,
    apply_security_headers,
    check_request_origin,
    check_spam_signals,
    constant_time_equal,
    escape_html,
    generate_secure_token,
    get_csrf_token,
    hash_token,
    new_uuid,
    sanitize_amount_text,
    sanitize_date,
    sanitize_email,
    sanitize_float,
    sanitize_int,
    sanitize_order_id,
    sanitize_phone,
    sanitize_text,
    sanitize_username,
    sanitize_utm,
    sanitize_uuid,
    utc_now_naive,
    validate_enum,
    validate_password_bounds,
    validate_payload_dict,
    verify_csrf_token,
)


# ─────────────────────────────────────────────
#  App Configuration
# ─────────────────────────────────────────────
app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
APP_ENV = os.environ.get("APP_ENV", "development").strip().lower()
_raw_secret = os.environ.get("SECRET_KEY", "").strip()
if not _raw_secret:
    _raw_secret = "nexora-dev-ephemeral-" + secrets.token_hex(16)
app.secret_key = _raw_secret

APP_URL = (os.environ.get("APP_URL") or "https://nexorainnovationslab.shop").strip().rstrip("/")
GA_MEASUREMENT_ID = (os.environ.get("GA_MEASUREMENT_ID") or "").strip()
WHATSAPP_NUMBER = re.sub(r"\D", "", os.environ.get("WHATSAPP_NUMBER", "917017096272")) or "917017096272"
WHATSAPP_WEBHOOK_URL = (os.environ.get("WHATSAPP_WEBHOOK_URL") or "").strip()
FORCE_HTTPS = os.environ.get("FORCE_HTTPS", "0") == "1"
ASSET_VERSION = os.environ.get("ASSET_VERSION", "6.1.0")

_is_https = (
    os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"
    or APP_URL.startswith("https://") and APP_ENV == "production"
    or os.environ.get("RENDER_EXTERNAL_URL", "").strip().startswith("https://")
)
app.config.update(
    SESSION_PERMANENT=False,
    SESSION_COOKIE_NAME="nexora_session",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=_is_https,
    MAX_CONTENT_LENGTH=1 * 1024 * 1024,
    PROPAGATE_EXCEPTIONS=False,
)

# ─────────────────────────────────────────────
#  Database Configuration (PostgreSQL or SQLite local/test)
# ─────────────────────────────────────────────
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_PORT = int(os.environ.get("DB_PORT", 5432))
DB_USER = os.environ.get("DB_USER", "postgres")
DB_PASS = os.environ.get("DB_PASS", "")
DB_NAME = os.environ.get("DB_NAME", "postgres")
SQLITE_PATH = os.environ.get("SQLITE_PATH", os.path.join(os.path.dirname(os.path.abspath(__file__)), "nexora_local.db"))

# ─────────────────────────────────────────────
#  Email Configuration
# ─────────────────────────────────────────────
EMAIL_ADDRESS = os.environ.get("EMAIL_ADDRESS", "nexorainnovationshub@gmail.com")
EMAIL_PASSWORD = os.environ.get("EMAIL_PASSWORD", "")
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "nexorainnovationshub@gmail.com")

DEFAULT_ADMIN_USER = os.environ.get("DEFAULT_ADMIN_USER", "Tanmay Mittal")
DEFAULT_ADMIN_PASS = os.environ.get("DEFAULT_ADMIN_PASS", "")
if not DEFAULT_ADMIN_PASS and APP_ENV != "production":
    # Non-production bootstrap fallback read from env or generated per-process
    DEFAULT_ADMIN_PASS = os.environ.get("DEV_BOOTSTRAP_PASS", "")

ALLOWED_ADMIN_ROLES = ("super_admin", "staff", "viewer")
ALLOWED_MAINTENANCE_CATEGORIES = ("ssl", "domain", "dependency", "backup", "general")
ALLOWED_MAINTENANCE_STATUSES = ("upcoming", "completed", "overdue")
ALLOWED_PRIVACY_TYPES = ("export", "delete")

# Allowed whitelists for strict input validation
ALLOWED_SERVICES = (
    "Web Development",
    "UI/UX Design",
    "Graphic Design",
    "Custom Solution",
    "AI & Automation",
    "Pricing & Quote",
    "General",
)
ALLOWED_ORDER_SERVICES = (
    "Web Development",
    "UI/UX Design",
    "Graphic Design",
    "Custom Solution",
)
ALLOWED_ENQUIRY_STATUSES = ("new", "read", "replied")
ALLOWED_ORDER_STATUSES = ("pending", "accepted", "inprogress", "completed", "rejected")
ALLOWED_CLIENT_STATUSES = ("active", "onboarding", "completed", "paused")
ALLOWED_LEAD_STATUSES = ("new", "contacted", "proposal", "converted", "lost")
ALLOWED_PROJECT_STAGES = ("design", "development", "testing", "delivered")
ALLOWED_PAYMENT_STATUSES = ("paid", "pending", "overdue")
ALLOWED_PAYMENT_METHODS = ("UPI", "Bank Transfer", "Card", "Cash")
ALLOWED_REVIEW_CATEGORIES = (
    "Restaurant & Cafe",
    "E-Commerce & Retail",
    "Business & Startup",
    "Healthcare & Clinic",
    "Coaching & Education",
    "Business",
    "Other",
)

# Security & Monitoring Singletons
rate_limiter = RateLimiter()
failed_auth_guard = FailedAuthTracker(threshold=5, window_seconds=300)
monitoring = MonitoringManager()
logger = monitoring.logger


# ═════════════════════════════════════════════
#  DATABASE HELPERS (PostgreSQL Pool + SQLite Local/Test Mode)
# ═════════════════════════════════════════════
LAST_DB_ERROR = ""
_db_pool = None
_pool_lock = threading.Lock()


def _use_sqlite() -> bool:
    """Use SQLite when explicitly configured or during local/test runs without PostgreSQL."""
    db_engine = os.environ.get("DB_ENGINE", "").strip().lower()
    db_url = os.environ.get("DATABASE_URL", "").strip().lower()
    if db_engine == "sqlite" or db_url.startswith("sqlite:") or os.environ.get("TESTING") == "1":
        return True
    if not _HAS_PSYCOPG2 and APP_ENV != "production":
        return True
    return False


def _sqlite_db_path() -> str:
    db_url = os.environ.get("DATABASE_URL", "").strip()
    if db_url.lower().startswith("sqlite:///"):
        return db_url[10:]
    return os.environ.get("SQLITE_PATH", SQLITE_PATH)


def _fmt_dt(val, fmt: str = "%Y-%m-%d %H:%M") -> str | None:
    """Format a datetime/date object or ISO timestamp string uniformly across PostgreSQL & SQLite."""
    if val is None or val == "":
        return None
    if isinstance(val, (datetime, date)):
        return val.strftime(fmt)
    s = str(val).strip()
    for pat in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, pat).strftime(fmt)
        except ValueError:
            continue
    return s


def _parse_dt(val) -> datetime | None:
    """Parse a datetime or ISO timestamp string into a naive UTC datetime."""
    if val is None or val == "":
        return None
    if isinstance(val, datetime):
        return val.replace(tzinfo=None)
    if isinstance(val, date):
        return datetime(val.year, val.month, val.day)
    s = str(val).strip()
    for pat in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, pat)
        except ValueError:
            continue
    return None


def _build_pool():
    """Create a ThreadedConnectionPool (min=1, max=5) using DATABASE_URL or individual params."""
    global LAST_DB_ERROR
    if _use_sqlite() or not _HAS_PSYCOPG2:
        return None
    try:
        db_url = os.environ.get("DATABASE_URL", "").strip()
        if db_url and DB_HOST == "localhost":
            pool = psycopg2.pool.ThreadedConnectionPool(1, 5, db_url, connect_timeout=10)
        else:
            pool = psycopg2.pool.ThreadedConnectionPool(
                1, 5,
                host=DB_HOST, port=DB_PORT,
                user=DB_USER, password=DB_PASS,
                dbname=DB_NAME, connect_timeout=10,
            )
        LAST_DB_ERROR = ""
        logger.info("PostgreSQL connection pool ready")
        return pool
    except Exception as exc:
        LAST_DB_ERROR = str(exc)
        monitoring.trigger_critical_alert(
            "DB_UNREACHABLE",
            "PostgreSQL connection pool creation failed",
            str(exc),
            persist_db=False,
        )
        return None


def get_db():
    """Borrow a PostgreSQL connection from pool, or open a SQLite connection in local/test mode."""
    global _db_pool, LAST_DB_ERROR
    if _use_sqlite():
        try:
            conn = sqlite3.connect(_sqlite_db_path(), timeout=10, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            return conn
        except Exception as exc:
            LAST_DB_ERROR = str(exc)
            return None

    with _pool_lock:
        if _db_pool is None:
            _db_pool = _build_pool()
        if _db_pool is None:
            return None
    try:
        conn = _db_pool.getconn()
        if conn.closed:
            with _pool_lock:
                try:
                    _db_pool.closeall()
                except Exception:
                    pass
                _db_pool = _build_pool()
            conn = _db_pool.getconn() if _db_pool else None
        return conn
    except Exception as exc:
        LAST_DB_ERROR = str(exc)
        monitoring.trigger_critical_alert(
            "DB_UNREACHABLE",
            "Failed to borrow DB connection from pool",
            str(exc),
            persist_db=False,
        )
        return None


def release_db(conn):
    """Return a connection back to the pool (or close SQLite connection)."""
    global _db_pool
    if not conn:
        return
    if _use_sqlite():
        try:
            conn.close()
        except Exception:
            pass
        return
    if _db_pool:
        try:
            _db_pool.putconn(conn)
        except Exception:
            try:
                conn.close()
            except Exception:
                pass


def _adapt_sql_for_sqlite(sql: str) -> str:
    """Translate PostgreSQL %s placeholders and RETURNING id for SQLite."""
    out = sql.replace("%s", "?")
    out = re.sub(r"\s+RETURNING\s+id\b", "", out, flags=re.IGNORECASE)
    return out


def db_ping() -> bool:
    """Safely verify database connectivity and return the pooled connection."""
    conn = get_db()
    if not conn:
        return False
    try:
        cur = conn.cursor()
        cur.execute("SELECT 1")
        cur.fetchone()
        return True
    except Exception as exc:
        logger.error(f"Database ping failed: {exc}")
        return False
    finally:
        release_db(conn)


def query_db(sql, args=(), one=False, commit=False):
    """Execute a parameterized query and return results (PostgreSQL pool or SQLite)."""
    conn = get_db()
    if not conn:
        logger.error(f"DB connection unavailable for query: {sql[:60]}")
        return None
    is_sqlite = _use_sqlite()
    try:
        if is_sqlite:
            cur = conn.cursor()
            exec_sql = _adapt_sql_for_sqlite(sql)
            cur.execute(exec_sql, args)
            if commit:
                conn.commit()
                if exec_sql.lstrip().upper().startswith("INSERT") and cur.lastrowid:
                    return cur.lastrowid
                return cur.rowcount or True
            rows = cur.fetchone() if one else cur.fetchall()
            if one:
                return dict(rows) if rows is not None else None
            return [dict(r) for r in rows]

        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(sql, args)
        if commit:
            try:
                row = cur.fetchone() if cur.description else None
            except Exception:
                row = None
            conn.commit()
            if row is not None:
                row_dict = dict(row)
                return row_dict.get("id") or cur.rowcount or True
            return cur.rowcount or True
        return cur.fetchone() if one else cur.fetchall()
    except (PgError, sqlite3.Error) as exc:
        logger.error(f"Database query error: {exc}")
        try:
            conn.rollback()
        except Exception:
            pass
        return None
    except Exception as exc:
        logger.error(f"Unexpected DB error: {exc}")
        try:
            conn.rollback()
        except Exception:
            pass
        return None
    finally:
        release_db(conn)


def _exec_ddl(cur, pg_sql: str, sqlite_sql: str | None = None):
    """Execute DDL statement compatible with active database engine."""
    if _use_sqlite():
        stmt = sqlite_sql or pg_sql
        stmt = stmt.replace("SERIAL PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")
        cur.execute(stmt)
    else:
        cur.execute(pg_sql)


def _add_col_if_missing(cur, table: str, column: str, col_def: str):
    """Idempotently add a column on both PostgreSQL and SQLite."""
    if _use_sqlite():
        cur.execute(f"PRAGMA table_info({table})")
        existing = {row[1] for row in cur.fetchall()}
        if column not in existing:
            cur.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_def}")
    else:
        cur.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} {col_def}")


def _backfill_uuids(cur):
    """Ensure all existing admin, order, enquiry, and review rows have valid UUIDs."""
    ph = "?" if _use_sqlite() else "%s"
    cur.execute("SELECT id FROM admin WHERE user_uuid IS NULL OR user_uuid = ''")
    for row in cur.fetchall():
        aid = row[0]
        cur.execute(f"UPDATE admin SET user_uuid = {ph} WHERE id = {ph}", (new_uuid(), aid))

    email_to_cust_uuid = {}
    cur.execute("SELECT LOWER(email), customer_uuid FROM orders WHERE customer_uuid IS NOT NULL")
    for row in cur.fetchall():
        em, cuuid = row[0], row[1]
        if em and cuuid:
            email_to_cust_uuid[em] = cuuid

    cur.execute("SELECT id, LOWER(email), access_uuid, customer_uuid FROM orders WHERE access_uuid IS NULL OR customer_uuid IS NULL")
    for row in cur.fetchall():
        oid, em, auuid, cuuid = row[0], row[1], row[2], row[3]
        resolved_auuid = auuid or new_uuid()
        resolved_cuuid = cuuid or email_to_cust_uuid.get(em) or new_uuid()
        if em:
            email_to_cust_uuid.setdefault(em, resolved_cuuid)
        cur.execute(
            f"UPDATE orders SET access_uuid = {ph}, customer_uuid = {ph} WHERE id = {ph}",
            (resolved_auuid, resolved_cuuid, oid),
        )

    cur.execute("SELECT id FROM enquiries WHERE access_uuid IS NULL OR access_uuid = ''")
    for row in cur.fetchall():
        cur.execute(f"UPDATE enquiries SET access_uuid = {ph} WHERE id = {ph}", (new_uuid(), row[0]))

    cur.execute("SELECT id FROM reviews WHERE review_uuid IS NULL OR review_uuid = ''")
    for row in cur.fetchall():
        cur.execute(f"UPDATE reviews SET review_uuid = {ph} WHERE id = {ph}", (new_uuid(), row[0]))


# ═════════════════════════════════════════════
#  INIT DATABASE ON STARTUP (Zero-Downtime Safe)
# ═════════════════════════════════════════════
def init_db():
    """Auto-create tables, UUID columns, roles, audit logs, hot-query indexes, and bootstrap admin safely."""
    conn = get_db()
    if not conn:
        logger.warning("Cannot connect to database during init_db; check DB configuration.")
        return
    ph = "?" if _use_sqlite() else "%s"
    try:
        cur = conn.cursor()
        _exec_ddl(cur, """
            CREATE TABLE IF NOT EXISTS admin (
                id SERIAL PRIMARY KEY,
                user_uuid VARCHAR(36) UNIQUE,
                username VARCHAR(100) NOT NULL UNIQUE,
                password VARCHAR(255) NOT NULL,
                full_name VARCHAR(150) DEFAULT '',
                email VARCHAR(200) DEFAULT '',
                phone VARCHAR(30) DEFAULT '',
                role VARCHAR(30) DEFAULT 'super_admin' CHECK (role IN ('super_admin','staff','viewer')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        _add_col_if_missing(cur, "admin", "user_uuid", "VARCHAR(36)")
        _add_col_if_missing(cur, "admin", "full_name", "VARCHAR(150) DEFAULT ''")
        _add_col_if_missing(cur, "admin", "email", "VARCHAR(200) DEFAULT ''")
        _add_col_if_missing(cur, "admin", "phone", "VARCHAR(30) DEFAULT ''")
        _add_col_if_missing(cur, "admin", "role", "VARCHAR(30) DEFAULT 'super_admin'")

        _exec_ddl(cur, """
            CREATE TABLE IF NOT EXISTS enquiries (
                id SERIAL PRIMARY KEY,
                access_uuid VARCHAR(36) UNIQUE,
                name VARCHAR(150) NOT NULL,
                email VARCHAR(200) NOT NULL,
                phone VARCHAR(20) NOT NULL,
                service VARCHAR(100) DEFAULT 'General',
                subject VARCHAR(255) DEFAULT '',
                message TEXT NOT NULL,
                status VARCHAR(10) DEFAULT 'new' CHECK (status IN ('new','read','replied')),
                utm_source VARCHAR(120) DEFAULT '',
                utm_medium VARCHAR(120) DEFAULT '',
                utm_campaign VARCHAR(120) DEFAULT '',
                utm_term VARCHAR(120) DEFAULT '',
                utm_content VARCHAR(120) DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        _add_col_if_missing(cur, "enquiries", "access_uuid", "VARCHAR(36)")
        for _ucol in ("utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content"):
            _add_col_if_missing(cur, "enquiries", _ucol, "VARCHAR(120) DEFAULT ''")

        _exec_ddl(cur, """
            CREATE TABLE IF NOT EXISTS orders (
                id SERIAL PRIMARY KEY,
                order_id VARCHAR(20) NOT NULL UNIQUE,
                access_uuid VARCHAR(36) UNIQUE,
                customer_uuid VARCHAR(36),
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
                utm_source VARCHAR(120) DEFAULT '',
                utm_medium VARCHAR(120) DEFAULT '',
                utm_campaign VARCHAR(120) DEFAULT '',
                utm_term VARCHAR(120) DEFAULT '',
                utm_content VARCHAR(120) DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        _add_col_if_missing(cur, "orders", "final_amount", "VARCHAR(100) DEFAULT ''")
        _add_col_if_missing(cur, "orders", "access_uuid", "VARCHAR(36)")
        _add_col_if_missing(cur, "orders", "customer_uuid", "VARCHAR(36)")
        for _ucol in ("utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content"):
            _add_col_if_missing(cur, "orders", _ucol, "VARCHAR(120) DEFAULT ''")

        _exec_ddl(cur, """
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
        _exec_ddl(cur, """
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
        _exec_ddl(cur, """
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
        _exec_ddl(cur, """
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
        _exec_ddl(cur, """
            CREATE TABLE IF NOT EXISTS reviews (
                id SERIAL PRIMARY KEY,
                review_uuid VARCHAR(36) UNIQUE,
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
        _add_col_if_missing(cur, "reviews", "review_uuid", "VARCHAR(36)")

        _exec_ddl(cur, """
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
        if _use_sqlite():
            cur.execute(
                "INSERT OR IGNORE INTO admin_settings (id, full_name, email, phone) VALUES (1, 'Nexora Admin', 'nexorainnovationshub@gmail.com', '+91 7017096272')"
            )
        else:
            cur.execute("""
                INSERT INTO admin_settings (id, full_name, email, phone)
                VALUES (1, 'Nexora Admin', 'nexorainnovationshub@gmail.com', '+91 7017096272')
                ON CONFLICT (id) DO NOTHING
            """)

        _exec_ddl(cur, """
            CREATE TABLE IF NOT EXISTS password_resets (
                id SERIAL PRIMARY KEY,
                reset_uuid VARCHAR(36) NOT NULL UNIQUE,
                admin_id INT NOT NULL REFERENCES admin(id) ON DELETE CASCADE,
                user_uuid VARCHAR(36) NOT NULL,
                token_hash VARCHAR(64) NOT NULL UNIQUE,
                expires_at TIMESTAMP NOT NULL,
                used_at TIMESTAMP DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        _exec_ddl(cur, """
            CREATE TABLE IF NOT EXISTS customer_access_tokens (
                id SERIAL PRIMARY KEY,
                token_uuid VARCHAR(36) NOT NULL UNIQUE,
                customer_uuid VARCHAR(36) NOT NULL,
                email VARCHAR(200) NOT NULL,
                token_hash VARCHAR(64) NOT NULL UNIQUE,
                expires_at TIMESTAMP NOT NULL,
                used_at TIMESTAMP DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        _exec_ddl(cur, """
            CREATE TABLE IF NOT EXISTS system_alerts (
                id SERIAL PRIMARY KEY,
                alert_uuid VARCHAR(36) NOT NULL UNIQUE,
                alert_type VARCHAR(80) NOT NULL,
                severity VARCHAR(20) NOT NULL DEFAULT 'critical',
                summary VARCHAR(255) NOT NULL,
                details TEXT DEFAULT '',
                acknowledged SMALLINT DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        _exec_ddl(cur, """
            CREATE TABLE IF NOT EXISTS order_history (
                id SERIAL PRIMARY KEY,
                order_id VARCHAR(20) NOT NULL,
                status VARCHAR(20) NOT NULL,
                note TEXT DEFAULT '',
                changed_by VARCHAR(100) DEFAULT 'System',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        _exec_ddl(cur, """
            CREATE TABLE IF NOT EXISTS activity_logs (
                id SERIAL PRIMARY KEY,
                actor VARCHAR(100) NOT NULL,
                actor_role VARCHAR(30) DEFAULT 'super_admin',
                action VARCHAR(80) NOT NULL,
                target_type VARCHAR(40) DEFAULT '',
                target_id VARCHAR(80) DEFAULT '',
                details TEXT DEFAULT '',
                ip_address VARCHAR(64) DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        _exec_ddl(cur, """
            CREATE TABLE IF NOT EXISTS privacy_requests (
                id SERIAL PRIMARY KEY,
                request_uuid VARCHAR(36) NOT NULL UNIQUE,
                email VARCHAR(200) NOT NULL,
                request_type VARCHAR(20) NOT NULL CHECK (request_type IN ('export','delete')),
                reason TEXT DEFAULT '',
                status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending','completed','rejected')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        _exec_ddl(cur, """
            CREATE TABLE IF NOT EXISTS maintenance_reminders (
                id SERIAL PRIMARY KEY,
                title VARCHAR(200) NOT NULL,
                category VARCHAR(40) DEFAULT 'domain' CHECK (category IN ('ssl','domain','dependency','backup','general')),
                due_date DATE DEFAULT NULL,
                notes TEXT DEFAULT '',
                status VARCHAR(20) DEFAULT 'upcoming' CHECK (status IN ('upcoming','completed','overdue')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Seed initial maintenance reminders if empty
        cur.execute("SELECT COUNT(*) FROM maintenance_reminders")
        rem_count = cur.fetchone()[0]
        if rem_count == 0:
            seeds = [
                ("Domain Renewal: nexorainnovationslab.shop", "domain", "2027-06-01", "Verify registrar auto-renew and WHOIS contact."),
                ("TLS / SSL Certificate Check", "ssl", "2027-03-01", "Verify HTTPS certificate chain, HSTS, and CAA records."),
                ("Python Dependency & Security Audit", "dependency", "2027-01-15", "Run pip-audit / security_audit.py and review CVEs."),
                ("PostgreSQL Backup & Restore Drill", "backup", "2027-01-01", "Run backup_db.py and verify restore_db.py in staging."),
            ]
            for title, cat, due, notes in seeds:
                cur.execute(
                    f"INSERT INTO maintenance_reminders (title, category, due_date, notes, status) VALUES ({ph},{ph},{ph},{ph},'upcoming')",
                    (title, cat, due, notes),
                )

        # Backfill UUIDs for legacy rows
        _backfill_uuids(cur)

        # Selective Indexes ONLY on Hot / High-Traffic Query Paths
        cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_admin_user_uuid ON admin (user_uuid)")
        cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_orders_access_uuid ON orders (access_uuid)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_orders_customer_uuid ON orders (customer_uuid)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_orders_email_lower ON orders (LOWER(email))")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_orders_status_created ON orders (status, created_at DESC)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_enquiries_status_created ON enquiries (status, created_at DESC)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_reviews_visible_created ON reviews (is_visible, created_at DESC)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_password_resets_admin_exp ON password_resets (admin_id, expires_at DESC)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_customer_tokens_exp ON customer_access_tokens (expires_at)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_system_alerts_created ON system_alerts (created_at DESC)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_order_history_oid ON order_history (order_id, created_at ASC)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_activity_logs_created ON activity_logs (created_at DESC)")

        conn.commit()

        cur.execute(f"DELETE FROM admin WHERE username = {ph}", ("NexoraWebDev",))
        conn.commit()

        cur.execute("SELECT COUNT(*) FROM admin")
        admin_total = cur.fetchone()[0]
        if admin_total == 0 and DEFAULT_ADMIN_PASS:
            hashed = generate_password_hash(DEFAULT_ADMIN_PASS, method="pbkdf2:sha256")
            cur.execute(
                f"INSERT INTO admin (user_uuid, username, password, full_name, email, phone, role) VALUES ({ph},{ph},{ph},{ph},{ph},{ph},'super_admin')",
                (new_uuid(), DEFAULT_ADMIN_USER, hashed, DEFAULT_ADMIN_USER, EMAIL_ADDRESS, "+91 7017096272"),
            )
            conn.commit()
            logger.info(f"Bootstrap super_admin initialized from env: {DEFAULT_ADMIN_USER}")
        else:
            cur.execute(f"SELECT id, password, full_name, user_uuid, email, role FROM admin WHERE username = {ph}", (DEFAULT_ADMIN_USER,))
            row = cur.fetchone()
            if row:
                if (not row[1].startswith(("scrypt:", "pbkdf2:")) or row[1].endswith("$placeholder")) and DEFAULT_ADMIN_PASS:
                    hashed = generate_password_hash(DEFAULT_ADMIN_PASS, method="pbkdf2:sha256")
                    cur.execute(f"UPDATE admin SET password = {ph} WHERE id = {ph}", (hashed, row[0]))
                if not (row[2] or "").strip():
                    cur.execute(f"UPDATE admin SET full_name = {ph} WHERE id = {ph}", (DEFAULT_ADMIN_USER, row[0]))
                if not (row[3] or "").strip():
                    cur.execute(f"UPDATE admin SET user_uuid = {ph} WHERE id = {ph}", (new_uuid(), row[0]))
                if not (row[4] or "").strip():
                    cur.execute(f"UPDATE admin SET email = {ph} WHERE id = {ph}", (EMAIL_ADDRESS, row[0]))
                if not (row[5] or "").strip():
                    cur.execute(f"UPDATE admin SET role = 'super_admin' WHERE id = {ph}", (row[0],))
                conn.commit()

        logger.info("Database schema, UUID constraints, roles, and hot-query indexes ready")
    except (PgError, sqlite3.Error) as exc:
        logger.error(f"DB init error: {exc}")
        try:
            conn.rollback()
        except Exception:
            pass
    finally:
        release_db(conn)


# ═════════════════════════════════════════════
#  HELPERS
# ═════════════════════════════════════════════
def generate_order_id() -> str:
    """Generate unique order ID like NL-XXXXXX."""
    suffix = "".join(random.choices(string.digits, k=6))
    return f"NL-{suffix}"


def _build_whatsapp_link(phone: str, text: str) -> str:
    digits = re.sub(r"\D", "", str(phone or ""))
    if len(digits) == 10:
        digits = "91" + digits
    if not digits:
        digits = WHATSAPP_NUMBER
    return f"https://wa.me/{digits}?text={urllib.parse.quote(text)}"


def _notify_whatsapp_hook(event_type: str, summary: str, payload: dict | None = None):
    """Fire optional WhatsApp webhook notification if enabled in admin_settings."""
    if not WHATSAPP_WEBHOOK_URL:
        return
    try:
        settings = query_db("SELECT whatsapp_alerts FROM admin_settings WHERE id=1", one=True) or {}
        if not settings.get("whatsapp_alerts"):
            return
    except Exception:
        return

    def _send():
        try:
            body = json.dumps({
                "event": event_type,
                "summary": summary,
                "payload": payload or {},
                "timestamp": utc_now_naive().isoformat() + "Z",
            }).encode("utf-8")
            req = urllib.request.Request(
                WHATSAPP_WEBHOOK_URL,
                data=body,
                headers={"Content-Type": "application/json", "User-Agent": "NexoraWhatsAppHook/1.0"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5):
                pass
        except Exception as exc:
            logger.warning(f"WhatsApp webhook failed: {exc}")

    threading.Thread(target=_send, daemon=True).start()


def log_activity(action: str, target_type: str = "", target_id: str = "", details: str = "", actor: str | None = None, actor_role: str | None = None):
    """Persist an auditable admin/system activity entry."""
    try:
        cur_admin = getattr(g, "current_admin", None) or {}
        who = actor or cur_admin.get("username") or session.get("admin_user") or "System"
        role = actor_role or cur_admin.get("role") or session.get("admin_role") or "system"
        ip = (request.remote_addr if request else "") or ""
        query_db(
            """INSERT INTO activity_logs (actor, actor_role, action, target_type, target_id, details, ip_address)
               VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
            (
                sanitize_text(who, 100),
                sanitize_text(role, 30),
                sanitize_text(action, 80),
                sanitize_text(target_type, 40),
                sanitize_text(target_id, 80),
                sanitize_text(details, 500),
                sanitize_text(ip, 64),
            ),
            commit=True,
        )
    except Exception as exc:
        logger.warning(f"Activity log write failed: {exc}")


def add_order_history(order_id: str, status: str, note: str = "", changed_by: str = "System"):
    """Append an entry to the order milestone/status history timeline."""
    try:
        query_db(
            "INSERT INTO order_history (order_id, status, note, changed_by) VALUES (%s,%s,%s,%s) RETURNING id",
            (order_id, status, sanitize_text(note, 500), sanitize_text(changed_by, 100)),
            commit=True,
        )
    except Exception as exc:
        logger.warning(f"Order history write failed: {exc}")


def _get_public_review_stats() -> dict:
    """Return approved review count and average rating for JSON-LD schema."""
    try:
        row = query_db(
            "SELECT COUNT(*) AS cnt, AVG(rating) AS avg_rating FROM reviews WHERE is_visible = 1",
            one=True,
        )
        if row and (row.get("cnt") or 0) > 0:
            return {
                "count": int(row["cnt"]),
                "avg": round(float(row["avg_rating"] or 5.0), 1),
            }
    except Exception:
        pass
    return {"count": 0, "avg": 5.0}


def send_email(to_email, subject, body_html):
    """Send email via Gmail SMTP in a background thread so API requests never block or time out."""
    if not EMAIL_PASSWORD or EMAIL_PASSWORD == "YOUR_GMAIL_APP_PASSWORD":
        return False

    def _deliver():
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = sanitize_text(subject, max_length=200)
            msg["From"] = EMAIL_ADDRESS
            msg["To"] = to_email
            msg.attach(MIMEText(body_html, "html"))

            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as server:
                server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
                server.sendmail(EMAIL_ADDRESS, to_email, msg.as_string())
        except Exception as exc:
            logger.error(f"SMTP delivery failed: {exc}")
            # Avoid infinite email recursion if an alert email itself fails
            if "[NEXORA ALERT" not in str(subject):
                monitoring.trigger_critical_alert(
                    "EMAIL_FAILURE",
                    "Failed to send email notification",
                    str(exc),
                )

    threading.Thread(target=_deliver, daemon=True).start()
    return True


monitoring.attach_callbacks(query_db, send_email, ADMIN_EMAIL)


@app.context_processor
def inject_template_globals():
    """Provide CSRF token, SEO canonical URL, asset flags, and studio metadata to all templates."""
    static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
    has_min = (
        os.path.exists(os.path.join(static_dir, "css", "style.min.css"))
        and os.path.exists(os.path.join(static_dir, "js", "main.min.js"))
    )
    req_path = request.path if request else "/"
    return {
        "csrf_token": get_csrf_token(session),
        "ga_measurement_id": GA_MEASUREMENT_ID,
        "whatsapp_number": WHATSAPP_NUMBER,
        "app_env": APP_ENV,
        "app_version": monitoring.app_version,
        "asset_version": ASSET_VERSION,
        "use_minified": has_min and os.environ.get("USE_MINIFIED_ASSETS", "1") == "1",
        "app_url": APP_URL,
        "canonical_url": f"{APP_URL}{req_path}",
        "review_stats": _get_public_review_stats(),
        "demo_catalog": DEMO_CATALOG,
    }


def _wants_json_response() -> bool:
    if request.path.startswith("/api/"):
        return True
    if request.is_json:
        return True
    best = request.accept_mimetypes.best_match(["application/json", "text/html"])
    return (
        best == "application/json"
        and request.accept_mimetypes[best] > request.accept_mimetypes["text/html"]
    )


def render_error_response(status_code: int, title: str, message: str, hint: str | None = None, headers: dict | None = None):
    """Return custom JSON or Obsidian error screen for any failure state."""
    req_id = getattr(g, "request_id", "")
    if _wants_json_response():
        payload = {
            "success": False,
            "error": title,
            "message": message,
            "code": status_code,
            "requestId": req_id,
        }
        resp = make_response(jsonify(payload), status_code)
    else:
        html_body = render_template(
            "error.html",
            status_code=status_code,
            title=title,
            message=message,
            hint=hint,
            request_id=req_id,
            active_page="",
            meta_title=f"{status_code} — {title} | Nexora Labs",
            meta_description=message,
        )
        resp = make_response(html_body, status_code)

    if headers:
        for k, v in headers.items():
            resp.headers[k] = str(v)
    return resp


def _classify_rate_limit(path: str, method: str) -> tuple[str, int, int] | None:
    """Determine (scope, limit, window_seconds) for the incoming request."""
    if path.startswith("/static/") or path in ("/health", "/api/health"):
        return None
    if (
        path == "/admin/login"
        or path == "/admin/reset-password"
        or path.startswith("/api/admin/password-reset/")
        or path.startswith("/api/admin/manage/")
    ):
        return ("auth", 10, 60)
    if (
        path == "/api/enquiry"
        or (path == "/api/order" and method == "POST")
        or (path == "/api/reviews" and method == "POST")
        or path == "/api/orders/access-link"
    ):
        return ("public_write", 10, 60)
    if path.startswith("/api/order/track/") or path.startswith("/api/orders/"):
        return ("track_read", 30, 60)
    if path.startswith("/api/"):
        return ("api_general", 120, 60)
    return None


@app.before_request
def security_and_telemetry_before():
    """Enforce CORS/Origin allowlist, rate limits, and attach request telemetry."""
    g.request_id = new_uuid()[:12]
    g.start_time = time.perf_counter()
    g.cors_origin = None
    g.rate_limit_meta = None

    # 1. Strict Same-Domain CORS & Origin Verification
    origin_ok, matched_origin, reason = check_request_origin(request)
    if request.method == "OPTIONS":
        if origin_ok and matched_origin:
            resp = make_response("", 204)
            resp.headers["Access-Control-Allow-Origin"] = matched_origin
            resp.headers["Vary"] = "Origin"
            resp.headers["Access-Control-Allow-Credentials"] = "true"
            resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PATCH, DELETE, OPTIONS"
            resp.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Access-UUID, X-Requested-With"
            resp.headers["Access-Control-Max-Age"] = "600"
            return resp
        monitoring.record_cors_block()
        logger.warning(f"CORS preflight rejected on {request.path}: {reason}")
        return render_error_response(
            403,
            "Cross-Origin Request Blocked",
            "API access is restricted exclusively to requests originating from our own domain.",
        )

    if not origin_ok:
        monitoring.record_cors_block()
        logger.warning(f"Cross-origin request rejected on {request.path}: {reason}")
        return render_error_response(
            403,
            "Origin Not Allowed",
            "Cross-origin requests from unauthorized domains are blocked by Nexora Labs security policy.",
        )

    g.cors_origin = matched_origin

    # 2. Sliding-Window Rate Limiting
    rule = _classify_rate_limit(request.path, request.method)
    if rule:
        scope, limit, window = rule
        client_ip = request.remote_addr or "127.0.0.1"
        allowed, lim, rem, reset_epoch, retry_after = rate_limiter.check(scope, client_ip, limit, window)
        g.rate_limit_meta = (lim, rem, reset_epoch)
        if not allowed:
            logger.warning(f"Rate limit exceeded scope={scope} ip={client_ip} path={request.path}")
            return render_error_response(
                429,
                "Too Many Requests",
                f"Rate limit active: please wait {retry_after} second(s) before trying again.",
                hint="Our rate limiter protects forms, order tracking, and authentication endpoints against abuse.",
                headers={
                    "Retry-After": retry_after,
                    "X-RateLimit-Limit": lim,
                    "X-RateLimit-Remaining": 0,
                    "X-RateLimit-Reset": reset_epoch,
                },
            )


@app.after_request
def security_and_telemetry_after(response):
    """Attach security headers, strict CORS headers, rate limit metadata, and log request."""
    sensitive = (
        request.path.startswith("/admin")
        or request.path.startswith("/api/admin")
        or request.path.startswith("/api/order")
    )
    apply_security_headers(response, is_sensitive_path=sensitive)

    cors_origin = getattr(g, "cors_origin", None)
    if cors_origin:
        response.headers["Access-Control-Allow-Origin"] = cors_origin
        response.headers["Vary"] = "Origin"
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PATCH, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Access-UUID, X-Requested-With"

    rate_meta = getattr(g, "rate_limit_meta", None)
    if rate_meta:
        lim, rem, reset_epoch = rate_meta
        response.headers.setdefault("X-RateLimit-Limit", str(lim))
        response.headers.setdefault("X-RateLimit-Remaining", str(rem))
        response.headers.setdefault("X-RateLimit-Reset", str(reset_epoch))

    response.headers["X-Request-ID"] = getattr(g, "request_id", "")
    response.headers["X-Deploy-Color"] = monitoring.deploy_color
    response.headers["X-App-Version"] = monitoring.app_version

    elapsed_ms = (time.perf_counter() - getattr(g, "start_time", time.perf_counter())) * 1000
    monitoring.record_request(response.status_code)

    if not request.path.startswith("/static/"):
        msg = f"{request.method} {request.path} -> {response.status_code} ({elapsed_ms:.1f}ms) ip={request.remote_addr}"
        if response.status_code >= 500:
            logger.error(msg)
        elif response.status_code >= 400:
            logger.warning(msg)
        else:
            logger.info(msg)

    return response


def admin_required(f):
    """Decorator: verify active admin session AND matching admin UUID in database."""
    @wraps(f)
    def decorated(*args, **kwargs):
        admin_uuid = sanitize_uuid(session.get("admin_uuid"))
        if not session.get("is_admin") or not admin_uuid:
            if request.path.startswith("/api/"):
                return jsonify({"success": False, "message": "Unauthorized"}), 401
            return redirect(url_for("admin_login"))

        admin_row = query_db(
            "SELECT id, user_uuid, username FROM admin WHERE user_uuid=%s",
            (admin_uuid,),
            one=True,
        )
        if not admin_row:
            session.clear()
            if request.path.startswith("/api/"):
                return jsonify({"success": False, "message": "Session revoked or expired."}), 401
            return redirect(url_for("admin_login"))

        g.current_admin = dict(admin_row)
        return f(*args, **kwargs)
    return decorated


def _is_order_authorized(order_row: dict, provided_key: str | None = None) -> bool:
    """Strictly lock order visibility to the owning UUID, verified email session, or admin."""
    if session.get("is_admin") and sanitize_uuid(session.get("admin_uuid")):
        return True
    clean_key = sanitize_uuid(provided_key)
    if clean_key and constant_time_equal(clean_key, order_row.get("access_uuid")):
        return True
    sess_cust_uuid = sanitize_uuid(session.get("customer_uuid"))
    if sess_cust_uuid and constant_time_equal(sess_cust_uuid, order_row.get("customer_uuid")):
        return True
    verified_email = (session.get("verified_email") or "").strip().lower()
    row_email = (order_row.get("email") or "").strip().lower()
    if verified_email and row_email and constant_time_equal(verified_email, row_email):
        return True
    return False


# ═════════════════════════════════════════════
#  CUSTOM ERROR HANDLERS (Every Failure State)
# ═════════════════════════════════════════════
@app.errorhandler(400)
def handle_400(err):
    return render_error_response(400, "Bad Request", "The submitted request could not be processed due to invalid input.", "Check your entered fields and try again.")


@app.errorhandler(401)
def handle_401(err):
    return render_error_response(401, "Authentication Required", "You must authenticate before accessing this resource.", "Sign in with valid credentials or provide your private Access UUID.")


@app.errorhandler(403)
def handle_403(err):
    return render_error_response(403, "Access Forbidden", "You do not have permission to access this resource.", "Users can only access records strictly locked to their own UUID.")


@app.errorhandler(404)
def handle_404(err):
    return render_error_response(404, "Page Not Found", "The page or endpoint you requested does not exist on Nexora Labs.", "Verify the URL or navigate back to the home console.")


@app.errorhandler(405)
def handle_405(err):
    return render_error_response(405, "Method Not Allowed", "This HTTP method is not permitted on this endpoint.")


@app.errorhandler(413)
def handle_413(err):
    return render_error_response(413, "Payload Too Large", "The submitted request payload exceeds the 1 MB security limit.")


@app.errorhandler(429)
def handle_429(err):
    return render_error_response(429, "Too Many Requests", "You have exceeded the active rate limit for this endpoint. Please wait briefly before retrying.")


@app.errorhandler(500)
def handle_500(err):
    return render_error_response(500, "Internal Server Error", "An unexpected server error occurred. Our monitoring team has been alerted.", "Please try again shortly or contact nexorainnovationshub@gmail.com.")


@app.errorhandler(502)
def handle_502(err):
    return render_error_response(502, "Bad Gateway", "An upstream service returned an invalid response. Please retry momentarily.")


@app.errorhandler(503)
def handle_503(err):
    return render_error_response(503, "Service Temporarily Unavailable", "Our service or database is undergoing a brief recovery or blue-green switchover.", "Please try again in a few moments.")


@app.errorhandler(Exception)
def handle_unhandled_exception(err):
    if isinstance(err, HTTPException):
        code = err.code or 500
        return render_error_response(code, err.name, err.description or "Request failed.")
    monitoring.trigger_critical_alert(
        "UNHANDLED_EXCEPTION",
        f"Unhandled server exception on {request.method} {request.path}",
        traceback.format_exc(),
    )
    return render_error_response(
        500,
        "Internal Server Error",
        "An unexpected error occurred. Our engineering team has received an automated alert.",
        "Please try again shortly or reach out via /enquiry.",
    )


# ═════════════════════════════════════════════
#  HEALTH & READINESS PROBE (Monitoring + Blue-Green)
# ═════════════════════════════════════════════
@app.route("/health")
@app.route("/api/health")
def health_check():
    """Liveness & readiness probe used by Blue-Green load balancer and uptime monitors."""
    db_ok = db_ping()
    ready = db_ok and not monitoring.draining
    status_code = 200 if ready else 503
    payload = {
        "status": "healthy" if ready else ("draining" if monitoring.draining else "degraded"),
        "service": "nexora-labs",
        "deploy_color": monitoring.deploy_color,
        "version": monitoring.app_version,
        "draining": monitoring.draining,
        "db": "connected" if db_ok else "unreachable",
        "uptime_seconds": int(time.time() - START_TIME),
    }
    return jsonify(payload), status_code


# ═════════════════════════════════════════════
#  SERVICE CATALOG & PUBLIC VISITOR ROUTES
# ═════════════════════════════════════════════
SERVICE_CATALOG = [
    {
        "slug": "web-development",
        "title": "Web Development",
        "query_name": "Web Development",
        "featured": True,
        "coming_soon": False,
        "price_prefix": "Starting from",
        "starting_price": "₹7,999",
        "price_numeric": "7999",
        "timeline": "5–14 Days (Custom builds 2–4 Weeks)",
        "tagline": "Restaurant ordering sites, e-commerce stores, clinic & business sites, coaching portals, and custom full-stack web apps.",
        "hero_subtitle": "Custom-engineered responsive websites, ordering systems, business portals, and full-stack web applications built cleanly from scratch.",
        "overview": "Every Web Development build at Nexora Labs uses clean semantic HTML5, modular CSS, ES6 JavaScript or React, and Python/Flask + PostgreSQL backends when dynamic data, admin panels, or live order flows are needed.",
        "included": [
            "Restaurant Menus & Table Booking Systems",
            "Business, Clinic, Salon & Startup Websites",
            "E-Commerce Stores & Admin Dashboards",
            "Coaching & Institute Admission Portals",
            "Mobile-First Responsive Architecture & Speed Tuning",
            "Transactional Email Alerts & Contact Pipelines",
        ],
        "deliverables": [
            "Clean source code files (Git-ready & documented)",
            "Deployed production build on Pro (3-year hosting/domain) or Premium (5-year hosting/domain) plans",
            "Technical SEO meta tags, Open Graph & sitemap integration",
            "Post-delivery launch verification & walkthrough",
        ],
        "process": [
            {"title": "Scope & Requirements", "desc": "Confirm pages, features, and business goals."},
            {"title": "Final ₹ & ETA Lock", "desc": "Approved on Work List with confirmed timeline."},
            {"title": "UI & Backend Build", "desc": "Responsive frontend + secure API & database."},
            {"title": "QA & Security Check", "desc": "Cross-device testing, sanitization, and speed checks."},
            {"title": "Production Launch", "desc": "Go live on your domain with post-launch support."},
        ],
        "faqs": [
            {"q": "Which package includes hosting and domain registration?", "a": "The Basic plan (₹7,999) delivers source code files without hosting/domain. Pro (₹12,300) includes 3 years hosting and domain; Premium (₹19,000) includes 5 years hosting, domain, advanced SEO, and priority support."},
            {"q": "Can I get a custom full-stack dashboard with login?", "a": "Yes! Select Custom Solution or Business Growth / Full Custom Pro, and our team will scope and set the Final Amount (₹) before work starts."},
            {"q": "Will my website work cleanly on phones and tablets?", "a": "Yes, every layout is mobile-first and tested across mobile, tablet, and desktop breakpoints."},
        ],
    },
    {
        "slug": "ui-ux-design",
        "title": "UI/UX Design",
        "query_name": "UI/UX Design",
        "featured": False,
        "coming_soon": False,
        "price_prefix": "Starting from",
        "starting_price": "₹5,999",
        "price_numeric": "5999",
        "timeline": "5–10 Days",
        "tagline": "Clean, modern interfaces, wireframes, and interactive Figma prototypes engineered to convert visitors into clients.",
        "hero_subtitle": "Conversion-focused user journeys, responsive wireframes, high-contrast dark or light UI systems, and developer-ready Figma prototypes.",
        "overview": "Great software starts with effortless clarity. Our UI/UX Design engagement maps user flows, reduces friction on key conversion screens, and hands off organized Figma component systems ready for engineering.",
        "included": [
            "Landing Page UI Architecture & Visual Hierarchy",
            "Complete Website & Portal Redesigns",
            "Interactive Clickable Figma Prototypes",
            "Mobile App & SaaS Dashboard UX Screens",
            "Reusable Typography, Color & Component Tokens",
        ],
        "deliverables": [
            "Organized Figma design file with auto-layout frames",
            "Desktop + mobile responsive screen artboards",
            "Interactive prototype link for stakeholder review",
            "Developer handoff specs (spacing, tokens, exported SVGs)",
        ],
        "process": [
            {"title": "User Flow Audit", "desc": "Review current friction points and conversion goals."},
            {"title": "Low-Fi Wireframes", "desc": "Approve information architecture and section flow."},
            {"title": "High-Fi Visual System", "desc": "Typography, glass/surface contrast, and UI states."},
            {"title": "Interactive Prototype", "desc": "Clickable navigation & modal flow review."},
            {"title": "Design Handoff", "desc": "Structured Figma source & asset export."},
        ],
        "faqs": [
            {"q": "Do I receive the editable Figma source file?", "a": "Yes, full Figma source files and design tokens belong to you upon completion and final payment."},
            {"q": "Can Nexora Labs also build the approved Figma UI into code?", "a": "Yes! We can seamlessly convert any UI/UX project into a live production website under Web Development."},
        ],
    },
    {
        "slug": "graphic-design",
        "title": "Graphic Design",
        "query_name": "Graphic Design",
        "featured": False,
        "coming_soon": False,
        "price_prefix": "Starting from",
        "starting_price": "₹4,999",
        "price_numeric": "4999",
        "timeline": "3–7 Days",
        "tagline": "Distinctive visual identities, restaurant menus, social creatives, and pitch materials tailored for your brand.",
        "hero_subtitle": "Sharp brand marks, print-ready restaurant menus, social media launch kits, and investor pitch graphics designed to stand out.",
        "overview": "Consistent visuals build immediate credibility online and in print. From brand identity systems to cafe menus and high-converting social creatives, every asset is delivered in print-ready and web-optimized formats.",
        "included": [
            "Brand Identity, Logo Marks & Color Systems",
            "Social Media Launch Kits & Ad Creatives",
            "Restaurant Menus, Flyers & Promotional Posters",
            "Investor Pitch Decks & Presentation Templates",
            "Print & Business Stationery Assets",
        ],
        "deliverables": [
            "Vector master files (SVG / PDF / AI or source)",
            "High-resolution PNG / Web-optimized social exports",
            "Print-ready CMYK PDF layouts with bleed margins",
            "Typography & brand color usage quick-guide",
        ],
        "process": [
            {"title": "Brand Brief", "desc": "Understand audience, tone, and industry references."},
            {"title": "Concept Direction", "desc": "Explore layout directions and logo concepts."},
            {"title": "Design Craft", "desc": "Refine typography, balance, and visual hierarchy."},
            {"title": "Revisions", "desc": "Tighten details based on your feedback."},
            {"title": "Master Export", "desc": "Deliver print & digital vector/raster bundles."},
        ],
        "faqs": [
            {"q": "Are restaurant menus delivered print-ready?", "a": "Yes, menu and flyer projects include print-ready PDF files alongside digital QR/WhatsApp versions."},
            {"q": "What file formats are included?", "a": "You receive vector/master source files plus ready-to-post PNG/JPEG/PDF exports."},
        ],
    },
    {
        "slug": "ai-automation",
        "title": "AI & Automation",
        "query_name": "AI & Automation",
        "featured": False,
        "coming_soon": True,
        "price_prefix": "Est. from",
        "starting_price": "₹7,999",
        "price_numeric": "7999",
        "timeline": "Coming Soon • Beta Waitlist Open",
        "tagline": "Intelligent chatbots, automated lead pipelines, and business workflow tools currently in final release prep.",
        "hero_subtitle": "Upcoming 24/7 AI assistants, WhatsApp/Email routing hooks, and Python workflow automation tailored for Indian SMBs.",
        "overview": "Our AI & Automation suite is currently in final engineering validation. Register on the early-access waitlist below to share your workflow use case and receive priority onboarding when slots open.",
        "included": [
            "24/7 Website & Support AI Chatbots",
            "Automated Lead Qualification & Capture Pipelines",
            "WhatsApp & Email Notification Routing",
            "Custom Python & API Sync Automations",
        ],
        "deliverables": [
            "Custom prompt & knowledge-base configuration",
            "Webhook / API connectors into your dashboard or sheets",
            "Safety guardrails, rate limits & logging hooks",
            "Onboarding guide and monitoring handoff",
        ],
        "process": [
            {"title": "Waitlist Registration", "desc": "Submit your workflow use case below."},
            {"title": "Early Access Invite", "desc": "Prioritized by readiness and business fit."},
            {"title": "Workflow Blueprint", "desc": "Define triggers, channels, and safety rules."},
            {"title": "Sandbox Validation", "desc": "Test responses & webhooks end-to-end."},
            {"title": "Production Rollout", "desc": "Go live with telemetry & fallback controls."},
        ],
        "faqs": [
            {"q": "Can I place a paid order for AI & Automation today?", "a": "AI & Automation is currently marked Coming Soon. Join the waitlist on this page or submit an early-access enquiry — we notify waitlist teams before public launch."},
            {"q": "What workflows are planned first?", "a": "Lead-qualifying website chatbots, WhatsApp enquiry notifications, and CRM/order-sheet sync automations."},
        ],
    },
]

_SERVICES_BY_SLUG = {s["slug"]: s for s in SERVICE_CATALOG}

DEMO_CATALOG = [
    {
        "slug": "restaurant",
        "live_url": "https://restaurantbynexora.ai.studio/",
        "spec_key": "restaurant",
        "aliases": [],
        "badge": "Restaurants & Cafes",
        "category": "hospitality",
        "title": "Restaurant Ordering & Table Hub",
        "demo_brand": "Saffron & Ember Bistro",
        "starting_price": "From ₹7,999",
        "eta": "7–14 Days",
        "highlight": "QR Menu • Table Booking • Kitchen Token",
        "featured": True,
        "short_desc": "Interactive QR digital menu, instant table reservations, online food ordering, and kitchen order tracking.",
        "tags": ["Digital Menu", "Table Booking", "Live Orders"],
        "visual_type": "restaurant",
        "order_href": "/order?service=Web+Development&details=Interested+in+Restaurant+Ordering+%26+Table+Hub+architecture",
        "order_label": "Order Similar →",
        "coming_soon": False,
        "template": "demos/restaurant.html",
        "meta_description": "Live interactive Restaurant Ordering & Table Booking demo built by Nexora Labs — QR digital menu, cart checkout, kitchen tracker, and reservations.",
    },
    {
        "slug": "ecommerce",
        "live_url": "https://ecombynexo.ai.studio/",
        "spec_key": "ecom",
        "aliases": ["ecom"],
        "badge": "Retail & D2C",
        "category": "hospitality",
        "title": "Modern E-Commerce Store",
        "demo_brand": "Veloce Studio Goods",
        "starting_price": "From ₹12,300",
        "eta": "10–18 Days",
        "highlight": "Live Search • Cart Drawer • ID Tracker",
        "featured": False,
        "short_desc": "Category filtering, smooth cart experience, checkout workflow, and order status tracking for growing stores.",
        "tags": ["JS ES6", "Cart & Checkout", "Order Tracker"],
        "visual_type": "ecom",
        "order_href": "/order?service=Web+Development&details=Interested+in+Modern+E-Commerce+Store+architecture",
        "order_label": "Order Similar →",
        "coming_soon": False,
        "template": "demos/ecommerce.html",
        "meta_description": "Live interactive Modern E-Commerce Store demo built by Nexora Labs — product search, category filters, shopping bag drawer, and order tracker.",
    },
    {
        "slug": "clinic",
        "live_url": "https://healthbynexora.ai.studio/",
        "spec_key": "clinic",
        "aliases": [],
        "badge": "Healthcare & Clinics",
        "category": "web",
        "title": "Clinic & Healthcare Portal",
        "demo_brand": "ArogyaCare PolyClinic",
        "starting_price": "From ₹7,999",
        "eta": "7–12 Days",
        "highlight": "Doctor Directory • Slot Booking • Lab Cards",
        "featured": False,
        "short_desc": "Doctor schedules, instant appointment slot booking, health checkup packages, and automated confirmation slips.",
        "tags": ["Slot Booking", "Doctor Directory", "Lab Packages"],
        "visual_type": "web",
        "order_href": "/order?service=Web+Development&details=Interested+in+Clinic+%26+Healthcare+Portal+architecture",
        "order_label": "Order Similar →",
        "coming_soon": False,
        "template": "demos/clinic.html",
        "meta_description": "Live interactive Clinic & Healthcare Appointment Portal demo built by Nexora Labs — department filters, doctor slot booking, and lab packages.",
    },
    {
        "slug": "salon",
        "live_url": "https://salonbynexora.ai.studio/",
        "spec_key": "salon",
        "aliases": [],
        "badge": "Salons & Local Studios",
        "category": "web",
        "title": "Salon, Spa & Local Business Site",
        "demo_brand": "Velvet & Scissors Studio",
        "starting_price": "From ₹7,999",
        "eta": "5–10 Days",
        "highlight": "Rate Cards • Stylist Slots • Combo Builder",
        "featured": False,
        "short_desc": "Service rate cards, stylist selection, real-time appointment slots, and custom grooming/bridal combo builder.",
        "tags": ["Service Menu", "Stylist Booking", "Combo Builder"],
        "visual_type": "salon",
        "order_href": "/order?service=Web+Development&details=Interested+in+Salon+%26+Local+Business+Portal+architecture",
        "order_label": "Order Similar →",
        "coming_soon": False,
        "template": "demos/salon.html",
        "meta_description": "Live interactive Salon & Spa Booking Studio demo built by Nexora Labs — service rate cards, stylist selection, and slot scheduling.",
    },
    {
        "slug": "coaching",
        "live_url": "https://coachingbynexora.ai.studio/",
        "spec_key": "coaching",
        "aliases": [],
        "badge": "Education & Institutes",
        "category": "web",
        "title": "Coaching Institute Platform",
        "demo_brand": "Apex Rankers Academy",
        "starting_price": "From ₹7,999",
        "eta": "7–12 Days",
        "highlight": "Batch Schedules • Fee Estimator • Student Portal",
        "featured": False,
        "short_desc": "Course catalog, batch schedules, fee & scholarship estimator, admission capture, and student portal preview.",
        "tags": ["Batch Schedules", "Admissions", "Student Portal"],
        "visual_type": "coaching",
        "order_href": "/order?service=Web+Development&details=Interested+in+Coaching+Institute+Platform+architecture",
        "order_label": "Order Similar →",
        "coming_soon": False,
        "template": "demos/coaching.html",
        "meta_description": "Live interactive Coaching Institute Platform demo built by Nexora Labs — course batches, scholarship calculator, admission registration, and student portal.",
    },
    {
        "slug": "startup",
        "live_url": "https://saasbynexora.ai.studio/",
        "spec_key": "startup",
        "aliases": [],
        "badge": "Startups & SaaS",
        "category": "web",
        "title": "Startup & SaaS Launch Site",
        "demo_brand": "PulseFlow Cloud",
        "starting_price": "From ₹12,300",
        "eta": "7–14 Days",
        "highlight": "Product Tour • Billing Toggle • ROI Calc",
        "featured": False,
        "short_desc": "High-converting product showcase, interactive workflow tour, monthly/annual pricing toggle, and demo scheduling.",
        "tags": ["SaaS Pricing", "Product Tour", "Lead Capture"],
        "visual_type": "startup",
        "order_href": "/order?service=Web+Development&details=Interested+in+Startup+%26+SaaS+Launch+Site+architecture",
        "order_label": "Order Similar →",
        "coming_soon": False,
        "template": "demos/startup.html",
        "meta_description": "Live interactive Startup & SaaS Product Site demo built by Nexora Labs — interactive product tour, billing toggle, and ROI calculator.",
    },
    {
        "slug": "real-estate",
        "live_url": "https://estatebynexora.ai.studio/",
        "spec_key": "realestate",
        "aliases": ["realestate"],
        "badge": "Real Estate & Builders",
        "category": "web",
        "title": "Real Estate & Property Portal",
        "demo_brand": "Skyline Crest Realty",
        "starting_price": "From ₹12,300",
        "eta": "10–16 Days",
        "highlight": "BHK & Budget Filter • RERA • EMI Planner",
        "featured": False,
        "short_desc": "BHK & budget property filters, RERA-verified listings, interactive EMI calculator, and site-visit scheduling.",
        "tags": ["Property Search", "EMI Calculator", "Site Visits"],
        "visual_type": "realestate",
        "order_href": "/order?service=Web+Development&details=Interested+in+Real+Estate+%26+Property+Portal+architecture",
        "order_label": "Order Similar →",
        "coming_soon": False,
        "template": "demos/real_estate.html",
        "meta_description": "Live interactive Real Estate & Property Portal demo built by Nexora Labs — property search, EMI calculator, shortlist, and site-visit booking.",
    },
    {
        "slug": "dashboard",
        "live_url": "/demo/dashboard",
        "spec_key": "dash",
        "aliases": ["dash"],
        "badge": "Control Center",
        "category": "dashboard",
        "title": "Business Admin Dashboard",
        "demo_brand": "Nexora Ops Control",
        "starting_price": "From ₹19,000",
        "eta": "12–21 Days",
        "highlight": "Multi-Admin • Revenue Charts • Kanban",
        "featured": True,
        "short_desc": "Role-separated private control center with analytics charts, work list kanban, final amount billing, and ETA controls.",
        "tags": ["Live Charts", "Kanban Board", "ETA & Billing"],
        "visual_type": "dash",
        "order_href": "/order?service=Custom+Solution&details=Interested+in+Business+Admin+Dashboard+architecture",
        "order_label": "Order Similar →",
        "coming_soon": False,
        "template": "demos/dashboard.html",
        "meta_description": "Live interactive Business Admin Dashboard demo built by Nexora Labs — analytics chart, kanban board, and order ETA/billing console.",
    },
    {
        "slug": "ai-automation",
        "live_url": "/demo/ai-automation",
        "spec_key": "ai",
        "aliases": ["ai"],
        "badge": "Coming Soon Preview",
        "category": "ai",
        "title": "AI Chatbot & Automation",
        "demo_brand": "Nexora AI Lead Engine",
        "starting_price": "Est. ₹7,999",
        "eta": "Early Access",
        "highlight": "24/7 Lead Qualification • WhatsApp Routing",
        "featured": False,
        "short_desc": "Upcoming 24/7 assistant for restaurants, stores, and service brands to qualify leads and sync CRM alerts.",
        "tags": ["Python", "LLM Flow", "Coming Soon"],
        "visual_type": "ai",
        "order_href": "/services/ai-automation#waitlist",
        "order_label": "Join Waitlist →",
        "coming_soon": True,
        "template": "demos/ai_automation.html",
        "meta_description": "Interactive Coming Soon preview of Nexora Labs AI Chatbot & Automation — multi-industry lead qualification and CRM routing simulator.",
    },
]

_DEMOS_BY_SLUG = {}
for _d in DEMO_CATALOG:
    _DEMOS_BY_SLUG[_d["slug"]] = _d
    for _alias in _d["aliases"]:
        _DEMOS_BY_SLUG[_alias] = _d


@app.route("/")
def home():
    return render_template(
        "index.html",
        active_page="home",
        meta_title="Nexora Labs – Building Digital Futures",
        meta_description="Nexora Labs – Engineering fast web apps, UI/UX design systems, graphic identities, and upcoming AI automation from Greater Noida, India.",
    )


@app.route("/services")
def services_overview():
    return render_template(
        "services.html",
        active_page="services",
        service_slug="overview",
        services_list=SERVICE_CATALOG,
        meta_title="Services – Web Development, UI/UX & Graphic Design | Nexora Labs",
        meta_description="Explore Nexora Labs services: custom Web Development, UI/UX Design, Graphic Design, and upcoming AI & Automation workflows with transparent pricing.",
    )


@app.route("/services/<slug>")
def service_detail(slug):
    clean_slug = sanitize_text(slug, max_length=64).lower()
    svc = _SERVICES_BY_SLUG.get(clean_slug)
    if not svc:
        return render_error_response(
            404,
            "Service Not Found",
            "The requested service page could not be found.",
            "Browse all Nexora Labs services or contact our team.",
        )
    related = [s for s in SERVICE_CATALOG if s["slug"] != clean_slug]
    schema_obj = {
        "@context": "https://schema.org",
        "@type": "Service",
        "name": svc["title"],
        "description": svc["tagline"],
        "serviceType": svc["title"],
        "provider": {
            "@type": "Organization",
            "name": "Nexora Labs",
            "url": APP_URL,
            "email": "nexorainnovationshub@gmail.com",
        },
        "areaServed": "IN",
        "offers": {
            "@type": "Offer",
            "priceCurrency": "INR",
            "price": svc["price_numeric"],
            "url": f"{APP_URL}/services/{svc['slug']}",
        },
    }
    return render_template(
        "service_detail.html",
        active_page="services",
        service_slug=clean_slug,
        service=svc,
        related_services=related,
        meta_title=f"{svc['title']} ({svc['starting_price']}) – Nexora Labs",
        meta_description=svc["hero_subtitle"],
        extra_schema_json=json.dumps(schema_obj),
    )


@app.route("/about")
def about_page():
    return render_template(
        "about.html",
        active_page="about",
        meta_title="About Us – Engineering & Digital Studio | Nexora Labs",
        meta_description="Learn about Nexora Labs in Greater Noida, India: our mission, custom code philosophy, tech stack, and transparent 5-step project delivery.",
    )


@app.route("/contact")
def contact_page():
    contact_schema = {
        "@context": "https://schema.org",
        "@type": "ContactPage",
        "name": "Contact Nexora Labs",
        "url": f"{APP_URL}/contact",
        "mainEntity": {
            "@type": "LocalBusiness",
            "name": "Nexora Labs",
            "email": "nexorainnovationshub@gmail.com",
            "telephone": ["+91-7017096272", "+91-7015993958"],
            "address": {
                "@type": "PostalAddress",
                "addressLocality": "Greater Noida",
                "addressRegion": "Uttar Pradesh",
                "addressCountry": "IN",
            },
            "openingHours": "Mo-Su 10:00-20:00",
        },
    }
    return render_template(
        "contact.html",
        active_page="contact",
        meta_title="Contact Us – Greater Noida, India | Nexora Labs",
        meta_description="Contact Nexora Labs in Greater Noida, India by form, email, phone, or WhatsApp. Our team replies within 24 hours.",
        extra_schema_json=json.dumps(contact_schema),
    )


@app.route("/portfolio")
@app.route("/demos")
def portfolio_page():
    return render_template(
        "portfolio.html",
        active_page="portfolio",
        meta_title="Showcase & Live Demo Websites – Nexora Labs",
        meta_description="Explore interactive live demo websites built by Nexora Labs across restaurants, e-commerce, clinics, salons, coaching portals, startups, real estate, dashboards, and AI.",
    )


@app.route("/demo/<slug>")
def demo_site(slug):
    clean_slug = sanitize_text(slug, max_length=64).lower()
    demo = _DEMOS_BY_SLUG.get(clean_slug)
    if not demo:
        return render_error_response(
            404,
            "Demo Not Found",
            "The requested live demo website could not be found.",
            "Browse all available interactive demos on our Showcase page.",
        )
    return render_template(
        demo["template"],
        demo=demo,
        active_page="portfolio",
        meta_title=f"{demo['demo_brand']} — {demo['title']} Live Demo | Nexora Labs",
        meta_description=demo["meta_description"],
    )


@app.route("/pricing")
def pricing_page():
    return render_template(
        "pricing.html",
        active_page="pricing",
        meta_title="Website Packages & Quote Estimator – Nexora Labs",
        meta_description="Compare Basic (₹7,999), Pro (₹12,300), and Premium (₹19,000) website development packages or use the interactive quote estimator.",
    )


@app.route("/faq")
def faq_page():
    faq_schema = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": "How does Nexora Labs' Order Tracking & Final Amount (₹) work?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "When you submit an order, you receive a unique Order ID (NL-XXXXXX). After reviewing your brief, our team defines the confirmed Final Amount (₹) and Expected Completion Date in My Orders.",
                },
            },
            {
                "@type": "Question",
                "name": "What are the starting prices and timelines?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "Graphic Design starts from ₹4,999, UI/UX Design from ₹5,999, and Web Development from ₹7,999. Starter sites launch in 5–7 days, business platforms in 10–14 days, and custom builds in 2–4 weeks.",
                },
            },
            {
                "@type": "Question",
                "name": "What is included in the Basic, Pro, and Premium Website Packages?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "Basic (₹7,999) includes code files and basic web design without hosting/domain. Pro (₹12,300) adds 3 years hosting and domain. Premium (₹19,000) includes custom web design, 5 years hosting, 5 years domain, advanced SEO, and priority support.",
                },
            },
        ],
    }
    return render_template(
        "faq.html",
        active_page="faq",
        meta_title="Frequently Asked Questions – Nexora Labs",
        meta_description="Answers to common questions about Nexora Labs pricing, order tracking, hosting packages, revisions, and upcoming AI automation.",
        extra_schema_json=json.dumps(faq_schema),
    )


@app.route("/privacy-policy")
def privacy_policy():
    return render_template(
        "privacy_policy.html",
        active_page="legal",
        meta_title="Privacy Policy – Nexora Labs",
        meta_description="Read how Nexora Labs collects, stores, protects, and handles user data and deletion requests under Indian IT Act & DPDP Act principles.",
    )


@app.route("/terms")
def terms_page():
    return render_template(
        "terms.html",
        active_page="legal",
        meta_title="Terms & Conditions – Nexora Labs",
        meta_description="Terms governing Nexora Labs project orders, confirmed Final Amount quotes, hosting/domain packages, revisions, and IP ownership.",
    )


@app.route("/disclaimer")
def disclaimer_page():
    return render_template(
        "disclaimer.html",
        active_page="legal",
        meta_title="Disclaimer – Nexora Labs",
        meta_description="Clarifications on starting prices, estimated completion dates, showcase demos, SEO results, and third-party services at Nexora Labs.",
    )


@app.route("/refund-policy")
def refund_policy():
    return render_template(
        "refund_policy.html",
        active_page="legal",
        meta_title="Refund & Cancellation Policy – Nexora Labs",
        meta_description="Nexora Labs refund and cancellation terms before project start, during active sprints, and after final delivery.",
    )


@app.route("/sitemap.xml")
def sitemap_xml():
    base = APP_URL or request.url_root.rstrip("/")
    urls = [
        ("/", "1.0", "weekly"),
        ("/services", "0.9", "weekly"),
        ("/services/web-development", "0.9", "weekly"),
        ("/services/ui-ux-design", "0.8", "weekly"),
        ("/services/graphic-design", "0.8", "weekly"),
        ("/services/ai-automation", "0.7", "weekly"),
        ("/pricing", "0.9", "weekly"),
        ("/portfolio", "0.8", "weekly"),
        *[(f"/demo/{d['slug']}", "0.7", "monthly") for d in DEMO_CATALOG],
        ("/about", "0.8", "monthly"),
        ("/contact", "0.9", "monthly"),
        ("/enquiry", "0.9", "monthly"),
        ("/order", "0.9", "monthly"),
        ("/track", "0.7", "monthly"),
        ("/faq", "0.8", "monthly"),
        ("/privacy-policy", "0.4", "yearly"),
        ("/terms", "0.4", "yearly"),
        ("/disclaimer", "0.4", "yearly"),
        ("/refund-policy", "0.4", "yearly"),
    ]
    today_iso = utc_now_naive().strftime("%Y-%m-%d")
    entries = "\n".join(
        f"  <url><loc>{escape_html(base + path)}</loc><lastmod>{today_iso}</lastmod><changefreq>{freq}</changefreq><priority>{prio}</priority></url>"
        for path, prio, freq in urls
    )
    xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{entries}\n</urlset>\n'
    return Response(xml, mimetype="application/xml")


@app.route("/robots.txt")
def robots_txt():
    base = APP_URL or request.url_root.rstrip("/")
    body = f"User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /api/\n\nSitemap: {base}/sitemap.xml\n"
    return Response(body, mimetype="text/plain")


@app.route("/enquiry")
def enquiry():
    service = validate_enum(request.args.get("service", ""), ALLOWED_SERVICES, "")
    return render_template(
        "enquiry.html",
        preselect_service=service,
        active_page="enquiry",
        meta_title="Make an Enquiry – Nexora Labs",
        meta_description="Submit a project enquiry or technical question to Nexora Labs. Get a response within 24 hours.",
    )


@app.route("/order")
def order():
    service = validate_enum(request.args.get("service", ""), ALLOWED_ORDER_SERVICES, "")
    return render_template(
        "order.html",
        preselect_service=service,
        active_page="order",
        meta_title="Place Project Order – Nexora Labs",
        meta_description="Submit your project order to Nexora Labs and receive an instant NL-Order ID with live progress tracking.",
    )


@app.route("/track")
def track():
    # Handle 30-minute expiring customer access link exchange
    raw_access_token = sanitize_text(request.args.get("access_token", ""), max_length=128)
    access_error = None
    access_verified = False

    if raw_access_token:
        tok_hash = hash_token(raw_access_token)
        tok_row = query_db(
            "SELECT id, customer_uuid, email, expires_at, used_at FROM customer_access_tokens WHERE token_hash=%s",
            (tok_hash,),
            one=True,
        )
        now = utc_now_naive()
        exp_dt = _parse_dt(tok_row.get("expires_at")) if tok_row else None
        if not tok_row or tok_row.get("used_at") is not None or not exp_dt or exp_dt <= now:
            access_error = "This private access link is invalid, already used, or expired (links expire after 30 minutes)."
        else:
            query_db(
                "UPDATE customer_access_tokens SET used_at=CURRENT_TIMESTAMP WHERE id=%s",
                (tok_row["id"],),
                commit=True,
            )
            session["customer_uuid"] = tok_row["customer_uuid"]
            session["customer_email"] = tok_row["email"]
            session["verified_email"] = tok_row["email"].strip().lower()
            access_verified = True

    return render_template(
        "track.html",
        active_page="track",
        meta_title="My Orders & Live Project Tracker – Nexora Labs",
        meta_description="Track your Nexora Labs project order status, confirmed Final Amount (₹), and Expected Completion Date.",
        session_unlocked=bool(sanitize_uuid(session.get("customer_uuid"))),
        access_verified=access_verified,
        access_error=access_error,
    )


@app.route("/thank-you")
def thank_you():
    sub_type = validate_enum(request.args.get("type", "enquiry"), ("enquiry", "order", "review"), "enquiry")
    order_id = sanitize_order_id(request.args.get("id", "")) or ""
    access_key = sanitize_uuid(request.args.get("key", "")) or ""
    name = sanitize_text(request.args.get("name", ""), max_length=120)
    service = sanitize_text(request.args.get("service", ""), max_length=100)
    return render_template(
        "thank_you.html",
        active_page="",
        meta_title="Thank You – Nexora Labs",
        meta_description="Submission received by Nexora Labs. Save your Order ID or check next steps.",
        sub_type=sub_type,
        order_id=order_id,
        access_key=access_key,
        name=name,
        service=service,
    )


@app.route("/google1213d62f2cebf45a.html")
def google_verification():
    return "google-site-verification: google1213d62f2cebf45a.html"


@app.route("/google14106485b66bdfe6.html")
def google_verification_2():
    return "google-site-verification: google14106485b66bdfe6.html"


# ═════════════════════════════════════════════
#  ENQUIRY API (Sanitized + Rate-Limited)
# ═════════════════════════════════════════════
@app.route("/api/enquiry", methods=["POST"])
def submit_enquiry():
    data = request.get_json(silent=True) or request.form or {}
    name = sanitize_text(data.get("name"), max_length=120)
    email, email_ok = sanitize_email(data.get("email"), max_length=200)
    phone, phone_ok = sanitize_phone(data.get("phone"), max_length=24)
    service = validate_enum(data.get("service"), ALLOWED_SERVICES, "General")
    subject = sanitize_text(data.get("subject"), max_length=200)
    message = sanitize_text(data.get("message"), max_length=4000, multiline=True)

    if not all([name, email, phone, message]):
        return jsonify({"success": False, "message": "Please fill all required fields (Name, Email, Phone, Message)."}), 400
    if not email_ok:
        return jsonify({"success": False, "message": "Please enter a valid email address."}), 400
    if not phone_ok:
        return jsonify({"success": False, "message": "Please enter a valid phone number (7–16 digits)."}), 400

    if not db_ping():
        return jsonify({"success": False, "message": "Service temporarily unavailable. Please try again in a moment."}), 503

    access_uuid = new_uuid()
    res = query_db(
        "INSERT INTO enquiries (access_uuid, name, email, phone, service, subject, message) VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id",
        (access_uuid, name, email, phone, service, subject, message),
        commit=True,
    )
    if res is None:
        init_db()
        res = query_db(
            "INSERT INTO enquiries (access_uuid, name, email, phone, service, subject, message) VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id",
            (access_uuid, name, email, phone, service, subject, message),
            commit=True,
        )
    if res is None:
        monitoring.trigger_critical_alert("DB_WRITE_FAILURE", "Failed to save customer enquiry", f"service={service}")
        return jsonify({"success": False, "message": "Could not save enquiry right now. Please try again shortly."}), 500

    send_email(
        ADMIN_EMAIL,
        f"New Enquiry: {subject or service} from {name}",
        f"""
        <h2 style="color:#00d4ff">New Enquiry — Nexora Labs</h2>
        <p><b>Name:</b> {escape_html(name)}</p>
        <p><b>Email:</b> {escape_html(email)}</p>
        <p><b>Phone:</b> {escape_html(phone)}</p>
        <p><b>Enquiry For:</b> {escape_html(service)}</p>
        <p><b>Subject:</b> {escape_html(subject)}</p>
        <p><b>Message:</b><br>{escape_html(message).replace(chr(10), '<br>')}</p>
        """,
    )
    return jsonify({
        "success": True,
        "message": "Enquiry submitted successfully! We will contact you via email or phone soon.",
        "name": name,
        "service": service,
    })


# ═════════════════════════════════════════════
#  ORDER API (UUID-Locked Ownership + Sanitized)
# ═════════════════════════════════════════════
@app.route("/api/order", methods=["POST"])
def submit_order():
    data = request.get_json(silent=True) or request.form or {}
    name = sanitize_text(data.get("name"), max_length=120)
    email, email_ok = sanitize_email(data.get("email"), max_length=200)
    phone, phone_ok = sanitize_phone(data.get("phone"), max_length=24)
    service = validate_enum(data.get("service"), ALLOWED_ORDER_SERVICES, "")
    project_details = sanitize_text(data.get("projectDetails"), max_length=5000, multiline=True)
    budget = sanitize_text(data.get("budget") or "To be discussed", max_length=100) or "To be discussed"
    timeline = sanitize_text(data.get("timeline") or "To be discussed", max_length=100) or "To be discussed"

    if not all([name, email, phone, service, project_details]):
        return jsonify({"success": False, "message": "Please fill all required fields (Name, Email, Phone, valid Service, Requirements)."}), 400
    if not email_ok:
        return jsonify({"success": False, "message": "Please enter a valid email address."}), 400
    if not phone_ok:
        return jsonify({"success": False, "message": "Please enter a valid phone number (7–16 digits)."}), 400

    if not db_ping():
        return jsonify({"success": False, "message": "Service temporarily unavailable. Please try again in a moment."}), 503

    order_id = generate_order_id()
    for _ in range(5):
        if not query_db("SELECT id FROM orders WHERE order_id=%s", (order_id,), one=True):
            break
        order_id = generate_order_id()

    # Bind order strictly to session's customer_uuid when email matches, else mint fresh UUID
    existing_sess_uuid = sanitize_uuid(session.get("customer_uuid"))
    existing_sess_email = (session.get("customer_email") or "").strip().lower()
    if existing_sess_uuid and existing_sess_email == email:
        customer_uuid = existing_sess_uuid
    else:
        customer_uuid = new_uuid()
    access_uuid = new_uuid()

    res = query_db(
        """INSERT INTO orders
           (order_id, access_uuid, customer_uuid, name, email, phone, service, project_details, budget, timeline)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
        (order_id, access_uuid, customer_uuid, name, email, phone, service, project_details, budget, timeline),
        commit=True,
    )
    if res is None:
        init_db()
        res = query_db(
            """INSERT INTO orders
               (order_id, access_uuid, customer_uuid, name, email, phone, service, project_details, budget, timeline)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
            (order_id, access_uuid, customer_uuid, name, email, phone, service, project_details, budget, timeline),
            commit=True,
        )
    if res is None:
        monitoring.trigger_critical_alert("DB_WRITE_FAILURE", "Failed to save customer order", f"order_id={order_id}")
        return jsonify({"success": False, "message": "Could not save your order right now. Please try again shortly."}), 500

    session["customer_uuid"] = customer_uuid
    session["customer_email"] = email

    base_url = request.url_root.rstrip("/")
    track_url = f"{base_url}/track?id={order_id}&key={access_uuid}"

    send_email(
        ADMIN_EMAIL,
        f"New Project Order #{order_id} from {name}",
        f"""
        <h2 style="color:#7b2fff">New Order Received — Nexora Labs</h2>
        <p><b>Order ID:</b> {escape_html(order_id)}</p>
        <p><b>Name:</b> {escape_html(name)}</p>
        <p><b>Email:</b> {escape_html(email)}</p>
        <p><b>Phone:</b> {escape_html(phone)}</p>
        <p><b>Service:</b> {escape_html(service)}</p>
        <p><b>Budget:</b> {escape_html(budget)}</p>
        <p><b>Timeline:</b> {escape_html(timeline)}</p>
        <p><b>Details:</b><br>{escape_html(project_details).replace(chr(10), '<br>')}</p>
        """,
    )

    send_email(
        email,
        f"Your Nexora Labs Order #{order_id} — Private Tracking Link",
        f"""
        <h2 style="color:#111111">Order Confirmed — Nexora Labs</h2>
        <p>Hi {escape_html(name)},</p>
        <p>We received your project order for <b>{escape_html(service)}</b>.</p>
        <p><b>Order ID:</b> {escape_html(order_id)}<br/>
        <b>Private Access UUID:</b> <code>{escape_html(access_uuid)}</code></p>
        <p><a href="{escape_html(track_url)}">Open Your Private Order Tracker →</a></p>
        <p style="color:#666;font-size:12px;">Keep your Private Access UUID safe — access to your order is strictly locked to your UUID.</p>
        """,
    )

    return jsonify({
        "success": True,
        "message": "Order submitted successfully! Save your Order ID and Private Access UUID to track status.",
        "orderId": order_id,
        "accessUuid": access_uuid,
        "trackUrl": f"/track?id={order_id}&key={access_uuid}",
        "name": name,
        "service": service,
    })


# ═════════════════════════════════════════════
#  ORDER TRACKING API (Strictly Locked to Own UUID)
# ═════════════════════════════════════════════
def _format_customer_order(row: dict) -> dict:
    ecd = row.get("expected_completion_date")
    return {
        "order_id": row["order_id"],
        "access_uuid": row.get("access_uuid"),
        "name": row["name"],
        "service": row["service"],
        "budget": row.get("budget"),
        "final_amount": row.get("final_amount"),
        "status": row["status"],
        "expected_completion_date": _fmt_dt(ecd, "%Y-%m-%d") if ecd else None,
        "admin_notes": row.get("admin_notes"),
        "created_at": _fmt_dt(row.get("created_at"), "%Y-%m-%d %H:%M:%S"),
    }


@app.route("/api/order/track/<order_id>")
def track_order(order_id):
    clean_oid = sanitize_order_id(order_id)
    if not clean_oid:
        return jsonify({"success": False, "message": "Invalid Order ID format. Expected format: NL-123456."}), 400

    row = query_db(
        """SELECT order_id, access_uuid, customer_uuid, email, name, service, budget, final_amount,
                  status, expected_completion_date, admin_notes, created_at
           FROM orders WHERE order_id=%s""",
        (clean_oid,),
        one=True,
    )
    if not row:
        return jsonify({"success": False, "message": "Order not found or access denied."}), 404

    provided_key = request.args.get("key") or request.args.get("uuid") or request.headers.get("X-Access-UUID")
    if not _is_order_authorized(row, provided_key):
        return jsonify({
            "success": False,
            "message": "Access denied: orders are strictly locked to your private Access UUID or verified session.",
        }), 403

    return jsonify({"success": True, "data": _format_customer_order(row)})


@app.route("/api/orders/customer")
def customer_orders():
    """Return ONLY orders strictly belonging to the caller's verified UUID (session or access key)."""
    sess_uuid = sanitize_uuid(session.get("customer_uuid"))
    verified_email = (session.get("verified_email") or "").strip().lower()
    key_uuid = sanitize_uuid(request.args.get("key") or request.headers.get("X-Access-UUID"))

    target_customer_uuid = None
    if sess_uuid:
        target_customer_uuid = sess_uuid
    elif key_uuid:
        match = query_db("SELECT customer_uuid FROM orders WHERE access_uuid=%s", (key_uuid,), one=True)
        if match and match.get("customer_uuid"):
            target_customer_uuid = match["customer_uuid"]
            session["customer_uuid"] = target_customer_uuid

    if not target_customer_uuid and not verified_email:
        return jsonify({
            "success": False,
            "message": "Verification required: request a 30-minute private access link or supply an Order Access UUID.",
        }), 403

    if verified_email:
        rows = query_db(
            """SELECT order_id, access_uuid, name, service, budget, final_amount, status,
                      expected_completion_date, admin_notes, created_at
               FROM orders WHERE customer_uuid=%s OR LOWER(email)=%s ORDER BY created_at DESC""",
            (target_customer_uuid or "", verified_email),
        )
    else:
        rows = query_db(
            """SELECT order_id, access_uuid, name, service, budget, final_amount, status,
                      expected_completion_date, admin_notes, created_at
               FROM orders WHERE customer_uuid=%s ORDER BY created_at DESC""",
            (target_customer_uuid,),
        )
    if rows is None:
        return jsonify({"success": False, "message": "Could not load orders right now."}), 500

    return jsonify({"success": True, "orders": [_format_customer_order(r) for r in rows]})


@app.route("/api/orders/access-link", methods=["POST"])
def request_customer_access_link():
    """Send a 30-minute expiring UUID-locked access link to the customer's email."""
    data = request.get_json(silent=True) or request.form or {}
    email, email_ok = sanitize_email(data.get("email"), max_length=200)
    if not email_ok:
        return jsonify({"success": False, "message": "Please enter a valid email address."}), 400

    generic_msg = (
        f"If orders exist for {email}, a private access link (valid for {CUSTOMER_LINK_TTL_MINUTES} minutes) has been emailed."
    )
    row = query_db(
        "SELECT customer_uuid, name FROM orders WHERE LOWER(email)=%s AND customer_uuid IS NOT NULL ORDER BY created_at DESC LIMIT 1",
        (email,),
        one=True,
    )
    if row:
        raw_tok, tok_hash = generate_secure_token()
        expires_at = utc_now_naive() + timedelta(minutes=CUSTOMER_LINK_TTL_MINUTES)
        query_db(
            "UPDATE customer_access_tokens SET used_at=CURRENT_TIMESTAMP WHERE LOWER(email)=%s AND used_at IS NULL",
            (email,),
            commit=True,
        )
        query_db(
            """INSERT INTO customer_access_tokens (token_uuid, customer_uuid, email, token_hash, expires_at)
               VALUES (%s,%s,%s,%s,%s) RETURNING id""",
            (new_uuid(), row["customer_uuid"], email, tok_hash, expires_at),
            commit=True,
        )
        link = f"{request.url_root.rstrip('/')}/track?access_token={raw_tok}"
        send_email(
            email,
            "Nexora Labs — Your Private Order Access Link (Expires in 30 Minutes)",
            f"""
            <h2 style="color:#111111">Private Order Access — Nexora Labs</h2>
            <p>Hi {escape_html(row.get('name') or 'Customer')},</p>
            <p>Click the link below to unlock your Nexora Labs orders. For your security, this link <b>expires in {CUSTOMER_LINK_TTL_MINUTES} minutes</b> and can only be used once:</p>
            <p><a href="{escape_html(link)}">View My Orders →</a></p>
            """,
        )
    return jsonify({"success": True, "message": generic_msg})


# ═════════════════════════════════════════════
#  ADMIN — LOGIN / LOGOUT / 30-MIN PASSWORD RESET
# ═════════════════════════════════════════════
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        data = request.get_json(silent=True) or request.form or {}
        username, user_ok = sanitize_username(data.get("username"))
        password = data.get("password") or ""
        pwd_ok, _ = validate_password_bounds(password, min_len=1, max_len=128)
        client_ip = request.remote_addr or "127.0.0.1"
        guard_key = f"{client_ip}:{(username or '').lower()}"

        locked, retry_after = failed_auth_guard.is_locked(guard_key)
        if locked:
            return jsonify({
                "success": False,
                "message": f"Too many failed login attempts. Try again in {retry_after} seconds.",
            }), 429

        if not user_ok or not pwd_ok:
            failed_auth_guard.record_failure(guard_key)
            return jsonify({"success": False, "message": "Invalid username or password!"}), 401

        if not db_ping():
            return jsonify({"success": False, "message": "Authentication service temporarily unavailable."}), 503

        admin = query_db("SELECT * FROM admin WHERE username=%s", (username,), one=True)
        if admin is None:
            init_db()
            admin = query_db("SELECT * FROM admin WHERE username=%s", (username,), one=True)

        valid = False
        if admin:
            try:
                valid = check_password_hash(admin.get("password", ""), password)
            except Exception as exc:
                logger.error(f"Password hash verification error: {exc}")

        if valid and admin:
            failed_auth_guard.clear(guard_key)
            session.clear()
            session.permanent = False
            session["is_admin"] = True
            session["admin_user"] = admin["username"]
            session["admin_id"] = admin["id"]
            session["admin_uuid"] = admin.get("user_uuid") or new_uuid()
            logger.info(f"Admin signed in: {admin['username']} ({session['admin_uuid']})")
            return jsonify({"success": True, "message": "Login successful!", "username": admin["username"]})

        count, tripped = failed_auth_guard.record_failure(guard_key)
        logger.warning(f"Failed admin login attempt #{count} for user='{username}' ip={client_ip}")
        if tripped:
            monitoring.trigger_critical_alert(
                "AUTH_BRUTE_FORCE",
                "Repeated failed admin login attempts detected",
                f"ip={client_ip} username={username} attempts={count}",
            )
        return jsonify({"success": False, "message": "Invalid username or password!"}), 401

    return render_template("admin_login.html")


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.clear()
    return jsonify({"success": True})


@app.route("/api/admin/check")
def admin_check():
    return jsonify({"isAdmin": bool(session.get("is_admin") and sanitize_uuid(session.get("admin_uuid")))})


@app.route("/api/admin/password-reset/request", methods=["POST"])
def request_admin_password_reset():
    """Generate a 30-minute expiring password reset link for an admin account."""
    data = request.get_json(silent=True) or request.form or {}
    identifier = sanitize_text(data.get("identifier"), max_length=200)
    if not identifier:
        return jsonify({"success": False, "message": "Please enter your admin username or email."}), 400

    generic_resp = {
        "success": True,
        "message": f"If a matching admin account with an email exists, a reset link valid for {RESET_LINK_TTL_MINUTES} minutes has been sent.",
    }

    admin = query_db(
        "SELECT id, user_uuid, username, email FROM admin WHERE LOWER(username)=LOWER(%s) OR LOWER(email)=LOWER(%s) LIMIT 1",
        (identifier, identifier),
        one=True,
    )
    if not admin:
        return jsonify(generic_resp)

    target_email = (admin.get("email") or "").strip() or ADMIN_EMAIL
    target_email, email_ok = sanitize_email(target_email)
    if not email_ok:
        return jsonify(generic_resp)

    raw_token, token_hash = generate_secure_token()
    expires_at = utc_now_naive() + timedelta(minutes=RESET_LINK_TTL_MINUTES)

    # Invalidate prior unused tokens for this admin
    query_db(
        "UPDATE password_resets SET used_at=CURRENT_TIMESTAMP WHERE admin_id=%s AND used_at IS NULL",
        (admin["id"],),
        commit=True,
    )
    ins = query_db(
        """INSERT INTO password_resets (reset_uuid, admin_id, user_uuid, token_hash, expires_at)
           VALUES (%s, %s, %s, %s, %s) RETURNING id""",
        (new_uuid(), admin["id"], admin["user_uuid"], token_hash, expires_at),
        commit=True,
    )
    if ins is None:
        return jsonify({"success": False, "message": "Could not create password reset request right now."}), 500

    reset_url = f"{request.url_root.rstrip('/')}/admin/reset-password?token={raw_token}"
    logger.info(f"Password reset link generated for admin='{admin['username']}' ttl={RESET_LINK_TTL_MINUTES}m")

    send_email(
        target_email,
        f"Nexora Labs Admin Password Reset (Expires in {RESET_LINK_TTL_MINUTES} Minutes)",
        f"""
        <h2 style="color:#111111">Admin Password Reset — Nexora Labs</h2>
        <p>A password reset was requested for administrator <b>{escape_html(admin['username'])}</b>.</p>
        <p>This link is strictly valid for <b>{RESET_LINK_TTL_MINUTES} minutes</b> and expires automatically after one use:</p>
        <p><a href="{escape_html(reset_url)}">Reset Admin Password →</a></p>
        <p style="color:#666;font-size:12px;">If you did not request this reset, you can safely ignore this email.</p>
        """,
    )
    return jsonify(generic_resp)


@app.route("/admin/reset-password", methods=["GET"])
def admin_reset_password_page():
    """Render reset password screen ONLY if token exists, is unused, and < 30 minutes old."""
    raw_token = sanitize_text(request.args.get("token", ""), max_length=128)
    if not raw_token:
        return render_template(
            "reset_password.html",
            valid=False,
            reason="No password reset token was provided.",
            token="",
        ), 400

    tok_hash = hash_token(raw_token)
    row = query_db(
        """SELECT pr.id, pr.expires_at, pr.used_at, a.username
           FROM password_resets pr
           JOIN admin a ON a.id = pr.admin_id
           WHERE pr.token_hash=%s""",
        (tok_hash,),
        one=True,
    )
    now = utc_now_naive()
    if not row:
        return render_template(
            "reset_password.html",
            valid=False,
            reason="This password reset link is invalid.",
            token="",
        ), 400
    if row.get("used_at") is not None:
        return render_template(
            "reset_password.html",
            valid=False,
            reason="This password reset link has already been used.",
            token="",
        ), 410
    exp_dt = _parse_dt(row.get("expires_at"))
    if not exp_dt or exp_dt <= now:
        return render_template(
            "reset_password.html",
            valid=False,
            reason=f"This password reset link expired (all reset links expire after {RESET_LINK_TTL_MINUTES} minutes).",
            token="",
        ), 410

    return render_template(
        "reset_password.html",
        valid=True,
        username=row["username"],
        token=raw_token,
        ttl_minutes=RESET_LINK_TTL_MINUTES,
    )


@app.route("/api/admin/password-reset/confirm", methods=["POST"])
def confirm_admin_password_reset():
    """Validate 30-min token and atomically update the admin password."""
    data = request.get_json(silent=True) or request.form or {}
    raw_token = sanitize_text(data.get("token", ""), max_length=128)
    new_password = data.get("new_password") or ""
    confirm_password = data.get("confirm_password") or ""

    if not raw_token:
        return jsonify({"success": False, "message": "Reset token is required."}), 400
    ok_pwd, pwd_msg = validate_password_bounds(new_password, min_len=8, max_len=128)
    if not ok_pwd:
        return jsonify({"success": False, "message": pwd_msg}), 400
    if new_password != confirm_password:
        return jsonify({"success": False, "message": "Passwords do not match."}), 400

    tok_hash = hash_token(raw_token)
    row = query_db(
        "SELECT id, admin_id, expires_at, used_at FROM password_resets WHERE token_hash=%s",
        (tok_hash,),
        one=True,
    )
    now = utc_now_naive()
    exp_dt = _parse_dt(row.get("expires_at")) if row else None
    if not row or row.get("used_at") is not None or not exp_dt or exp_dt <= now:
        return jsonify({
            "success": False,
            "message": f"Reset link is invalid, already used, or expired (links expire after {RESET_LINK_TTL_MINUTES} minutes).",
        }), 410

    hashed = generate_password_hash(new_password, method="pbkdf2:sha256")
    query_db("UPDATE admin SET password=%s WHERE id=%s", (hashed, row["admin_id"]), commit=True)
    query_db("UPDATE password_resets SET used_at=CURRENT_TIMESTAMP WHERE id=%s", (row["id"],), commit=True)
    session.clear()
    logger.info(f"Admin password reset completed for admin_id={row['admin_id']}")
    return jsonify({"success": True, "message": "Password updated successfully! You can now sign in."})


# ═════════════════════════════════════════════
#  ADMIN — DASHBOARD PAGE
# ═════════════════════════════════════════════
@app.route("/admin")
@admin_required
def admin_dashboard():
    return render_template("admin.html")


# ═════════════════════════════════════════════
#  ADMIN — DATA APIs
# ═════════════════════════════════════════════
@app.route("/api/admin/stats")
@admin_required
def admin_stats():
    def count_val(sql):
        res = query_db(sql, one=True)
        return res["c"] if res else 0

    return jsonify({
        "total_orders": count_val("SELECT COUNT(*) as c FROM orders"),
        "pending_orders": count_val("SELECT COUNT(*) as c FROM orders WHERE status='pending'"),
        "active_orders": count_val("SELECT COUNT(*) as c FROM orders WHERE status IN ('accepted','inprogress')"),
        "total_enquiries": count_val("SELECT COUNT(*) as c FROM enquiries"),
        "new_enquiries": count_val("SELECT COUNT(*) as c FROM enquiries WHERE status='new'"),
    })


@app.route("/api/admin/enquiries")
@admin_required
def get_enquiries():
    rows = query_db("SELECT * FROM enquiries ORDER BY created_at DESC") or []
    for r in rows:
        r["created_at"] = _fmt_dt(r.get("created_at"), "%Y-%m-%d %H:%M")
    return jsonify(rows)


@app.route("/api/admin/enquiry/<int:eid>", methods=["PATCH", "DELETE"])
@admin_required
def manage_enquiry(eid):
    if request.method == "PATCH":
        data = request.get_json(silent=True) or {}
        status = validate_enum(data.get("status", "read"), ALLOWED_ENQUIRY_STATUSES)
        if not status:
            return jsonify({"success": False, "message": "Invalid enquiry status."}), 400
        query_db("UPDATE enquiries SET status=%s WHERE id=%s", (status, eid), commit=True)
        return jsonify({"success": True})
    query_db("DELETE FROM enquiries WHERE id=%s", (eid,), commit=True)
    return jsonify({"success": True})


@app.route("/api/admin/orders")
@admin_required
def get_orders():
    rows = query_db("SELECT * FROM orders ORDER BY created_at DESC") or []
    for r in rows:
        r["created_at"] = _fmt_dt(r.get("created_at"), "%Y-%m-%d %H:%M")
        r["updated_at"] = _fmt_dt(r.get("updated_at"), "%Y-%m-%d %H:%M")
        ecd = r.get("expected_completion_date")
        r["expected_completion_date"] = _fmt_dt(ecd, "%Y-%m-%d") if ecd else None
    return jsonify(rows)


@app.route("/api/admin/order/<int:oid>", methods=["PATCH", "DELETE"])
@admin_required
def manage_order(oid):
    if request.method == "PATCH":
        data = request.get_json(silent=True) or {}
        existing = query_db(
            "SELECT status, expected_completion_date, final_amount, admin_notes FROM orders WHERE id=%s",
            (oid,),
            one=True,
        ) or {}

        if "status" in data and data["status"] is not None:
            status = validate_enum(data["status"], ALLOWED_ORDER_STATUSES)
            if not status:
                return jsonify({"success": False, "message": "Invalid order status."}), 400
        else:
            status = existing.get("status", "pending")

        if "expected_completion_date" in data:
            raw_ecd = data.get("expected_completion_date")
            if raw_ecd:
                ecd = sanitize_date(raw_ecd)
                if not ecd:
                    return jsonify({"success": False, "message": "Invalid completion date format (YYYY-MM-DD)."}), 400
            else:
                ecd = None
        else:
            ecd = existing.get("expected_completion_date")

        if "final_amount" in data:
            final_amount, _ = sanitize_amount_text(data.get("final_amount"), max_length=80)
        else:
            final_amount = existing.get("final_amount") or ""

        if "admin_notes" in data:
            notes = sanitize_text(data.get("admin_notes"), max_length=2000, multiline=True)
        else:
            notes = existing.get("admin_notes") or ""

        query_db(
            "UPDATE orders SET status=%s, expected_completion_date=%s, final_amount=%s, admin_notes=%s, updated_at=CURRENT_TIMESTAMP WHERE id=%s",
            (status, ecd, final_amount, notes, oid),
            commit=True,
        )
        return jsonify({"success": True})

    query_db("DELETE FROM orders WHERE id=%s", (oid,), commit=True)
    return jsonify({"success": True})


# ═════════════════════════════════════════════
#  REVIEWS API (Hidden/Empty by Default Until Approved)
# ═════════════════════════════════════════════
@app.route("/api/reviews", methods=["GET", "POST"])
def public_reviews():
    if request.method == "GET":
        rows = query_db(
            """SELECT id, review_uuid, name, business_role, category, rating, review_text, created_at
               FROM reviews WHERE is_visible = 1 ORDER BY created_at DESC"""
        )
        if rows is None:
            return jsonify([])
        for r in rows:
            r["created_at"] = _fmt_dt(r.get("created_at"), "%Y-%m-%d")
        return jsonify(rows)

    data = request.get_json(silent=True) or request.form or {}
    name = sanitize_text(data.get("name"), max_length=120)
    business_role = sanitize_text(data.get("business_role"), max_length=160)
    category = validate_enum(data.get("category"), ALLOWED_REVIEW_CATEGORIES, "Business")
    review_text = sanitize_text(data.get("review_text"), max_length=2000, multiline=True)
    order_id = sanitize_order_id(data.get("order_id")) or ""
    rating = sanitize_int(data.get("rating"), min_val=1, max_val=5, default=5)

    if not all([name, business_role, review_text]):
        return jsonify({"success": False, "message": "Please fill your name, business/role, and review text."}), 400

    rid = query_db(
        """INSERT INTO reviews (review_uuid, name, business_role, category, rating, review_text, order_id, is_visible)
           VALUES (%s,%s,%s,%s,%s,%s,%s,0) RETURNING id""",
        (new_uuid(), name, business_role, category, rating, review_text, order_id),
        commit=True,
    )
    if rid is None:
        return jsonify({"success": False, "message": "Could not save review right now."}), 500
    return jsonify({
        "success": True,
        "message": "Thank you! Your review has been submitted and is pending admin approval before appearing on the website.",
    })


@app.route("/api/admin/reviews", methods=["GET", "POST"])
@admin_required
def admin_reviews():
    if request.method == "GET":
        rows = query_db("SELECT * FROM reviews ORDER BY created_at DESC") or []
        for r in rows:
            r["created_at"] = _fmt_dt(r.get("created_at"), "%Y-%m-%d %H:%M")
        return jsonify(rows)

    data = request.get_json(silent=True) or {}
    name = sanitize_text(data.get("name"), max_length=120)
    business_role = sanitize_text(data.get("business_role"), max_length=160)
    category = validate_enum(data.get("category"), ALLOWED_REVIEW_CATEGORIES, "Business")
    review_text = sanitize_text(data.get("review_text"), max_length=2000, multiline=True)
    order_id = sanitize_order_id(data.get("order_id")) or ""
    is_visible = 1 if data.get("is_visible", True) else 0
    rating = sanitize_int(data.get("rating"), min_val=1, max_val=5, default=5)

    if not all([name, business_role, review_text]):
        return jsonify({"success": False, "message": "Name, business/role, and review are required."}), 400

    rid = query_db(
        """INSERT INTO reviews (review_uuid, name, business_role, category, rating, review_text, order_id, is_visible)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
        (new_uuid(), name, business_role, category, rating, review_text, order_id, is_visible),
        commit=True,
    )
    return jsonify({"success": rid is not None, "id": rid})


@app.route("/api/admin/review/<int:rid>", methods=["PATCH", "DELETE"])
@admin_required
def manage_review(rid):
    if request.method == "PATCH":
        data = request.get_json(silent=True) or {}
        is_visible = 1 if data.get("is_visible") else 0
        query_db("UPDATE reviews SET is_visible=%s WHERE id=%s", (is_visible, rid), commit=True)
        return jsonify({"success": True})
    query_db("DELETE FROM reviews WHERE id=%s", (rid,), commit=True)
    return jsonify({"success": True})


# ─────────────────────────────────────────────
#  ADMIN — CLIENTS, LEADS, PROJECTS, PAYMENTS, SETTINGS APIs
# ─────────────────────────────────────────────
@app.route("/api/admin/clients", methods=["GET", "POST"])
@admin_required
def admin_clients():
    if request.method == "GET":
        rows = query_db("SELECT * FROM clients ORDER BY created_at DESC") or []
        for r in rows:
            jd = r.get("joined_date")
            r["joined_date"] = _fmt_dt(jd, "%Y-%m-%d") if jd else _fmt_dt(r.get("created_at"), "%Y-%m-%d")
            r["created_at"] = _fmt_dt(r.get("created_at"), "%Y-%m-%d %H:%M")
        return jsonify(rows)

    data = request.get_json(silent=True) or {}
    institute_name = sanitize_text(data.get("institute_name"), max_length=180)
    owner_name = sanitize_text(data.get("owner_name"), max_length=120)
    if not institute_name or not owner_name:
        return jsonify({"success": False, "message": "Business/Institute name and owner name are required."}), 400

    raw_email = (data.get("email") or "").strip()
    email = ""
    if raw_email:
        email, email_ok = sanitize_email(raw_email)
        if not email_ok:
            return jsonify({"success": False, "message": "Invalid client email address."}), 400

    raw_phone = (data.get("phone") or "").strip()
    phone = sanitize_text(raw_phone, max_length=24)
    if raw_phone:
        phone, phone_ok = sanitize_phone(raw_phone)
        if not phone_ok:
            return jsonify({"success": False, "message": "Invalid client phone number."}), 400

    status = validate_enum(data.get("status"), ALLOWED_CLIENT_STATUSES, "active")
    joined_date = sanitize_date(data.get("joined_date")) if data.get("joined_date") else None

    cid = query_db(
        """INSERT INTO clients (institute_name, owner_name, email, phone, location, projects_count, status, joined_date)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
        (
            institute_name,
            owner_name,
            email,
            phone,
            sanitize_text(data.get("location"), max_length=140),
            sanitize_int(data.get("projects_count"), min_val=1, max_val=1000, default=1),
            status,
            joined_date,
        ),
        commit=True,
    )
    return jsonify({"success": cid is not None, "id": cid})


@app.route("/api/admin/client/<int:cid>", methods=["PATCH", "DELETE"])
@admin_required
def manage_client(cid):
    if request.method == "PATCH":
        data = request.get_json(silent=True) or {}
        status = validate_enum(data.get("status"), ALLOWED_CLIENT_STATUSES, "active")
        projects_count = sanitize_int(data.get("projects_count"), min_val=1, max_val=1000, default=1)
        query_db(
            "UPDATE clients SET status=%s, projects_count=%s WHERE id=%s",
            (status, projects_count, cid),
            commit=True,
        )
        return jsonify({"success": True})
    query_db("DELETE FROM clients WHERE id=%s", (cid,), commit=True)
    return jsonify({"success": True})


@app.route("/api/admin/leads", methods=["GET", "POST"])
@admin_required
def admin_leads():
    if request.method == "GET":
        rows = query_db("SELECT * FROM leads ORDER BY created_at DESC") or []
        for r in rows:
            r["created_at"] = _fmt_dt(r.get("created_at"), "%Y-%m-%d %H:%M")
        return jsonify(rows)

    data = request.get_json(silent=True) or {}
    institute_name = sanitize_text(data.get("institute_name"), max_length=180)
    owner_name = sanitize_text(data.get("owner_name"), max_length=120)
    phone, phone_ok = sanitize_phone(data.get("phone"))
    if not all([institute_name, owner_name, phone]):
        return jsonify({"success": False, "message": "Business name, owner name, and phone are required."}), 400
    if not phone_ok:
        return jsonify({"success": False, "message": "Please enter a valid phone number."}), 400

    status = validate_enum(data.get("status"), ALLOWED_LEAD_STATUSES, "new")
    lid = query_db(
        """INSERT INTO leads (institute_name, owner_name, phone, location, source, status, notes)
           VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
        (
            institute_name,
            owner_name,
            phone,
            sanitize_text(data.get("location"), max_length=140),
            sanitize_text(data.get("source") or "Website", max_length=80) or "Website",
            status,
            sanitize_text(data.get("notes"), max_length=2000, multiline=True),
        ),
        commit=True,
    )
    return jsonify({"success": lid is not None, "id": lid})


@app.route("/api/admin/lead/<int:lid>", methods=["PATCH", "DELETE"])
@admin_required
def manage_lead(lid):
    if request.method == "PATCH":
        data = request.get_json(silent=True) or {}
        status = validate_enum(data.get("status"), ALLOWED_LEAD_STATUSES)
        if not status:
            return jsonify({"success": False, "message": "Invalid lead status."}), 400
        query_db("UPDATE leads SET status=%s WHERE id=%s", (status, lid), commit=True)
        return jsonify({"success": True})
    query_db("DELETE FROM leads WHERE id=%s", (lid,), commit=True)
    return jsonify({"success": True})


@app.route("/api/admin/projects", methods=["GET", "POST"])
@admin_required
def admin_projects():
    if request.method == "GET":
        rows = query_db("SELECT * FROM projects ORDER BY created_at DESC") or []
        for r in rows:
            dd = r.get("due_date")
            r["due_date"] = _fmt_dt(dd, "%Y-%m-%d") if dd else None
            r["created_at"] = _fmt_dt(r.get("created_at"), "%Y-%m-%d %H:%M")
        return jsonify(rows)

    data = request.get_json(silent=True) or {}
    title = sanitize_text(data.get("title"), max_length=180)
    client_name = sanitize_text(data.get("client_name"), max_length=140)
    if not title or not client_name:
        return jsonify({"success": False, "message": "Project title and client name are required."}), 400

    service = validate_enum(data.get("service"), ALLOWED_SERVICES, "Web Development")
    stage = validate_enum(data.get("stage"), ALLOWED_PROJECT_STAGES, "design")
    due_date = sanitize_date(data.get("due_date")) if data.get("due_date") else None

    pid = query_db(
        """INSERT INTO projects (title, client_name, service, stage, due_date, notes)
           VALUES (%s,%s,%s,%s,%s,%s) RETURNING id""",
        (
            title,
            client_name,
            service,
            stage,
            due_date,
            sanitize_text(data.get("notes"), max_length=2000, multiline=True),
        ),
        commit=True,
    )
    return jsonify({"success": pid is not None, "id": pid})


@app.route("/api/admin/project/<int:pid>", methods=["PATCH", "DELETE"])
@admin_required
def manage_project(pid):
    if request.method == "PATCH":
        data = request.get_json(silent=True) or {}
        stage = validate_enum(data.get("stage"), ALLOWED_PROJECT_STAGES)
        if not stage:
            return jsonify({"success": False, "message": "Invalid project stage."}), 400
        query_db("UPDATE projects SET stage=%s WHERE id=%s", (stage, pid), commit=True)
        return jsonify({"success": True})
    query_db("DELETE FROM projects WHERE id=%s", (pid,), commit=True)
    return jsonify({"success": True})


@app.route("/api/admin/payments", methods=["GET", "POST"])
@admin_required
def admin_payments():
    if request.method == "GET":
        rows = query_db("SELECT * FROM payments ORDER BY COALESCE(payment_date, DATE(created_at)) DESC, id DESC") or []
        for r in rows:
            r["amount"] = float(r.get("amount") or 0)
            pd = r.get("payment_date")
            r["payment_date"] = _fmt_dt(pd, "%Y-%m-%d") if pd else _fmt_dt(r.get("created_at"), "%Y-%m-%d")
            r["created_at"] = _fmt_dt(r.get("created_at"), "%Y-%m-%d %H:%M")
        return jsonify(rows)

    data = request.get_json(silent=True) or {}
    client_name = sanitize_text(data.get("client_name"), max_length=140)
    amount = sanitize_float(data.get("amount"), min_val=0.0, max_val=1e8, default=0.0)
    if not client_name or amount <= 0:
        return jsonify({"success": False, "message": "Client name and valid positive amount are required."}), 400

    invoice_no = sanitize_text(data.get("invoice_no"), max_length=40) or f"INV-{''.join(random.choices(string.digits, k=5))}"
    method = validate_enum(data.get("method"), ALLOWED_PAYMENT_METHODS, "UPI")
    status = validate_enum(data.get("status"), ALLOWED_PAYMENT_STATUSES, "paid")
    payment_date = sanitize_date(data.get("payment_date")) if data.get("payment_date") else None

    pay_id = query_db(
        """INSERT INTO payments (invoice_no, client_name, project_name, amount, payment_date, method, status)
           VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
        (
            invoice_no,
            client_name,
            sanitize_text(data.get("project_name"), max_length=180),
            amount,
            payment_date,
            method,
            status,
        ),
        commit=True,
    )
    if pay_id is None:
        return jsonify({"success": False, "message": "Could not save payment (duplicate invoice number?)."}), 400
    return jsonify({"success": True, "id": pay_id})


@app.route("/api/admin/payment/<int:pay_id>", methods=["PATCH", "DELETE"])
@admin_required
def manage_payment(pay_id):
    if request.method == "PATCH":
        data = request.get_json(silent=True) or {}
        status = validate_enum(data.get("status"), ALLOWED_PAYMENT_STATUSES)
        if not status:
            return jsonify({"success": False, "message": "Invalid payment status."}), 400
        query_db("UPDATE payments SET status=%s WHERE id=%s", (status, pay_id), commit=True)
        return jsonify({"success": True})
    query_db("DELETE FROM payments WHERE id=%s", (pay_id,), commit=True)
    return jsonify({"success": True})


def _verify_admin_credentials(username: str, password: str, guard_prefix: str = "manage"):
    """Verify admin credentials with brute-force lockout protection."""
    clean_user, user_ok = sanitize_username(username)
    client_ip = request.remote_addr or "127.0.0.1"
    guard_key = f"{guard_prefix}:{client_ip}:{clean_user.lower()}"
    locked, _ = failed_auth_guard.is_locked(guard_key)
    if locked or not user_ok or not password:
        return None, locked

    admin = query_db("SELECT * FROM admin WHERE username=%s", (clean_user,), one=True)
    if not admin:
        failed_auth_guard.record_failure(guard_key)
        return None, False
    try:
        if check_password_hash(admin.get("password", ""), password):
            failed_auth_guard.clear(guard_key)
            return admin, False
    except Exception:
        pass
    count, tripped = failed_auth_guard.record_failure(guard_key)
    if tripped:
        monitoring.trigger_critical_alert(
            "AUTH_BRUTE_FORCE",
            "Repeated failed admin authorization on account management",
            f"ip={client_ip} username={clean_user} attempts={count}",
        )
    return None, False


@app.route("/api/admin/settings", methods=["GET", "POST"])
@admin_required
def admin_settings_api():
    current_admin = g.current_admin
    current_uuid = current_admin["user_uuid"]
    current_user = current_admin["username"]

    if request.method == "GET":
        admin_row = query_db(
            "SELECT user_uuid, username, full_name, email, phone FROM admin WHERE user_uuid=%s",
            (current_uuid,),
            one=True,
        ) or {}
        toggles = query_db(
            "SELECT email_notifications, whatsapp_alerts, two_factor_auth, new_lead_alerts FROM admin_settings WHERE id=1",
            one=True,
        ) or {}
        return jsonify({
            "user_uuid": admin_row.get("user_uuid") or current_uuid,
            "username": admin_row.get("username") or current_user,
            "full_name": (admin_row.get("full_name") or "").strip() or current_user,
            "email": (admin_row.get("email") or "").strip() or EMAIL_ADDRESS,
            "phone": (admin_row.get("phone") or "").strip(),
            "email_notifications": toggles.get("email_notifications", 1),
            "whatsapp_alerts": toggles.get("whatsapp_alerts", 0),
            "two_factor_auth": toggles.get("two_factor_auth", 0),
            "new_lead_alerts": toggles.get("new_lead_alerts", 1),
        })

    data = request.get_json(silent=True) or {}
    full_name = sanitize_text(data.get("full_name"), max_length=120) or current_user
    raw_email = (data.get("email") or "").strip()
    email = ""
    if raw_email:
        email, email_ok = sanitize_email(raw_email)
        if not email_ok:
            return jsonify({"success": False, "message": "Please enter a valid email address."}), 400
    raw_phone = (data.get("phone") or "").strip()
    phone = ""
    if raw_phone:
        phone, phone_ok = sanitize_phone(raw_phone)
        if not phone_ok:
            return jsonify({"success": False, "message": "Please enter a valid phone number."}), 400

    res_admin = query_db(
        "UPDATE admin SET full_name=%s, email=%s, phone=%s WHERE user_uuid=%s",
        (full_name, email, phone, current_uuid),
        commit=True,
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
            1 if data.get("email_notifications") else 0,
            1 if data.get("whatsapp_alerts") else 0,
            1 if data.get("two_factor_auth") else 0,
            1 if data.get("new_lead_alerts") else 0,
        ),
        commit=True,
    )
    if res_admin is None or res_toggles is None:
        return jsonify({"success": False, "message": "Database error while saving settings."}), 500

    new_pwd = (data.get("new_password") or "").strip()
    if new_pwd:
        ok_pwd, pwd_msg = validate_password_bounds(new_pwd, min_len=6, max_len=128)
        if not ok_pwd:
            return jsonify({"success": False, "message": pwd_msg}), 400
        hashed = generate_password_hash(new_pwd, method="pbkdf2:sha256")
        query_db("UPDATE admin SET password=%s WHERE user_uuid=%s", (hashed, current_uuid), commit=True)

    return jsonify({
        "success": True,
        "message": "Settings saved successfully!",
        "username": current_user,
        "full_name": full_name,
        "email": email,
        "phone": phone,
    })


@app.route("/api/admin/manage/list", methods=["POST"])
def admin_manage_list():
    data = request.get_json(silent=True) or {}
    auth, locked = _verify_admin_credentials(
        data.get("auth_username") or "",
        data.get("auth_password") or "",
    )
    if locked:
        return jsonify({"success": False, "message": "Too many failed authorization attempts. Try again later."}), 429
    if not auth:
        return jsonify({"success": False, "message": "Invalid authorizing admin username or password."}), 401
    rows = query_db("SELECT id, user_uuid, username, full_name, created_at FROM admin ORDER BY id ASC") or []
    for r in rows:
        r["created_at"] = _fmt_dt(r.get("created_at"), "%Y-%m-%d %H:%M")
    return jsonify({"success": True, "admins": rows})


@app.route("/api/admin/manage/add", methods=["POST"])
def admin_manage_add():
    data = request.get_json(silent=True) or {}
    auth, locked = _verify_admin_credentials(
        data.get("auth_username") or "",
        data.get("auth_password") or "",
    )
    if locked:
        return jsonify({"success": False, "message": "Too many failed authorization attempts. Try again later."}), 429
    if not auth:
        return jsonify({"success": False, "message": "Invalid existing admin username or password."}), 401

    new_user, user_ok = sanitize_username(data.get("new_username"))
    new_pass = (data.get("new_password") or "").strip()
    if not user_ok:
        return jsonify({"success": False, "message": "New admin username must be 3–64 valid characters."}), 400
    ok_pwd, pwd_msg = validate_password_bounds(new_pass, min_len=6, max_len=128)
    if not ok_pwd:
        return jsonify({"success": False, "message": pwd_msg}), 400

    raw_email = (data.get("new_email") or "").strip()
    admin_email = EMAIL_ADDRESS
    if raw_email:
        admin_email, email_ok = sanitize_email(raw_email)
        if not email_ok:
            return jsonify({"success": False, "message": "Invalid email address for new admin."}), 400

    if query_db("SELECT id FROM admin WHERE username=%s", (new_user,), one=True):
        return jsonify({"success": False, "message": f"Admin '{new_user}' already exists."}), 409

    hashed = generate_password_hash(new_pass, method="pbkdf2:sha256")
    aid = query_db(
        "INSERT INTO admin (user_uuid, username, password, full_name, email, phone) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
        (new_uuid(), new_user, hashed, new_user, admin_email, ""),
        commit=True,
    )
    if aid is None:
        return jsonify({"success": False, "message": "Database error while adding admin."}), 500
    return jsonify({"success": True, "id": aid, "message": f"Admin '{new_user}' added! You can now sign in with it."})


@app.route("/api/admin/manage/delete", methods=["POST"])
def admin_manage_delete():
    data = request.get_json(silent=True) or {}
    auth, locked = _verify_admin_credentials(
        data.get("auth_username") or "",
        data.get("auth_password") or "",
    )
    if locked:
        return jsonify({"success": False, "message": "Too many failed authorization attempts. Try again later."}), 429
    if not auth:
        return jsonify({"success": False, "message": "Invalid existing admin username or password."}), 401

    target_user, user_ok = sanitize_username(data.get("target_username"))
    if not target_user or not user_ok:
        return jsonify({"success": False, "message": "Please enter a valid admin username to delete."}), 400
    target = query_db("SELECT id, username FROM admin WHERE username=%s", (target_user,), one=True)
    if not target:
        return jsonify({"success": False, "message": f"Admin '{target_user}' not found."}), 404

    total_row = query_db("SELECT COUNT(*) as c FROM admin", one=True)
    if not total_row or total_row["c"] <= 1:
        return jsonify({"success": False, "message": "At least one admin account must remain."}), 400
    if target["username"] == auth["username"]:
        return jsonify({"success": False, "message": "Authorize using the other admin to delete this account."}), 400

    query_db("DELETE FROM admin WHERE id=%s", (target["id"],), commit=True)
    if session.get("admin_user") == target["username"]:
        session.clear()
    return jsonify({"success": True, "message": f"Admin '{target_user}' deleted successfully."})


@app.route("/api/admin/admins", methods=["GET", "POST"])
@admin_required
def admin_accounts_api():
    if request.method == "GET":
        rows = query_db("SELECT id, user_uuid, username, email, created_at FROM admin ORDER BY id ASC") or []
        for r in rows:
            r["created_at"] = _fmt_dt(r.get("created_at"), "%Y-%m-%d %H:%M")
            r["is_current"] = r["username"] == session.get("admin_user")
        return jsonify(rows)

    data = request.get_json(silent=True) or {}
    username, user_ok = sanitize_username(data.get("username"))
    password = (data.get("password") or "").strip()
    if not user_ok:
        return jsonify({"success": False, "message": "Username must be 3–64 valid characters."}), 400
    ok_pwd, pwd_msg = validate_password_bounds(password, min_len=6, max_len=128)
    if not ok_pwd:
        return jsonify({"success": False, "message": pwd_msg}), 400
    if query_db("SELECT id FROM admin WHERE username=%s", (username,), one=True):
        return jsonify({"success": False, "message": f"Admin '{username}' already exists."}), 409

    hashed = generate_password_hash(password, method="pbkdf2:sha256")
    aid = query_db(
        "INSERT INTO admin (user_uuid, username, password, full_name, email, phone) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
        (new_uuid(), username, hashed, username, EMAIL_ADDRESS, ""),
        commit=True,
    )
    if aid is None:
        return jsonify({"success": False, "message": "Could not create admin account."}), 500
    return jsonify({"success": True, "id": aid, "message": f"Admin '{username}' added!"})


@app.route("/api/admin/admin/<int:aid>", methods=["DELETE"])
@admin_required
def delete_admin_account(aid):
    target = query_db("SELECT id, username FROM admin WHERE id=%s", (aid,), one=True)
    if not target:
        return jsonify({"success": False, "message": "Admin not found."}), 404
    if target["username"] == session.get("admin_user"):
        return jsonify({"success": False, "message": "You cannot remove your currently logged-in admin account."}), 400
    total_row = query_db("SELECT COUNT(*) as c FROM admin", one=True)
    if not total_row or total_row["c"] <= 1:
        return jsonify({"success": False, "message": "At least one admin account must remain."}), 400
    query_db("DELETE FROM admin WHERE id=%s", (aid,), commit=True)
    return jsonify({"success": True})


# ═════════════════════════════════════════════
#  ADMIN — MONITORING, ALERTS & BLUE-GREEN ROLLBACK APIs
# ═════════════════════════════════════════════
@app.route("/api/admin/monitoring")
@admin_required
def admin_monitoring():
    snap = monitoring.get_snapshot(rate_limiter_stats=rate_limiter.stats())
    snap["db_healthy"] = db_ping()
    snap["checklist"] = {
        "access_control_uuid": True,
        "reset_links_30m": True,
        "input_sanitizing": True,
        "cors_restricted": True,
        "rate_limits_active": True,
        "custom_error_screens": True,
        "hot_query_indexes": True,
        "monitoring_logs_alerts": True,
        "blue_green_rollback": True,
    }
    return jsonify(snap)


@app.route("/api/admin/monitoring/test-alert", methods=["POST"])
@admin_required
def admin_test_alert():
    rec = monitoring.trigger_critical_alert(
        "TEST_ALERT",
        "Manual test alert triggered from Admin Monitoring Console",
        f"Triggered by admin={session.get('admin_user')}",
        severity="critical",
        cooldown_seconds=0,
    )
    return jsonify({"success": True, "alert": rec})


@app.route("/api/admin/monitoring/alert/<int:aid>/ack", methods=["POST"])
@admin_required
def admin_ack_alert(aid):
    query_db("UPDATE system_alerts SET acknowledged=1 WHERE id=%s", (aid,), commit=True)
    return jsonify({"success": True})


@app.route("/api/admin/monitoring/drain", methods=["POST"])
@admin_required
def admin_toggle_drain():
    data = request.get_json(silent=True) or {}
    draining = bool(data.get("draining", not monitoring.draining))
    monitoring.set_draining(draining)
    return jsonify({"success": True, "draining": monitoring.draining, "deploy_color": monitoring.deploy_color})


# ═════════════════════════════════════════════
#  GRACEFUL SHUTDOWN & RUN
# ═════════════════════════════════════════════
def _handle_sigterm(signum, frame):
    monitoring.set_draining(True)
    logger.warning(f"Received signal {signum}; draining active connections for graceful blue-green switch...")
    with _pool_lock:
        if _db_pool:
            try:
                _db_pool.closeall()
            except Exception:
                pass


if threading.current_thread() is threading.main_thread():
    for _sig in (signal.SIGTERM, signal.SIGINT):
        try:
            signal.signal(_sig, _handle_sigterm)
        except Exception:
            pass


def reset_default_admin():
    """Ensure default admin exists with a fresh pbkdf2:sha256 hash."""
    init_db()
    hashed = generate_password_hash(DEFAULT_ADMIN_PASS, method="pbkdf2:sha256")
    existing = query_db("SELECT id FROM admin WHERE username=%s", (DEFAULT_ADMIN_USER,), one=True)
    if existing:
        query_db("UPDATE admin SET password=%s WHERE id=%s", (hashed, existing["id"]), commit=True)
    else:
        query_db(
            "INSERT INTO admin (user_uuid, username, password, full_name, email) VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (new_uuid(), DEFAULT_ADMIN_USER, hashed, DEFAULT_ADMIN_USER, EMAIL_ADDRESS),
            commit=True,
        )
    print(f"[✓] Admin '{DEFAULT_ADMIN_USER}' reset with password '{DEFAULT_ADMIN_PASS}'")


init_db()

if __name__ == "__main__":
    import sys

    if "--reset-admin" in sys.argv:
        reset_default_admin()
        sys.exit(0)
    print("\n" + "═" * 55)
    print("   NEXORA LABS — Building Digital Futures")
    print(f"   Slot   : {monitoring.deploy_color.upper()} ({monitoring.app_version})")
    print("   Contact: nexorainnovationshub@gmail.com")
    print("   Phone  : +91 7017096272 / +91 7015993958")
    print("═" * 55)
    print("\n🚀 Server: http://localhost:5000")
    print("🔑 Admin : http://localhost:5000/admin/login")
    print(f"   Default Admin: {DEFAULT_ADMIN_USER}")
    print("═" * 55 + "\n")
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(debug=debug_mode, host="0.0.0.0", port=port)
