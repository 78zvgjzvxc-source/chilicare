-- ChiliCare — MySQL schema
-- The Flask app creates this automatically on first run, but you can also import
-- it manually (e.g. in phpMyAdmin) and then run `python seed.py` to load data.

CREATE DATABASE IF NOT EXISTS chilicare_db
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE chilicare_db;

-- Symptom categories (fruit / leaf / stem / env) + their gateway questions.
CREATE TABLE IF NOT EXISTS categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    ckey VARCHAR(20) NOT NULL UNIQUE,
    label VARCHAR(60) NOT NULL,
    emoji VARCHAR(16) DEFAULT '',
    icon VARCHAR(40) DEFAULT '',
    color VARCHAR(16) DEFAULT '#2C5F3F',
    bg VARCHAR(16) DEFAULT '#E8F5E9',
    sort_order INT DEFAULT 0,
    gateway_text TEXT,
    gateway_hint TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Observable symptoms (facts) + the interview question for each.
CREATE TABLE IF NOT EXISTS facts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(10) NOT NULL UNIQUE,
    description TEXT NOT NULL,
    category_key VARCHAR(20) NOT NULL,
    question_text TEXT,
    hint TEXT,
    sort_order INT DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Diagnosable diseases.
CREATE TABLE IF NOT EXISTS diseases (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(10) NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    short_name VARCHAR(120) DEFAULT '',
    icon VARCHAR(40) DEFAULT 'fa-virus',
    color VARCHAR(16) DEFAULT '#8B4513',
    severity VARCHAR(20) DEFAULT 'Medium',
    display_category VARCHAR(60) DEFAULT '',
    description TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- IF <condition> THEN diagnose <disease>. condition_json holds nested AND/OR.
CREATE TABLE IF NOT EXISTS diagnosis_rules (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(10) NOT NULL UNIQUE,
    label VARCHAR(60) DEFAULT '',
    conclusion VARCHAR(10) NOT NULL,
    condition_json TEXT NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Recommended actions per diagnosed disease.
CREATE TABLE IF NOT EXISTS treatment_rules (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(10) NOT NULL UNIQUE,
    disease_code VARCHAR(10) NOT NULL,
    treatments_json TEXT NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Environmental risk heuristics.
CREATE TABLE IF NOT EXISTS risk_rules (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(10) NOT NULL UNIQUE,
    condition_json TEXT NOT NULL,
    disease_code VARCHAR(10) NOT NULL,
    label VARCHAR(160) DEFAULT '',
    level VARCHAR(20) DEFAULT 'HIGH'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Saved diagnosis runs (history).
CREATE TABLE IF NOT EXISTS diagnoses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    user_name VARCHAR(120) DEFAULT '',
    plant_age VARCHAR(20) DEFAULT '',
    severity_level VARCHAR(20) DEFAULT 'LOW',
    selected_facts_json TEXT,
    result_json LONGTEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
