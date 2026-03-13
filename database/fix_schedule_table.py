# fix_schedule_table.py
import sqlite3
from pathlib import Path
import time
import os

def fix_schedule_table():
    """Исправление структуры таблицы planned_work_schedule"""
    
    db_path = Path(__file__).parent / "time_tracking.db"
    print(f"Путь к БД: {db_path}")
    
    # Проверяем существование файла
    if not db_path.exists():
        print(f"❌ Файл базы данных не найден: {db_path}")
        return
    
    # Проверяем, не заблокирован ли файл
    try:
        test_conn = sqlite3.connect(str(db_path))
        test_conn.close()
        print("✅ Файл БД доступен")
    except sqlite3.OperationalError as e:
        print(f"❌ Файл БД заблокирован: {e}")
        print("   Закройте приложение TimeTrack и повторите попытку")
        return
    
    # Создаем резервную копию
    backup_path = db_path.parent / f"backup_before_fix_{int(time.time())}.db"
    import shutil
    shutil.copy2(db_path, backup_path)
    print(f"✅ Создана резервная копия: {backup_path}")
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    try:
        print("=" * 60)
        print("ИСПРАВЛЕНИЕ СТРУКТУРЫ ТАБЛИЦЫ planned_work_schedule")
        print("=" * 60)
        
        # Проверяем текущую структуру
        cursor.execute("PRAGMA table_info(planned_work_schedule);")
        columns = cursor.fetchall()
        print("\nТекущая структура:")
        for col in columns:
            print(f"  {col[1]}: {col[2]}")
        
        # Временно отключаем проверку внешних ключей
        cursor.execute("PRAGMA foreign_keys = OFF;")
        
        # Создаем временную таблицу с правильной структурой
        cursor.execute("""
            CREATE TABLE planned_work_schedule_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER NOT NULL,
                work_date DATE NOT NULL,
                planned_start_time TIME NOT NULL,
                planned_end_time TIME NOT NULL,
                actual_start_time TIMESTAMP,
                actual_end_time TIMESTAMP,
                bonus_deduction DECIMAL(10,2) DEFAULT 0,
                hours_worked DECIMAL(5,2) DEFAULT 0,
                earned_amount DECIMAL(10,2) DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
                UNIQUE(employee_id, work_date)
            );
        """)
        
        # Копируем данные из старой таблицы
        cursor.execute("""
            INSERT INTO planned_work_schedule_new (
                id, employee_id, work_date, planned_start_time, planned_end_time,
                actual_start_time, actual_end_time, earned_amount,
                created_at, updated_at
            )
            SELECT 
                id, employee_id, work_date, planned_start_time, planned_end_time,
                actual_start_time, actual_end_time, earned_amount,
                created_at, updated_at
            FROM planned_work_schedule;
        """)
        
        # Проверяем, есть ли колонка fine_amount и переносим значения
        cursor.execute("PRAGMA table_info(planned_work_schedule);")
        old_columns = [col[1] for col in cursor.fetchall()]
        
        if 'fine_amount' in old_columns:
            print("\n✅ Найдена колонка fine_amount, переносим значения...")
            cursor.execute("""
                UPDATE planned_work_schedule_new 
                SET bonus_deduction = COALESCE(
                    (SELECT fine_amount FROM planned_work_schedule 
                     WHERE planned_work_schedule.id = planned_work_schedule_new.id),
                    0
                );
            """)
        else:
            print("\n⚠️ Колонка fine_amount не найдена, устанавливаем bonus_deduction = 0")
            cursor.execute("""
                UPDATE planned_work_schedule_new SET bonus_deduction = 0;
            """)
        
        # Получаем количество строк
        cursor.execute("SELECT COUNT(*) FROM planned_work_schedule_new;")
        count = cursor.fetchone()[0]
        print(f"✅ Перенесено {count} записей")
        
        # Удаляем старую таблицу
        cursor.execute("DROP TABLE planned_work_schedule;")
        
        # Переименовываем новую
        cursor.execute("ALTER TABLE planned_work_schedule_new RENAME TO planned_work_schedule;")
        
        # Создаем индексы
        cursor.execute("CREATE INDEX idx_schedule_employee ON planned_work_schedule(employee_id);")
        cursor.execute("CREATE INDEX idx_schedule_date ON planned_work_schedule(work_date);")
        
        # Включаем обратно проверку внешних ключей
        cursor.execute("PRAGMA foreign_keys = ON;")
        
        conn.commit()
        
        # Проверяем новую структуру
        cursor.execute("PRAGMA table_info(planned_work_schedule);")
        new_columns = cursor.fetchall()
        print("\n✅ Новая структура:")
        for col in new_columns:
            print(f"  {col[1]}: {col[2]}")
        
        print("\n" + "=" * 60)
        print("✅ ТАБЛИЦА УСПЕШНО ИСПРАВЛЕНА")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        conn.rollback()
        import traceback
        traceback.print_exc()
    finally:
        conn.close()

if __name__ == "__main__":
    fix_schedule_table()