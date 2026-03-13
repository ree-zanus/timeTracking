# ui/login_window.py
import sys
import hashlib
from pathlib import Path
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QLineEdit, QPushButton, 
                             QMessageBox, QFrame)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont

sys.path.append(str(Path(__file__).parent.parent))
from database.db_manager import UserManager, AuditManager

class LoginWindow(QMainWindow):
    """Окно авторизации пользователя"""
    
    def __init__(self):
        super().__init__()
        self.user_manager = UserManager()
        self.audit_manager = AuditManager()
        self.init_ui()
        
    def init_ui(self):
        """Инициализация интерфейса"""
        self.setWindowTitle("Учёт рабочего времени - Вход в систему")
        
        # Устанавливаем размер окна на весь экран, но с возможностью изменения
        self.showMaximized()
        # Минимальный размер, чтобы окно можно было уменьшить
        self.setMinimumSize(1280, 800)
        
        # Центральный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Главный layout с центрированием
        main_layout = QVBoxLayout(central_widget)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Контейнер для формы (не фиксированный, а с максимальной шириной)
        form_container = QWidget()
        form_container.setMaximumWidth(500)
        form_layout = QVBoxLayout(form_container)
        form_layout.setSpacing(20)
        
        # Заголовок
        title_label = QLabel("Учёт рабочего времени")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("""
            font-size: 36px;
            font-weight: bold;
            color: #2c3e50;
            margin-bottom: 10px;
        """)
        form_layout.addWidget(title_label)
        
        # Подзаголовок
        subtitle_label = QLabel("Вход в систему")
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle_label.setStyleSheet("""
            font-size: 20px;
            color: #7f8c8d;
            margin-bottom: 20px;
        """)
        form_layout.addWidget(subtitle_label)
        
        # Рамка для формы
        form_frame = QFrame()
        form_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 2px solid #dee2e6;
                border-radius: 15px;
                padding: 30px;
            }
        """)
        
        frame_layout = QVBoxLayout(form_frame)
        frame_layout.setSpacing(15)
        
        # Поле логина
        login_label = QLabel("Логин:")
        login_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        frame_layout.addWidget(login_label)
        
        self.login_input = QLineEdit()
        self.login_input.setPlaceholderText("Введите логин")
        self.login_input.setMinimumHeight(40)
        self.login_input.setStyleSheet("""
            QLineEdit {
                border: 2px solid #dcdde1;
                border-radius: 8px;
                padding: 10px;
                font-size: 16px;
            }
            QLineEdit:focus {
                border-color: #3498db;
            }
        """)
        self.login_input.returnPressed.connect(self.on_login_clicked)
        frame_layout.addWidget(self.login_input)
        
        # Поле пароля
        password_label = QLabel("Пароль:")
        password_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        frame_layout.addWidget(password_label)
        
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Введите пароль")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setMinimumHeight(40)
        self.password_input.setStyleSheet("""
            QLineEdit {
                border: 2px solid #dcdde1;
                border-radius: 8px;
                padding: 10px;
                font-size: 16px;
            }
            QLineEdit:focus {
                border-color: #3498db;
            }
        """)
        self.password_input.returnPressed.connect(self.on_login_clicked)
        frame_layout.addWidget(self.password_input)
        
        form_layout.addWidget(form_frame)
        
        # Кнопки
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(10)
        
        self.login_button = QPushButton("Войти")
        self.login_button.setMinimumHeight(45)
        self.login_button.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 16px;
                font-weight: bold;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #2ecc71;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        self.login_button.clicked.connect(self.on_login_clicked)
        buttons_layout.addWidget(self.login_button)
        
        self.exit_button = QPushButton("Выход")
        self.exit_button.setMinimumHeight(45)
        self.exit_button.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 16px;
                font-weight: bold;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        self.exit_button.clicked.connect(self.close)
        buttons_layout.addWidget(self.exit_button)
        
        form_layout.addLayout(buttons_layout)
        
        # Статус сообщение
        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setMinimumHeight(30)
        self.status_label.setStyleSheet("color: #e74c3c; font-size: 14px;")
        form_layout.addWidget(self.status_label)
        
        main_layout.addWidget(form_container)
    
    def on_login_clicked(self):
        username = self.login_input.text().strip()
        password = self.password_input.text()
        
        if not username or not password:
            self.show_error("Введите логин и пароль")
            return
        
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        user = self.user_manager.get_by_username(username)
        
        if user and user['password_hash'] == password_hash:
            # Журналируем успешный вход
            self.audit_manager.log_action(
                user_id=user['id'],
                action='LOGIN_SUCCESS',
                entity_type='user',
                entity_id=user['id'],
                new_values={'username': username}
            )
            self.login_successful(user)
        else:
            # Журналируем неудачную попытку
            self.audit_manager.log_action(
                user_id=None,
                action='LOGIN_FAILED',
                entity_type='user',
                new_values={'username': username}
            )
            self.show_error("Введен неверный логин или пароль")
            self.password_input.clear()
    
    def show_error(self, message):
        """Показать сообщение об ошибке"""
        self.status_label.setText(message)
        self.status_label.setStyleSheet("color: #e74c3c; font-size: 14px;")
        # Таймер для очистки сообщения через 3 секунды
        QTimer.singleShot(3000, lambda: self.status_label.clear())
    
    def login_successful(self, user):
        """Успешный вход в систему"""
        try:
            # Закрываем соединения с БД в текущем окне
            if hasattr(self, 'user_manager'):
                # Не закрываем, просто обнуляем ссылки
                self.user_manager = None
            if hasattr(self, 'audit_manager'):
                self.audit_manager = None
            
            # Создаем главное окно
            from ui.main_window import MainWindow
            self.main_window = MainWindow(user)
            
            # Показываем главное окно на весь экран
            self.main_window.showMaximized()
            
            # Закрываем окно входа
            self.close()
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть главное окно:\n{str(e)}")
            import traceback
            traceback.print_exc()
                
    def open_main_window(self, user):
        try:
            from ui.main_window import MainWindow
            self.main_window = MainWindow(user)
            self.main_window.show()
            self.close()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть главное окно:\n{str(e)}")


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    window = LoginWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()