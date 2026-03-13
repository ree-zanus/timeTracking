# database/scheduler.py
import threading
import time
from datetime import datetime
from database.db_manager import NotificationManager
from PyQt6.QtCore import QTimer

class NotificationScheduler:
    """Планировщик для автоматических проверок уведомлений"""
    
    def __init__(self):
        self.notif_manager = NotificationManager()
        self.running = False
        self.thread = None
        self.timer = None
    
    def start(self):
        """Запуск планировщика"""
        if not self.running:
            self.running = True
            self.timer = QTimer()
            self.timer.timeout.connect(self._check_schedule)
            self.timer.start(30000)
    
    def stop(self):
        """Остановка планировщика"""
        self.running = False
        if self.timer:
            self.timer.stop()
            self.timer = None
    
    def _check_schedule(self):
        """Проверка расписания"""
        if not self.running:
            return
            
        now = datetime.now()
        current_time = now.strftime("%H:%M")
        
        # Получаем актуальные настройки из БД
        from database.db_manager import SettingsManager
        settings = SettingsManager()
        
        enable_night = settings.get_setting('enable_night_check', True)
        night_time = settings.get_setting('night_check_time', '23:00')
        
        # Только ночная проверка
        if current_time == night_time and enable_night:
            try:
                self.notif_manager.check_missing_exits()
            except Exception:
                pass
            
# Глобальный экземпляр планировщика
scheduler = NotificationScheduler()

def start_scheduler():
    """Запуск планировщика"""
    scheduler.start()

def stop_scheduler():
    """Остановка планировщика"""
    scheduler.stop()