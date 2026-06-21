import sqlite3
import os
import json
import time
import logging
import threading
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)

DEFAULT_DB_PATH = os.environ.get("SQLITE_PATH", os.path.join(os.path.dirname(__file__), "..", "..", "data", "universal_ai.db"))


class TranslationDatabase:
    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        self._local = threading.local()
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self._init_schema()

    @property
    def conn(self):
        if not hasattr(self._local, "conn") or self._local.conn is None:
            self._local.conn = sqlite3.connect(self.db_path)
            self._local.conn.row_factory = sqlite3.Row
            self._local.conn.execute("PRAGMA journal_mode=WAL")
        return self._local.conn

    def _init_schema(self):
        c = self.conn.cursor()
        c.executescript("""
            CREATE TABLE IF NOT EXISTS translations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_text TEXT NOT NULL,
                translated_text TEXT,
                source_lang TEXT NOT NULL,
                target_lang TEXT NOT NULL,
                confidence REAL DEFAULT 0.0,
                created_at REAL NOT NULL,
                user_id TEXT DEFAULT 'default',
                metadata TEXT DEFAULT '{}'
            );
            CREATE INDEX IF NOT EXISTS idx_translations_lookup
                ON translations(source_lang, target_lang, source_text);
            CREATE INDEX IF NOT EXISTS idx_translations_user
                ON translations(user_id, created_at);

            CREATE TABLE IF NOT EXISTS cache (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                created_at REAL NOT NULL,
                ttl_seconds REAL DEFAULT 3600,
                access_count INTEGER DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_cache_expiry ON cache(created_at);

            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                native_language TEXT DEFAULT 'en',
                preferences TEXT DEFAULT '{}',
                api_key TEXT,
                created_at REAL NOT NULL,
                last_login REAL
            );
            CREATE INDEX IF NOT EXISTS idx_users_api_key ON users(api_key);

            CREATE TABLE IF NOT EXISTS api_keys (
                key_id INTEGER PRIMARY KEY AUTOINCREMENT,
                api_key TEXT UNIQUE NOT NULL,
                user_id TEXT NOT NULL,
                name TEXT DEFAULT 'default',
                role TEXT DEFAULT 'user',
                rate_limit INTEGER DEFAULT 100,
                is_active INTEGER DEFAULT 1,
                created_at REAL NOT NULL,
                expires_at REAL
            );
            CREATE INDEX IF NOT EXISTS idx_api_keys_key ON api_keys(api_key);

            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                action TEXT NOT NULL,
                resource TEXT,
                details TEXT DEFAULT '{}',
                ip_address TEXT,
                created_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_audit_user ON audit_log(user_id, created_at);

            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                token TEXT,
                created_at REAL NOT NULL,
                expires_at REAL NOT NULL,
                is_active INTEGER DEFAULT 1
            );
        """)
        self.conn.commit()

    def save_translation(self, source_text: str, translated_text: str, source_lang: str,
                         target_lang: str, confidence: float = 0.0, user_id: str = "default") -> int:
        c = self.conn.cursor()
        c.execute(
            "INSERT INTO translations (source_text, translated_text, source_lang, target_lang, confidence, created_at, user_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (source_text, translated_text, source_lang, target_lang, confidence, time.time(), user_id),
        )
        self.conn.commit()
        return c.lastrowid

    def get_translation_history(self, user_id: str = "default", limit: int = 50) -> list[dict]:
        c = self.conn.cursor()
        c.execute(
            "SELECT * FROM translations WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit),
        )
        return [dict(row) for row in c.fetchall()]

    def log_audit(self, user_id: str, action: str, resource: str = None, details: dict = None, ip_address: str = None):
        c = self.conn.cursor()
        c.execute(
            "INSERT INTO audit_log (user_id, action, resource, details, ip_address, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, action, resource, json.dumps(details or {}), ip_address, time.time()),
        )
        self.conn.commit()

    def close(self):
        if hasattr(self._local, "conn") and self._local.conn:
            self._local.conn.close()
            self._local.conn = None


