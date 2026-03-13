# ui/employee_dialogs.py
from pathlib import Path
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
                             QLabel, QLineEdit, QComboBox, QDateEdit,
                             QTextEdit, QPushButton, QDialogButtonBox,
                             QMessageBox, QTabWidget, QTableWidget,
                             QTableWidgetItem, QHeaderView, QFrame, QWidget,
                             QCheckBox, QGroupBox, QSpinBox, QTimeEdit,
                             QDoubleSpinBox, QGridLayout, QMenu)
from PyQt6.QtCore import Qt, QDate, QTime
from PyQt6.QtGui import QColor, QIntValidator
from datetime import datetime, date, timedelta
import hashlib
from typing import Dict, Optional, List

# Импорт диалога редактирования смен
try:
    from ui.edit_shift_dialog import EditShiftDialog
except ImportError:
    print("Предупреждение: модуль edit_shift_dialog не найден")
    EditShiftDialog = None


class EmployeeDialog(QDialog):
    """Диалог для добавления/редактирования сотрудника"""
    
    def __init__(self, parent=None, employee=None, departments=None, positions=None, 
                 emp_manager=None, user_manager=None, all_employees=None):
        super().__init__(parent)
        self.employee = employee
        self.departments = departments or []
        self.positions = positions or []
        self.emp_manager = emp_manager
        self.user_manager = user_manager
        self.all_employees = all_employees or []
        self.is_edit = employee is not None
        
        # Добавляем settings_manager
        from database.db_manager import SettingsManager
        self.settings_manager = SettingsManager()
        
        self.setWindowTitle("Редактирование сотрудника" if self.is_edit else "Добавление сотрудника")
        self.setModal(True)
        self.setMinimumWidth(650)
        self.setMinimumHeight(800)
        self.init_ui()
        
        if employee:
            self.load_employee_data()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Создаем вкладки
        tabs = QTabWidget()
        
        # Вкладка с основной информацией
        self.info_tab = self.create_info_tab()
        tabs.addTab(self.info_tab, "Основная информация")
        
        # Вкладка с данными для авторизации
        self.auth_tab = self.create_auth_tab()
        tabs.addTab(self.auth_tab, "Данные для входа")
        
        # Вкладка с графиком работы
        self.schedule_tab = self.create_schedule_tab()
        tabs.addTab(self.schedule_tab, "График работы")
        
        layout.addWidget(tabs)
        
        # Кнопки
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
    
    def create_info_tab(self):
        """Вкладка с основной информацией"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        form_layout = QFormLayout()
        form_layout.setSpacing(15)
        
        # ФИО
        self.fio_edit = QLineEdit()
        self.fio_edit.setPlaceholderText("Иванов Иван Иванович")
        form_layout.addRow("ФИО:*", self.fio_edit)
        
        # Подразделение
        self.dept_combo = QComboBox()
        for dept in self.departments:
            self.dept_combo.addItem(dept['name'], dept['id'])
        form_layout.addRow("Подразделение:*", self.dept_combo)
        
        # Должность
        self.pos_combo = QComboBox()
        for pos in self.positions:
            self.pos_combo.addItem(pos['name'], pos['id'])
        form_layout.addRow("Должность:*", self.pos_combo)
        
        # Часовая ставка
        self.hourly_rate_edit = QDoubleSpinBox()
        self.hourly_rate_edit.setRange(0, 10000)
        self.hourly_rate_edit.setValue(500)
        self.hourly_rate_edit.setSuffix(" ₽/час")
        form_layout.addRow("Часовая ставка:*", self.hourly_rate_edit)
        
        # Руководитель
        self.manager_combo = QComboBox()
        self.manager_combo.addItem("Нет руководителя", None)
        for emp in self.all_employees:
            if not self.is_edit or emp.get('id') != self.employee.get('id'):
                self.manager_combo.addItem(
                    f"{emp['fio']} ({emp.get('department_name', '')})", 
                    emp['id']
                )
        form_layout.addRow("Руководитель:", self.manager_combo)
        
        # Телефон
        self.phone_edit = QLineEdit()
        self.phone_edit.setPlaceholderText("+7 (999) 123-45-67")
        form_layout.addRow("Телефон:", self.phone_edit)
        
        # Email
        self.email_edit = QLineEdit()
        self.email_edit.setPlaceholderText("ivanov@company.ru")
        form_layout.addRow("Email:", self.email_edit)
        
        # Дата рождения
        self.birth_date_edit = QDateEdit()
        self.birth_date_edit.setCalendarPopup(True)
        self.birth_date_edit.setDate(QDate.currentDate().addYears(-30))
        form_layout.addRow("Дата рождения:", self.birth_date_edit)
        
        # Адрес
        self.address_edit = QTextEdit()
        self.address_edit.setMaximumHeight(80)
        form_layout.addRow("Адрес:", self.address_edit)
        
        # Дата приема
        self.hire_date_edit = QDateEdit()
        self.hire_date_edit.setCalendarPopup(True)
        self.hire_date_edit.setDate(QDate.currentDate())
        form_layout.addRow("Дата приема:*", self.hire_date_edit)
        
        # Статус
        self.active_check = QCheckBox("Активный сотрудник")
        self.active_check.setChecked(True)
        form_layout.addRow("Статус:", self.active_check)
        
        layout.addLayout(form_layout)
        layout.addStretch()
        
        return tab
    
    def create_auth_tab(self):
        """Вкладка с данными для авторизации"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Группа для данных авторизации
        auth_group = QGroupBox("Данные для входа в систему")
        auth_layout = QFormLayout(auth_group)
        auth_layout.setSpacing(15)
        
        # Логин
        self.username_edit = QLineEdit()
        self.username_edit.setPlaceholderText("ivanov")
        auth_layout.addRow("Логин:*", self.username_edit)
        
        # Пароль (при редактировании можно оставить пустым, чтобы не менять)
        self.password_edit = QLineEdit()
        self.password_edit.setPlaceholderText("Минимум 6 символов")
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        auth_layout.addRow("Пароль:", self.password_edit)
        
        # Подтверждение пароля
        self.password_confirm_edit = QLineEdit()
        self.password_confirm_edit.setPlaceholderText("Повторите пароль")
        self.password_confirm_edit.setEchoMode(QLineEdit.EchoMode.Password)
        auth_layout.addRow("Подтверждение:", self.password_confirm_edit)
        
        # Пин-код (6 цифр)
        self.pin_code_edit = QLineEdit()
        self.pin_code_edit.setPlaceholderText("6 цифр")
        self.pin_code_edit.setMaxLength(6)
        # Убираем inputMask и устанавливаем валидатор
        self.pin_code_edit.setValidator(QIntValidator(0, 999999))
        self.pin_code_edit.setAlignment(Qt.AlignmentFlag.AlignLeft)
        auth_layout.addRow("Пин-код:*", self.pin_code_edit)
        
        # Подтверждение пин-кода
        self.pin_confirm_edit = QLineEdit()
        self.pin_confirm_edit.setPlaceholderText("Повторите пин-код")
        self.pin_confirm_edit.setMaxLength(6)
        self.pin_confirm_edit.setValidator(QIntValidator(0, 999999))
        self.pin_confirm_edit.setAlignment(Qt.AlignmentFlag.AlignLeft)
        auth_layout.addRow("Подтверждение:", self.pin_confirm_edit)
        
        # Роль
        self.role_combo = QComboBox()
        roles = [
            ("employee", "Сотрудник"),
            ("manager", "Руководитель"),
            ("hr", "HR-менеджер"),
            ("accountant", "Бухгалтер"),
            ("admin", "Администратор")
        ]
        for role_value, role_name in roles:
            self.role_combo.addItem(role_name, role_value)
        auth_layout.addRow("Роль:*", self.role_combo)
        
        layout.addWidget(auth_group)
        
        # Информация о пароле и пин-коде
        info_label = QLabel(
            "• При редактировании оставьте поля пароля пустыми, чтобы сохранить текущий пароль.\n"
            "• Пин-код обязателен и должен состоять из 6 цифр."
        )
        info_label.setStyleSheet("color: #6c757d; font-size: 12px; margin-top: 10px;")
        info_label.setWordWrap(True)
        layout.addWidget(info_label)
        
        layout.addStretch()
        
        return tab
    
    def create_schedule_tab(self):
        """Вкладка с графиком на текущий и следующий месяц"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Выбор месяца
        month_selection_layout = QHBoxLayout()
        month_selection_layout.addWidget(QLabel("Показать график на:"))
        
        self.month_combo = QComboBox()
        today = date.today()
        month_names = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
                       "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
        
        # Добавляем текущий месяц
        self.month_combo.addItem(f"{month_names[today.month-1]} {today.year}", 
                                  (today.year, today.month))
        
        # Добавляем следующий месяц
        if today.month == 12:
            next_month = 1
            next_year = today.year + 1
        else:
            next_month = today.month + 1
            next_year = today.year
        self.month_combo.addItem(f"{month_names[next_month-1]} {next_year}", 
                                  (next_year, next_month))
        
        self.month_combo.currentIndexChanged.connect(self.on_month_changed)
        month_selection_layout.addWidget(self.month_combo)
        month_selection_layout.addStretch()
        
        layout.addLayout(month_selection_layout)
        
        # Информация о выбранном месяце
        self.month_info_label = QLabel("")
        self.month_info_label.setStyleSheet("font-size: 14px; color: #3498db; margin-bottom: 5px;")
        layout.addWidget(self.month_info_label)
        
        # Таблица для ввода графика
        self.schedule_table = QTableWidget()
        self.schedule_table.setColumnCount(5)  # Добавляем колонку для чекбокса
        self.schedule_table.setHorizontalHeaderLabels(["Дата", "День", "Рабочий", "Начало", "Конец"])
        
        # Устанавливаем ширину колонок
        header = self.schedule_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)   # Дата
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)   # День недели
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)   # Рабочий день
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch) # Начало
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch) # Конец
        
        self.schedule_table.setColumnWidth(0, 100)  # Дата
        self.schedule_table.setColumnWidth(1, 60)   # День недели
        self.schedule_table.setColumnWidth(2, 70)   # Рабочий день
        
        layout.addWidget(self.schedule_table)
        
        # Кнопки управления
        btn_layout = QHBoxLayout()
        
        self.set_work_btn = QPushButton("Установить рабочие дни (Пн-Пт)")
        self.set_work_btn.clicked.connect(self.set_workdays)
        btn_layout.addWidget(self.set_work_btn)
        
        self.clear_all_btn = QPushButton("Очистить все")
        self.clear_all_btn.clicked.connect(self.clear_all_schedule)
        btn_layout.addWidget(self.clear_all_btn)
        
        layout.addLayout(btn_layout)
        
        # Загружаем текущий месяц
        self.current_schedule_year = today.year
        self.current_schedule_month = today.month
        self.load_month_schedule(self.current_schedule_year, self.current_schedule_month)
        
        return tab
    
    def on_month_changed(self, index):
        """Обработчик смены месяца"""
        year, month = self.month_combo.itemData(index)
        self.current_schedule_year = year
        self.current_schedule_month = month
        self.load_month_schedule(year, month)
    
    def load_month_schedule(self, year, month):
        """Загрузка дней указанного месяца в таблицу"""
        first_day = date(year, month, 1)
        
        if month == 12:
            last_day = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            last_day = date(year, month + 1, 1) - timedelta(days=1)
        
        days_in_month = last_day.day
        today = date.today()
        
        self.schedule_table.setRowCount(days_in_month)
        
        # Названия дней недели
        weekdays = ["ПН", "ВТ", "СР", "ЧТ", "ПТ", "СБ", "ВС"]
        
        # Если редактируем сотрудника, загружаем его существующий график
        existing_schedules = {}
        if self.is_edit and self.emp_manager:
            try:
                schedules = self.emp_manager.execute_query("""
                    SELECT * FROM planned_work_schedule 
                    WHERE employee_id = ? AND work_date BETWEEN ? AND ?;
                """, (self.employee['id'], first_day.isoformat(), last_day.isoformat()))
                
                for s in schedules:
                    existing_schedules[s['work_date']] = s
                    print(f"Загружена смена: {s['work_date']} - {s['planned_start_time']}-{s['planned_end_time']}")
            except Exception as e:
                print(f"Ошибка загрузки графика: {e}")
        
        for day in range(1, days_in_month + 1):
            current_date = date(year, month, day)
            date_str = current_date.strftime("%d.%m.%Y")
            iso_date = current_date.isoformat()
            weekday_num = current_date.weekday()  # 0-6 (ПН-ВС)
            weekday_str = weekdays[weekday_num]
            
            # Проверяем, является ли дата прошедшей
            is_past = current_date < today
            has_schedule = iso_date in existing_schedules
            
            # Дата
            date_item = QTableWidgetItem(date_str)
            if is_past:
                date_item.setForeground(QColor(150, 150, 150))  # Серый цвет для прошедших дат
            date_item.setFlags(date_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.schedule_table.setItem(day-1, 0, date_item)
            
            # День недели
            weekday_item = QTableWidgetItem(weekday_str)
            weekday_item.setFlags(weekday_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            weekday_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            # Выходные выделяем цветом
            if weekday_num >= 5:  # СБ, ВС
                weekday_item.setForeground(QColor(255, 0, 0))
                weekday_item.setBackground(QColor(255, 240, 240))
            else:
                weekday_item.setForeground(QColor(0, 128, 0))
            
            if is_past:
                weekday_item.setForeground(QColor(150, 150, 150))
                weekday_item.setBackground(QColor(240, 240, 240))
            
            self.schedule_table.setItem(day-1, 1, weekday_item)
            
            # Чекбокс "Рабочий день"
            check = QCheckBox()
            
            # ИЗМЕНЕНИЕ: По умолчанию все чекбоксы сняты
            # Галочка ставится ТОЛЬКО если есть существующий график
            if has_schedule:
                is_workday = True
                print(f"Дата {date_str}: есть в графике, устанавливаем чекбокс")
            else:
                is_workday = False  # По умолчанию все дни нерабочие
            
            check.setChecked(is_workday)
            
            # Для прошедших дат с существующим графиком показываем, но не даем редактировать
            if is_past:
                check.setEnabled(False)
                if has_schedule:
                    # Для прошедших смен с графиком делаем серый фон, но показываем, что смена была
                    check.setStyleSheet("QCheckBox { color: gray; background-color: #e0e0e0; }")
                    # Также выделим всю строку серым фоном
                    for col in range(5):
                        if col != 2:  # Для чекбокса особый подход
                            item = self.schedule_table.item(day-1, col)
                            if item:
                                item.setBackground(QColor(240, 240, 240))
                else:
                    check.setStyleSheet("QCheckBox { color: gray; }")
            else:
                # Для будущих дат с существующим графиком показываем обычным цветом
                if has_schedule:
                    check.setStyleSheet("QCheckBox { color: green; font-weight: bold; }")
            
            self.schedule_table.setCellWidget(day-1, 2, check)
            
            # Начало работы
            start_time = QTimeEdit()
            
            # Если есть существующий график, используем его время
            if has_schedule:
                try:
                    t = datetime.strptime(existing_schedules[iso_date]['planned_start_time'], '%H:%M').time()
                    start_time.setTime(QTime(t.hour, t.minute))
                    print(f"Устанавливаем время начала {date_str}: {t.hour}:{t.minute}")
                except Exception as e:
                    print(f"Ошибка установки времени начала: {e}")
                    # Если ошибка, используем базовое время
                    if hasattr(self, 'settings_manager') and self.settings_manager:
                        default_start = self.settings_manager.get_setting('default_work_start', '08:00')
                        start_parts = default_start.split(':')
                        start_time.setTime(QTime(int(start_parts[0]), int(start_parts[1])))
                    else:
                        start_time.setTime(QTime(8, 0))
            else:
                # Используем базовое время из настроек или по умолчанию
                if hasattr(self, 'settings_manager') and self.settings_manager:
                    default_start = self.settings_manager.get_setting('default_work_start', '08:00')
                    start_parts = default_start.split(':')
                    start_time.setTime(QTime(int(start_parts[0]), int(start_parts[1])))
                else:
                    start_time.setTime(QTime(8, 0))
            
            # Блокируем время для прошедших дат
            if is_past:
                start_time.setEnabled(False)
                if has_schedule:
                    start_time.setStyleSheet("QTimeEdit { background-color: #e0e0e0; }")
            
            self.schedule_table.setCellWidget(day-1, 3, start_time)
            
            # Конец работы
            end_time = QTimeEdit()
            
            # Если есть существующий график, используем его время
            if has_schedule:
                try:
                    t = datetime.strptime(existing_schedules[iso_date]['planned_end_time'], '%H:%M').time()
                    end_time.setTime(QTime(t.hour, t.minute))
                    print(f"Устанавливаем время окончания {date_str}: {t.hour}:{t.minute}")
                except Exception as e:
                    print(f"Ошибка установки времени окончания: {e}")
                    # Если ошибка, используем базовое время
                    if hasattr(self, 'settings_manager') and self.settings_manager:
                        default_end = self.settings_manager.get_setting('default_work_end', '20:00')
                        end_parts = default_end.split(':')
                        end_time.setTime(QTime(int(end_parts[0]), int(end_parts[1])))
                    else:
                        end_time.setTime(QTime(20, 0))
            else:
                # Используем базовое время из настроек или по умолчанию
                if hasattr(self, 'settings_manager') and self.settings_manager:
                    default_end = self.settings_manager.get_setting('default_work_end', '20:00')
                    end_parts = default_end.split(':')
                    end_time.setTime(QTime(int(end_parts[0]), int(end_parts[1])))
                else:
                    end_time.setTime(QTime(20, 0))
            
            # Блокируем время для прошедших дат
            if is_past:
                end_time.setEnabled(False)
                if has_schedule:
                    end_time.setStyleSheet("QTimeEdit { background-color: #e0e0e0; }")
            
            self.schedule_table.setCellWidget(day-1, 4, end_time)
            
            # Если есть существующий график и дата прошедшая, выделяем всю строку
            if is_past and has_schedule:
                for col in range(5):
                    if col == 2:  # Для чекбокса особый подход
                        continue
                    item = self.schedule_table.item(day-1, col)
                    if item:
                        item.setBackground(QColor(220, 220, 220))  # Чуть темнее серый
                        
    def set_workdays(self):
        """Установить рабочие дни (Пн-Пт) для текущего отображаемого месяца"""
        today = date.today()
        year = self.current_schedule_year
        month = self.current_schedule_month
        
        for row in range(self.schedule_table.rowCount()):
            current_date = date(year, month, row + 1)
            is_past = current_date < today
            
            # Пропускаем прошедшие даты
            if is_past:
                continue
            
            # Получаем день недели из второго столбца
            weekday_item = self.schedule_table.item(row, 1)
            if weekday_item:
                weekday = weekday_item.text()
                check = self.schedule_table.cellWidget(row, 2)
                
                if isinstance(check, QCheckBox):
                    # Рабочие дни: ПН-ПТ
                    if weekday in ["ПН", "ВТ", "СР", "ЧТ", "ПТ"]:
                        check.setChecked(True)

    def clear_all_schedule(self):
        """Снять все галочки с будущих дат"""
        today = date.today()
        year = self.current_schedule_year
        month = self.current_schedule_month
        
        for row in range(self.schedule_table.rowCount()):
            current_date = date(year, month, row + 1)
            is_past = current_date < today
            
            # Пропускаем прошедшие даты
            if is_past:
                continue
            
            check = self.schedule_table.cellWidget(row, 2)
            if isinstance(check, QCheckBox):
                check.setChecked(False)
            
            # Сбрасываем время на значения по умолчанию
            start_widget = self.schedule_table.cellWidget(row, 3)
            end_widget = self.schedule_table.cellWidget(row, 4)
            
            if isinstance(start_widget, QTimeEdit) and isinstance(end_widget, QTimeEdit):
                if hasattr(self, 'settings_manager') and self.settings_manager:
                    default_start = self.settings_manager.get_setting('default_work_start', '08:00')
                    start_parts = default_start.split(':')
                    start_widget.setTime(QTime(int(start_parts[0]), int(start_parts[1])))
                    
                    default_end = self.settings_manager.get_setting('default_work_end', '20:00')
                    end_parts = default_end.split(':')
                    end_widget.setTime(QTime(int(end_parts[0]), int(end_parts[1])))
                else:
                    start_widget.setTime(QTime(8, 0))
                    end_widget.setTime(QTime(20, 0))
                        
    def load_employee_data(self):
        """Загрузить данные сотрудника в форму"""
        self.fio_edit.setText(self.employee.get('fio', ''))
        self.phone_edit.setText(self.employee.get('phone', ''))
        self.email_edit.setText(self.employee.get('email', ''))
        self.address_edit.setText(self.employee.get('address', ''))
        self.active_check.setChecked(self.employee.get('is_active', 1))
        
        # Часовая ставка - используем current_hourly_rate если есть
        if self.emp_manager:
            try:
                # Сначала пробуем получить из employee_rates
                rate_result = self.emp_manager.execute_query("""
                    SELECT hourly_rate FROM employee_rates 
                    WHERE employee_id = ? 
                    ORDER BY effective_from DESC LIMIT 1;
                """, (self.employee['id'],))
                
                if rate_result:
                    self.hourly_rate_edit.setValue(rate_result[0]['hourly_rate'])
                    print(f"Загружена ставка из employee_rates: {rate_result[0]['hourly_rate']}")
                else:
                    # Если нет, используем базовую из должности
                    self.hourly_rate_edit.setValue(self.employee.get('base_hourly_rate', 500))
                    print(f"Загружена базовая ставка: {self.employee.get('base_hourly_rate')}")
            except Exception as e:
                print(f"Ошибка загрузки ставки: {e}")
                self.hourly_rate_edit.setValue(self.employee.get('base_hourly_rate', 500))
        
        # Устанавливаем подразделение
        dept_id = self.employee.get('department_id')
        for i in range(self.dept_combo.count()):
            if self.dept_combo.itemData(i) == dept_id:
                self.dept_combo.setCurrentIndex(i)
                break
        
        # Устанавливаем должность
        pos_id = self.employee.get('position_id')
        for i in range(self.pos_combo.count()):
            if self.pos_combo.itemData(i) == pos_id:
                self.pos_combo.setCurrentIndex(i)
                break
        
        # Устанавливаем руководителя
        manager_id = self.employee.get('manager_id')
        if manager_id:
            for i in range(self.manager_combo.count()):
                if self.manager_combo.itemData(i) == manager_id:
                    self.manager_combo.setCurrentIndex(i)
                    break
        
        # Устанавливаем даты
        if self.employee.get('birth_date'):
            try:
                bd = QDate.fromString(self.employee['birth_date'], "yyyy-MM-dd")
                self.birth_date_edit.setDate(bd)
            except:
                pass
        
        if self.employee.get('hire_date'):
            try:
                hd = QDate.fromString(self.employee['hire_date'], "yyyy-MM-dd")
                self.hire_date_edit.setDate(hd)
            except:
                pass
        
        # Загружаем данные пользователя, если есть
        if self.user_manager and self.employee.get('id'):
            try:
                user = self.user_manager.get_by_employee(self.employee['id'])
                if user:
                    self.username_edit.setText(user['username'])
                    # Устанавливаем роль
                    for i in range(self.role_combo.count()):
                        if self.role_combo.itemData(i) == user['role']:
                            self.role_combo.setCurrentIndex(i)
                            break
                    # Устанавливаем пин-код
                    if user.get('pin_code'):
                        self.pin_code_edit.setText(user['pin_code'])
                        self.pin_confirm_edit.setText(user['pin_code'])
            except Exception as e:
                print(f"Ошибка загрузки пользователя: {e}")
        
        # После загрузки всех данных, перезагружаем график для текущего месяца
        # чтобы убедиться, что чекбоксы установлены правильно
        if hasattr(self, 'current_schedule_year') and hasattr(self, 'current_schedule_month'):
            self.load_month_schedule(self.current_schedule_year, self.current_schedule_month)

    def validate_and_accept(self):
        """Проверка данных перед сохранением"""
        # Проверка обязательных полей
        if not self.fio_edit.text().strip():
            QMessageBox.warning(self, "Ошибка", "ФИО обязательно для заполнения")
            return
        
        if self.dept_combo.currentData() is None:
            QMessageBox.warning(self, "Ошибка", "Выберите подразделение")
            return
        
        if self.pos_combo.currentData() is None:
            QMessageBox.warning(self, "Ошибка", "Выберите должность")
            return
        
        # Проверка пин-кода (обязателен)
        pin = self.pin_code_edit.text().strip()
        pin_confirm = self.pin_confirm_edit.text().strip()
        
        if not pin:
            QMessageBox.warning(self, "Ошибка", "Пин-код обязателен для заполнения")
            return
        
        if len(pin) != 6 or not pin.isdigit():
            QMessageBox.warning(self, "Ошибка", "Пин-код должен состоять из 6 цифр")
            return
        
        if pin != pin_confirm:
            QMessageBox.warning(self, "Ошибка", "Пин-коды не совпадают")
            return
        
        # Проверка данных для авторизации
        username = self.username_edit.text().strip()
        password = self.password_edit.text()
        password_confirm = self.password_confirm_edit.text()
        
        if not self.is_edit and not username:
            QMessageBox.warning(self, "Ошибка", "Логин обязателен для нового сотрудника")
            return
        
        if username:
            # Проверка уникальности логина
            if self.user_manager:
                existing = self.user_manager.get_by_username(username)
                if existing and (not self.is_edit or existing['employee_id'] != self.employee.get('id')):
                    QMessageBox.warning(self, "Ошибка", "Пользователь с таким логином уже существует")
                    return
            
            # Проверка пароля
            if not self.is_edit and not password:
                QMessageBox.warning(self, "Ошибка", "Пароль обязателен для нового сотрудника")
                return
            
            if password and len(password) < 6:
                QMessageBox.warning(self, "Ошибка", "Пароль должен быть не менее 6 символов")
                return
            
            if password != password_confirm:
                QMessageBox.warning(self, "Ошибка", "Пароли не совпадают")
                return
        
        self.accept()
    
    def get_data(self):
        """Получить данные из формы"""
        data = {
            'fio': self.fio_edit.text().strip(),
            'department_id': self.dept_combo.currentData(),
            'position_id': self.pos_combo.currentData(),
            'hourly_rate': self.hourly_rate_edit.value(),
            'manager_id': self.manager_combo.currentData(),
            'phone': self.phone_edit.text().strip(),
            'email': self.email_edit.text().strip(),
            'birth_date': self.birth_date_edit.date().toString("yyyy-MM-dd"),
            'hire_date': self.hire_date_edit.date().toString("yyyy-MM-dd"),
            'address': self.address_edit.toPlainText().strip(),
            'is_active': 1 if self.active_check.isChecked() else 0,
            'username': self.username_edit.text().strip(),
            'role': self.role_combo.currentData(),
            'pin_code': self.pin_code_edit.text().strip(),
        }
        
        # Пароль (если указан)
        password = self.password_edit.text()
        if password:
            data['password'] = password
            data['password_hash'] = hashlib.sha256(password.encode()).hexdigest()
        
        # Собираем график для всех отображаемых месяцев
        schedule = []
        today = date.today()
        
        # Получаем информацию о выбранном месяце
        for idx in range(self.month_combo.count()):
            year, month = self.month_combo.itemData(idx)
            
            # Определяем количество дней в месяце
            if month == 12:
                last_day = date(year + 1, 1, 1) - timedelta(days=1)
            else:
                last_day = date(year, month + 1, 1) - timedelta(days=1)
            
            days_in_month = last_day.day
            
            # Для каждого дня добавляем смену, если отмечен чекбокс
            for day in range(1, days_in_month + 1):
                work_date = date(year, month, day)
                
                # Получаем данные из соответствующих ячеек
                if day <= self.schedule_table.rowCount():
                    check = self.schedule_table.cellWidget(day-1, 2)
                    start_widget = self.schedule_table.cellWidget(day-1, 3)
                    end_widget = self.schedule_table.cellWidget(day-1, 4)
                    
                    if (isinstance(check, QCheckBox) and 
                        isinstance(start_widget, QTimeEdit) and 
                        isinstance(end_widget, QTimeEdit)):
                        
                        # Добавляем смену в любом случае, если чекбокс отмечен
                        # (даже для прошедших дат - они уже есть в БД и должны сохраниться)
                        if check.isChecked():
                            schedule.append({
                                'work_date': work_date.isoformat(),
                                'planned_start': start_widget.time().toString("HH:mm"),
                                'planned_end': end_widget.time().toString("HH:mm")
                            })
                            print(f"Сохраняем смену: {work_date.isoformat()} - {start_widget.time().toString('HH:mm')}-{end_widget.time().toString('HH:mm')}")
        
        data['schedule'] = schedule
        print(f"Всего сохранено смен: {len(schedule)}")
        
        return data
    
class EmployeeDetailsDialog(QDialog):
    """Диалог с детальной информацией о сотруднике"""
    
    def __init__(self, parent=None, employee=None, emp_manager=None):
        super().__init__(parent)
        self.employee = employee
        self.emp_manager = emp_manager
        
        # ПРАВИЛЬНО получаем главное окно
        self.main_window = None
        temp = parent
        while temp is not None:
            if hasattr(temp, 'schedule_manager'):  # Ищем объект с менеджерами
                self.main_window = temp
                break
            temp = temp.parent() if hasattr(temp, 'parent') else None
        
        if self.main_window is None:
            print("❌ НЕ УДАЛОСЬ НАЙТИ ГЛАВНОЕ ОКНО!")
            # Пробуем найти через атрибуты
            if hasattr(parent, 'main_window'):
                self.main_window = parent.main_window
            elif hasattr(parent, 'parent') and hasattr(parent.parent(), 'main_window'):
                self.main_window = parent.parent().main_window
        
        # Получаем роль
        self.role = None
        if self.main_window and hasattr(self.main_window, 'role'):
            self.role = self.main_window.role
        elif hasattr(parent, 'role'):
            self.role = parent.role
            
        print(f"🔍 Главное окно найдено: {self.main_window is not None}")
        print(f"🔍 Роль в диалоге: {self.role}")
        if self.main_window:
            print(f"🔍 Есть schedule_manager: {hasattr(self.main_window, 'schedule_manager')}")
        
        self.setWindowTitle(f"Сотрудник: {employee.get('fio', '')}")
        self.setModal(True)
        self.setMinimumSize(900, 600)
        self.init_ui()
        self.load_data()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Вкладки
        tabs = QTabWidget()
        
        # Вкладка с основной информацией
        self.info_tab = self.create_info_tab()
        tabs.addTab(self.info_tab, "Основная информация")
        
        # Вкладка с графиком
        self.schedule_tab = self.create_schedule_tab()
        tabs.addTab(self.schedule_tab, "График работы")
        
        # Вкладка с нарушениями
        self.violations_tab = self.create_violations_tab()
        tabs.addTab(self.violations_tab, "Нарушения")
        
        layout.addWidget(tabs)
        
        # Кнопка закрытия
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.close)
        layout.addWidget(buttons)
    
    def create_info_tab(self):
        """Вкладка с основной информацией"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        info_frame = QFrame()
        info_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        info_layout = QFormLayout(info_frame)
        
        self.info_labels = {}
        fields = [
            ('ФИО:', 'fio'),
            ('Подразделение:', 'department_name'),
            ('Должность:', 'position_name'),
            ('Руководитель:', 'manager_name'),
            ('Телефон:', 'phone'),
            ('Email:', 'email'),
            ('Дата рождения:', 'birth_date'),
            ('Дата приема:', 'hire_date'),
            ('Адрес:', 'address'),
            ('Статус:', 'status')
        ]
        
        for label, field in fields:
            lbl = QLabel(label)
            lbl.setStyleSheet("font-weight: bold;")
            value_lbl = QLabel("-")
            value_lbl.setStyleSheet("color: #2c3e50;")
            value_lbl.setWordWrap(True)
            info_layout.addRow(lbl, value_lbl)
            self.info_labels[field] = value_lbl
        
        layout.addWidget(info_frame)
        layout.addStretch()
        
        return tab
    
    def create_schedule_tab(self):
        """Вкладка с графиком работы"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Фильтры по датам
        filter_layout = QHBoxLayout()
        
        filter_layout.addWidget(QLabel("Период:"))
        
        self.schedule_start = QDateEdit()
        self.schedule_start.setCalendarPopup(True)
        self.schedule_start.setDate(QDate.currentDate().addDays(-30))
        filter_layout.addWidget(self.schedule_start)
        
        filter_layout.addWidget(QLabel("по"))
        
        self.schedule_end = QDateEdit()
        self.schedule_end.setCalendarPopup(True)
        self.schedule_end.setDate(QDate.currentDate())
        filter_layout.addWidget(self.schedule_end)
        
        refresh_btn = QPushButton("Обновить")
        refresh_btn.clicked.connect(self.load_schedule_data)
        filter_layout.addWidget(refresh_btn)
        
        filter_layout.addStretch()
        layout.addLayout(filter_layout)
        
        # Таблица с графиком
        self.schedule_table = QTableWidget()
        self.schedule_table.setColumnCount(8)
        self.schedule_table.setHorizontalHeaderLabels([
            "Дата", "План приход", "План уход", "Факт приход", 
            "Факт уход", "Часов", "Статус", "Действия"
        ])
        
        header = self.schedule_table.horizontalHeader()
        for i in range(7):
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(7, QHeaderView.ResizeMode.Fixed)
        self.schedule_table.setColumnWidth(7, 100)
        
        self.schedule_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.schedule_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.schedule_table.customContextMenuRequested.connect(self.show_schedule_context_menu)
        
        layout.addWidget(self.schedule_table)
        
        return tab
    
    def create_violations_tab(self):
        """Вкладка с нарушениями"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        self.violations_table = QTableWidget()
        self.violations_table.setColumnCount(7)  # Добавляем колонку для действий
        self.violations_table.setHorizontalHeaderLabels([
            "Дата", "Тип", "Вычет", "Смена", "Комментарий", "Статус", "Действия"
        ])
        self.violations_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.violations_table)
        
        return tab
        
    def load_data(self):
        """Загрузить все данные"""
        if not self.employee:
            return
        
        # Получаем полные данные с руководителем
        emp_with_manager = self.emp_manager.execute_query("""
            SELECT e.*, 
                   d.name as department_name,
                   p.name as position_name,
                   m.fio as manager_name
            FROM employees e
            LEFT JOIN departments d ON e.department_id = d.id
            LEFT JOIN positions p ON e.position_id = p.id
            LEFT JOIN employees m ON e.manager_id = m.id
            WHERE e.id = ?;
        """, (self.employee['id'],))
        
        if emp_with_manager:
            self.employee = emp_with_manager[0]
        
        # Заполняем основную информацию
        for field, label in self.info_labels.items():
            if field == 'status':
                value = "Активен" if self.employee.get('is_active', 1) else "Уволен"
            elif field == 'manager_name':
                value = self.employee.get('manager_name', '-')
                if not value or value == 'None':
                    value = 'Нет руководителя'
            else:
                value = self.employee.get(field, '-')
                if value is None or value == '':
                    value = '-'
            label.setText(str(value))
        
        # Загружаем график
        self.load_schedule_data()
        
        # Загружаем нарушения
        self.load_violations_data()
    
    def load_schedule_data(self):
        """Загрузить данные графика"""
        if not self.emp_manager or not self.employee:
            return
        
        try:
            start = self.schedule_start.date().toPyDate()
            end = self.schedule_end.date().toPyDate()
            
            print(f"Загрузка данных за период {start} - {end}")
            
            # Принудительно получаем свежие данные из БД
            schedules = self.emp_manager.get_employee_schedule(self.employee['id'], start, end)
            
            # Очищаем таблицу перед загрузкой
            self.schedule_table.clearContents()
            self.schedule_table.setRowCount(len(schedules))
            
            # Получаем роль
            role = self.role
            print(f"📊 Загружено смен: {len(schedules)}")
            
            # Проверяем права на редактирование
            can_edit = (role in ['hr', 'admin'])
            
            for row, s in enumerate(schedules):
                # Сохраняем ID смены
                date_item = QTableWidgetItem(s['work_date'])
                date_item.setData(Qt.ItemDataRole.UserRole, s['id'])
                self.schedule_table.setItem(row, 0, date_item)
                
                self.schedule_table.setItem(row, 1, QTableWidgetItem(s['planned_start_time']))
                self.schedule_table.setItem(row, 2, QTableWidgetItem(s['planned_end_time']))
                
                actual_start = ""
                if s['actual_start_time']:
                    try:
                        actual_start = datetime.fromisoformat(s['actual_start_time']).strftime('%H:%M:%S')
                    except:
                        actual_start = str(s['actual_start_time'])
                self.schedule_table.setItem(row, 3, QTableWidgetItem(actual_start))
                
                actual_end = ""
                if s['actual_end_time']:
                    try:
                        actual_end = datetime.fromisoformat(s['actual_end_time']).strftime('%H:%M:%S')
                    except:
                        actual_end = str(s['actual_end_time'])
                self.schedule_table.setItem(row, 4, QTableWidgetItem(actual_end))
                
                hours = s.get('hours_worked', 0)
                self.schedule_table.setItem(row, 5, QTableWidgetItem(f"{hours:.1f}"))
                
                # Статус
                if s['actual_start_time'] and s['actual_end_time']:
                    status = "✅ Отработано"
                elif s['actual_start_time'] and not s['actual_end_time']:
                    status = "⏳ На работе"
                elif not s['actual_start_time']:
                    status = "⭕ Не начата"
                else:
                    status = "❓"
                self.schedule_table.setItem(row, 6, QTableWidgetItem(status))
                
                # Кнопка редактирования для HR и admin
                if can_edit:
                    actions_widget = QWidget()
                    actions_layout = QHBoxLayout(actions_widget)
                    actions_layout.setContentsMargins(2, 2, 2, 2)
                    actions_layout.setSpacing(2)
                    
                    edit_btn = QPushButton("✏️")
                    edit_btn.setFixedSize(30, 30)
                    edit_btn.setToolTip("Редактировать смену")
                    edit_btn.setStyleSheet("""
                        QPushButton {
                            background-color: #3498db;
                            color: white;
                            border: none;
                            border-radius: 4px;
                            font-size: 14px;
                        }
                        QPushButton:hover {
                            background-color: #2980b9;
                        }
                    """)
                    edit_btn.clicked.connect(lambda checked, sid=s['id']: self.edit_shift(sid))
                    actions_layout.addWidget(edit_btn)
                    
                    self.schedule_table.setCellWidget(row, 7, actions_widget)
            
            # Обновляем отображение таблицы
            self.schedule_table.viewport().update()
            
        except Exception as e:
            print(f"❌ Ошибка загрузки графика: {e}")
            import traceback
            traceback.print_exc()

    def load_violations_data(self):
        """Загрузить данные о нарушениях"""
        if not self.emp_manager or not self.employee:
            return
        
        try:
            violations = self.emp_manager.get_employee_violations(self.employee['id'])
            
            self.violations_table.setRowCount(len(violations))
            
            type_map = {
                'lateness': 'Опоздание',
                'early_departure': 'Ранний уход',
                'missing_exit': 'Неотмеченный выход',
                'no_show': 'Неявка'
            }
            
            status_map = {
                'pending': '⏳ Расследуется',
                'resolved': '✅ Подтверждено',
                'dismissed': '❌ Отменено (сбой)',
                'converted': '🔄 Преобразовано'
            }
            
            for row, v in enumerate(violations):
                self.violations_table.setItem(row, 0, QTableWidgetItem(v.get('date', '')))
                
                v_type = type_map.get(v.get('violation_type', ''), v.get('violation_type', ''))
                self.violations_table.setItem(row, 1, QTableWidgetItem(v_type))
                
                penalty = f"{v.get('penalty_amount', 0):.2f} ₽"
                self.violations_table.setItem(row, 2, QTableWidgetItem(penalty))
                
                shift_info = f"{v.get('work_date', '')} {v.get('planned_start_time', '')}"
                self.violations_table.setItem(row, 3, QTableWidgetItem(shift_info))
                
                self.violations_table.setItem(row, 4, QTableWidgetItem(v.get('comment', '')))
                
                status = status_map.get(v.get('investigation_status', 'resolved'), 'Неизвестно')
                status_item = QTableWidgetItem(status)
                
                if v.get('investigation_status') == 'pending':
                    status_item.setForeground(QColor(255, 165, 0))  # Оранжевый
                elif v.get('investigation_status') == 'dismissed':
                    status_item.setForeground(QColor(0, 128, 0))    # Зеленый
                elif v.get('investigation_status') == 'converted':
                    status_item.setForeground(QColor(128, 0, 128))  # Фиолетовый
                
                self.violations_table.setItem(row, 5, status_item)
                
                # Кнопка расследования для pending нарушений
                if v.get('investigation_status') == 'pending' and self.role in ['hr', 'admin']:
                    investigate_btn = QPushButton("🔍 Расследовать")
                    investigate_btn.setStyleSheet("""
                        QPushButton {
                            background-color: #f39c12;
                            color: white;
                            border: none;
                            border-radius: 4px;
                            padding: 5px;
                            font-size: 11px;
                        }
                        QPushButton:hover {
                            background-color: #e67e22;
                        }
                    """)
                    investigate_btn.clicked.connect(lambda checked, vid=v['id']: self.investigate_violation(vid))
                    self.violations_table.setCellWidget(row, 6, investigate_btn)
                else:
                    self.violations_table.setCellWidget(row, 6, QWidget())
                
        except Exception as e:
            print(f"Ошибка загрузки нарушений: {e}")

    def investigate_violation(self, violation_id):
        """Открыть диалог расследования нарушения"""
        try:
            # Получаем полные данные о нарушении
            violation = self.emp_manager.execute_query("""
                SELECT v.*, e.fio, s.work_date, s.planned_start_time, s.planned_end_time
                FROM violations v
                JOIN employees e ON v.employee_id = e.id
                LEFT JOIN planned_work_schedule s ON v.schedule_id = s.id
                WHERE v.id = ?;
            """, (violation_id,))
            
            if not violation:
                QMessageBox.critical(self, "Ошибка", "Нарушение не найдено")
                return
            
            from ui.investigation_dialog import InvestigationDialog
            
            dialog = InvestigationDialog(
                parent=self,
                violation=violation[0],
                user_manager=self.main_window.user_manager,
                violation_manager=self.main_window.violation_manager,
                current_user=self.main_window.user
            )
            
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.load_violations_data()
                
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть расследование: {str(e)}")

    def show_schedule_context_menu(self, position):
        """Показать контекстное меню для графика"""
        role = None
        if hasattr(self.main_window, 'role'):
            role = self.main_window.role
        
        if role not in ['hr', 'admin']:
            return
        
        current_row = self.schedule_table.currentRow()
        if current_row < 0:
            return
        
        schedule_id = self.schedule_table.item(current_row, 0).data(Qt.ItemDataRole.UserRole)
        if not schedule_id:
            return
        
        menu = QMenu()
        edit_action = menu.addAction("✏️ Редактировать смену")
        edit_action.triggered.connect(lambda: self.edit_shift(schedule_id))
        menu.exec(self.schedule_table.viewport().mapToGlobal(position))
    
    def edit_shift(self, schedule_id):
        """Редактирование конкретной смены"""
        try:
            print(f"=== РЕДАКТИРОВАНИЕ СМЕНЫ {schedule_id} ===")
            print(f"Роль пользователя: {self.role}")
            
            # Проверяем, что нашли главное окно
            if self.main_window is None:
                QMessageBox.critical(self, "Ошибка", 
                                    "Не удалось найти главное окно приложения")
                return
            
            # Проверяем права
            if self.role not in ['hr', 'admin']:
                QMessageBox.warning(self, "Доступ запрещен", 
                                   f"Только HR и администратор могут редактировать смены.\n"
                                   f"Ваша роль: {self.role}")
                return
            
            # Проверяем наличие всех менеджеров
            required_attrs = ['schedule_manager', 'violation_manager', 'user_manager', 
                             'notif_manager', 'audit_manager']
            missing = [attr for attr in required_attrs if not hasattr(self.main_window, attr)]
            
            if missing:
                msg = f"В главном окне отсутствуют менеджеры: {', '.join(missing)}"
                print(f"❌ {msg}")
                QMessageBox.critical(self, "Ошибка", msg)
                return
            
            # Проверяем наличие диалога
            try:
                from ui.edit_shift_dialog import EditShiftDialog
                print("✅ Модуль EditShiftDialog найден")
            except ImportError as e:
                QMessageBox.critical(self, "Ошибка", 
                                    f"Модуль редактирования смен не найден: {e}\n"
                                    "Убедитесь, что файл edit_shift_dialog.py существует в папке ui/")
                return
            
            # Получаем полные данные о смене и сотруднике
            schedule_query = """
                SELECT s.*, 
                       e.id as employee_id,
                       e.fio, 
                       e.department_id, 
                       d.name as department_name,
                       p.name as position_name,
                       p.base_hourly_rate
                FROM planned_work_schedule s
                JOIN employees e ON s.employee_id = e.id
                LEFT JOIN departments d ON e.department_id = d.id
                LEFT JOIN positions p ON e.position_id = p.id
                WHERE s.id = ?;
            """
            shift_data = self.emp_manager.execute_query(schedule_query, (schedule_id,))
            
            if not shift_data:
                QMessageBox.critical(self, "Ошибка", "Смена не найдена")
                return
            
            shift_data = shift_data[0]
            print(f"✅ Данные смены загружены:")
            print(f"   Смена ID: {shift_data['id']}")
            print(f"   Сотрудник ID: {shift_data['employee_id']}")
            print(f"   Сотрудник: {shift_data['fio']}")
            print(f"   Дата: {shift_data['work_date']}")
            print(f"   Текущие фактические данные: начало={shift_data.get('actual_start_time')}, конец={shift_data.get('actual_end_time')}")
            
            # Получаем данные сотрудника отдельно
            employee_data = {
                'id': shift_data['employee_id'],
                'fio': shift_data['fio'],
                'department_id': shift_data['department_id'],
                'department_name': shift_data['department_name'],
                'position_name': shift_data['position_name'],
                'base_hourly_rate': shift_data['base_hourly_rate']
            }
            
            # Создаем диалог с правильными данными
            dialog = EditShiftDialog(
                parent=self,
                shift_data=shift_data,
                employee=employee_data,  # Передаем данные сотрудника, а не смену
                emp_manager=self.emp_manager,
                schedule_manager=self.main_window.schedule_manager,
                violation_manager=self.main_window.violation_manager,
                user_manager=self.main_window.user_manager,
                notif_manager=self.main_window.notif_manager,
                audit_manager=self.main_window.audit_manager,
                current_user=self.main_window.user
            )
            
            result = dialog.exec()
            print(f"Результат диалога: {result}")
            
            if result == QDialog.DialogCode.Accepted:
                print("✅ Диалог завершен с Accept, обновляем данные")
                
                # Небольшая задержка перед обновлением
                import time
                time.sleep(0.5)
                
                # Принудительно очищаем кэш и обновляем данные
                self.load_schedule_data()
                self.load_violations_data()
                
                QMessageBox.information(self, "Успешно", "Изменения сохранены")
            else:
                print("Диалог завершен с Reject")
                
        except Exception as e:
            print(f"❌ ОШИБКА в edit_shift: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть редактор: {str(e)}")