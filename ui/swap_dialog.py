# ui/swap_dialog.py (полный исправленный файл)

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTableWidget, QTableWidgetItem,
                             QHeaderView, QComboBox, QMessageBox, QFrame,
                             QWidget, QGroupBox, QLineEdit)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QColor
from datetime import datetime, date, timedelta
from typing import Dict, Optional, List


class SwapRequestDialog(QDialog):
    """Диалог для создания запроса на обмен сменами"""
    
    def __init__(self, parent=None, employee_id=None, emp_manager=None,
                 schedule_manager=None, user_manager=None, notif_manager=None,
                 swap_manager=None):
        super().__init__(parent)
        self.employee_id = employee_id
        self.emp_manager = emp_manager
        self.schedule_manager = schedule_manager
        self.user_manager = user_manager
        self.notif_manager = notif_manager
        self.swap_manager = swap_manager
        
        self.setWindowTitle("Обмен сменами")
        self.setModal(True)
        self.setMinimumSize(1000, 700)
        
        self.selected_my_shift = None
        self.selected_other_shift = None
        
        self.init_ui()
        self.load_departments()
        self.load_my_shifts()
        self.load_other_shifts()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Заголовок
        title = QLabel("Запрос на обмен сменами")
        title.setStyleSheet("""
            font-size: 24px;
            font-weight: bold;
            color: #2c3e50;
            margin-bottom: 20px;
        """)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # Инструкция
        instruction = QLabel(
            "1. Выберите свою смену, которую хотите обменять\n"
            "2. Выберите смену другого сотрудника, на которую хотите поменяться\n"
            "3. Нажмите кнопку 'Отправить запрос'"
        )
        instruction.setStyleSheet("""
            font-size: 14px;
            color: #7f8c8d;
            padding: 10px;
            background-color: #f8f9fa;
            border: 1px solid #dee2e6;
            border-radius: 5px;
            margin-bottom: 20px;
        """)
        layout.addWidget(instruction)
        
        # Горизонтальный контейнер для двух таблиц
        tables_layout = QHBoxLayout()
        tables_layout.setSpacing(20)
        
        # Мои смены
        my_shifts_group = QGroupBox("Мои смены")
        my_shifts_layout = QVBoxLayout(my_shifts_group)
        
        self.my_shifts_table = QTableWidget()
        self.my_shifts_table.setColumnCount(2)
        self.my_shifts_table.setHorizontalHeaderLabels(["Дата", "Время"])
        self.my_shifts_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.my_shifts_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.my_shifts_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.my_shifts_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.my_shifts_table.setStyleSheet("""
            QTableWidget {
                background-color: white;
                border: 1px solid #dee2e6;
                border-radius: 5px;
            }
            QTableWidget::item:selected {
                background-color: #3498db;
                color: white;
            }
        """)
        self.my_shifts_table.itemSelectionChanged.connect(self.on_my_shift_selected)
        my_shifts_layout.addWidget(self.my_shifts_table)
        
        tables_layout.addWidget(my_shifts_group)
        
        # Смены других сотрудников
        other_shifts_group = QGroupBox("Смены других сотрудников")
        other_shifts_layout = QVBoxLayout(other_shifts_group)
        
        # Фильтры для поиска
        filter_layout = QHBoxLayout()
        
        filter_layout.addWidget(QLabel("Отдел:"))
        self.dept_filter = QComboBox()
        self.dept_filter.addItem("Все отделы", None)
        self.dept_filter.currentIndexChanged.connect(self.on_filter_changed)
        filter_layout.addWidget(self.dept_filter)
        
        filter_layout.addWidget(QLabel("Сотрудник:"))
        self.employee_filter = QComboBox()
        self.employee_filter.addItem("Все сотрудники", None)
        self.employee_filter.currentIndexChanged.connect(self.on_filter_changed)
        filter_layout.addWidget(self.employee_filter)
        
        filter_layout.addStretch()
        other_shifts_layout.addLayout(filter_layout)
        
        self.other_shifts_table = QTableWidget()
        self.other_shifts_table.setColumnCount(3)
        self.other_shifts_table.setHorizontalHeaderLabels(["Сотрудник", "Дата", "Время"])
        self.other_shifts_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.other_shifts_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.other_shifts_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.other_shifts_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.other_shifts_table.setStyleSheet("""
            QTableWidget {
                background-color: white;
                border: 1px solid #dee2e6;
                border-radius: 5px;
            }
            QTableWidget::item:selected {
                background-color: #3498db;
                color: white;
            }
        """)
        self.other_shifts_table.itemSelectionChanged.connect(self.on_other_shift_selected)
        other_shifts_layout.addWidget(self.other_shifts_table)
        
        tables_layout.addWidget(other_shifts_group)
        
        layout.addLayout(tables_layout)
        
        # Информация о выбранных сменах
        info_frame = QFrame()
        info_frame.setStyleSheet("""
            QFrame {
                background-color: #f0f7ff;
                border: 2px solid #3498db;
                border-radius: 8px;
                padding: 15px;
                margin-top: 20px;
            }
        """)
        info_layout = QHBoxLayout(info_frame)
        
        self.selected_info = QLabel("Выбрано: моя смена — не выбрана | смена для обмена — не выбрана")
        self.selected_info.setStyleSheet("font-size: 14px; font-weight: bold; color: #2c3e50;")
        info_layout.addWidget(self.selected_info)
        
        layout.addWidget(info_frame)
        
        # Кнопки
        buttons_layout = QHBoxLayout()
        
        self.send_btn = QPushButton("Отправить запрос")
        self.send_btn.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 12px 30px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2ecc71;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        self.send_btn.clicked.connect(self.send_request)
        self.send_btn.setEnabled(False)
        buttons_layout.addWidget(self.send_btn)
        
        cancel_btn = QPushButton("Отмена")
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 12px 30px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        cancel_btn.clicked.connect(self.reject)
        buttons_layout.addWidget(cancel_btn)
        
        layout.addLayout(buttons_layout)
    
    def on_filter_changed(self):
        """Обработчик изменения фильтров"""
        self.load_other_shifts()
    
    def load_departments(self):
        """Загрузка отделов для фильтра"""
        try:
            from database.db_manager import DepartmentManager
            dept_manager = DepartmentManager()
            departments = dept_manager.get_all()
            
            self.dept_filter.clear()
            self.dept_filter.addItem("Все отделы", None)
            
            for dept in departments:
                self.dept_filter.addItem(dept['name'], dept['id'])
        except Exception as e:
            print(f"Ошибка загрузки отделов: {e}")
    
    def load_my_shifts(self):
        """Загрузка моих будущих смен"""
        try:
            today = date.today()
            end_date = today + timedelta(days=30)
            
            shifts = self.schedule_manager.get_for_employee(self.employee_id, today, end_date)
            
            # Получаем все активные запросы для текущего сотрудника
            active_requests = {}
            try:
                requests = self.swap_manager.execute_query("""
                    SELECT r.*, 
                           s_init.work_date as initiator_date,
                           s_target.work_date as target_date
                    FROM shift_swap_requests r
                    JOIN planned_work_schedule s_init ON r.initiator_shift_id = s_init.id
                    JOIN planned_work_schedule s_target ON r.target_shift_id = s_target.id
                    WHERE (r.initiator_employee_id = ? OR r.target_employee_id = ?)
                      AND r.status = 'pending';
                """, (self.employee_id, self.employee_id))
                
                for req in requests:
                    if req['initiator_employee_id'] == self.employee_id:
                        active_requests[req['initiator_date']] = req
                    if req['target_employee_id'] == self.employee_id:
                        active_requests[req['target_date']] = req
            except Exception as e:
                print(f"Ошибка при загрузке активных запросов: {e}")
            
            # Фильтруем только будущие смены (без отметок) и не участвующие в активных запросах
            future_shifts = []
            for s in shifts:
                if not s.get('actual_start_time'):
                    # Проверяем, что дата больше или равна сегодня
                    if s['work_date'] >= today.isoformat():
                        # Проверяем, не участвует ли эта смена в активном запросе
                        if s['work_date'] not in active_requests:
                            future_shifts.append(s)
            
            self.my_shifts_table.setRowCount(len(future_shifts))
            
            # Сохраняем ID смен в отдельный список
            self.my_shift_ids = []
            
            for row, shift in enumerate(future_shifts):
                self.my_shift_ids.append(shift['id'])
                
                # Дата
                try:
                    shift_date = datetime.strptime(shift['work_date'], '%Y-%m-%d')
                    date_str = shift_date.strftime('%d.%m.%Y')
                except:
                    date_str = shift['work_date']
                date_item = QTableWidgetItem(date_str)
                date_item.setFlags(date_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.my_shifts_table.setItem(row, 0, date_item)
                
                # Время
                time_str = f"{shift['planned_start_time']} - {shift['planned_end_time']}"
                time_item = QTableWidgetItem(time_str)
                time_item.setFlags(time_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.my_shifts_table.setItem(row, 1, time_item)
            
            print(f"Загружено доступных смен: {len(future_shifts)}")
            
        except Exception as e:
            print(f"Ошибка загрузки моих смен: {e}")
            import traceback
            traceback.print_exc()
            
    def load_other_shifts(self):
        """Загрузка смен других сотрудников"""
        try:
            today = date.today()
            end_date = today + timedelta(days=30)
            
            dept_id = self.dept_filter.currentData()
            emp_id = self.employee_filter.currentData()
            
            # Получаем все активные запросы на ближайшие даты
            active_dates = set()
            try:
                # Получаем все активные запросы, где участвуют любые смены
                active_requests = self.swap_manager.execute_query("""
                    SELECT s_init.work_date as date1, s_target.work_date as date2
                    FROM shift_swap_requests r
                    JOIN planned_work_schedule s_init ON r.initiator_shift_id = s_init.id
                    JOIN planned_work_schedule s_target ON r.target_shift_id = s_target.id
                    WHERE r.status = 'pending';
                """)
                
                for req in active_requests:
                    active_dates.add(req['date1'])
                    active_dates.add(req['date2'])
            except Exception as e:
                print(f"Ошибка при загрузке активных дат: {e}")
            
            # Получаем всех сотрудников
            all_employees = self.emp_manager.get_all(only_active=True)
            
            shifts = []
            for emp in all_employees:
                # Пропускаем текущего сотрудника
                if emp['id'] == self.employee_id:
                    continue
                
                # Фильтр по отделу
                if dept_id and emp['department_id'] != dept_id:
                    continue
                
                # Фильтр по сотруднику
                if emp_id and emp['id'] != emp_id:
                    continue
                
                try:
                    emp_shifts = self.schedule_manager.get_for_employee(emp['id'], today, end_date)
                    
                    # Фильтруем только будущие смены (без отметок) и не участвующие в активных запросах
                    for s in emp_shifts:
                        if not s.get('actual_start_time'):
                            # Проверяем, не занята ли эта дата в активных запросах
                            if s['work_date'] not in active_dates:
                                s['fio'] = emp['fio']
                                s['department_name'] = emp.get('department_name', '')
                                shifts.append(s)
                            else:
                                print(f"Смена {emp['fio']} {s['work_date']} скрыта - дата уже в активном запросе")
                except Exception as e:
                    print(f"Ошибка загрузки смен для сотрудника {emp['id']}: {e}")
                    continue
            
            # Сортируем по дате
            shifts.sort(key=lambda x: x['work_date'])
            
            # Очищаем фильтр сотрудников перед обновлением
            current_emp_selection = self.employee_filter.currentData()
            
            # Обновляем фильтр сотрудников
            self.employee_filter.blockSignals(True)
            self.employee_filter.clear()
            self.employee_filter.addItem("Все сотрудники", None)
            
            # Добавляем сотрудников в фильтр
            added_ids = set()
            for shift in shifts:
                emp_id = shift['employee_id']
                if emp_id not in added_ids:
                    self.employee_filter.addItem(
                        f"{shift['fio']} ({shift.get('department_name', '')})",
                        emp_id
                    )
                    added_ids.add(emp_id)
            
            # Восстанавливаем выбор
            if current_emp_selection in added_ids or current_emp_selection is None:
                index = self.employee_filter.findData(current_emp_selection)
                if index >= 0:
                    self.employee_filter.setCurrentIndex(index)
            
            self.employee_filter.blockSignals(False)
            
            # Заполняем таблицу
            self.other_shifts_table.setRowCount(len(shifts))
            
            # Сохраняем ID смен в отдельный список для доступа при выборе
            self.other_shift_ids = []
            self.other_shift_data = []
            
            for row, shift in enumerate(shifts):
                self.other_shift_ids.append(shift['id'])
                self.other_shift_data.append({
                    'id': shift['id'],
                    'employee_id': shift['employee_id'],
                    'fio': shift['fio']
                })
                
                # Сотрудник
                emp_item = QTableWidgetItem(shift['fio'])
                emp_item.setFlags(emp_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.other_shifts_table.setItem(row, 0, emp_item)
                
                # Дата
                try:
                    shift_date = datetime.strptime(shift['work_date'], '%Y-%m-%d')
                    date_str = shift_date.strftime('%d.%m.%Y')
                except:
                    date_str = shift['work_date']
                date_item = QTableWidgetItem(date_str)
                date_item.setFlags(date_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.other_shifts_table.setItem(row, 1, date_item)
                
                # Время
                time_str = f"{shift['planned_start_time']} - {shift['planned_end_time']}"
                time_item = QTableWidgetItem(time_str)
                time_item.setFlags(time_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.other_shifts_table.setItem(row, 2, time_item)
            
            print(f"Загружено доступных смен других сотрудников: {len(shifts)}")
            
        except Exception as e:
            print(f"Ошибка загрузки смен других сотрудников: {e}")
            import traceback
            traceback.print_exc()

    def on_my_shift_selected(self):
        """Обработка выбора моей смены"""
        selected_rows = self.my_shifts_table.selectedItems()
        if selected_rows:
            row = selected_rows[0].row()
            if hasattr(self, 'my_shift_ids') and row < len(self.my_shift_ids):
                self.selected_my_shift = {
                    'id': self.my_shift_ids[row],
                    'row': row
                }
            else:
                self.selected_my_shift = None
        else:
            self.selected_my_shift = None
        
        self.update_selection_info()
    
    def on_other_shift_selected(self):
        """Обработка выбора смены другого сотрудника"""
        selected_rows = self.other_shifts_table.selectedItems()
        if selected_rows:
            row = selected_rows[0].row()
            if hasattr(self, 'other_shift_data') and row < len(self.other_shift_data):
                data = self.other_shift_data[row]
                emp_item = self.other_shifts_table.item(row, 0)
                self.selected_other_shift = {
                    'id': data['id'],
                    'employee_id': data['employee_id'],
                    'employee_name': emp_item.text() if emp_item else data['fio'],
                    'row': row
                }
            else:
                self.selected_other_shift = None
        else:
            self.selected_other_shift = None
        
        self.update_selection_info()
    
    def update_selection_info(self):
        """Обновление информации о выбранных сменах"""
        my_info = "не выбрана"
        other_info = "не выбрана"
        
        if self.selected_my_shift:
            row = self.selected_my_shift['row']
            date_item = self.my_shifts_table.item(row, 0)
            time_item = self.my_shifts_table.item(row, 1)
            if date_item and time_item:
                my_info = f"{date_item.text()} {time_item.text()}"
        
        if self.selected_other_shift:
            row = self.selected_other_shift['row']
            emp_item = self.other_shifts_table.item(row, 0)
            date_item = self.other_shifts_table.item(row, 1)
            time_item = self.other_shifts_table.item(row, 2)
            if emp_item and date_item and time_item:
                other_info = f"{emp_item.text()}: {date_item.text()} {time_item.text()}"
        
        self.selected_info.setText(
            f"Выбрано: моя смена — {my_info} | смена для обмена — {other_info}"
        )
        
        # Активируем кнопку отправки, если выбраны обе смены
        self.send_btn.setEnabled(
            self.selected_my_shift is not None and 
            self.selected_other_shift is not None
        )
    
    def send_request(self):
        """Отправка запроса на обмен"""
        try:
            if not self.selected_my_shift or not self.selected_other_shift:
                return
            
            print("=" * 60)
            print("ОТПРАВКА ЗАПРОСА НА ОБМЕН")
            
            # Получаем ID смен
            my_shift_id = self.selected_my_shift['id']
            other_shift_id = self.selected_other_shift['id']
            target_employee_id = self.selected_other_shift['employee_id']
            
            print(f"ID моей смены: {my_shift_id}")
            print(f"ID смены цели: {other_shift_id}")
            print(f"ID целевого сотрудника: {target_employee_id}")
            
            # Получаем информацию о сменах для проверки
            my_shift_result = self.schedule_manager.execute_query("""
                SELECT s.*, e.fio 
                FROM planned_work_schedule s
                JOIN employees e ON s.employee_id = e.id
                WHERE s.id = ?;
            """, (my_shift_id,))
            
            other_shift_result = self.schedule_manager.execute_query("""
                SELECT s.*, e.fio 
                FROM planned_work_schedule s
                JOIN employees e ON s.employee_id = e.id
                WHERE s.id = ?;
            """, (other_shift_id,))
            
            if not my_shift_result or not other_shift_result:
                QMessageBox.critical(self, "Ошибка", "Не удалось найти выбранные смены")
                return
            
            my_shift = my_shift_result[0]
            other_shift = other_shift_result[0]
            
            print(f"Моя смена: {my_shift['work_date']} {my_shift['planned_start_time']}-{my_shift['planned_end_time']}")
            print(f"Смена цели: {other_shift['work_date']} {other_shift['planned_start_time']}-{other_shift['planned_end_time']}")
            
            # ПРОВЕРКА 1: Нельзя обменять прошедшие смены
            today = date.today().isoformat()
            if my_shift['work_date'] < today:
                QMessageBox.warning(
                    self, 
                    "Ошибка", 
                    f"Нельзя обменять прошедшую смену ({my_shift['work_date']})"
                )
                return
            if other_shift['work_date'] < today:
                QMessageBox.warning(
                    self, 
                    "Ошибка", 
                    f"Нельзя обменять прошедшую смену ({other_shift['work_date']})"
                )
                return
            
            # ПРОВЕРКА 2: Нельзя обменять смену на ту же дату
            if my_shift['work_date'] == other_shift['work_date']:
                QMessageBox.warning(
                    self, 
                    "Ошибка", 
                    "Нельзя обменять смены на одну и ту же дату"
                )
                return
            
            # ПРОВЕРКА 3: Плановое время должно совпадать
            if (my_shift['planned_start_time'] != other_shift['planned_start_time'] or
                my_shift['planned_end_time'] != other_shift['planned_end_time']):
                QMessageBox.warning(
                    self, 
                    "Ошибка", 
                    f"Плановое время смен не совпадает.\n"
                    f"Ваша смена: {my_shift['planned_start_time']}-{my_shift['planned_end_time']}\n"
                    f"Смена для обмена: {other_shift['planned_start_time']}-{other_shift['planned_end_time']}"
                )
                return
            
            # Создаем запрос с проверками на уровне БД
            request_id = self.swap_manager.create_request(
                self.employee_id,
                target_employee_id,
                my_shift_id,
                other_shift_id
            )
            
            if request_id > 0:
                print(f"✅ Запрос создан с ID: {request_id}")
                
                # Получаем информацию об инициаторе
                initiator_info = self.emp_manager.get_by_id(self.employee_id)
                initiator_name = initiator_info['fio'] if initiator_info else "Неизвестно"
                
                # Получаем информацию о целевом сотруднике
                target_info = self.emp_manager.get_by_id(target_employee_id)
                target_name = target_info['fio'] if target_info else "Неизвестно"
                
                # Формируем строки смен
                initiator_shift_str = (f"{my_shift['work_date']} "
                                      f"{my_shift['planned_start_time']}-{my_shift['planned_end_time']}")
                target_shift_str = (f"{other_shift['work_date']} "
                                   f"{other_shift['planned_start_time']}-{other_shift['planned_end_time']}")
                
                # Отправляем уведомление инициатору (себе)
                initiator_user = self.user_manager.get_by_employee(self.employee_id)
                if initiator_user:
                    message = (f"✅ Запрос на обмен сменами отправлен сотруднику {target_name}. "
                              f"Ваша смена: {initiator_shift_str}, смена для обмена: {target_shift_str}")
                    
                    self.notif_manager.add_notification_with_reference(
                        initiator_user['id'], 
                        'swap_request_sent', 
                        message,
                        request_id
                    )
                
                # Отправляем уведомление целевому сотруднику
                target_user = self.user_manager.get_by_employee(target_employee_id)
                if target_user:
                    message = (f"🔄 Сотрудник {initiator_name} запрашивает обмен сменами.\n"
                              f"Ваша смена: {target_shift_str}\n"
                              f"Смена на обмен: {initiator_shift_str}")
                    
                    self.notif_manager.add_notification_with_reference(
                        target_user['id'], 
                        'swap_request', 
                        message,
                        request_id
                    )
                
                QMessageBox.information(
                    self, 
                    "Успешно", 
                    f"✅ Запрос на обмен сменами отправлен!\n\n"
                    f"Ваша смена: {initiator_shift_str}\n"
                    f"Смена для обмена: {target_shift_str}\n"
                    f"Сотрудник: {target_name}"
                )
                
                self.accept()
            else:
                # Если create_request вернул 0, значит какая-то проверка не прошла
                QMessageBox.warning(
                    self, 
                    "Ошибка", 
                    "Не удалось создать запрос на обмен.\n"
                    "Возможные причины:\n"
                    "• Одна из дат уже участвует в другом запросе\n"
                    "• У сотрудника уже есть смена на эту дату\n"
                    "• Плановое время смен не совпадает"
                )
                
        except Exception as e:
            print(f"❌ Ошибка при отправке запроса: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "Ошибка", f"Не удалось отправить запрос: {str(e)}")

class SwapResponseDialog(QDialog):
    """Диалог для ответа на запрос об обмене сменами"""
    
    def __init__(self, parent=None, request_data=None, user_id=None,
                 user_manager=None, notif_manager=None, swap_manager=None,
                 settings_manager=None):
        super().__init__(parent)
        self.request_data = request_data
        self.user_id = user_id
        self.user_manager = user_manager
        self.notif_manager = notif_manager
        self.swap_manager = swap_manager
        self.settings_manager = settings_manager
        
        print("=" * 60)
        print("СОЗДАН ДИАЛОГ ОТВЕТА НА ЗАПРОС")
        print(f"ID запроса: {request_data.get('id')}")
        print(f"Инициатор: {request_data.get('initiator_name')}")
        print(f"Цель: {request_data.get('target_name')}")
        print(f"Смена инициатора: {request_data.get('initiator_date')} {request_data.get('initiator_start')}-{request_data.get('initiator_end')}")
        print(f"Смена цели: {request_data.get('target_date')} {request_data.get('target_start')}-{request_data.get('target_end')}")
        print("=" * 60)
        
        self.setWindowTitle("Ответ на запрос об обмене сменами")
        self.setModal(True)
        self.setMinimumSize(600, 400)
        
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Заголовок
        title = QLabel("Запрос на обмен сменами")
        title.setStyleSheet("""
            font-size: 20px;
            font-weight: bold;
            color: #2c3e50;
            margin-bottom: 20px;
        """)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # Информация о запросе
        info_frame = QFrame()
        info_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 2px solid #3498db;
                border-radius: 10px;
                padding: 20px;
            }
        """)
        info_layout = QVBoxLayout(info_frame)
        
        # Кто запрашивает
        initiator_label = QLabel(f"Запрашивает: {self.request_data['initiator_name']}")
        initiator_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #2c3e50;")
        info_layout.addWidget(initiator_label)
        
        # Моя смена
        my_shift_info = (f"Ваша смена: {self.request_data['target_date']} "
                        f"{self.request_data['target_start']}-{self.request_data['target_end']}")
        my_shift_label = QLabel(my_shift_info)
        my_shift_label.setStyleSheet("font-size: 14px; color: #e74c3c; margin-top: 10px;")
        info_layout.addWidget(my_shift_label)
        
        # Смена на обмен
        their_shift_info = (f"Смена на обмен: {self.request_data['initiator_date']} "
                           f"{self.request_data['initiator_start']}-{self.request_data['initiator_end']}")
        their_shift_label = QLabel(their_shift_info)
        their_shift_label.setStyleSheet("font-size: 14px; color: #27ae60;")
        info_layout.addWidget(their_shift_label)
        
        # Предупреждение
        warning_label = QLabel("Если вы согласитесь, смены сразу поменяются местами.")
        warning_label.setStyleSheet("font-size: 12px; color: #f39c12; font-weight: bold; margin-top: 15px;")
        info_layout.addWidget(warning_label)
        
        layout.addWidget(info_frame)
        
        # Поле для комментария (опционально)
        layout.addWidget(QLabel("Комментарий (опционально):"))
        self.comment_input = QLineEdit()
        self.comment_input.setPlaceholderText("Введите комментарий к ответу...")
        layout.addWidget(self.comment_input)
        
        # Кнопки
        buttons_layout = QHBoxLayout()
        
        self.approve_btn = QPushButton("✓ Согласиться на обмен")
        self.approve_btn.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 12px 20px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2ecc71;
            }
        """)
        self.approve_btn.clicked.connect(self.approve_request)
        buttons_layout.addWidget(self.approve_btn)
        
        self.reject_btn = QPushButton("✗ Отказаться")
        self.reject_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 12px 20px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        self.reject_btn.clicked.connect(self.reject_request)
        buttons_layout.addWidget(self.reject_btn)
        
        layout.addLayout(buttons_layout)
    
    def approve_request(self):
        """Принять запрос и сразу выполнить обмен"""
        try:
            print("=" * 60)
            print("ПРИНЯТИЕ ЗАПРОСА В ДИАЛОГЕ")
            
            request_id = self.request_data['id']
            comment = self.comment_input.text()
            
            print(f"ID запроса: {request_id}")
            print(f"Комментарий: {comment}")
            
            # Блокируем кнопки
            self.approve_btn.setEnabled(False)
            self.reject_btn.setEnabled(False)
            
            # Отвечаем на запрос (при approve = True)
            print("Вызываем swap_manager.respond_to_request...")
            success = self.swap_manager.respond_to_request(request_id, True, comment)
            print(f"Результат respond_to_request: {success}")
            
            if success:
                # Проверяем, что обмен действительно выполнен
                print("Проверяем завершение обмена...")
                if self.swap_manager.verify_swap_completion(request_id):
                    print("Обмен успешно выполнен!")
                    
                    # Отправляем уведомление инициатору об успешном обмене
                    initiator_user = self.user_manager.get_by_employee(self.request_data['initiator_employee_id'])
                    if initiator_user:
                        message = (f"✅ Сотрудник {self.request_data['target_name']} согласился на обмен. "
                                  f"Смены успешно изменены.\n"
                                  f"Ваша новая смена: {self.request_data['target_date']} "
                                  f"{self.request_data['target_start']}-{self.request_data['target_end']}")
                        
                        self.notif_manager.add_notification_with_reference(
                            initiator_user['id'],
                            'swap_completed',
                            message,
                            request_id
                        )
                        print(f"Уведомление отправлено инициатору (ID {initiator_user['id']})")
                    
                    QMessageBox.information(
                        self,
                        "Успешно",
                        "✅ Вы согласились на обмен.\n\nСмены успешно изменены."
                    )
                    self.accept()
                else:
                    print("❌ Ошибка: обмен не выполнен")
                    QMessageBox.warning(
                        self,
                        "Ошибка",
                        "Не удалось выполнить обмен сменами. Пожалуйста, попробуйте позже."
                    )
                    self.approve_btn.setEnabled(True)
                    self.reject_btn.setEnabled(True)
            else:
                print("❌ Ошибка: respond_to_request вернул False")
                
                # Получаем информацию о причине отказа
                conflict_info = self.swap_manager.execute_query("""
                    SELECT 
                        s1.work_date as date1,
                        s2.work_date as date2,
                        e1.fio as emp1_name,
                        e2.fio as emp2_name
                    FROM shift_swap_requests r
                    JOIN planned_work_schedule s1 ON r.initiator_shift_id = s1.id
                    JOIN planned_work_schedule s2 ON r.target_shift_id = s2.id
                    JOIN employees e1 ON s1.employee_id = e1.id
                    JOIN employees e2 ON s2.employee_id = e2.id
                    WHERE r.id = ?;
                """, (request_id,))
                
                if conflict_info:
                    info = conflict_info[0]
                    
                    # Проверяем конкретные конфликты
                    conflict1 = self.swap_manager.execute_query("""
                        SELECT e.fio FROM planned_work_schedule s
                        JOIN employees e ON s.employee_id = e.id
                        WHERE s.employee_id = ? AND s.work_date = ?;
                    """, (self.request_data['initiator_employee_id'], info['date2']))
                    
                    conflict2 = self.swap_manager.execute_query("""
                        SELECT e.fio FROM planned_work_schedule s
                        JOIN employees e ON s.employee_id = e.id
                        WHERE s.employee_id = ? AND s.work_date = ?;
                    """, (self.request_data['target_employee_id'], info['date1']))
                    
                    error_msg = "Обмен невозможен по следующим причинам:\n\n"
                    
                    if conflict1:
                        error_msg += f"• У сотрудника {info['emp1_name']} уже есть смена на дату {info['date2']}\n"
                    if conflict2:
                        error_msg += f"• У сотрудника {info['emp2_name']} уже есть смена на дату {info['date1']}\n"
                    
                    error_msg += "\nВозможно, кто-то из сотрудников уже получил другую смену на эту дату."
                    
                    QMessageBox.warning(
                        self,
                        "Обмен невозможен",
                        error_msg
                    )
                else:
                    QMessageBox.critical(
                        self, 
                        "Ошибка", 
                        "Не удалось обработать запрос. Проверьте консоль для деталей."
                    )
                
                self.approve_btn.setEnabled(True)
                self.reject_btn.setEnabled(True)
                
        except Exception as e:
            print(f"❌ Ошибка в approve_request: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(
                self, 
                "Ошибка", 
                f"Не удалось принять запрос: {str(e)}"
            )
            self.approve_btn.setEnabled(True)
            self.reject_btn.setEnabled(True)

    def reject_request(self):
        """Отклонить запрос"""
        try:
            print("=" * 60)
            print("ОТКЛОНЕНИЕ ЗАПРОСА В ДИАЛОГЕ")
            
            request_id = self.request_data['id']
            comment = self.comment_input.text()
            
            print(f"ID запроса: {request_id}")
            print(f"Комментарий: {comment}")
            
            # Блокируем кнопки
            self.approve_btn.setEnabled(False)
            self.reject_btn.setEnabled(False)
            
            # Отвечаем на запрос (при approve = False)
            print("Вызываем swap_manager.respond_to_request...")
            success = self.swap_manager.respond_to_request(request_id, False, comment)
            print(f"Результат respond_to_request: {success}")
            
            if success:
                # Отправляем уведомление инициатору об отказе
                initiator_user = self.user_manager.get_by_employee(self.request_data['initiator_employee_id'])
                if initiator_user:
                    reason = f" Причина: {comment}" if comment else ""
                    message = f"❌ Сотрудник {self.request_data['target_name']} отклонил запрос на обмен.{reason}"
                    
                    self.notif_manager.add_notification_with_reference(
                        initiator_user['id'],
                        'swap_request_rejected',
                        message,
                        request_id
                    )
                    print(f"Уведомление отправлено инициатору (ID {initiator_user['id']})")
                
                QMessageBox.information(
                    self,
                    "Успешно",
                    "❌ Вы отклонили запрос на обмен сменами"
                )
                self.accept()
            else:
                print("❌ Ошибка: respond_to_request вернул False")
                QMessageBox.critical(
                    self, 
                    "Ошибка", 
                    "Не удалось обработать запрос.\nПроверьте консоль для деталей."
                )
                self.approve_btn.setEnabled(True)
                self.reject_btn.setEnabled(True)
                
        except Exception as e:
            print(f"❌ Ошибка в reject_request: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(
                self, 
                "Ошибка", 
                f"Не удалось отклонить запрос: {str(e)}"
            )
            self.approve_btn.setEnabled(True)
            self.reject_btn.setEnabled(True)