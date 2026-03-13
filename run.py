#!/usr/bin/env python3
# run.py - Точка запуска приложения

import sys
import os
from pathlib import Path

def setup_environment():
    """Настройка окружения"""
    # Добавляем путь к проекту
    project_root = str(Path(__file__).parent)
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    
    # Создаем необходимые папки
    folders = ['database', 'config', 'logs', 'backups']
    for folder in folders:
        Path(project_root, folder).mkdir(exist_ok=True)
    
    return project_root

def init_database_if_needed():
    """Проверка и инициализация базы данных"""
    db_path = Path(__file__).parent / "database" / "time_tracking.db"
    
    if not db_path.exists():
        try:
            from database.init_db import init_database
            init_database()
            
            from database.init_settings import init_system_settings
            init_system_settings()
            
            return True
        except Exception as e:
            return False
    
    return True

def main():
    """Главная функция запуска"""
    try:
        # Настройка окружения
        project_root = setup_environment()
        
        # Проверка базы данных
        if not init_database_if_needed():
            sys.exit(1)
        
        # Запуск приложения
        from main import main as start_app
        start_app()
        
    except Exception as e:
        sys.exit(1)

if __name__ == "__main__":
    main()