# database/init_settings.py
import sqlite3
from pathlib import Path
import json

def init_system_settings():
    """Инициализация системных настроек"""
    
    db_path = Path(__file__).parent / "time_tracking.db"
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    # Настройки по умолчанию
    default_settings = [
        # Включение/отключение проверок
        ('enable_morning_check', 'true', 'bool', 'Включить утреннюю проверку опозданий'),
        ('enable_evening_check', 'true', 'bool', 'Включить вечернюю проверку ранних уходов'),
        ('enable_night_check', 'true', 'bool', 'Включить ночную проверку'),
        
        # Время проверок
        ('morning_check_time', '08:15', 'string', 'Время проверки опозданий'),
        ('evening_check_time', '19:45', 'string', 'Время проверки ранних уходов'),
        ('night_check_time', '23:00', 'string', 'Время ночной проверки'),
        
        # Пороговые значения
        ('lateness_threshold', '15', 'int', 'Порог опоздания (минут)'),
        ('early_departure_threshold', '15', 'int', 'Порог раннего ухода (минут)'),
        
        # Настройки уведомлений
        ('notify_on_lateness', 'true', 'bool', 'Уведомлять об опозданиях'),
        ('notify_on_early_departure', 'true', 'bool', 'Уведомлять о ранних уходах'),
        ('notify_on_missing_exit', 'true', 'bool', 'Уведомлять о неотмеченных выходах'),
        ('notify_on_no_show', 'true', 'bool', 'Уведомлять о неявках'),
        ('notify_managers', 'true', 'bool', 'Уведомлять руководителей'),
        ('notify_hr', 'true', 'bool', 'Уведомлять HR'),
        
        # Получатели уведомлений об обмене сменами
        ('swap_approvers', 'manager,hr', 'string', 'Кто утверждает обмен сменами'),
        
        # Штрафы
        ('lateness_fine_name', 'Штраф за опоздание', 'string', 'Название штрафа за опоздание'),
        ('lateness_fine', '500', 'int', 'Штраф за опоздание'),
        ('early_departure_fine_name', 'Штраф за ранний уход', 'string', 'Название штрафа за ранний уход'),
        ('early_departure_fine', '300', 'int', 'Штраф за ранний уход'),
        ('missing_exit_fine_name', 'Штраф за неотмеченный выход', 'string', 'Название штрафа за неотмеченный выход'),
        ('missing_exit_fine', '1000', 'int', 'Штраф за неотмеченный выход'),
        ('no_show_fine_name', 'Штраф за неявку', 'string', 'Название штрафа за неявку'),
        ('no_show_fine', '2000', 'int', 'Штраф за неявку'),
        
        # Настройки бэкапа
        ('backup_enabled', 'true', 'bool', 'Включить резервное копирование'),
        ('backup_time', '02:00', 'string', 'Время создания бэкапа'),
        ('backup_retention_days', '7', 'int', 'Хранить бэкапов (дней)')
    ]
    
    try:
        for key, value, value_type, desc in default_settings:
            cursor.execute("""
                INSERT OR REPLACE INTO system_settings (setting_key, setting_value, setting_type, description)
                VALUES (?, ?, ?, ?);
            """, (key, value, value_type, desc))
        
        conn.commit()
        
    except Exception as e:
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    init_system_settings()