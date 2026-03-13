# database/init_db.py
import sqlite3
from pathlib import Path
from db_config import DatabaseConfig

def init_database():
    """Инициализация базы данных: создание таблиц и начальных данных"""
    
    # Получаем соединение с БД
    conn = DatabaseConfig.get_connection()
    cursor = conn.cursor()
    
    # Включаем поддержку внешних ключей
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    # Читаем SQL-скрипт из файла schema.sql
    schema_path = Path(__file__).parent / "schema.sql"
    
    with open(schema_path, 'r', encoding='utf-8') as f:
        sql_script = f.read()
    
    # Выполняем весь скрипт целиком
    try:
        cursor.executescript(sql_script)
    except sqlite3.Error as e:
        conn.rollback()
        return
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_database()