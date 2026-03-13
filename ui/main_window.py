# ui/main_window.py
import sys
from pathlib import Path
from datetime import datetime, date, timedelta, time
from typing import Optional, List, Dict
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QGridLayout, QLabel, QPushButton, QStackedWidget,
                             QFrame, QTableWidget, QTableWidgetItem, QComboBox,
                             QHeaderView, QMessageBox, QInputDialog, QDialog,
                             QLineEdit)
from PyQt6.QtCore import Qt, QTimer, QDate
from PyQt6.QtGui import QFont, QColor

sys.path.append(str(Path(__file__).parent.parent))
from database.db_manager import (
    EmployeeManager, ScheduleManager, AttendanceManager,
    UserManager, NotificationManager, ViolationManager,
    DepartmentManager, PositionManager, SettingsManager,
    SwapRequestManager, AuditManager
)

# Импортируем все страницы и диалоги
from ui.employees_page import EmployeesPage
from ui.reports_page import ReportsPage
from ui.admin_page import AdminPage
from ui.swap_dialog import SwapRequestDialog  # ЭТОТ ИМПОРТ ВАЖЕН!
from ui.day_details_dialog import DayDetailsDialog

class PinInputDialog(QDialog):
    """Диалог для ввода пин-кода"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Подтверждение действия")
        self.setModal(True)
        self.setFixedSize(300, 200)
        
        layout = QVBoxLayout(self)
        
        # Заголовок
        title = QLabel("Введите пин-код для подтверждения")
        title.setStyleSheet("font-size: 14px; font-weight: bold; margin-bottom: 10px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # Поле для ввода пин-кода
        self.pin_input = QLineEdit()
        # Инициализация менеджеров
        self.emp_manager = EmployeeManager()
        self.schedule_manager = ScheduleManager()
        self.attendance_manager = AttendanceManager()
        self.user_manager = UserManager()
        self.notif_manager = NotificationManager()
        self.violation_manager = ViolationManager()
        self.dept_manager = DepartmentManager()
        self.pos_manager = PositionManager()
        self.settings_manager = SettingsManager()
        self.swap_manager = SwapRequestManager()
        self.audit_manager = AuditManager()  # Добавьте эту строку, если её нет
        self.pin_input.setPlaceholderText("******")
        self.pin_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pin_input.setMaxLength(6)
        self.pin_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pin_input.setStyleSheet("""
            QLineEdit {
                font-size: 20px;
                padding: 10px;
                border: 2px solid #3498db;
                border-radius: 8px;
                font-family: monospace;
            }
        """)
        layout.addWidget(self.pin_input)
        
        # Кнопки
        btn_layout = QHBoxLayout()
        
        ok_btn = QPushButton("Подтвердить")
        ok_btn.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 15px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2ecc71;
            }
        """)
        ok_btn.clicked.connect(self.accept)
        btn_layout.addWidget(ok_btn)
        
        cancel_btn = QPushButton("Отмена")
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 15px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        
        layout.addLayout(btn_layout)
        
        # Устанавливаем фокус на поле ввода
        self.pin_input.setFocus()
        # В методе __init__ класса MainWindow добавьте:
        self.audit_manager = AuditManager()  # если еще не создан
        self.violation_manager = ViolationManager()  # если еще не создан
    
    def get_pin(self):
        """Получить введенный пин-код"""
        return self.pin_input.text()


