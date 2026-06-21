import sys
import os
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.persistence import TranslationDatabase, TranslationCache, UserSettingsDB


def test_database_init():
    db = TranslationDatabase(":memory:")
    assert db.db_path == ":memory:"


def test_save_and_get_translation():
    db = TranslationDatabase(":memory:")
    tid = db.save_translation("Hello", "Hola", "en", "es", 0.95, "test_user")
    assert tid > 0
    history = db.get_translation_history("test_user")
    assert len(history) >= 1
    assert history[0]["source_text"] == "Hello"
    assert history[0]["translated_text"] == "Hola"


def test_cache_set_get():
    db = TranslationDatabase(":memory:")
    cache = TranslationCache(db, default_ttl=3600)
    cache.set("Hello", "en", "es", "Hola")
    result = cache.get("Hello", "en", "es")
    assert result == "Hola"


def test_cache_expiry():
    db = TranslationDatabase(":memory:")
    cache = TranslationCache(db, default_ttl=0)
    cache.set("Hello", "en", "es", "Hola")
    time.sleep(0.01)
    result = cache.get("Hello", "en", "es")
    assert result is None


def test_cache_invalidate():
    db = TranslationDatabase(":memory:")
    cache = TranslationCache(db)
    cache.set("Hello", "en", "es", "Hola")
    cache.invalidate("Hello", "en", "es")
    result = cache.get("Hello", "en", "es")
    assert result is None


def test_cache_stats():
    db = TranslationDatabase(":memory:")
    cache = TranslationCache(db)
    assert cache.stats()["total_entries"] == 0
    cache.set("A", "en", "es", "X")
    cache.set("B", "en", "fr", "Y")
    cache.get("A", "en", "es")
    stats = cache.stats()
    assert stats["total_entries"] == 2
    assert stats["total_hits"] >= 1


def test_user_upsert():
    db = TranslationDatabase(":memory:")
    users = UserSettingsDB(db)
    users.upsert_user("user1", "hi", {"theme": "dark"})
    user = users.get_user("user1")
    assert user is not None
    assert user["native_language"] == "hi"


def test_user_update():
    db = TranslationDatabase(":memory:")
    users = UserSettingsDB(db)
    users.upsert_user("user1", "en", {"theme": "light"})
    users.upsert_user("user1", "hi", {"theme": "dark"})
    user = users.get_user("user1")
    assert user["native_language"] == "hi"


def test_api_key_management():
    db = TranslationDatabase(":memory:")
    users = UserSettingsDB(db)
    kid = users.set_api_key("user1", "test-key-123", "my-app", "developer", 200)
    assert kid > 0
    result = users.validate_api_key("test-key-123")
    assert result is not None
    assert result["user_id"] == "user1"
    assert result["role"] == "developer"
    assert result["rate_limit"] == 200


def test_api_key_invalid():
    db = TranslationDatabase(":memory:")
    users = UserSettingsDB(db)
    result = users.validate_api_key("nonexistent-key")
    assert result is None


def test_audit_log():
    db = TranslationDatabase(":memory:")
    db.log_audit("user1", "translate", "/api/v1/translate", {"lang": "en->hi"}, "127.0.0.1")
    c = db.conn.cursor()
    c.execute("SELECT * FROM audit_log WHERE user_id = ?", ("user1",))
    rows = c.fetchall()
    assert len(rows) == 1
    assert rows[0]["action"] == "translate"
    assert rows[0]["ip_address"] == "127.0.0.1"


def test_schema_created():
    db = TranslationDatabase(":memory:")
    c = db.conn.cursor()
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in c.fetchall()]
    for tbl in ["translations", "cache", "users", "api_keys", "audit_log", "sessions"]:
        assert tbl in tables, f"Missing table: {tbl}"