class TranslationCache:
    def __init__(self, db: TranslationDatabase = None, default_ttl: float = 3600):
        self.db = db or TranslationDatabase()
        self.default_ttl = default_ttl

    def get(self, source_text: str, source_lang: str, target_lang: str) -> Optional[str]:
        c = self.db.conn.cursor()
        c.execute(
            "SELECT value, created_at, ttl_seconds FROM cache WHERE key = ?",
            (f"{source_lang}:{target_lang}:{source_text}",),
        )
        row = c.fetchone()
        if row:
            if time.time() - row["created_at"] < row["ttl_seconds"]:
                c.execute("UPDATE cache SET access_count = access_count + 1 WHERE key = ?",
                          (f"{source_lang}:{target_lang}:{source_text}",))
                self.db.conn.commit()
                return row["value"]
        return None

    def set(self, source_text: str, source_lang: str, target_lang: str, translated_text: str, ttl: float = None):
        c = self.db.conn.cursor()
        key = f"{source_lang}:{target_lang}:{source_text}"
        c.execute(
            "INSERT OR REPLACE INTO cache (key, value, created_at, ttl_seconds) VALUES (?, ?, ?, ?)",
            (key, translated_text, time.time(), ttl or self.default_ttl),
        )
        self.db.conn.commit()

    def invalidate(self, source_text: str = None, source_lang: str = None, target_lang: str = None):
        c = self.db.conn.cursor()
        if source_text and source_lang and target_lang:
            c.execute("DELETE FROM cache WHERE key = ?", (f"{source_lang}:{target_lang}:{source_text}",))
        else:
            c.execute("DELETE FROM cache")
        self.db.conn.commit()

    def stats(self) -> dict:
        c = self.db.conn.cursor()
        c.execute("SELECT COUNT(*) as total, SUM(access_count) as hits FROM cache")
        row = c.fetchone()
        return {"total_entries": row["total"] or 0, "total_hits": row["hits"] or 0}


class UserSettingsDB:
    def __init__(self, db: TranslationDatabase = None):
        self.db = db or TranslationDatabase()

    def get_user(self, user_id: str) -> Optional[dict]:
        c = self.db.conn.cursor()
        c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = c.fetchone()
        return dict(row) if row else None

    def upsert_user(self, user_id: str, native_language: str = "en", preferences: dict = None):
        c = self.db.conn.cursor()
        existing = self.get_user(user_id)
        if existing:
            c.execute(
                "UPDATE users SET native_language = ?, preferences = ?, last_login = ? WHERE user_id = ?",
                (native_language, json.dumps(preferences or {}), time.time(), user_id),
            )
        else:
            c.execute(
                "INSERT INTO users (user_id, native_language, preferences, created_at) VALUES (?, ?, ?, ?)",
                (user_id, native_language, json.dumps(preferences or {}), time.time()),
            )
        self.db.conn.commit()

    def set_api_key(self, user_id: str, api_key: str, name: str = "default", role: str = "user",
                    rate_limit: int = 100) -> int:
        c = self.db.conn.cursor()
        c.execute(
            "INSERT INTO api_keys (api_key, user_id, name, role, rate_limit, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (api_key, user_id, name, role, rate_limit, time.time()),
        )
        self.db.conn.commit()
        c.execute("UPDATE users SET api_key = ? WHERE user_id = ?", (api_key, user_id))
        self.db.conn.commit()
        return c.lastrowid

    def validate_api_key(self, api_key: str) -> Optional[dict]:
        c = self.db.conn.cursor()
        c.execute("SELECT * FROM api_keys WHERE api_key = ? AND is_active = 1", (api_key,))
        row = c.fetchone()
        if row:
            row = dict(row)
            if row["expires_at"] and time.time() > row["expires_at"]:
                return None
            return row
        return None
