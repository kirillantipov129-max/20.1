import sqlite3
from datetime import datetime

DB_NAME = "rates.db"


def init_db() -> None:
    """Создаёт таблицу rates в БД, если она ещё не существует."""
    try:
        with sqlite3.connect(DB_NAME) as conn:
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS rates (
                    id INTEGER PRIMARY KEY,
                    currency TEXT NOT NULL,
                    rate REAL NOT NULL,
                    fetched_at TEXT NOT NULL
                )
                """)
            conn.commit()
    except sqlite3.Error as e:
        print(f"Ошибка при инициализации БД: {e}")


def save_rate(id: int, target_currency: str, rate: float) -> None:
    """Сохраняет или обновляет курс валюты в БД."""
    date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with sqlite3.connect(DB_NAME) as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO rates (id, currency, rate, fetched_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    rate = excluded.rate,
                    fetched_at = excluded.fetched_at
                """,
                (id, target_currency, rate, date_str),
            )
            conn.commit()
    except sqlite3.Error as e:
        print(f"Ошибка при сохранении курса в БД: {e}")


def get_saved_rate(target_currency: str = "USD") -> float:
    """Возвращает сохранённый курс валюты из БД по её коду."""
    try:
        with sqlite3.connect(DB_NAME) as conn:
            cur = conn.cursor()
            cur.execute("SELECT rate FROM rates WHERE currency = ?", (target_currency,))
            row = cur.fetchone()
            if row:
                return float(row[0])
            return 0.0
    except sqlite3.Error as e:
        print(f"Ошибка при чтении курса из БД: {e}")
        return 0.0