class MainWindow(QMainWindow):
    """Главное окно приложения"""
    
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.employee_id = user['employee_id']
        self.role = user['role']
        
        # Устанавливаем флаг, что это окно будет частью основного приложения
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
        
        # Инициализация менеджеров
        self.emp_manager = EmployeeManager()
        self.schedule_manager = ScheduleManager()
        self.attendance_manager = AttendanceManager()
        self.user_manager = UserManager()
        self.notif_manager = NotificationManager()
        self.violation_manager = ViolationManager()
        self.dept_manager = DepartmentManager()
        self.pos_manager = PositionManager()
        self.settings_manager = SettingsManager()
        self.swap_manager = SwapRequestManager()
        self.audit_manager = AuditManager()
        
        # Инициализация атрибутов для таблиц
        self.schedule_table = QTableWidget()
        self.notifications_table = QTableWidget()
        
        print(f"🔐 MainWindow инициализирован")
        print(f"   Пользователь: {user.get('username')}")
        print(f"   Роль: {self.role}")
        print(f"   Employee ID: {self.employee_id}")
        
        self.init_ui()
        self.load_user_data()
        self.start_timer()
        self.update_button_states()

        # Инициализируем атрибуты для кнопок уведомлений (будут созданы в create_notifications_page)
        self.clean_btn = None
        self.delete_all_btn = None
        self.manual_delete_btn = None
        
        # Запускаем планировщик проверок
        self.setup_scheduled_checks()
        
        # Показываем главную страницу
        self.show_main_page()

    def init_ui(self):
        """Инициализация интерфейса"""
        self.setWindowTitle(f"Учёт рабочего времени - {self.get_role_name()}")
        
        # Оконный режим на весь экран
        self.showMaximized()
        
        # Минимальный размер
        self.setMinimumSize(1280, 800)
        
        # Центральный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Главный layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Верхняя панель с навигацией
        self.create_top_bar(main_layout)
        
        # Стек страниц
        self.page_stack = QStackedWidget()
        self.page_stack.setStyleSheet("""
            QStackedWidget {
                background-color: #f5f7fa;
            }
        """)
        
        # Создаем все страницы
        self.create_pages()
        
        main_layout.addWidget(self.page_stack)

    def get_role_name(self):
        """Получить название роли на русском"""
        roles = {
            'employee': 'Сотрудник',
            'hr': 'Кадровик',
            'accountant': 'Бухгалтер',
            'manager': 'Руководитель',
            'admin': 'Администратор'
        }
        return roles.get(self.role, 'Пользователь')
        
    def create_top_bar(self, parent_layout):
        """Верхняя панель с навигацией"""
        top_frame = QFrame()
        top_frame.setStyleSheet("""
            QFrame {
                background-color: #2c3e50;
                padding: 10px 20px;
            }
        """)
        top_frame.setFixedHeight(60)
        
        layout = QHBoxLayout(top_frame)
        layout.setContentsMargins(20, 0, 20, 0)
        
        # Кнопка "Главная страница"
        self.btn_main = QPushButton("Главная")
        self.btn_main.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 20px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        self.btn_main.clicked.connect(self.show_main_page)
        layout.addWidget(self.btn_main)
        
        layout.addStretch()
        
        # Информация о пользователе
        user_info = QLabel(f"{self.user.get('fio', 'Пользователь')} | {self.get_role_name()}")
        user_info.setStyleSheet("""
            color: white;
            font-size: 14px;
            font-weight: bold;
            padding: 0 15px;
        """)
        layout.addWidget(user_info)
        
        # Время
        self.time_label = QLabel()
        self.time_label.setStyleSheet("""
            color: white;
            font-size: 14px;
            font-family: monospace;
            padding: 5px 15px;
            background-color: #34495e;
            border-radius: 4px;
        """)
        layout.addWidget(self.time_label)
        
        # Кнопка выхода
        logout_btn = QPushButton("Выход")
        logout_btn.setFixedSize(80, 32)
        logout_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: none;
                border-radius: 4px;
                font-size: 13px;
                font-weight: bold;
                margin-left: 10px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        logout_btn.clicked.connect(self.logout)
        layout.addWidget(logout_btn)
        
        parent_layout.addWidget(top_frame)

    def create_pages(self):
        """Создание отдельных страниц"""
        
        # Страница 0: Главная (с отметками)
        self.main_page = self.create_main_page()
        self.page_stack.addWidget(self.main_page)
        
        # Страница 1: Мой график (календарь)
        self.schedule_page = self.create_schedule_page()
        self.page_stack.addWidget(self.schedule_page)
        
        # Страница 2: Уведомления
        self.notifications_page = self.create_notifications_page()
        self.page_stack.addWidget(self.notifications_page)
        
        # Страница 3: Сотрудники
        self.employees_page = EmployeesPage(self)
        self.page_stack.addWidget(self.employees_page)
        
        # Страница 4: Отчеты
        if self.role in ['accountant', 'admin']:
            self.reports_page = ReportsPage(self)
        else:
            self.reports_page = self.create_placeholder_page("Отчеты")
        self.page_stack.addWidget(self.reports_page)
        
        # Страница 5: Администрирование
        if self.role == 'admin':
            self.admin_page = AdminPage(self)
        else:
            self.admin_page = self.create_placeholder_page("Администрирование")
        self.page_stack.addWidget(self.admin_page)

    def create_main_page(self):
        """Главная страница с отметками"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(50, 50, 50, 50)
        layout.setSpacing(30)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        # Информация о сотруднике (имя, отдел и должность)
        if hasattr(self, 'employee') and self.employee:
            # Получаем актуальные данные из БД
            emp_data = self.emp_manager.get_by_id(self.employee_id)
            if emp_data:
                self.employee = emp_data
            
            dept_name = self.employee.get('department_name', 'Не указано')
            position_name = self.employee.get('position_name', 'Не указана')
            
            info_frame = QFrame()
            info_frame.setStyleSheet("""
                QFrame {
                    background-color: #f8f9fa;
                    border: 2px solid #3498db;
                    border-radius: 10px;
                    padding: 15px;
                    margin-bottom: 20px;
                }
            """)
            info_layout = QHBoxLayout(info_frame)
            
            # Иконка пользователя
            icon_label = QLabel("👤")
            icon_label.setStyleSheet("font-size: 24px; margin-right: 10px;")
            info_layout.addWidget(icon_label)
            
            name_label = QLabel(f"<b>{self.employee['fio']}</b> | {dept_name} | {position_name}")
            name_label.setStyleSheet("font-size: 18px; color: #2c3e50;")
            info_layout.addWidget(name_label)
            
            info_layout.addStretch()
            
            layout.addWidget(info_frame)
        
        # Карточка с отметками
        card = QFrame()
        card.setMaximumWidth(800)
        card.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 2px solid #dee2e6;
                border-radius: 15px;
                padding: 30px;
                margin: 0 auto;
            }
        """)
        
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(20)
        
        title = QLabel("Отметка рабочего времени")
        title.setStyleSheet("""
            font-size: 24px;
            font-weight: bold;
            color: #2c3e50;
            margin-bottom: 10px;
        """)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(title)
        
        self.last_attendance_label = QLabel("Последняя отметка: —")
        self.last_attendance_label.setStyleSheet("""
            font-size: 18px;
            color: #495057;
            padding: 15px;
            background-color: #f8f9fa;
            border: 1px solid #dee2e6;
            border-radius: 8px;
            font-weight: bold;
        """)
        self.last_attendance_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.last_attendance_label)
        
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(20)
        
        self.btn_check_in = QPushButton("ОТМЕТИТЬ ПРИХОД")
        self.btn_check_in.setMinimumHeight(60)
        self.btn_check_in.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 18px;
                font-weight: bold;
                padding: 12px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
            QPushButton:disabled {
                background-color: #6c757d;
            }
        """)
        self.btn_check_in.clicked.connect(self.check_in_with_pin)
        buttons_layout.addWidget(self.btn_check_in)
        
        self.btn_check_out = QPushButton("ОТМЕТИТЬ УХОД")
        self.btn_check_out.setMinimumHeight(60)
        self.btn_check_out.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 18px;
                font-weight: bold;
                padding: 12px;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
            QPushButton:disabled {
                background-color: #6c757d;
            }
        """)
        self.btn_check_out.clicked.connect(self.check_out_with_pin)
        buttons_layout.addWidget(self.btn_check_out)
        
        card_layout.addLayout(buttons_layout)
        layout.addWidget(card, alignment=Qt.AlignmentFlag.AlignCenter)
        
        # Кнопки навигации
        nav_layout = QHBoxLayout()
        nav_layout.setSpacing(15)
        nav_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        nav_button_style = """
            QPushButton {
                background-color: #34495e;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 12px 25px;
                font-size: 14px;
                font-weight: bold;
                min-width: 120px;
            }
            QPushButton:hover {
                background-color: #3d566e;
            }
        """
        
        btn_schedule = QPushButton("Мой график")
        btn_schedule.setStyleSheet(nav_button_style)
        btn_schedule.clicked.connect(lambda: self.page_stack.setCurrentIndex(1))
        nav_layout.addWidget(btn_schedule)
        
        btn_notifications = QPushButton("Уведомления")
        btn_notifications.setStyleSheet(nav_button_style)
        btn_notifications.clicked.connect(lambda: self.page_stack.setCurrentIndex(2))
        nav_layout.addWidget(btn_notifications)
        
        if self.role in ['hr', 'admin']:
            btn_employees = QPushButton("Сотрудники")
            btn_employees.setStyleSheet(nav_button_style)
            btn_employees.clicked.connect(lambda: self.page_stack.setCurrentIndex(3))
            nav_layout.addWidget(btn_employees)
        
        if self.role in ['accountant', 'admin']:
            btn_reports = QPushButton("Отчеты")
            btn_reports.setStyleSheet(nav_button_style)
            btn_reports.clicked.connect(lambda: self.page_stack.setCurrentIndex(4))
            nav_layout.addWidget(btn_reports)
        
        if self.role == 'admin':
            btn_admin = QPushButton("Администрирование")
            btn_admin.setStyleSheet(nav_button_style)
            btn_admin.clicked.connect(lambda: self.page_stack.setCurrentIndex(5))
            nav_layout.addWidget(btn_admin)
        
        layout.addLayout(nav_layout)
        
        return page
    
    def create_schedule_page(self):
        """Страница с календарем графика работы"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)
        
        # Верхняя панель с заголовком и кнопками
        top_panel = QHBoxLayout()
        
        # Заголовок
        title = QLabel("Мой график работы")
        title.setStyleSheet("""
            font-size: 24px;
            font-weight: bold;
            color: #2c3e50;
        """)
        top_panel.addWidget(title)
        
        top_panel.addStretch()
        
        # Кнопка обновления
        self.refresh_schedule_btn = QPushButton("🔄 Обновить")
        self.refresh_schedule_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 20px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        self.refresh_schedule_btn.clicked.connect(self.refresh_schedule)
        top_panel.addWidget(self.refresh_schedule_btn)
        
        # Кнопка обмена сменами
        self.swap_btn = QPushButton("🔄 Обмен сменами")
        self.swap_btn.setStyleSheet("""
            QPushButton {
                background-color: #9b59b6;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 20px;
                font-size: 14px;
                font-weight: bold;
                margin-left: 10px;
            }
            QPushButton:hover {
                background-color: #8e44ad;
            }
        """)
        self.swap_btn.clicked.connect(self.open_swap_dialog)
        top_panel.addWidget(self.swap_btn)
        
        layout.addLayout(top_panel)
        
        # Информация о количестве смен
        self.shifts_info_label = QLabel("Загрузка...")
        self.shifts_info_label.setStyleSheet("""
            font-size: 14px;
            color: #27ae60;
            font-weight: bold;
            padding: 10px;
            background-color: #f0f9f0;
            border: 1px solid #27ae60;
            border-radius: 5px;
        """)
        layout.addWidget(self.shifts_info_label)
        
        # Навигация по месяцам
        nav_layout = QHBoxLayout()
        
        self.btn_prev_month = QPushButton("← Предыдущий")
        self.btn_prev_month.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 15px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        self.btn_prev_month.clicked.connect(self.prev_month)
        nav_layout.addWidget(self.btn_prev_month)
        
        nav_layout.addStretch()
        
        self.month_label = QLabel()
        self.month_label.setStyleSheet("""
            font-size: 24px;
            font-weight: bold;
            color: #2c3e50;
        """)
        self.month_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav_layout.addWidget(self.month_label)
        
        nav_layout.addStretch()
        
        self.btn_next_month = QPushButton("Следующий →")
        self.btn_next_month.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 15px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        self.btn_next_month.clicked.connect(self.next_month)
        nav_layout.addWidget(self.btn_next_month)
        
        layout.addLayout(nav_layout)
        
        # Дни недели
        weekdays_layout = QHBoxLayout()
        weekdays = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
        for day in weekdays:
            label = QLabel(day)
            label.setStyleSheet("""
                font-size: 16px;
                font-weight: bold;
                color: #7f8c8d;
                padding: 10px;
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
            """)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setMinimumHeight(40)
            weekdays_layout.addWidget(label)
        layout.addLayout(weekdays_layout)
        
        # Сетка календаря
        self.calendar_grid = QGridLayout()
        self.calendar_grid.setSpacing(2)
        layout.addLayout(self.calendar_grid)
        
        layout.addStretch()
        
        # Инициализируем текущий месяц
        self.current_year = datetime.now().year
        self.current_month = datetime.now().month
        self.update_calendar()
        
        return page
    

    def update_calendar(self):
        """Обновление календаря"""
        if hasattr(self, 'calendar_grid'):
            self.clear_layout(self.calendar_grid)
        
        first_day = date(self.current_year, self.current_month, 1)
        if self.current_month == 12:
            last_day = date(self.current_year + 1, 1, 1) - timedelta(days=1)
        else:
            last_day = date(self.current_year, self.current_month + 1, 1) - timedelta(days=1)
        
        first_weekday = first_day.weekday()
        
        start_date = first_day
        end_date = last_day
        
        # Получаем график текущего сотрудника
        my_schedules = {}
        shifts_count = 0
        if self.employee_id:
            my_sched_list = self.schedule_manager.get_for_employee(
                self.employee_id, start_date, end_date
            )
            for s in my_sched_list:
                my_schedules[s['work_date']] = s
                shifts_count += 1
        
        # Обновляем информацию о количестве смен
        self.shifts_info_label.setText(f"Всего смен в месяце: {shifts_count}")
        
        # Получаем графики всех сотрудников для подсчета количества работающих в каждый день
        all_schedules_by_date = {}
        all_employees = self.emp_manager.get_all(only_active=True)
        
        for emp in all_employees:
            emp_schedules = self.schedule_manager.get_for_employee(
                emp['id'], start_date, end_date
            )
            for s in emp_schedules:
                s['fio'] = emp['fio']
                s['position_name'] = emp.get('position_name', '')
                s['department_name'] = emp.get('department_name', '')
                
                date_str = s['work_date']
                if date_str not in all_schedules_by_date:
                    all_schedules_by_date[date_str] = []
                all_schedules_by_date[date_str].append(s)
        
        day = 1
        for row in range(6):
            for col in range(7):
                if row == 0 and col < first_weekday:
                    cell = QLabel()
                    cell.setMinimumSize(150, 120)
                    cell.setStyleSheet("""
                        background-color: #f8f9fa;
                        border: 1px solid #dee2e6;
                    """)
                    self.calendar_grid.addWidget(cell, row, col)
                elif day <= last_day.day:
                    current_date = date(self.current_year, self.current_month, day)
                    date_str = current_date.isoformat()
                    
                    # Создаем кликабельную ячейку
                    cell_widget = QFrame()
                    cell_widget.setMinimumSize(150, 120)
                    cell_widget.setCursor(Qt.CursorShape.PointingHandCursor)
                    
                    # Определяем цвет фона в зависимости от того, есть ли смена у текущего сотрудника
                    if date_str in my_schedules:
                        # У текущего сотрудника есть смена - зеленый фон
                        cell_widget.setStyleSheet("""
                            QFrame {
                                background-color: #d4edda;
                                border: 2px solid #28a745;
                                border-radius: 8px;
                            }
                            QFrame:hover {
                                background-color: #c3e6cb;
                            }
                        """)
                    else:
                        # У текущего сотрудника нет смены - серый фон
                        cell_widget.setStyleSheet("""
                            QFrame {
                                background-color: #f8f9fa;
                                border: 1px solid #dee2e6;
                                border-radius: 8px;
                            }
                            QFrame:hover {
                                background-color: #e9ecef;
                            }
                        """)
                    
                    # Делаем ячейку кликабельной
                    cell_widget.mousePressEvent = lambda e, d=current_date: self.show_day_details(d)
                    
                    cell_layout = QVBoxLayout(cell_widget)
                    cell_layout.setContentsMargins(8, 8, 8, 8)
                    cell_layout.setSpacing(4)
                    
                    # Верхняя строка с номером дня и кружочком
                    top_layout = QHBoxLayout()
                    
                    # Номер дня
                    day_label = QLabel(str(day))
                    day_label.setStyleSheet("""
                        font-size: 16px;
                        font-weight: bold;
                        color: #2c3e50;
                    """)
                    top_layout.addWidget(day_label)
                    
                    top_layout.addStretch()
                    
                    # Кружочек с количеством сотрудников (только если есть сотрудники)
                    if date_str in all_schedules_by_date:
                        count = len(all_schedules_by_date[date_str])
                        if count > 0:  # Показываем только если есть сотрудники
                            count_label = QLabel(str(count))
                            count_label.setFixedSize(24, 24)
                            count_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                            count_label.setStyleSheet("""
                                QLabel {
                                    background-color: #3498db;
                                    color: white;
                                    border-radius: 12px;
                                    font-size: 11px;
                                    font-weight: bold;
                                }
                            """)
                            top_layout.addWidget(count_label)
                    
                    cell_layout.addLayout(top_layout)
                    
                    # Если у текущего сотрудника есть смена, показываем время
                    if date_str in my_schedules:
                        s = my_schedules[date_str]
                        time_range = f"{s['planned_start_time']} - {s['planned_end_time']}"
                        
                        time_label = QLabel(time_range)
                        time_label.setStyleSheet("""
                            font-size: 12px;
                            color: #155724;
                            font-weight: bold;
                        """)
                        cell_layout.addWidget(time_label)
                    
                    cell_layout.addStretch()
                    self.calendar_grid.addWidget(cell_widget, row, col)
                    day += 1
                else:
                    cell = QLabel()
                    cell.setMinimumSize(150, 120)
                    cell.setStyleSheet("""
                        background-color: #f8f9fa;
                        border: 1px solid #dee2e6;
                    """)
                    self.calendar_grid.addWidget(cell, row, col)
        
        month_names = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
                    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
        self.month_label.setText(f"{month_names[self.current_month-1]} {self.current_year}")
            
    def refresh_schedule(self):
        """Обновить календарь"""
        self.update_calendar()
        QMessageBox.information(self, "Обновлено", "График успешно обновлен")
    
    def open_swap_dialog(self):
        """Открыть диалог обмена сменами"""
        try:
            if not self.employee_id:
                QMessageBox.warning(self, "Ошибка", "Сотрудник не найден")
                return
            
            print("🔄 Открытие диалога обмена сменами...")
            
            # Проверяем, что класс импортирован
            if 'SwapRequestDialog' not in dir():
                from ui.swap_dialog import SwapRequestDialog
                print("✅ SwapRequestDialog импортирован")
            
            # Создаем диалог
            dialog = SwapRequestDialog(
                self, 
                self.employee_id, 
                self.emp_manager, 
                self.schedule_manager, 
                self.user_manager,
                self.notif_manager, 
                self.swap_manager
            )
            
            # Показываем диалог
            result = dialog.exec()
            print(f"Диалог завершен с кодом: {result}")
            
        except ImportError as e:
            print(f"❌ Ошибка импорта: {e}")
            QMessageBox.critical(
                self, 
                "Ошибка", 
                f"Не удалось загрузить модуль обмена сменами:\n{str(e)}\n\n"
                "Убедитесь, что файл swap_dialog.py существует в папке ui/"
            )
        except Exception as e:
            print(f"❌ Ошибка при открытии диалога: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть диалог обмена сменами:\n{str(e)}")

    def show_day_details(self, selected_date):
        """Показать детали выбранного дня"""
        try:
            # Получаем всех сотрудников, работающих в этот день
            all_employees = self.emp_manager.get_all(only_active=True)
            schedules = []
            
            for emp in all_employees:
                emp_schedules = self.schedule_manager.get_for_employee(
                    emp['id'], selected_date, selected_date
                )
                for s in emp_schedules:
                    s['fio'] = emp['fio']
                    s['position_name'] = emp.get('position_name', '')
                    s['department_name'] = emp.get('department_name', '')
                    schedules.append(s)
            
            from ui.day_details_dialog import DayDetailsDialog
            dialog = DayDetailsDialog(self, selected_date, schedules)
            dialog.exec()
            
        except Exception as e:
            print(f"Ошибка при показе деталей дня: {e}")

    def prev_month(self):
        if self.current_month == 1:
            self.current_month = 12
            self.current_year -= 1
        else:
            self.current_month -= 1
        self.update_calendar()
    
    def next_month(self):
        if self.current_month == 12:
            self.current_month = 1
            self.current_year += 1
        else:
            self.current_month += 1
        self.update_calendar()
    
    def clear_layout(self, layout):
        if layout is None:
            return
        while layout.count():
            item = layout.takeAt(0)
            if item:
                widget = item.widget()
                if widget:
                    widget.deleteLater()
                else:
                    sub_layout = item.layout()
                    if sub_layout:
                        self.clear_layout(sub_layout)
    
    def create_notifications_page(self):
        """Страница с уведомлениями"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)
        
        # Заголовок
        title = QLabel("Уведомления")
        title.setStyleSheet("""
            font-size: 28px;
            font-weight: bold;
            color: #2c3e50;
            margin-bottom: 20px;
        """)
        layout.addWidget(title)
        
        # Верхняя панель с фильтрами и кнопками
        top_panel = QHBoxLayout()
        
        # Фильтры уведомлений (слева)
        filter_layout = QHBoxLayout()
        filter_label = QLabel("Показать:")
        filter_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #495057;")
        filter_layout.addWidget(filter_label)
        
        self.notification_filter = QComboBox()
        
        filter_options = [
            "Все уведомления",
            "Личные уведомления"
        ]
        
        if self.role == 'manager':
            filter_options.append("Уведомления подразделения")
        
        if self.role in ['hr', 'admin']:
            filter_options.append("Уведомления о всех сотрудниках")
        
        if self.role in ['manager', 'hr', 'admin']:
            filter_options.append("Требуют подтверждения")
            filter_options.append("Запросы на обмен сменами")
        
        self.notification_filter.addItems(filter_options)
        self.notification_filter.setStyleSheet("""
            QComboBox {
                padding: 8px 15px;
                border: 2px solid #dee2e6;
                border-radius: 6px;
                font-size: 14px;
                min-width: 250px;
            }
            QComboBox:hover {
                border-color: #3498db;
            }
        """)
        self.notification_filter.currentTextChanged.connect(self.filter_notifications)
        filter_layout.addWidget(self.notification_filter)
        
        top_panel.addLayout(filter_layout)
        top_panel.addStretch()
        
        # Кнопки управления уведомлениями (справа)
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(10)
        
        # Кнопка обновления
        refresh_btn = QPushButton("🔄 Обновить")
        refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 20px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        refresh_btn.clicked.connect(self.load_notifications)
        buttons_layout.addWidget(refresh_btn)
        
        # Кнопка очистки информационных уведомлений
        self.clean_info_btn = QPushButton("🧹 Оставить только важные")
        self.clean_info_btn.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 20px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2ecc71;
            }
        """)
        self.clean_info_btn.clicked.connect(self.clean_informational_notifications)
        self.clean_info_btn.setToolTip("Удалить информационные уведомления, оставить только важные (красные/желтые/синие)")
        buttons_layout.addWidget(self.clean_info_btn)
        
        # Кнопка удаления всех уведомлений
        self.delete_all_btn = QPushButton("🗑 Удалить все")
        self.delete_all_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 20px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        self.delete_all_btn.clicked.connect(self.delete_all_notifications)
        self.delete_all_btn.setToolTip("Удалить абсолютно все уведомления")
        buttons_layout.addWidget(self.delete_all_btn)
        
        # Кнопка ручного удаления
        self.manual_delete_btn = QPushButton("✏️ Выборочное удаление")
        self.manual_delete_btn.setStyleSheet("""
            QPushButton {
                background-color: #9b59b6;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 20px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #8e44ad;
            }
        """)
        self.manual_delete_btn.clicked.connect(self.manual_delete_notifications)
        self.manual_delete_btn.setToolTip("Выбрать уведомления для удаления")
        buttons_layout.addWidget(self.manual_delete_btn)
        
        top_panel.addLayout(buttons_layout)
        layout.addLayout(top_panel)
        
        # Таблица уведомлений
        self.notifications_table = QTableWidget()
        self.notifications_table.setColumnCount(4)
        self.notifications_table.setHorizontalHeaderLabels([
            "Дата и время", "Тип", "Уведомление", "Действия"
        ])
        
        # Устанавливаем пропорции колонок
        header = self.notifications_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)  # Дата - фиксированная
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)  # Тип - фиксированная
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)  # Текст - растягивается
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)  # Действия - фиксированная
        
        self.notifications_table.setColumnWidth(0, 150)  # Дата
        self.notifications_table.setColumnWidth(1, 120)  # Тип
        self.notifications_table.setColumnWidth(3, 150)  # Действия
        
        # Настройки таблицы для правильного отображения текста
        self.notifications_table.setWordWrap(True)
        self.notifications_table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.notifications_table.verticalHeader().setVisible(False)  # Скрываем вертикальные заголовки
        
        self.notifications_table.setStyleSheet("""
            QTableWidget {
                background-color: white;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 10px;
                font-size: 14px;
            }
            QHeaderView::section {
                background-color: #f8f9fa;
                padding: 12px;
                font-weight: bold;
                border: 1px solid #dee2e6;
            }
            QTableWidget::item {
                padding: 8px;
            }
        """)
        
        # Разрешаем выделение строк
        self.notifications_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.notifications_table.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)
        
        layout.addWidget(self.notifications_table)
        
        # Статистика
        stats_frame = QFrame()
        stats_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 15px;
                margin-top: 10px;
            }
        """)
        stats_layout = QHBoxLayout(stats_frame)
        
        self.notification_stats = QLabel("Всего уведомлений: 0")
        self.notification_stats.setStyleSheet("font-size: 14px; color: #495057; font-weight: bold;")
        stats_layout.addWidget(self.notification_stats)
        
        stats_layout.addStretch()
        
        # Добавляем информацию о цветах
        color_info = QLabel(
            "<span style='background-color: #ffc8c8; padding: 2px 5px;'>🔴 Нарушения</span> "
            "<span style='background-color: #ffffc8; padding: 2px 5px;'>🟡 Опоздания/Ранние уходы</span> "
            "<span style='background-color: #c8dcff; padding: 2px 5px;'>🔵 Запросы</span> "
            "<span style='background-color: #c8ffc8; padding: 2px 5px;'>🟢 Информационные</span>"
        )
        stats_layout.addWidget(color_info)
        
        layout.addWidget(stats_frame)
        
        return page
            
    def create_placeholder_page(self, title_text):
        """Страница-заглушка"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        title = QLabel(title_text)
        title.setStyleSheet("""
            font-size: 32px;
            font-weight: bold;
            color: #2c3e50;
            margin-bottom: 20px;
        """)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        message = QLabel("Раздел находится в разработке")
        message.setStyleSheet("""
            font-size: 18px;
            color: #7f8c8d;
        """)
        message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(message)
        
        return page
    
    def show_main_page(self):
        """Показать главную страницу"""
        self.page_stack.setCurrentIndex(0)
        self.update_button_states()

    def show_employees_page(self):
        """Показать страницу сотрудников и обновить данные"""
        self.page_stack.setCurrentIndex(3)  # Индекс страницы сотрудников
        if hasattr(self.employees_page, 'update_data'):
            self.employees_page.update_data()
    
    def start_timer(self):
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_time)
        self.timer.start(1000)
        self.update_time()
    
    def update_time(self):
        current_time = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        self.time_label.setText(current_time)
    
    def setup_scheduled_checks(self):
        """Настройка планировщика для проверок нарушений"""
        # Получаем настройки времени из БД
        morning_time = self.settings_manager.get_setting('morning_check_time', '08:15')
        evening_time = self.settings_manager.get_setting('evening_check_time', '19:45')
        night_time = self.settings_manager.get_setting('night_check_time', '23:00')
        
        # Проверка опозданий
        self.lateness_timer = QTimer()
        self.lateness_timer.timeout.connect(self.check_morning_attendance)
        
        # Проверка ранних уходов
        self.early_departure_timer = QTimer()
        self.early_departure_timer.timeout.connect(self.check_evening_attendance)
        
        # Проверка неотмеченных выходов и неявок
        self.night_check_timer = QTimer()
        self.night_check_timer.timeout.connect(self.check_missing_exits)
        
        # Запускаем проверки каждый час
        self.schedule_hourly_checks()
    
    def schedule_hourly_checks(self):
        """Планирование проверок по времени"""
        # Запускаем таймер, который проверяет каждую минуту, не настало ли нужное время
        self.check_scheduler = QTimer()
        self.check_scheduler.timeout.connect(self.run_scheduled_checks)
        self.check_scheduler.start(60000)  # Проверка каждую минуту
        
    def run_scheduled_checks(self):
        """Запуск проверок в нужное время"""
        now = datetime.now()
        current_time = now.strftime("%H:%M")
        
        # Получаем настройки времени
        morning_time = self.settings_manager.get_setting('morning_check_time', '08:15')
        evening_time = self.settings_manager.get_setting('evening_check_time', '19:45')
        night_time = self.settings_manager.get_setting('night_check_time', '23:00')
        
        # Проверка утром
        if current_time == morning_time:
            self.check_morning_attendance()
        
        # Проверка вечером
        if current_time == evening_time:
            self.check_evening_attendance()
        
        # Проверка ночью
        if current_time == night_time:
            self.check_missing_exits()
    
    def check_morning_attendance(self):
        """Проверка опозданий"""
        print("🔍 Проверка утренних опозданий...")
        
        # Получаем настройки
        notify_on_lateness = self.settings_manager.get_setting('notify_on_lateness', True)
        if not notify_on_lateness:
            print("   Уведомления об опозданиях отключены")
            return
        
        lateness_threshold = self.settings_manager.get_setting('lateness_threshold', 15)
        
        today = date.today()
        all_employees = self.emp_manager.get_all(only_active=True)
        
        for emp in all_employees:
            schedules = self.schedule_manager.get_for_employee(emp['id'], today, today)
            
            if not schedules:
                continue
                
            schedule = schedules[0]
            last_attendance = self.attendance_manager.get_last_for_employee(emp['id'])
            
            if not last_attendance or last_attendance['type'] != 'in':
                planned_start = datetime.strptime(schedule['planned_start_time'], '%H:%M').time()
                planned_datetime = datetime.combine(today, planned_start)
                now_datetime = datetime.now()
                
                if now_datetime > planned_datetime + timedelta(minutes=lateness_threshold):
                    fine_name = self.settings_manager.get_setting('lateness_fine_name', 'Штраф за опоздание')
                    fine_amount = self.settings_manager.get_setting('lateness_fine', 500)
                    
                    self.create_violation_notification(
                        emp['id'], 
                        'lateness', 
                        f"{fine_name} (плановое время: {schedule['planned_start_time']})"
                    )
    
    def check_evening_attendance(self):
        """Проверка ранних уходов"""
        print("🔍 Проверка ранних уходов...")
        
        # Получаем настройки
        notify_on_early = self.settings_manager.get_setting('notify_on_early_departure', True)
        if not notify_on_early:
            print("   Уведомления о ранних уходах отключены")
            return
        
        early_threshold = self.settings_manager.get_setting('early_departure_threshold', 15)
        
        today = date.today()
        all_employees = self.emp_manager.get_all(only_active=True)
        
        for emp in all_employees:
            schedules = self.schedule_manager.get_for_employee(emp['id'], today, today)
            
            if not schedules:
                continue
                
            schedule = schedules[0]
            
            if schedule['actual_start_time'] and not schedule['actual_end_time']:
                planned_end = datetime.strptime(schedule['planned_end_time'], '%H:%M').time()
                planned_end_datetime = datetime.combine(today, planned_end)
                now_datetime = datetime.now()
                
                if now_datetime < planned_end_datetime - timedelta(minutes=early_threshold):
                    fine_name = self.settings_manager.get_setting('early_departure_fine_name', 'Штраф за ранний уход')
                    fine_amount = self.settings_manager.get_setting('early_departure_fine', 300)
                    
                    self.create_violation_notification(
                        emp['id'],
                        'early_departure',
                        f"{fine_name} (плановое время: {schedule['planned_end_time']})"
                    )
    
    def check_missing_exits(self):
        """Проверка неотмеченных выходов и неявок"""
        print("🔍 Ночная проверка неотмеченных выходов...")
        
        # Получаем настройки
        notify_missing = self.settings_manager.get_setting('notify_on_missing_exit', True)
        notify_noshow = self.settings_manager.get_setting('notify_on_no_show', True)
        
        today = date.today()
        all_employees = self.emp_manager.get_all(only_active=True)
        
        for emp in all_employees:
            schedules = self.schedule_manager.get_for_employee(emp['id'], today, today)
            
            if not schedules:
                continue
                
            schedule = schedules[0]
            
            if schedule['actual_start_time'] and not schedule['actual_end_time'] and notify_missing:
                self.notif_manager.create_missing_exit_notification(emp['id'], schedule)
            elif not schedule['actual_start_time'] and notify_noshow:
                self.notif_manager.create_no_show_notification(emp['id'], schedule)
    
    def create_violation_notification(self, employee_id, violation_type, message, is_critical=False):
        """Создание уведомления о нарушении"""
        user_manager = UserManager()
        emp_manager = EmployeeManager()
        
        employee = emp_manager.get_by_id(employee_id)
        if not employee:
            return
        
        # Получаем настройки уведомлений
        notify_managers = self.settings_manager.get_setting('notify_managers', True)
        notify_hr = self.settings_manager.get_setting('notify_hr', True)
        
        # Определяем тип уведомления
        notif_type = violation_type
        full_message = f"{employee['fio']}: {message}"
        
        # Множество для отслеживания отправленных уведомлений
        sent_to = set()
        
        # Руководителю отдела (если включено)
        if notify_managers and employee.get('department_id'):
            managers = user_manager.execute_query("""
                SELECT u.* FROM users u
                JOIN employees e ON u.employee_id = e.id
                WHERE e.department_id = ? AND u.role = 'manager'
            """, (employee['department_id'],))
            
            for manager in managers:
                if manager['id'] not in sent_to:
                    self.notif_manager.add_notification(
                        manager['id'], 
                        notif_type, 
                        f"[{employee.get('department_name', 'Отдел')}] {full_message}"
                    )
                    sent_to.add(manager['id'])
        
        # HR и администраторам (если включено)
        if notify_hr:
            hr_admins = user_manager.execute_query("""
                SELECT * FROM users WHERE role IN ('hr', 'admin')
            """)
            
            for hr_admin in hr_admins:
                if hr_admin['id'] not in sent_to:
                    dept_info = f"[{employee.get('department_name', 'Без отдела')}] "
                    self.notif_manager.add_notification(
                        hr_admin['id'], 
                        notif_type, 
                        dept_info + full_message
                    )
                    sent_to.add(hr_admin['id'])
        
        return True
    
    def get_notification_color(self, notification_type, message):
        """Определить цвет для уведомления"""
        # Красный - критичные нарушения (неявка, неотмеченный выход)
        if notification_type in ['missing_exit', 'no_show']:
            return QColor(255, 200, 200)  # Светло-красный
        
        # Желтый - опоздания, ранний уход
        if notification_type in ['lateness', 'early_departure']:
            return QColor(255, 255, 200)  # Светло-желтый
        
        # Синий/голубой - запросы на подтверждение, обмен сменами
        if notification_type in ['swap_request', 'swap_completed', 'swap_approved', 'swap_rejected']:
            return QColor(200, 220, 255)  # Светло-синий
        
        # Зеленый - штатные события (приход/уход вовремя)
        if notification_type in ['attendance_in', 'attendance_out']:
            # Проверяем, было ли это вовремя
            if 'опоздал' not in message.lower() and 'ранний' not in message.lower():
                return QColor(200, 255, 200)  # Светло-зеленый
        
        # По умолчанию - белый
        return QColor(255, 255, 255)
    
    def load_user_data(self):
        """Загрузка данных пользователя"""
        if self.employee_id:
            # Всегда загружаем свежие данные из БД
            emp_data = self.emp_manager.execute_query("""
                SELECT e.*, d.name as department_name, p.name as position_name
                FROM employees e
                LEFT JOIN departments d ON e.department_id = d.id
                LEFT JOIN positions p ON e.position_id = p.id
                WHERE e.id = ?
            """, (self.employee_id,))
            
            if emp_data:
                self.employee = emp_data[0]
                print(f"Загружены данные сотрудника: {self.employee['fio']}, отдел: {self.employee.get('department_name')}")
        
        self.load_notifications()

        # Загружаем уведомления
        self.load_notifications()  # <-- Этот вызов должен быть здесь
    # ui/main_window.py (часть с методом load_notifications)

    def load_notifications(self, filter_type=None):
        """Загрузка уведомлений с фильтрацией"""
        if not self.employee_id:
            return
        
        user = self.user_manager.get_by_employee(self.employee_id)
        if not user:
            return
        
        user_id = user['id']
        print(f"Загрузка уведомлений для пользователя ID: {user_id}")
        
        if filter_type is None and hasattr(self, 'notification_filter'):
            filter_type = self.notification_filter.currentText()
        
        # Простой запрос для начала
        query = """
            SELECT n.*, 
                   e.fio, 
                   e.id as employee_id,
                   d.name as department_name,
                   p.name as position_name,
                   u.role as user_role
            FROM notifications n
            JOIN users u ON n.recipient_id = u.id
            LEFT JOIN employees e ON u.employee_id = e.id
            LEFT JOIN departments d ON e.department_id = d.id
            LEFT JOIN positions p ON e.position_id = p.id
            WHERE n.recipient_id = ?
            ORDER BY n.created_at DESC
            LIMIT 100;
        """
        
        notifications = self.notif_manager.execute_query(query, (user_id,))
        
        print(f"Найдено уведомлений: {len(notifications)}")
        
        self.notifications_table.setRowCount(len(notifications))
        self.notifications_table.setColumnCount(4)
        
        for row, n in enumerate(notifications):
            # Дата
            created = datetime.fromisoformat(n['created_at'])
            date_item = QTableWidgetItem(created.strftime('%d.%m.%Y %H:%M:%S'))
            
            # Тип уведомления
            type_map = {
                'swap_request': '🔄 Запрос на обмен',
                'swap_request_sent': '✅ Запрос отправлен',
                'swap_request_accepted': '✓ Запрос принят',
                'swap_request_rejected': '✗ Запрос отклонен',
                'swap_completed': '✓ Обмен выполнен',
                'lateness': '⚠️ Опоздание',
                'early_departure': '⚠️ Ранний уход',
                'missing_exit': '❌ Неотмеченный выход',
                'no_show': '❌ Неявка',
                'attendance_in': '📥 Приход',
                'attendance_out': '📤 Уход',
                'info': 'ℹ️ Информация'
            }
            type_text = type_map.get(n['type'], n['type'])
            type_item = QTableWidgetItem(type_text)
            
            # Сообщение
            message = n['message']
            message_item = QTableWidgetItem(message)
            message_item.setToolTip(message)
            message_item.setFlags(message_item.flags() | Qt.ItemFlag.ItemIsEnabled)
            message_item.setTextAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
            
            # Устанавливаем цвет для строки
            color = self.get_notification_color(n['type'], message)
            date_item.setBackground(color)
            type_item.setBackground(color)
            message_item.setBackground(color)
            
            # Сохраняем ID уведомления в данных элемента для последующего удаления
            date_item.setData(Qt.ItemDataRole.UserRole, n['id'])
            
            self.notifications_table.setItem(row, 0, date_item)
            self.notifications_table.setItem(row, 1, type_item)
            self.notifications_table.setItem(row, 2, message_item)
            
            # Кнопки действий для запросов на обмен
            if n['type'] == 'swap_request':
                actions_widget = QWidget()
                actions_layout = QHBoxLayout(actions_widget)
                actions_layout.setContentsMargins(2, 2, 2, 2)
                actions_layout.setSpacing(5)
                
                # Получаем информацию о запросе
                request = None
                if n.get('reference_id'):
                    request = self.swap_manager.get_request_by_id(n['reference_id'])
                
                if request and request['status'] == 'pending':
                    reply_btn = QPushButton("✉️ Ответить")
                    reply_btn.setStyleSheet("""
                        QPushButton {
                            background-color: #3498db;
                            color: white;
                            border: none;
                            border-radius: 4px;
                            padding: 5px 10px;
                            font-size: 12px;
                            font-weight: bold;
                            min-width: 80px;
                        }
                        QPushButton:hover {
                            background-color: #2980b9;
                        }
                    """)
                    reply_btn.setToolTip("Ответить на запрос об обмене")
                    reply_btn.clicked.connect(lambda checked, notif=n: self.reply_to_swap_request(notif))
                    actions_layout.addWidget(reply_btn)
                else:
                    status_label = QLabel("✓ Обработано")
                    status_label.setStyleSheet("color: #27ae60; font-weight: bold;")
                    actions_layout.addWidget(status_label)
                
                self.notifications_table.setCellWidget(row, 3, actions_widget)
            elif n['type'] == 'swap_request_sent':
                # Для отправленных запросов показываем статус
                actions_widget = QWidget()
                actions_layout = QHBoxLayout(actions_widget)
                actions_layout.setContentsMargins(2, 2, 2, 2)
                
                request = None
                if n.get('reference_id'):
                    request = self.swap_manager.get_request_by_id(n['reference_id'])
                
                if request:
                    if request['status'] == 'pending':
                        status_label = QLabel("⏳ Ожидает ответа")
                        status_label.setStyleSheet("color: #f39c12; font-weight: bold;")
                    elif request['status'] == 'approved':
                        status_label = QLabel("✓ Принят")
                        status_label.setStyleSheet("color: #27ae60; font-weight: bold;")
                    elif request['status'] == 'rejected':
                        status_label = QLabel("✗ Отклонен")
                        status_label.setStyleSheet("color: #e74c3c; font-weight: bold;")
                    else:
                        status_label = QLabel("?")
                else:
                    status_label = QLabel("✓ Отправлено")
                    status_label.setStyleSheet("color: #27ae60;")
                
                actions_layout.addWidget(status_label)
                self.notifications_table.setCellWidget(row, 3, actions_widget)
            else:
                empty_widget = QWidget()
                self.notifications_table.setCellWidget(row, 3, empty_widget)
        
        # Принудительно подгоняем высоту строк под содержимое
        self.notifications_table.resizeRowsToContents()
        
        if hasattr(self, 'notification_stats'):
            self.notification_stats.setText(f"Всего уведомлений: {len(notifications)}")

    def clean_informational_notifications(self):
        """Удалить информационные уведомления (зеленые и без цвета)"""
        try:
            user = self.user_manager.get_by_employee(self.employee_id)
            if not user:
                return
            
            user_id = user['id']
            
            # Получаем все уведомления пользователя
            notifications = self.notif_manager.execute_query("""
                SELECT id, type FROM notifications WHERE recipient_id = ?;
            """, (user_id,))
            
            informational_types = ['attendance_in', 'attendance_out', 'info', 'swap_request_sent']
            ids_to_delete = []
            
            for n in notifications:
                # Удаляем информационные уведомления (зеленые)
                if n['type'] in informational_types:
                    ids_to_delete.append(n['id'])
                # Также удаляем уведомления, которые не имеют специального цвета
                # (белые - которые не попали в цветовую классификацию)
                elif n['type'] not in ['lateness', 'early_departure', 'missing_exit', 
                                       'no_show', 'swap_request', 'swap_completed']:
                    ids_to_delete.append(n['id'])
            
            if not ids_to_delete:
                QMessageBox.information(self, "Информация", "Нет информационных уведомлений для удаления")
                return
            
            reply = QMessageBox.question(
                self,
                "Подтверждение",
                f"Удалить {len(ids_to_delete)} информационных уведомлений?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                # Удаляем уведомления
                for n_id in ids_to_delete:
                    self.notif_manager.execute_update("DELETE FROM notifications WHERE id = ?;", (n_id,))
                
                QMessageBox.information(self, "Успешно", f"Удалено {len(ids_to_delete)} уведомлений")
                self.load_notifications()
                
        except Exception as e:
            print(f"Ошибка при очистке информационных уведомлений: {e}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось очистить уведомления: {str(e)}")

    def delete_all_notifications(self):
        """Удалить все уведомления"""
        try:
            user = self.user_manager.get_by_employee(self.employee_id)
            if not user:
                return
            
            user_id = user['id']
            
            # Получаем количество уведомлений
            count = self.notif_manager.execute_query(
                "SELECT COUNT(*) as cnt FROM notifications WHERE recipient_id = ?;",
                (user_id,)
            )[0]['cnt']
            
            if count == 0:
                QMessageBox.information(self, "Информация", "Нет уведомлений для удаления")
                return
            
            reply = QMessageBox.question(
                self,
                "Подтверждение",
                f"Вы действительно хотите удалить ВСЕ уведомления ({count} шт.)?\nЭто действие нельзя отменить.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                # Удаляем все уведомления пользователя
                self.notif_manager.execute_update(
                    "DELETE FROM notifications WHERE recipient_id = ?;",
                    (user_id,)
                )
                
                QMessageBox.information(self, "Успешно", f"Все уведомления удалены")
                self.load_notifications()
                
        except Exception as e:
            print(f"Ошибка при удалении всех уведомлений: {e}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось удалить уведомления: {str(e)}")

    def manual_delete_notifications(self):
        """Ручное удаление выбранных уведомлений"""
        try:
            # Получаем выбранные строки
            selected_rows = set()
            for item in self.notifications_table.selectedItems():
                selected_rows.add(item.row())
            
            if not selected_rows:
                QMessageBox.warning(self, "Предупреждение", "Выберите уведомления для удаления")
                return
            
            # Собираем ID уведомлений из выбранных строк
            ids_to_delete = []
            for row in selected_rows:
                date_item = self.notifications_table.item(row, 0)
                if date_item and date_item.data(Qt.ItemDataRole.UserRole):
                    ids_to_delete.append(date_item.data(Qt.ItemDataRole.UserRole))
            
            if not ids_to_delete:
                QMessageBox.warning(self, "Ошибка", "Не удалось определить ID уведомлений")
                return
            
            reply = QMessageBox.question(
                self,
                "Подтверждение",
                f"Удалить {len(ids_to_delete)} выбранных уведомлений?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                # Удаляем выбранные уведомления
                for n_id in ids_to_delete:
                    self.notif_manager.execute_update("DELETE FROM notifications WHERE id = ?;", (n_id,))
                
                QMessageBox.information(self, "Успешно", f"Удалено {len(ids_to_delete)} уведомлений")
                self.load_notifications()
                
        except Exception as e:
            print(f"Ошибка при ручном удалении уведомлений: {e}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось удалить уведомления: {str(e)}")


    def reply_to_swap_request(self, notification):
        """Ответ на запрос об обмене (единая кнопка)"""
        try:
            print("=" * 60)
            print("ОТВЕТ НА ЗАПРОС ОБ ОБМЕНЕ")
            
            request_id = notification.get('reference_id')
            if not request_id:
                QMessageBox.warning(self, "Ошибка", "Не удалось определить запрос")
                return
            
            print(f"ID запроса: {request_id}")
            
            # Получаем информацию о запросе
            request = self.swap_manager.get_request_by_id(request_id)
            if not request:
                QMessageBox.warning(self, "Ошибка", "Запрос не найден")
                self.notif_manager.mark_request_notification_handled(request_id)
                self.load_notifications()
                return
            
            print(f"Статус запроса: {request['status']}")
            
            # Проверяем статус
            if request['status'] != 'pending':
                QMessageBox.information(
                    self,
                    "Информация",
                    f"Этот запрос уже обработан. Статус: {request['status']}"
                )
                self.notif_manager.mark_request_notification_handled(request_id)
                self.load_notifications()
                return
            
            # Открываем диалог ответа
            try:
                from ui.swap_dialog import SwapResponseDialog
                
                dialog = SwapResponseDialog(
                    self,
                    request,
                    self.user['id'],
                    self.user_manager,
                    self.notif_manager,
                    self.swap_manager,
                    self.settings_manager
                )
                
                result = dialog.exec()
                print(f"Результат диалога: {result}")
                
                if result == QDialog.DialogCode.Accepted:
                    self.notif_manager.mark_request_notification_handled(request_id)
                    self.load_notifications()
                    
            except ImportError as e:
                QMessageBox.critical(
                    self, 
                    "Ошибка", 
                    f"Не удалось загрузить диалог ответа: {str(e)}"
                )
                
        except Exception as e:
            print(f"❌ Ошибка при ответе на запрос: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(
                self, 
                "Ошибка", 
                f"Не удалось обработать запрос: {str(e)}"
            )

            
    def notify_managers_about_swap(self, request_id, request):
        """Уведомление руководителей о запросе на обмен"""
        try:
            approvers = self.settings_manager.get_swap_approvers()
            
            managers = []
            if 'manager' in approvers:
                dept_managers = self.user_manager.execute_query("""
                    SELECT u.* FROM users u
                    JOIN employees e ON u.employee_id = e.id
                    WHERE u.role = 'manager'
                """)
                managers.extend(dept_managers)
            
            if 'hr' in approvers:
                hr_users = self.user_manager.execute_query(
                    "SELECT * FROM users WHERE role = 'hr'"
                )
                managers.extend(hr_users)
            
            if 'admin' in approvers:
                admin_users = self.user_manager.execute_query(
                    "SELECT * FROM users WHERE role = 'admin'"
                )
                managers.extend(admin_users)
            
            message = (f"Требуется утверждение обмена сменами.\n"
                      f"Инициатор: {request['initiator_name']} ({request['initiator_dept']})\n"
                      f"Смена инициатора: {request['initiator_date']} {request['initiator_start']}-{request['initiator_end']}\n"
                      f"Целевой сотрудник: {request['target_name']} ({request['target_dept']})\n"
                      f"Смена целевого сотрудника: {request['target_date']} {request['target_start']}-{request['target_end']}")
            
            for manager in managers:
                self.notif_manager.add_notification_with_reference(
                    manager['id'],
                    'swap_approval_required',
                    message,
                    request_id
                )
                
        except Exception as e:
            print(f"Ошибка при уведомлении руководителей: {e}")
    
    def notify_managers_about_swap(self, request_id, request):
        """Уведомление руководителей о запросе на обмен"""
        try:
            # Получаем настройки - кто утверждает обмен
            approvers = self.settings_manager.get_swap_approvers()
            
            # Получаем всех пользователей с нужными ролями
            managers = []
            if 'manager' in approvers:
                # Руководители отделов
                dept_managers = self.user_manager.execute_query("""
                    SELECT u.* FROM users u
                    JOIN employees e ON u.employee_id = e.id
                    WHERE u.role = 'manager'
                """)
                managers.extend(dept_managers)
            
            if 'hr' in approvers:
                # HR-менеджеры
                hr_users = self.user_manager.execute_query(
                    "SELECT * FROM users WHERE role = 'hr'"
                )
                managers.extend(hr_users)
            
            if 'admin' in approvers:
                # Администраторы
                admin_users = self.user_manager.execute_query(
                    "SELECT * FROM users WHERE role = 'admin'"
                )
                managers.extend(admin_users)
            
            # Отправляем уведомление каждому
            message = (f"Требуется утверждение обмена сменами.\n"
                      f"Инициатор: {request['initiator_name']} ({request['initiator_dept']})\n"
                      f"Смена инициатора: {request['initiator_date']} {request['initiator_start']}-{request['initiator_end']}\n"
                      f"Целевой сотрудник: {request['target_name']} ({request['target_dept']})\n"
                      f"Смена целевого сотрудника: {request['target_date']} {request['target_start']}-{request['target_end']}")
            
            for manager in managers:
                self.notif_manager.add_notification_with_reference(
                    manager['id'],
                    'swap_approval_required',
                    message,
                    request_id
                )
                
        except Exception as e:
            print(f"Ошибка при уведомлении руководителей: {e}")
    
    def approve_swap_as_manager(self, notification):
        """Утверждение обмена руководителем"""
        try:
            request_id = notification.get('reference_id')
            if not request_id:
                QMessageBox.warning(self, "Ошибка", "Не удалось определить запрос")
                return
            
            from ui.swap_dialog import ManagerSwapDialog
            
            request = self.swap_manager.get_request_by_id(request_id)
            if not request:
                QMessageBox.warning(self, "Ошибка", "Запрос не найден")
                # Помечаем уведомление как прочитанное, так как запрос не существует
                self.notif_manager.mark_request_notification_handled(request_id)
                self.load_notifications()
                return
            
            # Проверяем, что запрос действительно требует утверждения
            if request['status'] != 'approved_by_target':
                status_text = {
                    'pending': 'ожидает ответа от сотрудника',
                    'approved_by_manager': 'уже утвержден',
                    'rejected_by_manager': 'уже отклонен',
                    'rejected_by_target': 'отклонен сотрудником'
                }.get(request['status'], 'обработан')
                
                QMessageBox.information(
                    self,
                    "Информация",
                    f"Этот запрос больше не требует утверждения. Статус: {status_text}"
                )
                # Помечаем уведомление как прочитанное
                self.notif_manager.mark_request_notification_handled(request_id)
                self.load_notifications()
                return
            
            dialog = ManagerSwapDialog(
                self,
                request,
                self.user['id'],
                self.user_manager,
                self.notif_manager,
                self.swap_manager
            )
            
            if dialog.exec() == QDialog.DialogCode.Accepted:
                # После успешного утверждения, помечаем ВСЕ уведомления для этого запроса как прочитанные
                self.notif_manager.mark_request_notification_handled(request_id)
                self.load_notifications()
                QMessageBox.information(
                    self,
                    "Успешно",
                    "Обмен сменами выполнен. Графики сотрудников обновлены."
                )
            else:
                # Если пользователь нажал Отмена в диалоге, ничего не делаем
                pass
                
        except Exception as e:
            print(f"Ошибка при утверждении обмена: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "Ошибка", f"Не удалось обработать запрос: {str(e)}")

    def get_notification_color(self, notification_type, message):
        """Определить цвет для уведомления"""
        # Красный - критичные нарушения (неявка, неотмеченный выход)
        if notification_type in ['missing_exit', 'no_show']:
            return QColor(255, 200, 200)  # Светло-красный
        
        # Желтый - опоздания, ранний уход
        if notification_type in ['lateness', 'early_departure']:
            return QColor(255, 255, 200)  # Светло-желтый
        
        # Синий/голубой - запросы на обмен
        if notification_type in ['swap_request', 'swap_completed']:
            return QColor(200, 220, 255)  # Светло-синий
        
        # Зеленый - штатные события (приход/уход вовремя, информация)
        if notification_type in ['attendance_in', 'attendance_out', 'info', 'swap_request_sent']:
            return QColor(200, 255, 200)  # Светло-зеленый
        
        # По умолчанию - белый
        return QColor(255, 255, 255)

        # Создаем виджет с кнопками для уведомлений об обмене
        if n['type'] == 'swap_request' and 'запрашивает обмен' in message.lower():
            actions_widget = QWidget()
            actions_layout = QHBoxLayout(actions_widget)
            actions_layout.setContentsMargins(2, 2, 2, 2)
                
            # Пытаемся найти ID запроса в сообщении (в реальном приложении нужно добавить поле)
            # Пока создадим заглушки
                
            approve_btn = QPushButton("✓")
            approve_btn.setFixedSize(30, 30)
            approve_btn.setStyleSheet("""
                QPushButton {
                    background-color: #27ae60;
                    color: white;
                    border: none;
                    border-radius: 15px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #2ecc71;
                    }
            """)
            approve_btn.setToolTip("Принять")
            # Здесь должна быть логика принятия запроса
            # approve_btn.clicked.connect(lambda: self.approve_swap_request(n))
            actions_layout.addWidget(approve_btn)
                
            reject_btn = QPushButton("✗")
            reject_btn.setFixedSize(30, 30)
            reject_btn.setStyleSheet("""
                QPushButton {
                    background-color: #e74c3c;
                    color: white;
                    border: none;
                    border-radius: 15px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #c0392b;
                }
            """)
            reject_btn.setToolTip("Отклонить")
            # Здесь должна быть логика отклонения запроса
            # reject_btn.clicked.connect(lambda: self.reject_swap_request(n))
            actions_layout.addWidget(reject_btn)
                
            self.notifications_table.setCellWidget(row, 3, actions_widget)
        elif n['type'] == 'swap_request_sent':
            # Уведомление для инициатора - без кнопок
            empty_widget = QWidget()
            self.notifications_table.setCellWidget(row, 3, empty_widget)
        else:
            empty_widget = QWidget()
            self.notifications_table.setCellWidget(row, 3, empty_widget)

        if hasattr(self, 'notification_stats'):
            self.notification_stats.setText(f"Всего уведомлений: {len(notifications)}")

    def filter_notifications(self, filter_text):
        """Фильтрация уведомлений"""
        self.load_notifications(filter_text)
    
    def update_button_states(self):
        if not self.employee_id:
            self.btn_check_in.setEnabled(False)
            self.btn_check_out.setEnabled(False)
            return
        
        last = self.attendance_manager.get_last_for_employee(self.employee_id)
        
        if not last:
            self.btn_check_in.setEnabled(True)
            self.btn_check_out.setEnabled(False)
            self.last_attendance_label.setText("Последняя отметка: —")
        elif last['type'] == 'out':
            self.btn_check_in.setEnabled(True)
            self.btn_check_out.setEnabled(False)
            last_time = datetime.fromisoformat(last['timestamp'])
            self.last_attendance_label.setText(
                f"Последняя отметка: уход в {last_time.strftime('%H:%M:%S')}"
            )
        else:
            self.btn_check_in.setEnabled(False)
            self.btn_check_out.setEnabled(True)
            last_time = datetime.fromisoformat(last['timestamp'])
            self.last_attendance_label.setText(
                f"Последняя отметка: приход в {last_time.strftime('%H:%M:%S')}"
            )
    
    def check_in_with_pin(self):
        """Отметить приход с проверкой пин-кода"""
        self.check_attendance_with_pin('in')
    
    def check_out_with_pin(self):
        """Отметить уход с проверкой пин-кода"""
        self.check_attendance_with_pin('out')
    
    def check_attendance_with_pin(self, expected_type):
        """Отметка с проверкой пин-кода"""
        if not self.employee_id:
            QMessageBox.warning(self, "Ошибка", "Сотрудник не найден")
            return
        
        # Запрашиваем пин-код
        dialog = PinInputDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        
        pin_code = dialog.get_pin()
        if not pin_code or len(pin_code) != 6 or not pin_code.isdigit():
            QMessageBox.warning(self, "Ошибка", "Пин-код должен состоять из 6 цифр")
            return
        
        # Проверяем пин-код
        user = self.user_manager.get_by_employee(self.employee_id)
        if not user or user.get('pin_code') != pin_code:
            QMessageBox.warning(self, "Ошибка", "Неверный пин-код")
            return
        
        # Выполняем отметку
        result = self.attendance_manager.process_attendance(self.employee_id, 'manual', pin_code)
        
        if not result.get('success', False):
            QMessageBox.warning(self, "Ошибка", result.get('error', 'Неизвестная ошибка'))
            return
        
        if result['type'] == expected_type:
            # Получаем настройки
            lateness_threshold = self.settings_manager.get_setting('lateness_threshold', 15)
            early_threshold = self.settings_manager.get_setting('early_departure_threshold', 15)
            
            if result['type'] == 'in':
                # Проверяем на опоздание
                today = date.today()
                schedules = self.schedule_manager.get_for_employee(self.employee_id, today, today)
                
                if schedules:
                    schedule = schedules[0]
                    planned_start = datetime.strptime(schedule['planned_start_time'], '%H:%M').time()
                    planned_datetime = datetime.combine(today, planned_start)
                    actual_datetime = datetime.fromisoformat(result['timestamp'])
                    
                    diff_minutes = int((actual_datetime - planned_datetime).total_seconds() / 60)
                    
                    if diff_minutes > lateness_threshold:
                        fine_name = self.settings_manager.get_setting('lateness_fine_name', 'Штраф за опоздание')
                        QMessageBox.warning(
                            self,
                            "Внимание",
                            f"Вы опоздали на работу на {diff_minutes} минут!\n"
                            f"Отмечено в {actual_datetime.strftime('%H:%M:%S')}"
                        )
                    else:
                        QMessageBox.information(
                            self, 
                            "Успешно", 
                            f"Приход отмечен в {actual_datetime.strftime('%H:%M:%S')}\n"
                            f"Опоздание не зафиксировано"
                        )
                else:
                    QMessageBox.information(
                        self, 
                        "Успешно", 
                        f"Приход отмечен в {datetime.fromisoformat(result['timestamp']).strftime('%H:%M:%S')}"
                    )
            
            else:  # out
                # Проверяем на ранний уход
                today = date.today()
                schedules = self.schedule_manager.get_for_employee(self.employee_id, today, today)
                
                if schedules:
                    schedule = schedules[0]
                    planned_end = datetime.strptime(schedule['planned_end_time'], '%H:%M').time()
                    planned_datetime = datetime.combine(today, planned_end)
                    actual_datetime = datetime.fromisoformat(result['timestamp'])
                    
                    diff_minutes = int((planned_datetime - actual_datetime).total_seconds() / 60)
                    
                    if diff_minutes > early_threshold:
                        fine_name = self.settings_manager.get_setting('early_departure_fine_name', 'Штраф за ранний уход')
                        QMessageBox.warning(
                            self,
                            "Внимание",
                            f"Вы уходите раньше времени на {diff_minutes} минут!\n"
                            f"Отмечено в {actual_datetime.strftime('%H:%M:%S')}"
                        )
                    else:
                        # Рассчитываем отработанные часы
                        if schedules[0].get('actual_start_time'):
                            start_time = datetime.fromisoformat(schedules[0]['actual_start_time'])
                            worked_hours = round((actual_datetime - start_time).total_seconds() / 3600, 1)
                            QMessageBox.information(
                                self, 
                                "Успешно", 
                                f"Уход отмечен в {actual_datetime.strftime('%H:%M:%S')}\n"
                                f"Отработано часов: {worked_hours}"
                            )
                        else:
                            QMessageBox.information(
                                self, 
                                "Успешно", 
                                f"Уход отмечен в {actual_datetime.strftime('%H:%M:%S')}"
                            )
                else:
                    QMessageBox.information(
                        self, 
                        "Успешно", 
                        f"Уход отмечен в {datetime.fromisoformat(result['timestamp']).strftime('%H:%M:%S')}"
                    )
        else:
            QMessageBox.warning(
                self, 
                "Ошибка", 
                f"Неверный тип отметки. Ожидалось: {expected_type}, получено: {result['type']}"
            )
        
        self.update_button_states()
    
    def logout(self):
        reply = QMessageBox.question(
            self, 
            "Подтверждение",
            "Вы действительно хотите выйти?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # Останавливаем планировщик
            if hasattr(self, 'check_scheduler'):
                self.check_scheduler.stop()
            
            # Закрываем соединения с БД
            self.emp_manager = None
            self.schedule_manager = None
            self.attendance_manager = None
            self.user_manager = None
            self.notif_manager = None
            self.violation_manager = None
            self.dept_manager = None
            self.pos_manager = None
            self.settings_manager = None
            self.swap_manager = None
            self.audit_manager = None
            
            # Создаем окно входа
            from ui.login_window import LoginWindow
            self.login_window = LoginWindow()
            self.login_window.show()
            
            # Закрываем текущее окно
            self.close()

    def get_current_rate(self, emp_id: int, on_date: date = None) -> Optional[float]:
        """Получить действующую ставку сотрудника на указанную дату"""
        if on_date is None:
            on_date = date.today()
        
        # Сначала ищем индивидуальную ставку
        query = """
            SELECT hourly_rate FROM employee_rates
            WHERE employee_id = ? 
            AND effective_from <= ?
            AND (effective_to IS NULL OR effective_to >= ?)
            ORDER BY effective_from DESC LIMIT 1;
        """
        result = self.execute_query(query, (emp_id, on_date.isoformat(), on_date.isoformat()))
        
        if result:
            return result[0]['hourly_rate']
        
        # Если нет индивидуальной, берём базовую из должности
        query = """
            SELECT p.base_hourly_rate
            FROM employees e
            JOIN positions p ON e.position_id = p.id
            WHERE e.id = ?;
        """
        result = self.execute_query(query, (emp_id,))
        return result[0]['base_hourly_rate'] if result else None
    
    def closeEvent(self, event):
        """Обработка закрытия окна"""
        try:
            # Останавливаем таймеры
            if hasattr(self, 'timer'):
                self.timer.stop()
            if hasattr(self, 'check_scheduler'):
                self.check_scheduler.stop()
            
            # Закрываем соединения с БД
            self.emp_manager = None
            self.schedule_manager = None
            self.attendance_manager = None
            self.user_manager = None
            self.notif_manager = None
            self.violation_manager = None
            self.dept_manager = None
            self.pos_manager = None
            self.settings_manager = None
            self.swap_manager = None
            self.audit_manager = None
            
            event.accept()
        except Exception as e:
            print(f"Ошибка при закрытии окна: {e}")
            event.accept()
    



def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    test_user = {
        'id': 2,
        'username': 'admin',
        'role': 'admin',
        'employee_id': 1,
        'fio': 'Администратор Системы'
    }
    
    window = MainWindow(test_user)
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()