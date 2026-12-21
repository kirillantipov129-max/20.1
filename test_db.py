import os
import sqlite3
import tempfile
from unittest.mock import MagicMock, patch

import pytest

from db import get_saved_rate, init_db, save_rate


class TestDatabase:
    @pytest.fixture
    def temp_db(self):
        """Create a temporary database for testing"""
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        temp_file.close()

        with patch("db.DB_NAME", temp_file.name):
            init_db()
            yield temp_file.name

        try:
            os.unlink(temp_file.name)
        except (PermissionError, FileNotFoundError):
            pass

    @pytest.fixture
    def sample_data(self):
        """Sample data for testing"""
        return {"id": 1, "currency": "USD", "rate": 90.5}

    def test_init_db_creates_table(self, temp_db):
        conn = sqlite3.connect(temp_db)
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='rates'"
        )
        assert cur.fetchone() is not None
        conn.close()

    def test_save_rate_new_record(self, temp_db, sample_data):
        with patch("db.DB_NAME", temp_db):
            save_rate(sample_data["id"], sample_data["currency"], sample_data["rate"])
            assert get_saved_rate("USD") == 90.5

    def test_save_rate_update_existing(self, temp_db):
        with patch("db.DB_NAME", temp_db):
            save_rate(1, "USD", 90.0)
            save_rate(1, "USD", 95.5)
            assert get_saved_rate("USD") == 95.5

    def test_save_rate_date_format(self, temp_db):
        with patch("db.DB_NAME", temp_db):
            save_rate(1, "USD", 90.0)
            conn = sqlite3.connect(temp_db)
            cur = conn.cursor()
            cur.execute("SELECT fetched_at FROM rates WHERE id = 1")
            fetched_at = cur.fetchone()[0]
            conn.close()
            assert len(fetched_at) == 19

    def test_save_rate_multiple_currencies(self, temp_db):
        with patch("db.DB_NAME", temp_db):
            save_rate(1, "USD", 90.0)
            save_rate(2, "EUR", 98.5)
            save_rate(3, "CNY", 12.4)
            assert get_saved_rate("USD") == 90.0
            assert get_saved_rate("EUR") == 98.5
            assert get_saved_rate("CNY") == 12.4

    def test_save_rate_edge_cases(self, temp_db):
        with patch("db.DB_NAME", temp_db):
            save_rate(1, "JPY", 0.0001)
            save_rate(2, "BTC", 9999999.99)
            assert get_saved_rate("JPY") == 0.0001
            assert get_saved_rate("BTC") == 9999999.99

    def test_save_rate_database_connection_error(self):
        with patch("sqlite3.connect", side_effect=sqlite3.Error("Connection failed")):
            save_rate(1, "USD", 90.0)

    def test_save_rate_commit_error(self, temp_db):
        mock_conn = MagicMock()
        mock_conn.__enter__.return_value = mock_conn
        mock_conn.commit.side_effect = sqlite3.Error("Commit failed")

        with patch("db.DB_NAME", temp_db), patch(
            "sqlite3.connect", return_value=mock_conn
        ):
            save_rate(1, "USD", 90.0)

    def test_save_rate_parameter_types(self, temp_db):
        with patch("db.DB_NAME", temp_db):
            save_rate(10, "GBP", 115)
            result = get_saved_rate("GBP")
            assert isinstance(result, float)
            assert result == 115.0

    def test_save_rate_sql_injection_protection(self, temp_db):
        with patch("db.DB_NAME", temp_db):
            malicious = "USD'); DROP TABLE rates; --"
            save_rate(1, malicious, 90.0)
            assert get_saved_rate(malicious) == 90.0

    def test_get_saved_rate_success(self, temp_db):
        with patch("db.DB_NAME", temp_db):
            save_rate(1, "USD", 88.75)
            assert get_saved_rate("USD") == 88.75

    def test_get_saved_rate_default_currency(self, temp_db):
        with patch("db.DB_NAME", temp_db):
            save_rate(1, "USD", 91.2)
            assert get_saved_rate() == 91.2

    def test_get_saved_rate_nonexistent_currency(self, temp_db):
        with patch("db.DB_NAME", temp_db):
            assert get_saved_rate("UNKNOWN") == 0.0

    def test_get_saved_rate_empty_database(self, temp_db):
        with patch("db.DB_NAME", temp_db):
            assert get_saved_rate("USD") == 0.0

    def test_get_saved_rate_multiple_currencies(self, temp_db):
        with patch("db.DB_NAME", temp_db):
            save_rate(1, "USD", 90.0)
            save_rate(2, "EUR", 100.0)
            assert get_saved_rate("EUR") == 100.0

    def test_get_saved_rate_case_sensitivity(self, temp_db):
        with patch("db.DB_NAME", temp_db):
            save_rate(1, "USD", 90.0)
            assert get_saved_rate("usd") == 0.0

    def test_get_saved_rate_sql_injection_protection(self, temp_db):
        with patch("db.DB_NAME", temp_db):
            save_rate(1, "USD", 90.0)
            assert get_saved_rate("USD' OR '1'='1") == 0.0

    def test_get_saved_rate_database_connection_error(self):
        with patch("sqlite3.connect", side_effect=sqlite3.Error("DB error")):
            assert get_saved_rate("USD") == 0.0
