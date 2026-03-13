# main.py
import sys
import os
import atexit
from pathlib import Path

# Добавляем текущую папку в путь поиска модулей
sys.path.append(str(Path(__file__).parent))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt

# Импортируем планировщик
from database.scheduler import start_scheduler, stop_scheduler

# Настройка для правильного отображения на Windows с высоким DPI
os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"

def main():
    """Главная функция запуска приложения"""
    
    # Запускаем планировщик уведомлений в фоне
    start_scheduler()
    
    # Регистрируем остановку планировщика при выходе
    atexit.register(stop_scheduler)
    
    # Создание приложения
    app = QApplication(sys.argv)
    app.setApplicationName("TimeTrack - Учёт рабочего времени")
    app.setOrganizationName("TimeTrack")
    
    # Установка стиля
    app.setStyle('Fusion')
    
    # Импортируем окно авторизации
    from ui.login_window import LoginWindow
    
    # Создание и отображение окна авторизации
    login_window = LoginWindow()
    login_window.show()
    
    # Запуск главного цикла приложения
    sys.exit(app.exec())

if __name__ == "__main__":
    main()