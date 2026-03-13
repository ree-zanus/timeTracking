# ui/edit_shift_dialog.py
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
                             QLabel, QDateTimeEdit, QDoubleSpinBox, QComboBox,
                             QPushButton, QDialogButtonBox, QMessageBox,
                             QGroupBox, QCheckBox, QTextEdit, QLineEdit,
                             QTableWidget, QTableWidgetItem, QHeaderView,
                             QFrame, QWidget, QScrollArea, QSizePolicy)
from PyQt6.QtCore import Qt, QDateTime, QDate
from PyQt6.QtGui import QColor
from datetime import datetime, date, timedelta
import hashlib
from typing import Dict, Optional, List


class EditShiftDialog(QDialog):
    """Диалог для редактирования фактических данных смены"""
    
    def __init__(self, parent=None, shift_data=None, employee=None,
                 emp_manager=None, schedule_manager=None, violation_manager=None,
                 user_manager=None, notif_manager=None, audit_manager=None,
                 current_user=None):
        super().__init__(parent)
        self.shift_data = shift_data or {}
        self.employee = employee or {}
        self.emp_manager = emp_manager
        self.schedule_manager = schedule_manager
        self.violation_manager = violation_manager
        self.user_manager = user_manager
        self.notif_manager = notif_manager
        self.audit_manager = audit_manager
        self.current_user = current_user
        
        print("=" * 60)
        print("ИНИЦИАЛИЗАЦИЯ EditShiftDialog")
        print(f"shift_data ID: {self.shift_data.get('id')}")
        print(f"employee ID: {self.employee.get('id')}")
        print(f"emp_manager: {self.emp_manager is not None}")
        print(f"schedule_manager: {self.schedule_manager is not None}")
        print(f"violation_manager: {self.violation_manager is not None}")
        print(f"user_manager: {self.user_manager is not None}")
        print(f"notif_manager: {self.notif_manager is not None}")
        print(f"audit_manager: {self.audit_manager is not None}")
        print(f"current_user: {self.current_user is not None}")
        print("=" * 60)
        
        # Если violation_manager не передан, создаем его
        if self.violation_manager is None:
            from database.db_manager import ViolationManager
            self.violation_manager = ViolationManager()
            print("✅ Создан новый ViolationManager")
        
        self.setWindowTitle(f"Редактирование смены - {self.employee.get('fio', '')}")
        # ... остальной код        self.setModal(True)
        self.setMinimumWidth(650)
        self.setMaximumWidth(900)
        self.setMinimumHeight(600)
        self.setMaximumHeight(800)
        
        # Основной layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # Создаем прокручиваемую область
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        # Контейнер для прокручиваемого содержимого
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(5, 5, 5, 5)
        scroll_layout.setSpacing(10)
        
        # Информация о сотруднике и дате
        info_frame = QFrame()
        info_frame.setStyleSheet("""
            QFrame {
                background-color: #e8f4fd;
                border: 2px solid #3498db;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        info_layout = QVBoxLayout(info_frame)
        info_layout.setContentsMargins(10, 10, 10, 10)
        
        info_text = (
            f"<b>Сотрудник:</b> {self.employee.get('fio', '')}<br>"
            f"<b>Дата:</b> {self.shift_data.get('work_date', '')}<br>"
            f"<b>Должность:</b> {self.employee.get('position_name', '')}<br>"
            f"<b>Подразделение:</b> {self.employee.get('department_name', '')}"
        )
        info_label = QLabel(info_text)
        info_label.setStyleSheet("font-size: 13px;")
        info_label.setWordWrap(True)
        info_layout.addWidget(info_label)
        
        scroll_layout.addWidget(info_frame)
        
        # Группа планового времени
        planned_group = QGroupBox("Плановое время")
        planned_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 13px;
                margin-top: 5px;
            }
        """)
        planned_layout = QFormLayout(planned_group)
        planned_layout.setContentsMargins(10, 15, 10, 10)
        planned_layout.setSpacing(8)
        
        self.planned_start_label = QLabel(self.shift_data.get('planned_start_time', ''))
        self.planned_start_label.setStyleSheet("font-size: 13px; color: #2c3e50;")
        self.planned_end_label = QLabel(self.shift_data.get('planned_end_time', ''))
        self.planned_end_label.setStyleSheet("font-size: 13px; color: #2c3e50;")
        
        planned_layout.addRow("Начало:", self.planned_start_label)
        planned_layout.addRow("Окончание:", self.planned_end_label)
        
        scroll_layout.addWidget(planned_group)
        
        # Группа фактического времени
        actual_group = QGroupBox("Фактическое время")
        actual_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 13px;
                margin-top: 5px;
            }
        """)
        actual_layout = QFormLayout(actual_group)
        actual_layout.setContentsMargins(10, 15, 10, 10)
        actual_layout.setSpacing(8)
        
        # Фактическое начало
        self.actual_start_edit = QDateTimeEdit()
        self.actual_start_edit.setCalendarPopup(True)
        self.actual_start_edit.setDisplayFormat("dd.MM.yyyy HH:mm:ss")
        self.actual_start_edit.setStyleSheet("""
            QDateTimeEdit {
                padding: 4px;
                font-size: 13px;
                border: 1px solid #dee2e6;
                border-radius: 4px;
            }
        """)
        actual_layout.addRow("Фактическое начало:", self.actual_start_edit)
        
        # Фактическое окончание
        self.actual_end_edit = QDateTimeEdit()
        self.actual_end_edit.setCalendarPopup(True)
        self.actual_end_edit.setDisplayFormat("dd.MM.yyyy HH:mm:ss")
        self.actual_end_edit.setStyleSheet("""
            QDateTimeEdit {
                padding: 4px;
                font-size: 13px;
                border: 1px solid #dee2e6;
                border-radius: 4px;
            }
        """)
        actual_layout.addRow("Фактическое окончание:", self.actual_end_edit)
        
        # Кнопки управления временем (в две строки)
        time_buttons_layout1 = QHBoxLayout()
        time_buttons_layout1.setSpacing(5)
        
        self.clear_start_btn = QPushButton("Очистить начало")
        self.clear_start_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 10px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        self.clear_start_btn.clicked.connect(self.clear_start_time)
        time_buttons_layout1.addWidget(self.clear_start_btn)
        
        self.clear_end_btn = QPushButton("Очистить окончание")
        self.clear_end_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 10px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        self.clear_end_btn.clicked.connect(self.clear_end_time)
        time_buttons_layout1.addWidget(self.clear_end_btn)
        
        actual_layout.addRow("", time_buttons_layout1)
        
        time_buttons_layout2 = QHBoxLayout()
        time_buttons_layout2.setSpacing(5)
        
        self.set_now_start_btn = QPushButton("Текущее как начало")
        self.set_now_start_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 10px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        self.set_now_start_btn.clicked.connect(self.set_now_as_start)
        time_buttons_layout2.addWidget(self.set_now_start_btn)
        
        self.set_now_end_btn = QPushButton("Текущее как окончание")
        self.set_now_end_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 10px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        self.set_now_end_btn.clicked.connect(self.set_now_as_end)
        time_buttons_layout2.addWidget(self.set_now_end_btn)
        
        actual_layout.addRow("", time_buttons_layout2)
        
        # Отображаем расчет часов
        self.hours_display = QLabel("Отработано часов: —")
        self.hours_display.setStyleSheet("""
            font-size: 13px;
            font-weight: bold;
            color: #27ae60;
            padding: 8px;
            background-color: #f0f9f0;
            border: 1px solid #27ae60;
            border-radius: 4px;
            margin-top: 5px;
        """)
        actual_layout.addRow("", self.hours_display)
        
        scroll_layout.addWidget(actual_group)
        
        # Группа вычетов
        deductions_group = QGroupBox("Вычеты из премии по смене")
        deductions_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 13px;
                margin-top: 5px;
            }
        """)
        deductions_layout = QVBoxLayout(deductions_group)
        deductions_layout.setContentsMargins(10, 15, 10, 10)
        deductions_layout.setSpacing(8)
        
        # Таблица существующих вычетов
        self.deductions_table = QTableWidget()
        self.deductions_table.setColumnCount(4)
        self.deductions_table.setHorizontalHeaderLabels(["Тип", "Сумма", "Комментарий", "Действия"])
        self.deductions_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.deductions_table.setMaximumHeight(120)
        self.deductions_table.setStyleSheet("font-size: 12px;")
        deductions_layout.addWidget(self.deductions_table)
        
        # Добавление нового вычета
        add_deduction_layout = QHBoxLayout()
        add_deduction_layout.setSpacing(5)
        
        self.deduction_type_combo = QComboBox()
        deduction_types = [
            ('lateness', 'Опоздание'),
            ('early_departure', 'Ранний уход'),
            ('missing_exit', 'Неотмеченный выход'),
            ('no_show', 'Неявка'),
            ('other', 'Другое')
        ]
        for type_value, type_name in deduction_types:
            self.deduction_type_combo.addItem(type_name, type_value)
        self.deduction_type_combo.setStyleSheet("font-size: 12px; padding: 3px;")
        add_deduction_layout.addWidget(QLabel("Тип:"))
        add_deduction_layout.addWidget(self.deduction_type_combo)
        
        self.deduction_amount = QDoubleSpinBox()
        self.deduction_amount.setRange(0, 100000)
        self.deduction_amount.setSuffix(" ₽")
        self.deduction_amount.setValue(500)
        self.deduction_amount.setStyleSheet("font-size: 12px; padding: 3px;")
        add_deduction_layout.addWidget(QLabel("Сумма:"))
        add_deduction_layout.addWidget(self.deduction_amount)
        
        deductions_layout.addLayout(add_deduction_layout)
        
        self.deduction_comment = QLineEdit()
        self.deduction_comment.setPlaceholderText("Комментарий к вычету")
        self.deduction_comment.setStyleSheet("font-size: 12px; padding: 5px;")
        deductions_layout.addWidget(self.deduction_comment)
        
        add_deduction_btn = QPushButton("➕ Добавить вычет")
        add_deduction_btn.setStyleSheet("""
            QPushButton {
                background-color: #e67e22;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #d35400;
            }
        """)
        add_deduction_btn.clicked.connect(self.add_deduction)
        deductions_layout.addWidget(add_deduction_btn)
        
        scroll_layout.addWidget(deductions_group)
        
        # Комментарий к изменению
        comment_group = QGroupBox("Комментарий к изменению")
        comment_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 13px;
                margin-top: 5px;
            }
        """)
        comment_layout = QVBoxLayout(comment_group)
        comment_layout.setContentsMargins(10, 15, 10, 10)
        
        self.change_comment = QTextEdit()
        self.change_comment.setPlaceholderText("Укажите причину изменения (обязательно)")
        self.change_comment.setMaximumHeight(60)
        self.change_comment.setStyleSheet("font-size: 12px;")
        comment_layout.addWidget(self.change_comment)
        
        scroll_layout.addWidget(comment_group)
        
        # Устанавливаем контейнер в прокручиваемую область
        scroll.setWidget(scroll_content)
        main_layout.addWidget(scroll)
        
        # Кнопки внизу (всегда видимы)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.validate_and_save)
        buttons.rejected.connect(self.reject)
        buttons.setStyleSheet("padding: 8px;")
        
        main_layout.addWidget(buttons)
        
        # Подключаем сигналы изменения времени
        self.actual_start_edit.dateTimeChanged.connect(self.update_hours_display)
        self.actual_end_edit.dateTimeChanged.connect(self.update_hours_display)
        
        self.load_data()
    
    def load_data(self):
        """Загрузка данных смены в форму"""
        # Устанавливаем фактическое время, если есть
        if self.shift_data.get('actual_start_time'):
            try:
                start_dt = datetime.fromisoformat(self.shift_data['actual_start_time'])
                self.actual_start_edit.setDateTime(QDateTime(
                    start_dt.year, start_dt.month, start_dt.day,
                    start_dt.hour, start_dt.minute, start_dt.second
                ))
            except:
                pass
        
        if self.shift_data.get('actual_end_time'):
            try:
                end_dt = datetime.fromisoformat(self.shift_data['actual_end_time'])
                self.actual_end_edit.setDateTime(QDateTime(
                    end_dt.year, end_dt.month, end_dt.day,
                    end_dt.hour, end_dt.minute, end_dt.second
                ))
            except:
                pass
        
        # Загружаем вычеты по этой смене
        self.load_deductions()
        
        # Обновляем отображение часов
        self.update_hours_display()
    
    def load_deductions(self):
        """Загрузка вычетов по этой смене"""
        if not self.violation_manager or not self.shift_data.get('id'):
            print("Нет violation_manager или ID смены")
            self.deductions_table.setRowCount(0)
            return
        
        try:
            print(f"Загрузка вычетов для смены ID: {self.shift_data['id']}")
            
            # Проверяем, что violation_manager работает
            test_query = self.violation_manager.execute_query("SELECT 1;")
            print(f"Тест violation_manager: {test_query}")
            
            violations = self.violation_manager.execute_query("""
                SELECT * FROM violations 
                WHERE schedule_id = ? 
                ORDER BY created_at DESC;
            """, (self.shift_data['id'],))
            
            print(f"Найдено вычетов: {len(violations)}")
            self.deductions_table.setRowCount(len(violations))
            
            type_names = {
                'lateness': 'Опоздание',
                'early_departure': 'Ранний уход',
                'missing_exit': 'Неотмеченный выход',
                'no_show': 'Неявка',
                'other': 'Другое'
            }
            
            for row, v in enumerate(violations):
                v_type = type_names.get(v['violation_type'], v['violation_type'])
                self.deductions_table.setItem(row, 0, QTableWidgetItem(v_type))
                
                amount_item = QTableWidgetItem(f"{v['penalty_amount']:.2f} ₽")
                if v['penalty_amount'] > 0:
                    amount_item.setForeground(QColor(255, 0, 0))
                self.deductions_table.setItem(row, 1, amount_item)
                
                self.deductions_table.setItem(row, 2, QTableWidgetItem(v.get('comment', '')))
                
                # Кнопка удаления вычета
                delete_btn = QPushButton("✖")
                delete_btn.setFixedSize(24, 24)
                delete_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #e74c3c;
                        color: white;
                        border: none;
                        border-radius: 12px;
                        font-weight: bold;
                        font-size: 12px;
                    }
                    QPushButton:hover {
                        background-color: #c0392b;
                    }
                """)
                delete_btn.clicked.connect(lambda checked, vid=v['id']: self.delete_deduction(vid))
                
                self.deductions_table.setCellWidget(row, 3, delete_btn)
                
        except Exception as e:
            print(f"Ошибка загрузки вычетов: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить вычеты: {str(e)}")

    def update_hours_display(self):
        """Обновить отображение отработанных часов"""
        if (self.actual_start_edit.dateTime().isValid() and 
            self.actual_end_edit.dateTime().isValid()):
            start_dt = self.actual_start_edit.dateTime().toPyDateTime()
            end_dt = self.actual_end_edit.dateTime().toPyDateTime()
            
            if end_dt > start_dt:
                hours = (end_dt - start_dt).total_seconds() / 3600
                self.hours_display.setText(f"Отработано часов: {hours:.2f}")
                
                # Получаем ставку и рассчитываем заработок
                rate = self.emp_manager.get_current_rate(
                    self.employee['id'], 
                    datetime.strptime(self.shift_data['work_date'], '%Y-%m-%d').date()
                )
                if rate:
                    earned = hours * rate
                    total_deductions = self.get_total_deductions()
                    net = earned - total_deductions
                    self.hours_display.setText(
                        f"Отработано часов: {hours:.2f} | "
                        f"Ставка: {rate:.2f} ₽/ч | "
                        f"Начислено: {earned:.2f} ₽ | "
                        f"Вычеты: {total_deductions:.2f} ₽ | "
                        f"ИТОГО: {net:.2f} ₽"
                    )
            else:
                self.hours_display.setText("Ошибка: время окончания раньше времени начала")
        else:
            self.hours_display.setText("Отработано часов: —")
    
    def get_total_deductions(self):
        """Получить общую сумму вычетов по смене"""
        total = 0
        for row in range(self.deductions_table.rowCount()):
            item = self.deductions_table.item(row, 1)
            if item:
                try:
                    total += float(item.text().replace(' ₽', ''))
                except:
                    pass
        return total
    
    def clear_start_time(self):
        """Очистить время начала"""
        self.actual_start_edit.clear()
        self.update_hours_display()
    
    def clear_end_time(self):
        """Очистить время окончания"""
        self.actual_end_edit.clear()
        self.update_hours_display()
    
    def set_now_as_start(self):
        """Установить текущее время как начало"""
        now = QDateTime.currentDateTime()
        self.actual_start_edit.setDateTime(now)
    
    def set_now_as_end(self):
        """Установить текущее время как окончание"""
        now = QDateTime.currentDateTime()
        self.actual_end_edit.setDateTime(now)
    
    def add_deduction(self):
        """Добавить новый вычет"""
        if not self.change_comment.toPlainText().strip():
            QMessageBox.warning(self, "Ошибка", "Добавьте комментарий к изменению")
            return
        
        try:
            deduction_type = self.deduction_type_combo.currentData()
            amount = self.deduction_amount.value()
            comment = self.deduction_comment.text().strip()
            
            if amount <= 0:
                QMessageBox.warning(self, "Ошибка", "Укажите сумму вычета больше 0")
                return
            
            # Проверяем, что смена существует и у нее есть ID
            if not self.shift_data or not self.shift_data.get('id'):
                QMessageBox.critical(self, "Ошибка", "Не удалось определить смену")
                return
            
            # Проверяем, что есть данные сотрудника
            if not self.employee or not self.employee.get('id'):
                QMessageBox.critical(self, "Ошибка", "Не удалось определить сотрудника")
                return
            
            # Проверяем, что violation_manager существует
            if not self.violation_manager:
                QMessageBox.critical(self, "Ошибка", "violation_manager не инициализирован")
                return
            
            print("=" * 60)
            print("ДОБАВЛЕНИЕ ВЫЧЕТА ИЗ GUI")
            print(f"Смена ID: {self.shift_data['id']}")
            print(f"Сотрудник ID: {self.employee['id']}")  # Теперь это правильный ID
            print(f"Тип: {deduction_type}")
            print(f"Сумма: {amount}")
            print(f"Комментарий: {comment}")
            print(f"Дата смены: {self.shift_data['work_date']}")
            
            # Преобразуем дату
            try:
                violation_date = datetime.strptime(self.shift_data['work_date'], '%Y-%m-%d').date()
                print(f"Преобразованная дата: {violation_date}")
            except Exception as e:
                print(f"Ошибка преобразования даты: {e}")
                QMessageBox.critical(self, "Ошибка", f"Неверный формат даты: {self.shift_data['work_date']}")
                return
            
            full_comment = f"{comment} (добавлено {self.current_user.get('fio', 'администратором')})"
            
            # Добавляем вычет
            deduction_id = self.violation_manager.add_violation(
                emp_id=self.employee['id'],  # Используем правильный ID сотрудника
                violation_type=deduction_type,
                violation_date=violation_date,
                penalty=amount,
                schedule_id=self.shift_data['id'],
                comment=full_comment
            )
            
            print(f"Результат add_violation: {deduction_id}")
            
            if deduction_id and deduction_id > 0:
                QMessageBox.information(self, "Успешно", "Вычет добавлен")
                self.deduction_comment.clear()
                self.load_deductions()
                self.update_hours_display()
                
                # Логируем действие
                if self.audit_manager and self.current_user:
                    self.audit_manager.log_action(
                        user_id=self.current_user['id'],
                        action='ADD_DEDUCTION_MANUAL',
                        entity_type='violation',
                        entity_id=deduction_id,
                        new_values={
                            'employee_id': self.employee['id'],
                            'schedule_id': self.shift_data['id'],
                            'deduction_type': deduction_type,
                            'amount': amount,
                            'comment': comment
                        }
                    )
            else:
                QMessageBox.critical(self, "Ошибка", f"Не удалось добавить вычет (БД вернула {deduction_id})")
                
        except Exception as e:
            print(f"❌ Ошибка в add_deduction: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "Ошибка", f"Не удалось добавить вычет: {str(e)}")
            
    def delete_deduction(self, deduction_id):
        """Удалить вычет"""
        if not self.change_comment.toPlainText().strip():
            QMessageBox.warning(self, "Ошибка", "Добавьте комментарий к изменению")
            return
        
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            "Вы уверены, что хотите удалить этот вычет?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                # Получаем информацию о вычете перед удалением для лога
                deduction = self.violation_manager.execute_query(
                    "SELECT * FROM violations WHERE id = ?;", (deduction_id,)
                )
                
                # Удаляем вычет
                self.violation_manager.execute_update(
                    "DELETE FROM violations WHERE id = ?;", (deduction_id,)
                )
                
                QMessageBox.information(self, "Успешно", "Вычет удален")
                self.load_deductions()
                self.update_hours_display()
                
                # Логируем действие
                if self.audit_manager and self.current_user and deduction:
                    self.audit_manager.log_action(
                        user_id=self.current_user['id'],
                        action='DELETE_DEDUCTION_MANUAL',
                        entity_type='violation',
                        entity_id=deduction_id,
                        old_values=dict(deduction[0])
                    )
                
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить вычет: {str(e)}")
    
    def validate_and_save(self):
        """Проверка и сохранение изменений"""
        comment = self.change_comment.toPlainText().strip()
        if not comment:
            QMessageBox.warning(self, "Ошибка", "Добавьте комментарий к изменению")
            return
        
        # Собираем старые данные для сравнения
        old_data = {
            'actual_start_time': self.shift_data.get('actual_start_time'),
            'actual_end_time': self.shift_data.get('actual_end_time')
        }
        
        # Получаем новые данные
        new_data = {}
        changes = []
        
        # Фактическое начало
        if self.actual_start_edit.dateTime().isValid():
            start_dt = self.actual_start_edit.dateTime().toPyDateTime()
            new_data['actual_start_time'] = start_dt.isoformat()
            if old_data['actual_start_time'] != new_data['actual_start_time']:
                changes.append('время прихода')
        else:
            new_data['actual_start_time'] = None
            if old_data['actual_start_time'] is not None:
                changes.append('время прихода (очищено)')
        
        # Фактическое окончание
        if self.actual_end_edit.dateTime().isValid():
            end_dt = self.actual_end_edit.dateTime().toPyDateTime()
            new_data['actual_end_time'] = end_dt.isoformat()
            if old_data['actual_end_time'] != new_data['actual_end_time']:
                changes.append('время ухода')
        else:
            new_data['actual_end_time'] = None
            if old_data['actual_end_time'] is not None:
                changes.append('время ухода (очищено)')
        
        # Проверяем, были ли изменения во времени
        time_changed = (old_data['actual_start_time'] != new_data['actual_start_time'] or 
                       old_data['actual_end_time'] != new_data['actual_end_time'])
        
        if not time_changed and self.deductions_table.rowCount() == self.get_original_deductions():
            self.accept()
            return        
        # Сохраняем изменения
        try:
            # Обновляем фактические времена в расписании, если они изменились
            if time_changed:
                if new_data['actual_start_time'] is not None:
                    self.schedule_manager.mark_attendance(
                        self.shift_data['id'],
                        start_dt,
                        True
                    )
                else:
                    self.schedule_manager.execute_update("""
                        UPDATE planned_work_schedule 
                        SET actual_start_time = NULL 
                        WHERE id = ?;
                    """, (self.shift_data['id'],))
                
                if new_data['actual_end_time'] is not None:
                    self.schedule_manager.mark_attendance(
                        self.shift_data['id'],
                        end_dt,
                        False
                    )
                else:
                    self.schedule_manager.execute_update("""
                        UPDATE planned_work_schedule 
                        SET actual_end_time = NULL 
                        WHERE id = ?;
                    """, (self.shift_data['id'],))
                
                self.schedule_manager.calculate_earnings(self.shift_data['id'])
            
            # Логируем действие
            if self.audit_manager and self.current_user:
                changes_str = ", ".join(changes) if changes else "изменены вычеты"
                self.audit_manager.log_action(
                    user_id=self.current_user['id'],
                    action='EDIT_SHIFT_MANUAL',
                    entity_type='schedule',
                    entity_id=self.shift_data['id'],
                    old_values={'changes': changes_str},
                    new_values={'comment': comment, 'changed_by': self.current_user.get('fio')}
                )
            
            # Отправляем уведомление руководителю
            self.notify_manager(changes_str if changes else "вычеты", comment)
            
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить изменения: {str(e)}")
    
    def get_original_deductions(self) -> int:
        """Получить количество исходных вычетов"""
        if not self.violation_manager or not self.shift_data.get('id'):
            return 0
        try:
            result = self.violation_manager.execute_query(
                "SELECT COUNT(*) as count FROM violations WHERE schedule_id = ?;",
                (self.shift_data['id'],)
            )
            count = result[0]['count'] if result else 0
            print(f"get_original_deductions: {count}")
            return count
        except Exception as e:
            print(f"Ошибка в get_original_deductions: {e}")
            return 0
            
    def notify_manager(self, changes, comment):
        """Отправить уведомление руководителю об изменениях"""
        try:
            if not self.notif_manager or not self.current_user:
                return
            
            # Находим руководителя сотрудника
            manager_query = """
                SELECT u.* FROM users u
                JOIN employees e ON u.employee_id = e.id
                WHERE e.department_id = ? AND u.role = 'manager';
            """
            managers = self.user_manager.execute_query(
                manager_query, 
                (self.employee.get('department_id'),)
            )
            
            if not managers:
                managers = self.user_manager.execute_query("""
                    SELECT * FROM users WHERE role IN ('hr', 'admin');
                """)
            
            if not managers:
                return
            
            # Формируем сообщение
            message = (
                f"🔄 Ручное изменение данных смены\n"
                f"👤 Сотрудник: {self.employee['fio']}\n"
                f"📅 Дата: {self.shift_data['work_date']}\n"
                f"✏️ Изменено: {changes}\n"
                f"💬 Комментарий: {comment}\n"
                f"👤 Изменил: {self.current_user.get('fio', 'Неизвестно')}"
            )
            
            for manager in managers:
                self.notif_manager.add_notification(
                    manager['id'],
                    'info',
                    message
                )
                
        except Exception as e:
            print(f"Ошибка при отправке уведомления: {e}")