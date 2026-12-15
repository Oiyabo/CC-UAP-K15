import os
import time
import pymysql
from pymysql.cursors import DictCursor


def get_db_config() -> dict:
    """Mengambil konfigurasi koneksi database dari environment variable Docker."""
    return {
        "host": os.getenv("DB_HOST", "db"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "driveease_user"),
        "password": os.getenv("DB_PASSWORD", "driveease_pass"),
        "database": os.getenv("DB_NAME", "driveease_db"),
        "charset": "utf8mb4",
        "cursorclass": DictCursor,
        "autocommit": False,
    }


def get_connection(retries: int = 3, delay: float = 1.0):
    """Membuka koneksi ke MySQL dengan mekanisme retry ringan jika DB baru mulai."""
    config = get_db_config()
    last_error = None
    for attempt in range(retries):
        try:
            return pymysql.connect(**config)
        except pymysql.MySQLError as err:
            last_error = err
            if attempt < retries - 1:
                time.sleep(delay)
    raise last_error


def format_rupiah(value) -> str:
    """Memformat angka integer ke format mata uang Rupiah (contoh: Rp 350.000)."""
    try:
        amount = int(value)
    except (TypeError, ValueError):
        return "Rp 0"
    return f"Rp {amount:,}".replace(",", ".")
