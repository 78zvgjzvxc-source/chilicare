"""
MySQL data-access layer (using mysql-connector-python, plain SQL).

A new connection is opened per call and closed afterwards — simple and reliable
for an app this size. ``bootstrap()`` creates the database and tables on first
run and seeds the knowledge base, so a fresh checkout only needs a running MySQL
server (XAMPP defaults work out of the box).
"""
import mysql.connector

from core.config import Config

# ── Table definitions (kept in sync with schema.sql) ───────────────────────────
# NOTE: `order`/`key` are reserved words in MySQL, so the columns are named
# `sort_order` / `ckey` and mapped back to friendly names when rows are read.
CREATE_STATEMENTS = [
    """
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
    """,
    """
    CREATE TABLE IF NOT EXISTS facts (
        id INT AUTO_INCREMENT PRIMARY KEY,
        code VARCHAR(10) NOT NULL UNIQUE,
        description TEXT NOT NULL,
        category_key VARCHAR(20) NOT NULL,
        question_text TEXT,
        hint TEXT,
        sort_order INT DEFAULT 0
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """,
    """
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
    """,
    """
    CREATE TABLE IF NOT EXISTS diagnosis_rules (
        id INT AUTO_INCREMENT PRIMARY KEY,
        code VARCHAR(10) NOT NULL UNIQUE,
        label VARCHAR(60) DEFAULT '',
        conclusion VARCHAR(10) NOT NULL,
        condition_json TEXT NOT NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """,
    """
    CREATE TABLE IF NOT EXISTS treatment_rules (
        id INT AUTO_INCREMENT PRIMARY KEY,
        code VARCHAR(10) NOT NULL UNIQUE,
        disease_code VARCHAR(10) NOT NULL,
        treatments_json TEXT NOT NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """,
    """
    CREATE TABLE IF NOT EXISTS risk_rules (
        id INT AUTO_INCREMENT PRIMARY KEY,
        code VARCHAR(10) NOT NULL UNIQUE,
        condition_json TEXT NOT NULL,
        disease_code VARCHAR(10) NOT NULL,
        label VARCHAR(160) DEFAULT '',
        level VARCHAR(20) DEFAULT 'HIGH'
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """,
    """
    CREATE TABLE IF NOT EXISTS diagnoses (
        id INT AUTO_INCREMENT PRIMARY KEY,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        user_name VARCHAR(120) DEFAULT '',
        plant_age VARCHAR(20) DEFAULT '',
        severity_level VARCHAR(20) DEFAULT 'LOW',
        mode VARCHAR(20) DEFAULT 'diagnosis',
        selected_facts_json TEXT,
        result_json LONGTEXT
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """,
    # ── Prevention mode (Mode A) ────────────────────────────────────────────
    """
    CREATE TABLE IF NOT EXISTS prevention_questions (
        id INT AUTO_INCREMENT PRIMARY KEY,
        code VARCHAR(20) NOT NULL UNIQUE,
        step INT DEFAULT 1,
        title VARCHAR(200) NOT NULL,
        subtitle TEXT,
        qtype VARCHAR(20) DEFAULT 'single',
        help TEXT,
        options_json TEXT NOT NULL,
        sort_order INT DEFAULT 0
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """,
    """
    CREATE TABLE IF NOT EXISTS prevention_rules (
        id INT AUTO_INCREMENT PRIMARY KEY,
        code VARCHAR(10) NOT NULL UNIQUE,
        label VARCHAR(120) DEFAULT '',
        kind VARCHAR(20) DEFAULT 'risk',
        produces VARCHAR(40) NOT NULL,
        risk_level VARCHAR(20) DEFAULT '',
        message TEXT,
        condition_json TEXT NOT NULL,
        sort_order INT DEFAULT 0
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """,
]

# Best-effort, idempotent migrations for databases created before a column existed.
MIGRATIONS = [
    "ALTER TABLE diagnoses ADD COLUMN mode VARCHAR(20) DEFAULT 'diagnosis'",
]


def get_connection(with_db=True):
    """Open a new MySQL connection (optionally without selecting a database)."""
    params = dict(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        charset="utf8mb4",
        use_unicode=True,
    )
    if with_db:
        params["database"] = Config.MYSQL_DB
    return mysql.connector.connect(**params)


def query(sql, params=None):
    """Run a SELECT and return a list of dict rows."""
    cnx = get_connection()
    cur = cnx.cursor(dictionary=True)
    try:
        cur.execute(sql, params or ())
        return cur.fetchall()
    finally:
        cur.close()
        cnx.close()


def query_one(sql, params=None):
    rows = query(sql, params)
    return rows[0] if rows else None


def execute(sql, params=None):
    """Run an INSERT/UPDATE/DELETE; return lastrowid (or affected rowcount)."""
    cnx = get_connection()
    cur = cnx.cursor()
    try:
        cur.execute(sql, params or ())
        cnx.commit()
        return cur.lastrowid or cur.rowcount
    finally:
        cur.close()
        cnx.close()


def executemany(sql, seq):
    cnx = get_connection()
    cur = cnx.cursor()
    try:
        cur.executemany(sql, seq)
        cnx.commit()
    finally:
        cur.close()
        cnx.close()


def bootstrap():
    """Create the database + tables (if missing) and seed when empty.

    Raises mysql.connector.Error if the MySQL server is unreachable — the caller
    surfaces a friendly message.
    """
    db_name = Config.MYSQL_DB
    if not db_name.replace("_", "").isalnum():
        raise ValueError(f"Unsafe MYSQL_DB name: {db_name!r}")

    # 1. Create the database. Managed MySQL hosts (Railway, Aiven, Clever Cloud,
    #    etc.) usually pre-create the database for you and deny the global
    #    CREATE DATABASE privilege, so skip this step gracefully if it fails —
    #    step 2 will connect straight to the existing database.
    try:
        root = get_connection(with_db=False)
        cur = root.cursor()
        cur.execute(
            f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        root.commit()
        cur.close()
        root.close()
    except mysql.connector.Error:
        pass

    # 2. Create the tables.
    cnx = get_connection()
    cur = cnx.cursor()
    for stmt in CREATE_STATEMENTS:
        cur.execute(stmt)
    # Best-effort migrations (ignore "duplicate column" etc. on existing DBs).
    for stmt in MIGRATIONS:
        try:
            cur.execute(stmt)
        except mysql.connector.Error:
            pass
    cnx.commit()
    cur.close()
    cnx.close()

    # 3. Seed the knowledge base (diagnosis + prevention) if empty.
    from knowledge.seed import seed_if_empty

    seed_if_empty()
