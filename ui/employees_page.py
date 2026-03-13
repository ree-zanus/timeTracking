# ui/employees_page.py
from pathlib import Path
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTableWidget, QTableWidgetItem,
                             QHeaderView, QComboBox, QLineEdit, QFrame,
                             QMessageBox, QMenu, QDialog, QApplication)  # Добавьте QApplication сюда
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QColor, QAction
from datetime import datetime, date, timedelta
from typing import Dict, Optional, List

from ui.employee_dialogs import EmployeeDialog, EmployeeDetailsDialog


class EmployeesPage(QWidget):
    """Страница управления сотрудниками"""
    
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.emp_manager = main_window.emp_manager
        self.dept_manager = main_window.dept_manager
        self.pos_manager = main_window.pos_manager
        self.role = main_window.role
        
        self.init_ui()
        # Загружаем данные после инициализации UI
        self.load_data()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # Заголовок
        title = QLabel("Управление сотрудниками")
        title.setStyleSheet("""
            font-size: 28px;
            font-weight: bold;
            color: #2c3e50;
            margin-bottom: 20px;
        """)
        layout.addWidget(title)
        
        # Панель инструментов
        toolbar = QFrame()
        toolbar.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        toolbar_layout = QHBoxLayout(toolbar)
        
        # Поиск
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по ФИО, должности, подразделению...")
        self.search_input.setMinimumHeight(35)
        self.search_input.setStyleSheet("""
            QLineEdit {
                border: 2px solid #dee2e6;
                border-radius: 6px;
                padding: 8px 15px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border-color: #3498db;
            }
        """)
        self.search_input.textChanged.connect(self.filter_employees)
        toolbar_layout.addWidget(self.search_input, 2)
        
        # Фильтр по отделу
        self.dept_filter = QComboBox()
        self.dept_filter.addItem("Все отделы", None)
        self.dept_filter.setStyleSheet("""
            QComboBox {
                border: 2px solid #dee2e6;
                border-radius: 6px;
                padding: 8px 15px;
                font-size: 14px;
                min-width: 150px;
            }
        """)
        self.dept_filter.currentIndexChanged.connect(self.filter_employees)
        toolbar_layout.addWidget(QLabel("Отдел:"))
        toolbar_layout.addWidget(self.dept_filter)
        
        # Фильтр по статусу
        self.status_filter = QComboBox()
        self.status_filter.addItems(["Все сотрудники", "Только активные", "Уволенные"])
        self.status_filter.setStyleSheet("""
            QComboBox {
                border: 2px solid #dee2e6;
                border-radius: 6px;
                padding: 8px 15px;
                font-size: 14px;
                min-width: 150px;
            }
        """)
        self.status_filter.currentIndexChanged.connect(self.filter_employees)
        toolbar_layout.addWidget(QLabel("Статус:"))
        toolbar_layout.addWidget(self.status_filter)
        
        # КНОПКА ОБНОВЛЕНИЯ - добавляем здесь
        refresh_btn = QPushButton("🔄 Обновить")
        refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
                margin-left: 10px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        refresh_btn.clicked.connect(self.refresh_data)
        toolbar_layout.addWidget(refresh_btn)
        
        toolbar_layout.addStretch()
        
        # Кнопки действий (только для HR и администратора)
        if self.role in ['hr', 'admin']:
            self.add_btn = QPushButton("Добавить сотрудника")
            self.add_btn.setStyleSheet("""
                QPushButton {
                    background-color: #27ae60;
                    color: white;
                    border: none;
                    border-radius: 6px;
                    padding: 10px 20px;
                    font-size: 14px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #2ecc71;
                }
            """)
            self.add_btn.clicked.connect(self.add_employee)
            toolbar_layout.addWidget(self.add_btn)
        
        layout.addWidget(toolbar)

        # Таблица сотрудников
        self.employees_table = QTableWidget()
        self.employees_table.setColumnCount(10)
        self.employees_table.setHorizontalHeaderLabels([
            "ID", "ФИО", "Подразделение", "Должность", "Телефон",
            "Смен", "Часов", "Нарушения", "Вычеты", "Статус"  # Штрафы -> Вычеты
        ])
        self.employees_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.employees_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.employees_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.employees_table.setStyleSheet("""
            QTableWidget {
                background-color: white;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 5px;
                font-size: 13px;
            }
            QHeaderView::section {
                background-color: #f8f9fa;
                padding: 10px;
                font-weight: bold;
                border: 1px solid #dee2e6;
            }
            QTableWidget::item {
                padding: 5px;
            }
        """)
        
        # Добавляем контекстное меню
        self.employees_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.employees_table.customContextMenuRequested.connect(self.show_context_menu)
        
        self.employees_table.itemDoubleClicked.connect(self.show_employee_details)
        
        layout.addWidget(self.employees_table)
        
        # Статистика
        stats_frame = QFrame()
        stats_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        stats_layout = QHBoxLayout(stats_frame)
        
        self.total_employees_label = QLabel("Всего сотрудников: 0")
        self.total_employees_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #2c3e50;")
        stats_layout.addWidget(self.total_employees_label)
        
        self.active_employees_label = QLabel("Активных: 0")
        self.active_employees_label.setStyleSheet("font-size: 14px; color: #27ae60;")
        stats_layout.addWidget(self.active_employees_label)
        
        self.total_violations_label = QLabel("Нарушений: 0")
        self.total_violations_label.setStyleSheet("font-size: 14px; color: #e74c3c;")
        stats_layout.addWidget(self.total_violations_label)
        
        self.total_fines_label = QLabel("Штрафов: 0 руб")
        self.total_fines_label.setStyleSheet("font-size: 14px; color: #f39c12;")
        stats_layout.addWidget(self.total_fines_label)
        
        stats_layout.addStretch()
        
        layout.addWidget(stats_frame)
    
    def load_data(self):
        """Загрузка данных (вызывается из __init__)"""
        try:
            print("📊 Первичная загрузка данных сотрудников...")
            # Загружаем отделы для фильтра
            departments = self.dept_manager.get_all()
            self.dept_filter.clear()
            self.dept_filter.addItem("Все отделы", None)
            for dept in departments:
                self.dept_filter.addItem(dept['name'], dept['id'])
            
            # Загружаем сотрудников
            self.load_employees()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить данные: {str(e)}")

    def load_employees(self):
        """Загрузка списка сотрудников"""
        try:
            print("Загрузка сотрудников...")
            employees = self.emp_manager.get_all_with_details()
            print(f"Получено сотрудников: {len(employees)}")
            
            # Отладочный вывод для проверки данных
            for emp in employees:
                print(f"  ID: {emp['id']}, ФИО: {emp['fio']}, Ставка: {emp.get('current_hourly_rate', 'N/A')}")
            
            # Применяем фильтры
            filtered = self.apply_filters(employees)
            print(f"После фильтрации: {len(filtered)}")
            
            self.employees_table.setRowCount(len(filtered))
            self.employees_table.setColumnCount(10)
            
            total_deductions_sum = 0
            
            for row, emp in enumerate(filtered):
                # ID
                id_item = QTableWidgetItem(str(emp['id']))
                self.employees_table.setItem(row, 0, id_item)
                
                # ФИО
                self.employees_table.setItem(row, 1, QTableWidgetItem(emp.get('fio', '')))
                
                # Подразделение
                self.employees_table.setItem(row, 2, QTableWidgetItem(emp.get('department_name', '-')))
                
                # Должность
                self.employees_table.setItem(row, 3, QTableWidgetItem(emp.get('position_name', '-')))
                
                # Телефон
                self.employees_table.setItem(row, 4, QTableWidgetItem(emp.get('phone', '-')))
                
                # Смены
                shifts = str(emp.get('shifts_count', 0))
                self.employees_table.setItem(row, 5, QTableWidgetItem(shifts))
                
                # Часы
                hours = f"{emp.get('total_hours', 0):.1f}"
                self.employees_table.setItem(row, 6, QTableWidgetItem(hours))
                
                # Нарушения
                violations = emp.get('violations_count', 0)
                if violations is None:
                    violations = 0
                self.employees_table.setItem(row, 7, QTableWidgetItem(str(violations)))
                
                # Вычеты
                deductions = emp.get('total_fines', 0)
                if deductions is None:
                    deductions = 0
                total_deductions_sum += deductions
                deductions_item = QTableWidgetItem(f"{deductions:.2f} руб")
                if deductions > 0:
                    deductions_item.setForeground(QColor(255, 0, 0))
                self.employees_table.setItem(row, 8, deductions_item)
                
                # Статус
                status = "Активен" if emp.get('is_active', 1) else "Уволен"
                status_item = QTableWidgetItem(status)
                if emp.get('is_active', 1):
                    status_item.setForeground(QColor(0, 128, 0))
                else:
                    status_item.setForeground(QColor(255, 0, 0))
                self.employees_table.setItem(row, 9, status_item)
            
            # Обновляем статистику
            self.update_stats(employees, total_deductions_sum)
            
        except Exception as e:
            print(f"Ошибка загрузки сотрудников: {e}")
            import traceback
            traceback.print_exc()
            
    def update_stats(self, employees, total_deductions):
        """Обновить статистику"""
        try:
            total = len(employees)
            active = sum(1 for e in employees if e.get('is_active', 1))
            violations = 0
            for e in employees:
                v_count = e.get('violations_count')
                if v_count is not None:
                    violations += v_count
            
            self.total_employees_label.setText(f"Всего сотрудников: {total}")
            self.active_employees_label.setText(f"Активных: {active}")
            self.total_violations_label.setText(f"Нарушений: {violations}")
            self.total_fines_label.setText(f"Вычетов: {total_deductions:.2f} руб")  # Штрафов -> Вычетов
        except Exception as e:
            print(f"Ошибка обновления статистики: {e}")

    def apply_filters(self, employees):
        """Применить фильтры к списку сотрудников"""
        filtered = employees.copy()
        
        try:
            # Поиск по тексту
            search_text = self.search_input.text().lower()
            if search_text:
                filtered = [e for e in filtered if 
                           search_text in e['fio'].lower() or
                           search_text in e.get('department_name', '').lower() or
                           search_text in e.get('position_name', '').lower()]
            
            # Фильтр по отделу
            dept_id = self.dept_filter.currentData()
            if dept_id:
                filtered = [e for e in filtered if e['department_id'] == dept_id]
            
            # Фильтр по статусу
            status_idx = self.status_filter.currentIndex()
            if status_idx == 1:  # Только активные
                filtered = [e for e in filtered if e.get('is_active', 1)]
            elif status_idx == 2:  # Уволенные
                filtered = [e for e in filtered if not e.get('is_active', 1)]
        except Exception as e:
            print(f"Ошибка фильтрации: {e}")
        
        return filtered
    
    def filter_employees(self):
        """Фильтрация сотрудников"""
        self.load_employees()
    
    def update_stats(self, employees, total_fines):
        """Обновить статистику"""
        try:
            total = len(employees)
            active = sum(1 for e in employees if e.get('is_active', 1))
            violations = 0
            for e in employees:
                v_count = e.get('violations_count')
                if v_count is not None:
                    violations += v_count
            
            self.total_employees_label.setText(f"Всего сотрудников: {total}")
            self.active_employees_label.setText(f"Активных: {active}")
            self.total_violations_label.setText(f"Нарушений: {violations}")
            self.total_fines_label.setText(f"Штрафов: {total_fines:.2f} руб")
        except Exception as e:
            print(f"Ошибка обновления статистики: {e}")
    
    def show_context_menu(self, position):
        """Показать контекстное меню"""
        current_row = self.employees_table.currentRow()
        if current_row < 0:
            return
        
        # Получаем ID сотрудника с проверкой на None
        id_item = self.employees_table.item(current_row, 0)
        if not id_item or not id_item.text():
            return
            
        emp_id = int(id_item.text())
        
        # Получаем статус сотрудника с проверкой
        status_item = self.employees_table.item(current_row, 9)
        emp_status = status_item.text() if status_item else "Активен"
        
        menu = QMenu()
        
        # Действия для всех
        view_action = menu.addAction("Просмотреть детали")
        view_action.triggered.connect(self.show_selected_details)
        
        if self.role in ['hr', 'admin']:
            menu.addSeparator()
            edit_action = menu.addAction("Редактировать")
            edit_action.triggered.connect(self.edit_selected_employee)
            
            # Смена статуса (увольнение/восстановление)
            if emp_status == "Активен":
                dismiss_action = menu.addAction("Уволить")
                dismiss_action.triggered.connect(self.dismiss_selected_employee)
            else:
                restore_action = menu.addAction("Восстановить")
                restore_action.triggered.connect(self.restore_selected_employee)
            
            if self.role == 'admin':
                menu.addSeparator()
                delete_action = menu.addAction("Удалить")
                delete_action.triggered.connect(self.delete_selected_employee)
        
        menu.exec(self.employees_table.viewport().mapToGlobal(position))
    
    def show_selected_details(self):
        """Показать детали выбранного сотрудника"""
        try:
            current_row = self.employees_table.currentRow()
            if current_row >= 0:
                id_item = self.employees_table.item(current_row, 0)
                if not id_item or not id_item.text():
                    return
                    
                emp_id = int(id_item.text())
                employee = self.emp_manager.get_employee_details(emp_id)
                if employee:
                    dialog = EmployeeDetailsDialog(self, employee, self.emp_manager)
                    dialog.exec()
        except Exception as e:
            print(f"Ошибка при показе деталей: {e}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить детали: {str(e)}")

    def show_employee_details(self, item):
        """Показать детали при двойном клике"""
        try:
            current_row = self.employees_table.currentRow()
            if current_row >= 0:
                emp_id = int(self.employees_table.item(current_row, 0).text())
                employee = self.emp_manager.get_employee_details(emp_id)
                if employee:
                    from ui.employee_dialogs import EmployeeDetailsDialog
                    # Передаем self (EmployeesPage) как parent
                    dialog = EmployeeDetailsDialog(self, employee, self.emp_manager)
                    dialog.exec()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить детали: {str(e)}")

    def add_employee(self):
        """Добавить нового сотрудника"""
        try:
            departments = self.dept_manager.get_all()
            positions = self.pos_manager.get_all()
            all_employees = self.emp_manager.get_all(only_active=True)
            
            # Создаем диалог
            dialog = EmployeeDialog(
                self, 
                None, 
                departments, 
                positions, 
                self.emp_manager,
                self.main_window.user_manager,
                all_employees
            )
            
            # Показываем диалог
            if dialog.exec() == QDialog.DialogCode.Accepted:
                data = dialog.get_data()
                try:
                    # Добавляем сотрудника
                    emp_id = self.emp_manager.add_employee_full(data)
                    
                    # Добавляем график, если есть
                    if hasattr(self.main_window, 'schedule_manager'):
                        schedule_manager = self.main_window.schedule_manager
                        for s in data.get('schedule', []):
                            try:
                                schedule_manager.add_schedule(
                                    emp_id=emp_id,
                                    work_date=date.fromisoformat(s['work_date']),
                                    planned_start=datetime.strptime(s['planned_start'], '%H:%M').time(),
                                    planned_end=datetime.strptime(s['planned_end'], '%H:%M').time()
                                )
                            except Exception as e:
                                print(f"Ошибка добавления смены: {e}")
                    
                    # Создаем пользователя, если указан логин
                    if data.get('username') and self.main_window.user_manager:
                        if not data.get('password_hash'):
                            # Если пароль не указан, генерируем случайный
                            import hashlib
                            import random
                            import string
                            random_password = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
                            data['password_hash'] = hashlib.sha256(random_password.encode()).hexdigest()
                            QMessageBox.information(self, "Пароль", f"Сгенерирован пароль: {random_password}")
                        
                        # Создаем пользователя с пин-кодом
                        pin_code = data.get('pin_code')
                        self.main_window.user_manager.create_user(
                            username=data['username'],
                            password_hash=data['password_hash'],
                            role=data['role'],
                            employee_id=emp_id,
                            pin_code=pin_code
                        )
                        
                        # Журналируем действие
                        if hasattr(self.main_window, 'audit_manager'):
                            user = self.main_window.user_manager.get_by_username(self.main_window.user['username'])
                            if user:
                                self.main_window.audit_manager.log_action(
                                    user_id=user['id'],
                                    action='CREATE_EMPLOYEE',
                                    entity_type='employee',
                                    entity_id=emp_id,
                                    new_values={'fio': data['fio'], 'role': data['role']}
                                )
                    
                    QMessageBox.information(self, "Успешно", f"Сотрудник добавлен с ID {emp_id}")
                    self.load_employees()
                    
                except Exception as e:
                    QMessageBox.critical(self, "Ошибка", f"Не удалось добавить сотрудника: {str(e)}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть диалог: {str(e)}")
            import traceback
            traceback.print_exc()
    
    def edit_selected_employee(self):
        """Редактировать выбранного сотрудника"""
        try:
            current_row = self.employees_table.currentRow()
            if current_row < 0:
                return
            
            emp_id = int(self.employees_table.item(current_row, 0).text())
            employee = self.emp_manager.get_employee_details(emp_id)
            
            if employee:
                departments = self.dept_manager.get_all()
                positions = self.pos_manager.get_all()
                all_employees = self.emp_manager.get_all(only_active=True)
                
                dialog = EmployeeDialog(
                    self, 
                    employee, 
                    departments, 
                    positions, 
                    self.emp_manager,
                    self.main_window.user_manager,
                    all_employees
                )
                
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    data = dialog.get_data()
                    old_data = employee.copy()
                    try:
                        # Обновляем данные сотрудника
                        self.emp_manager.update_employee_full(emp_id, data)
                        
                        # СОХРАНЯЕМ НОВУЮ ЧАСОВУЮ СТАВКУ
                        # Проверяем, изменилась ли ставка
                        old_rate = self.emp_manager.get_current_rate(emp_id)
                        new_rate = data.get('hourly_rate')
                        
                        if old_rate != new_rate:
                            # Устанавливаем новую ставку с сегодняшнего дня
                            self.emp_manager.set_rate(
                                emp_id=emp_id,
                                hourly_rate=new_rate,
                                effective_from=date.today()
                            )
                            print(f"✅ Ставка изменена с {old_rate} на {new_rate}")
                        
                        # Обновляем график на текущий месяц
                        if hasattr(self.main_window, 'schedule_manager'):
                            schedule_manager = self.main_window.schedule_manager
                            today = date.today()
                            first_day = date(today.year, today.month, 1)
                            if today.month == 12:
                                last_day = date(today.year + 1, 1, 1) - timedelta(days=1)
                            else:
                                last_day = date(today.year, today.month + 1, 1) - timedelta(days=1)
                            
                            # Удаляем старый график на текущий месяц
                            schedule_manager.execute_update(
                                "DELETE FROM planned_work_schedule WHERE employee_id = ? AND work_date BETWEEN ? AND ?;",
                                (emp_id, first_day.isoformat(), last_day.isoformat())
                            )
                            
                            # Добавляем новый график
                            for s in data.get('schedule', []):
                                try:
                                    schedule_manager.add_schedule(
                                        emp_id=emp_id,
                                        work_date=date.fromisoformat(s['work_date']),
                                        planned_start=datetime.strptime(s['planned_start'], '%H:%M').time(),
                                        planned_end=datetime.strptime(s['planned_end'], '%H:%M').time()
                                    )
                                except Exception as e:
                                    print(f"Ошибка добавления смены: {e}")
                        
                        # Обновляем пользователя
                        if data.get('username') and self.main_window.user_manager:
                            user = self.main_window.user_manager.get_by_employee(emp_id)
                            if user:
                                # Обновляем существующего пользователя
                                updates = []
                                params = []
                                
                                if user['username'] != data['username']:
                                    updates.append("username = ?")
                                    params.append(data['username'])
                                
                                if user['role'] != data['role']:
                                    updates.append("role = ?")
                                    params.append(data['role'])
                                
                                if data.get('password_hash'):
                                    updates.append("password_hash = ?")
                                    params.append(data['password_hash'])
                                
                                if data.get('pin_code') and user.get('pin_code') != data['pin_code']:
                                    updates.append("pin_code = ?")
                                    params.append(data['pin_code'])
                                
                                if updates:
                                    query = f"UPDATE users SET {', '.join(updates)} WHERE id = ?;"
                                    params.append(user['id'])
                                    self.main_window.user_manager.execute_update(query, tuple(params))
                            else:
                                # Создаем нового пользователя
                                if not data.get('password_hash'):
                                    import hashlib
                                    import random
                                    import string
                                    random_password = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
                                    data['password_hash'] = hashlib.sha256(random_password.encode()).hexdigest()
                                    QMessageBox.information(self, "Пароль", f"Сгенерирован пароль: {random_password}")
                                
                                self.main_window.user_manager.create_user(
                                    username=data['username'],
                                    password_hash=data['password_hash'],
                                    role=data['role'],
                                    employee_id=emp_id,
                                    pin_code=data.get('pin_code')
                                )
                        
                        # Журналируем действие
                        if hasattr(self.main_window, 'audit_manager'):
                            user = self.main_window.user_manager.get_by_username(self.main_window.user['username'])
                            if user:
                                self.main_window.audit_manager.log_action(
                                    user_id=user['id'],
                                    action='UPDATE_EMPLOYEE',
                                    entity_type='employee',
                                    entity_id=emp_id,
                                    old_values={'fio': old_data.get('fio'), 'position': old_data.get('position_name')},
                                    new_values={'fio': data['fio'], 'role': data['role']}
                                )
                        
                        QMessageBox.information(self, "Успешно", "Данные сотрудника обновлены")
                        self.load_employees()
                        
                    except Exception as e:
                        QMessageBox.critical(self, "Ошибка", f"Не удалось обновить данные: {str(e)}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть диалог: {str(e)}")
            import traceback
            traceback.print_exc()
    
    def dismiss_selected_employee(self):
        """Уволить выбранного сотрудника"""
        try:
            current_row = self.employees_table.currentRow()
            if current_row < 0:
                return
            
            emp_id = int(self.employees_table.item(current_row, 0).text())
            emp_name = self.employees_table.item(current_row, 1).text()
            
            reply = QMessageBox.question(
                self,
                "Подтверждение увольнения",
                f"Вы действительно хотите уволить сотрудника {emp_name}?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                success = self.emp_manager.dismiss(emp_id, date.today())
                if success:
                    # Журналируем действие
                    if hasattr(self.main_window, 'audit_manager'):
                        user = self.main_window.user_manager.get_by_username(self.main_window.user['username'])
                        if user:
                            self.main_window.audit_manager.log_action(
                                user_id=user['id'],
                                action='DISMISS_EMPLOYEE',
                                entity_type='employee',
                                entity_id=emp_id,
                                new_values={'dismissal_date': date.today().isoformat()}
                            )
                    
                    QMessageBox.information(self, "Успешно", f"Сотрудник {emp_name} уволен")
                    self.load_employees()
                else:
                    QMessageBox.critical(self, "Ошибка", "Не удалось уволить сотрудника")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {str(e)}")
    
    def restore_selected_employee(self):
        """Восстановить уволенного сотрудника"""
        try:
            current_row = self.employees_table.currentRow()
            if current_row < 0:
                return
            
            emp_id = int(self.employees_table.item(current_row, 0).text())
            emp_name = self.employees_table.item(current_row, 1).text()
            
            reply = QMessageBox.question(
                self,
                "Подтверждение восстановления",
                f"Вы действительно хотите восстановить сотрудника {emp_name}?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                success = self.emp_manager.restore(emp_id)
                if success:
                    # Журналируем действие
                    if hasattr(self.main_window, 'audit_manager'):
                        user = self.main_window.user_manager.get_by_username(self.main_window.user['username'])
                        if user:
                            self.main_window.audit_manager.log_action(
                                user_id=user['id'],
                                action='RESTORE_EMPLOYEE',
                                entity_type='employee',
                                entity_id=emp_id
                            )
                    
                    QMessageBox.information(self, "Успешно", f"Сотрудник {emp_name} восстановлен")
                    self.load_employees()
                else:
                    QMessageBox.critical(self, "Ошибка", "Не удалось восстановить сотрудника")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {str(e)}")
    
    def delete_selected_employee(self):
        """Удалить выбранного сотрудника (только для администратора)"""
        if self.role != 'admin':
            QMessageBox.warning(self, "Доступ запрещен", "Только администратор может удалять сотрудников")
            return
        
        try:
            current_row = self.employees_table.currentRow()
            if current_row < 0:
                return
            
            emp_id = int(self.employees_table.item(current_row, 0).text())
            emp_name = self.employees_table.item(current_row, 1).text()
            
            reply = QMessageBox.question(
                self,
                "Подтверждение удаления",
                f"Вы действительно хотите удалить сотрудника {emp_name}?\n"
                "Будут удалены все связанные данные (графики, отметки, нарушения).",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    # Журналируем действие перед удалением
                    if hasattr(self.main_window, 'audit_manager'):
                        user = self.main_window.user_manager.get_by_username(self.main_window.user['username'])
                        if user:
                            self.main_window.audit_manager.log_action(
                                user_id=user['id'],
                                action='DELETE_EMPLOYEE',
                                entity_type='employee',
                                entity_id=emp_id,
                                new_values={'fio': emp_name}
                            )
                    
                    self.emp_manager.delete_employee(emp_id)
                    QMessageBox.information(self, "Успешно", "Сотрудник удален")
                    self.load_employees()
                except Exception as e:
                    QMessageBox.critical(self, "Ошибка", f"Не удалось удалить сотрудника: {str(e)}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {str(e)}")

    def refresh_data(self):
        """Принудительное обновление данных на странице"""
        try:
            print("🔄 Принудительное обновление данных сотрудников...")
            
            # Показываем курсор ожидания
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            
            # Перезагружаем отделы для фильтра (на случай, если они изменились)
            departments = self.dept_manager.get_all()
            current_dept = self.dept_filter.currentData()
            
            self.dept_filter.blockSignals(True)
            self.dept_filter.clear()
            self.dept_filter.addItem("Все отделы", None)
            for dept in departments:
                self.dept_filter.addItem(dept['name'], dept['id'])
            
            # Восстанавливаем выбранный отдел
            if current_dept:
                index = self.dept_filter.findData(current_dept)
                if index >= 0:
                    self.dept_filter.setCurrentIndex(index)
            self.dept_filter.blockSignals(False)
            
            # Перезагружаем сотрудников
            self.load_employees()
            
            # Возвращаем обычный курсор
            QApplication.restoreOverrideCursor()
            
            # Показываем сообщение об успешном обновлении
            # Можно убрать, если будет раздражать
            # QMessageBox.information(self, "Обновлено", "Данные сотрудников обновлены")
            
        except Exception as e:
            QApplication.restoreOverrideCursor()
            print(f"❌ Ошибка при обновлении данных: {e}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось обновить данные: {str(e)}")

    def update_data(self):
        """Обновить данные при переключении на страницу"""
        print("📊 Страница сотрудников активирована, обновляем данные...")
        self.refresh_data()