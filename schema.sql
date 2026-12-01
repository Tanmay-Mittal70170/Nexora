-- ═══════════════════════════════════════════════════════════════════
--  NEXORA LABS — PostgreSQL Database Schema (Supabase / Production)
--  Note: app.py auto-creates tables, UUID columns & hot indexes
-- ═══════════════════════════════════════════════════════════════════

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
);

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
);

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
);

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
);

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
);

CREATE TABLE IF NOT EXISTS projects (
    id SERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    client_name VARCHAR(150) NOT NULL,
    service VARCHAR(100) DEFAULT 'Web Development',
    stage VARCHAR(20) DEFAULT 'design' CHECK (stage IN ('design','development','testing','delivered')),
    due_date DATE DEFAULT NULL,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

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
);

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
);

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
);

-- 30-Minute Expiring Password Reset Links
CREATE TABLE IF NOT EXISTS password_resets (
    id SERIAL PRIMARY KEY,
    reset_uuid VARCHAR(36) NOT NULL UNIQUE,
    admin_id INT NOT NULL REFERENCES admin(id) ON DELETE CASCADE,
    user_uuid VARCHAR(36) NOT NULL,
    token_hash VARCHAR(64) NOT NULL UNIQUE,
    expires_at TIMESTAMP NOT NULL,
    used_at TIMESTAMP DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 30-Minute Expiring Customer Order Access Links
CREATE TABLE IF NOT EXISTS customer_access_tokens (
    id SERIAL PRIMARY KEY,
    token_uuid VARCHAR(36) NOT NULL UNIQUE,
    customer_uuid VARCHAR(36) NOT NULL,
    email VARCHAR(200) NOT NULL,
    token_hash VARCHAR(64) NOT NULL UNIQUE,
    expires_at TIMESTAMP NOT NULL,
    used_at TIMESTAMP DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Critical Monitoring Alerts
CREATE TABLE IF NOT EXISTS system_alerts (
    id SERIAL PRIMARY KEY,
    alert_uuid VARCHAR(36) NOT NULL UNIQUE,
    alert_type VARCHAR(80) NOT NULL,
    severity VARCHAR(20) NOT NULL DEFAULT 'critical',
    summary VARCHAR(255) NOT NULL,
    details TEXT DEFAULT '',
    acknowledged SMALLINT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Order Status & Milestone History
CREATE TABLE IF NOT EXISTS order_history (
    id SERIAL PRIMARY KEY,
    order_id VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL,
    note TEXT DEFAULT '',
    changed_by VARCHAR(100) DEFAULT 'System',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Admin Activity Audit Log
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
);

-- GDPR / Privacy Data Export & Deletion Requests
CREATE TABLE IF NOT EXISTS privacy_requests (
    id SERIAL PRIMARY KEY,
    request_uuid VARCHAR(36) NOT NULL UNIQUE,
    email VARCHAR(200) NOT NULL,
    request_type VARCHAR(20) NOT NULL CHECK (request_type IN ('export','delete')),
    reason TEXT DEFAULT '',
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending','completed','rejected')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Yearly & Recurring Maintenance Reminders (SSL, Domain, Dependencies, Backups)
CREATE TABLE IF NOT EXISTS maintenance_reminders (
    id SERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    category VARCHAR(40) DEFAULT 'domain' CHECK (category IN ('ssl','domain','dependency','backup','general')),
    due_date DATE DEFAULT NULL,
    notes TEXT DEFAULT '',
    status VARCHAR(20) DEFAULT 'upcoming' CHECK (status IN ('upcoming','completed','overdue')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Selective Hot-Query Indexes ONLY (keeps write overhead low)
CREATE UNIQUE INDEX IF NOT EXISTS idx_admin_user_uuid ON admin (user_uuid);
CREATE UNIQUE INDEX IF NOT EXISTS idx_orders_access_uuid ON orders (access_uuid);
CREATE INDEX IF NOT EXISTS idx_orders_customer_uuid ON orders (customer_uuid);
CREATE INDEX IF NOT EXISTS idx_orders_email_lower ON orders (LOWER(email));
CREATE INDEX IF NOT EXISTS idx_orders_status_created ON orders (status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_enquiries_status_created ON enquiries (status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_reviews_visible_created ON reviews (is_visible, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_password_resets_admin_exp ON password_resets (admin_id, expires_at DESC);
CREATE INDEX IF NOT EXISTS idx_customer_tokens_exp ON customer_access_tokens (expires_at);
CREATE INDEX IF NOT EXISTS idx_system_alerts_created ON system_alerts (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_order_history_oid ON order_history (order_id, created_at ASC);
CREATE INDEX IF NOT EXISTS idx_activity_logs_created ON activity_logs (created_at DESC);
