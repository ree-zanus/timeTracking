# database/db_config.py
import sqlite3
from pathlib import Path

class DatabaseConfig:
    """Класс для настройки подключения к базе данных"""
    
    DB_PATH = Path(__file__).parent / "time_tracking.db"
    
    @classmethod
    def get_connection(cls):
        """Получить соединение с базой данных"""
        conn = sqlite3.connect(str(cls.DB_PATH))
        conn.row_factory = sqlite3.Row
        return conn
    
    @classmethod
    def init_database(cls):
        """Инициализация базы данных (создание таблиц)"""
        conn = cls.get_connection()
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON;")
        conn.commit()
        conn.close()