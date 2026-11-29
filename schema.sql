-- ═══════════════════════════════════════════════════
--  NEXORA LABS — MySQL Database Schema
--  Optional: app.py auto-creates database, tables & admin
-- ═══════════════════════════════════════════════════

CREATE DATABASE IF NOT EXISTS nexora_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE nexora_db;

CREATE TABLE IF NOT EXISTS admin (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) DEFAULT '',
    email VARCHAR(200) DEFAULT '',
    phone VARCHAR(30) DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS enquiries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    email VARCHAR(200) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    service VARCHAR(100) DEFAULT 'General',
    subject VARCHAR(255) DEFAULT '',
    message TEXT NOT NULL,
    status ENUM('new','read','replied') DEFAULT 'new',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(150) NOT NULL,
    email VARCHAR(200) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    service VARCHAR(100) NOT NULL,
    project_details TEXT NOT NULL,
    budget VARCHAR(100) DEFAULT 'To be discussed',
    final_amount VARCHAR(100) DEFAULT '',
    timeline VARCHAR(100) DEFAULT 'To be discussed',
    status ENUM('pending','accepted','inprogress','completed','rejected') DEFAULT 'pending',
    expected_completion_date DATE DEFAULT NULL,
    admin_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS clients (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institute_name VARCHAR(200) NOT NULL,
    owner_name VARCHAR(150) NOT NULL,
    email VARCHAR(200) DEFAULT '',
    phone VARCHAR(30) DEFAULT '',
    location VARCHAR(150) DEFAULT '',
    projects_count INT DEFAULT 1,
    status ENUM('active','onboarding','completed','paused') DEFAULT 'active',
    joined_date DATE DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS leads (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institute_name VARCHAR(200) NOT NULL,
    owner_name VARCHAR(150) NOT NULL,
    phone VARCHAR(30) NOT NULL,
    location VARCHAR(150) DEFAULT '',
    source VARCHAR(100) DEFAULT 'Website',
    status ENUM('new','contacted','proposal','converted','lost') DEFAULT 'new',
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS projects (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    client_name VARCHAR(150) NOT NULL,
    service VARCHAR(100) DEFAULT 'Web Development',
    stage ENUM('design','development','testing','delivered') DEFAULT 'design',
    due_date DATE DEFAULT NULL,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS payments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    invoice_no VARCHAR(40) NOT NULL UNIQUE,
    client_name VARCHAR(150) NOT NULL,
    project_name VARCHAR(200) DEFAULT '',
    amount DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    payment_date DATE DEFAULT NULL,
    method VARCHAR(60) DEFAULT 'UPI',
    status ENUM('paid','pending','overdue') DEFAULT 'paid',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    business_role VARCHAR(200) NOT NULL,
    category VARCHAR(80) DEFAULT 'Business',
    rating INT DEFAULT 5,
    review_text TEXT NOT NULL,
    order_id VARCHAR(20) DEFAULT '',
    is_visible TINYINT(1) DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS admin_settings (
    id INT PRIMARY KEY,
    full_name VARCHAR(150) DEFAULT 'Nexora Admin',
    email VARCHAR(200) DEFAULT 'nexorainnovationshub@gmail.com',
    phone VARCHAR(30) DEFAULT '+91 7017096272',
    email_notifications TINYINT(1) DEFAULT 1,
    whatsapp_alerts TINYINT(1) DEFAULT 0,
    two_factor_auth TINYINT(1) DEFAULT 0,
    new_lead_alerts TINYINT(1) DEFAULT 1,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
