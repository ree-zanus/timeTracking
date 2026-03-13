# ui/reports_page.py
from pathlib import Path
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTableWidget, QTableWidgetItem,
                             QHeaderView, QComboBox, QDateEdit, QFrame,
                             QMessageBox, QGroupBox, QGridLayout, QFileDialog,
                             QDialog, QDialogButtonBox)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QColor, QFont
from datetime import datetime, date, timedelta
from typing import Dict, Optional, List
import pandas as pd
import os


class ReportsPage(QWidget):
    """Страница отчетов"""
    
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.emp_manager = main_window.emp_manager
        self.schedule_manager = main_window.schedule_manager
        self.violation_manager = main_window.violation_manager
        self.role = main_window.role
        self.settings_manager = main_window.settings_manager
        
        self.init_ui()
        self.load_employees()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # Заголовок
        title = QLabel("Отчеты по сотрудникам")
        title.setStyleSheet("""
            font-size: 28px;
            font-weight: bold;
            color: #2c3e50;
            margin-bottom: 20px;
        """)
        layout.addWidget(title)
        
        # Панель фильтров
        filter_frame = QFrame()
        filter_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        filter_layout = QGridLayout(filter_frame)
        
        # Выбор периода
        filter_layout.addWidget(QLabel("Период:"), 0, 0)
        
        self.period_start = QDateEdit()
        self.period_start.setCalendarPopup(True)
        self.period_start.setDate(QDate.currentDate().addMonths(-1))
        filter_layout.addWidget(self.period_start, 0, 1)
        
        filter_layout.addWidget(QLabel("по"), 0, 2)
        
        self.period_end = QDateEdit()
        self.period_end.setCalendarPopup(True)
        self.period_end.setDate(QDate.currentDate())
        filter_layout.addWidget(self.period_end, 0, 3)
        
        # Выбор сотрудника
        filter_layout.addWidget(QLabel("Сотрудник:"), 1, 0)
        
        self.employee_combo = QComboBox()
        self.employee_combo.addItem("Все сотрудники", None)
        self.employee_combo.currentIndexChanged.connect(self.load_report_data)
        filter_layout.addWidget(self.employee_combo, 1, 1, 1, 3)
        
        # Кнопки действий
        btn_layout = QHBoxLayout()
        
        self.refresh_btn = QPushButton("Обновить")
        self.refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        self.refresh_btn.clicked.connect(self.load_report_data)
        btn_layout.addWidget(self.refresh_btn)
        
        self.calc_btn = QPushButton("Рассчитать ведомость")
        self.calc_btn.setStyleSheet("""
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
        self.calc_btn.clicked.connect(self.show_payroll)
        btn_layout.addWidget(self.calc_btn)
        
        self.export_btn = QPushButton("Экспорт в Excel")
        self.export_btn.setStyleSheet("""
            QPushButton {
                background-color: #f39c12;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #e67e22;
            }
        """)
        self.export_btn.clicked.connect(self.export_to_excel)
        btn_layout.addWidget(self.export_btn)
        
        filter_layout.addLayout(btn_layout, 2, 0, 1, 4)
        
        layout.addWidget(filter_frame)
        
        # Таблица с данными
        self.report_table = QTableWidget()
        self.report_table.setColumnCount(8)
        self.report_table.setHorizontalHeaderLabels([
            "Сотрудник", "Отдел", "Должность", "Ставка",
            "Отработано дней", "Отработано часов", "Вычеты из премии", "К выплате"
        ])
        self.report_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.report_table.setStyleSheet("""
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
        """)
        layout.addWidget(self.report_table)
        
        # Итоговая информация
        summary_frame = QFrame()
        summary_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        summary_layout = QHBoxLayout(summary_frame)
        
        self.total_employees_label = QLabel("Сотрудников: 0")
        self.total_employees_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #2c3e50;")
        summary_layout.addWidget(self.total_employees_label)
        
        self.total_hours_label = QLabel("Всего часов: 0")
        self.total_hours_label.setStyleSheet("font-size: 14px; color: #3498db;")
        summary_layout.addWidget(self.total_hours_label)
        
        self.total_payment_label = QLabel("Всего к выплате: 0 ₽")
        self.total_payment_label.setStyleSheet("font-size: 14px; color: #27ae60; font-weight: bold;")
        summary_layout.addWidget(self.total_payment_label)
        
        self.total_deductions_label = QLabel("Вычетов из премии: 0 ₽")
        self.total_deductions_label.setStyleSheet("font-size: 14px; color: #e74c3c;")
        summary_layout.addWidget(self.total_deductions_label)
        
        summary_layout.addStretch()
        
        layout.addWidget(summary_frame)
    
    def load_employees(self):
        """Загрузка списка сотрудников"""
        try:
            employees = self.emp_manager.get_all_with_details()
            self.employee_combo.clear()
            self.employee_combo.addItem("Все сотрудники", None)
            for emp in employees:
                self.employee_combo.addItem(
                    f"{emp['fio']} ({emp.get('department_name', '')})", 
                    emp['id']
                )
        except Exception as e:
            print(f"Ошибка загрузки сотрудников: {e}")
    
    def load_report_data(self):
        """Загрузка данных для отчета"""
        try:
            start = self.period_start.date().toPyDate()
            end = self.period_end.date().toPyDate()
            selected_emp_id = self.employee_combo.currentData()
            
            if selected_emp_id:
                # Отчет по одному сотруднику
                emp = self.emp_manager.get_employee_details(selected_emp_id)
                employees = [emp] if emp else []
            else:
                # Отчет по всем сотрудникам
                employees = self.emp_manager.get_all_with_details()
            
            report_data = []
            total_hours = 0
            total_payment = 0
            total_deductions = 0
            
            for emp in employees:
                if not emp:
                    continue
                
                print(f"\nОбработка сотрудника: {emp['fio']}")
                print(f"  Данные из emp: {emp.get('current_hourly_rate')}")
                
                # Получаем график сотрудника за период
                schedules = self.schedule_manager.get_for_employee(
                    emp['id'], start, end
                )
                
                # Получаем нарушения за период
                violations = self.violation_manager.get_for_employee(
                    emp['id'], start, end
                )
                
                # Получаем часовую ставку - ИСПРАВЛЕНО
                # Сначала пробуем получить из employee_rates через отдельный запрос
                rate_query = """
                    SELECT hourly_rate FROM employee_rates
                    WHERE employee_id = ? 
                      AND effective_from <= ?
                      AND (effective_to IS NULL OR effective_to >= ?)
                    ORDER BY effective_from DESC LIMIT 1;
                """
                rate_result = self.emp_manager.execute_query(
                    rate_query, 
                    (emp['id'], end.isoformat(), end.isoformat())
                )
                
                if rate_result:
                    hourly_rate = rate_result[0]['hourly_rate']
                    print(f"  Найдена индивидуальная ставка: {hourly_rate}")
                else:
                    # Если нет индивидуальной, берем из должности
                    hourly_rate = emp.get('base_hourly_rate', 0)
                    print(f"  Используем базовую ставку из должности: {hourly_rate}")
                
                # Рассчитываем показатели
                worked_days = 0
                worked_hours = 0.0
                deductions_sum = 0.0
                
                for s in schedules:
                    if s.get('actual_start_time') and s.get('actual_end_time'):
                        worked_days += 1
                        try:
                            start_time = datetime.fromisoformat(s['actual_start_time'])
                            end_time = datetime.fromisoformat(s['actual_end_time'])
                            hours = (end_time - start_time).total_seconds() / 3600
                            worked_hours += hours
                        except (ValueError, TypeError):
                            worked_hours += s.get('hours_worked', 0)
                    
                    # Учитываем вычеты из премии за эту смену
                    deductions_sum += s.get('bonus_deduction', 0)
                
                # Добавляем вычеты из нарушений
                for v in violations:
                    if v.get('penalty_amount'):
                        deductions_sum += v.get('penalty_amount', 0)
                
                # Расчет к выплате: часы * ставка (вычеты из премии, не из оклада)
                accruals = worked_hours * hourly_rate
                payment = accruals  # Оклад за отработанные часы
                
                report_data.append({
                    'employee': emp,
                    'worked_days': worked_days,
                    'worked_hours': round(worked_hours, 2),
                    'deductions': round(deductions_sum, 2),
                    'payment': round(payment, 2),
                    'hourly_rate': hourly_rate
                })
                
                total_hours += worked_hours
                total_payment += payment
                total_deductions += deductions_sum
                
                print(f"  Итог: дней={worked_days}, часов={worked_hours:.2f}, вычеты={deductions_sum:.2f}, ставка={hourly_rate}, к выплате={payment:.2f}")
            
            # Обновляем таблицу
            self.report_table.setRowCount(len(report_data))
            
            for row, data in enumerate(report_data):
                emp = data['employee']
                
                self.report_table.setItem(row, 0, QTableWidgetItem(emp['fio']))
                self.report_table.setItem(row, 1, QTableWidgetItem(emp.get('department_name', '-')))
                self.report_table.setItem(row, 2, QTableWidgetItem(emp.get('position_name', '-')))
                self.report_table.setItem(row, 3, QTableWidgetItem(f"{data['hourly_rate']:.2f} ₽"))
                self.report_table.setItem(row, 4, QTableWidgetItem(str(data['worked_days'])))
                self.report_table.setItem(row, 5, QTableWidgetItem(f"{data['worked_hours']:.2f}"))
                
                deductions_item = QTableWidgetItem(f"{data['deductions']:.2f} ₽")
                if data['deductions'] > 0:
                    deductions_item.setForeground(QColor(255, 0, 0))
                self.report_table.setItem(row, 6, deductions_item)
                
                payment_item = QTableWidgetItem(f"{data['payment']:.2f} ₽")
                if data['payment'] > 0:
                    payment_item.setForeground(QColor(0, 128, 0))
                self.report_table.setItem(row, 7, payment_item)
            
            # Обновляем итоги
            self.total_employees_label.setText(f"Сотрудников: {len(report_data)}")
            self.total_hours_label.setText(f"Всего часов: {total_hours:.2f}")
            self.total_payment_label.setText(f"Всего к выплате: {total_payment:.2f} ₽")
            self.total_deductions_label.setText(f"Вычетов из премии: {total_deductions:.2f} ₽")
            
        except Exception as e:
            print(f"Ошибка в load_report_data: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить отчет: {str(e)}")
                
    def show_payroll(self):
        """Показать расчетную ведомость"""
        try:
            start = self.period_start.date().toPyDate()
            end = self.period_end.date().toPyDate()
            
            dialog = PayrollDialog(self, start, end, self.emp_manager, 
                                   self.schedule_manager, self.violation_manager,
                                   self.settings_manager)
            dialog.exec()
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось создать ведомость: {str(e)}")
    
    def export_to_excel(self):
        """Экспорт отчета в Excel"""
        try:
            file_path, _ = QFileDialog.getSaveFileName(
                self, 
                "Сохранить отчет", 
                f"отчет_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                "Excel Files (*.xlsx)"
            )
            
            if not file_path:
                return
            
            data = []
            for row in range(self.report_table.rowCount()):
                row_data = []
                for col in range(self.report_table.columnCount()):
                    item = self.report_table.item(row, col)
                    row_data.append(item.text() if item else "")
                data.append(row_data)
            
            columns = [
                "Сотрудник", "Отдел", "Должность", "Ставка",
                "Отработано дней", "Отработано часов", "Вычеты из премии", "К выплате"
            ]
            df = pd.DataFrame(data, columns=columns)
            
            total_row = pd.DataFrame({
                "Сотрудник": ["ИТОГО:"],
                "Отдел": [""],
                "Должность": [""],
                "Ставка": [""],
                "Отработано дней": [""],
                "Отработано часов": [self.total_hours_label.text().split(": ")[1]],
                "Вычеты из премии": [self.total_deductions_label.text().split(": ")[1]],
                "К выплате": [self.total_payment_label.text().split(": ")[1]]
            })
            df = pd.concat([df, total_row], ignore_index=True)
            
            df.to_excel(file_path, index=False)
            
            QMessageBox.information(self, "Успешно", f"Отчет сохранен: {file_path}")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось экспортировать отчет: {str(e)}")


class PayrollDialog(QDialog):
    """Диалог с расчетной ведомостью"""
    
    def __init__(self, parent=None, start_date=None, end_date=None,
                 emp_manager=None, schedule_manager=None, violation_manager=None,
                 settings_manager=None):
        super().__init__(parent)
        self.start_date = start_date
        self.end_date = end_date
        self.emp_manager = emp_manager
        self.schedule_manager = schedule_manager
        self.violation_manager = violation_manager
        self.settings_manager = settings_manager
        
        self.setWindowTitle(f"Расчетная ведомость за период {start_date.strftime('%d.%m.%Y')} - {end_date.strftime('%d.%m.%Y')}")
        self.setModal(True)
        self.setMinimumSize(1000, 600)
        self.init_ui()
        self.load_data()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        title = QLabel("Расчетная ведомость")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #2c3e50; margin-bottom: 10px;")
        layout.addWidget(title)
        
        self.table = QTableWidget()
        self.table.setColumnCount(10)  # Увеличиваем количество колонок
        self.table.setHorizontalHeaderLabels([
            "Сотрудник", "Отдел", "Должность", "Ставка",
            "Отработано дней", "Отработано часов", "Начислено за часы",
            "Вычеты из премии", "Премия", "К выплате"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setStyleSheet("""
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
        """)
        layout.addWidget(self.table)
        
        summary_frame = QFrame()
        summary_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        summary_layout = QHBoxLayout(summary_frame)
        
        self.total_employees = QLabel("Сотрудников: 0")
        self.total_employees.setStyleSheet("font-size: 14px; font-weight: bold;")
        summary_layout.addWidget(self.total_employees)
        
        self.total_hours = QLabel("Всего часов: 0")
        self.total_hours.setStyleSheet("font-size: 14px; color: #3498db;")
        summary_layout.addWidget(self.total_hours)
        
        self.total_accruals = QLabel("Всего начислено: 0 ₽")
        self.total_accruals.setStyleSheet("font-size: 14px; color: #27ae60;")
        summary_layout.addWidget(self.total_accruals)
        
        self.total_deductions = QLabel("Всего вычетов: 0 ₽")
        self.total_deductions.setStyleSheet("font-size: 14px; color: #e74c3c;")
        summary_layout.addWidget(self.total_deductions)
        
        self.total_bonus = QLabel("Премии: 0 ₽")
        self.total_bonus.setStyleSheet("font-size: 14px; color: #f39c12;")
        summary_layout.addWidget(self.total_bonus)
        
        self.total_payment = QLabel("ИТОГО к выплате: 0 ₽")
        self.total_payment.setStyleSheet("font-size: 16px; font-weight: bold; color: #2c3e50;")
        summary_layout.addWidget(self.total_payment)
        
        layout.addWidget(summary_frame)
        
        btn_layout = QHBoxLayout()
        
        export_btn = QPushButton("Экспорт в Excel")
        export_btn.setStyleSheet("""
            QPushButton {
                background-color: #f39c12;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #e67e22;
            }
        """)
        export_btn.clicked.connect(self.export_to_excel)
        btn_layout.addWidget(export_btn)
        
        close_btn = QPushButton("Закрыть")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #95a5a6;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #7f8c8d;
            }
        """)
        close_btn.clicked.connect(self.close)
        btn_layout.addWidget(close_btn)
        
        layout.addLayout(btn_layout)
    
    def load_data(self):
        """Загрузка данных для ведомости"""
        try:
            employees = self.emp_manager.get_all_with_details()
            
            data = []
            total_hours = 0
            total_accruals = 0
            total_deductions = 0
            total_bonus = 0
            total_payment = 0
            
            for emp in employees:
                schedules = self.schedule_manager.get_for_employee(
                    emp['id'], self.start_date, self.end_date
                )
                
                violations = self.violation_manager.get_for_employee(
                    emp['id'], self.start_date, self.end_date
                )
                
                hourly_rate = self.emp_manager.get_current_rate(emp['id'], self.start_date)
                if not hourly_rate:
                    hourly_rate = emp.get('base_hourly_rate', 0)
                
                # Базовая премия (можно настроить в админке)
                base_bonus = 5000  # Например, 5000 рублей базовой премии
                
                worked_days = 0
                worked_hours = 0.0
                deductions_sum = 0.0
                
                for s in schedules:
                    if s.get('actual_start_time') and s.get('actual_end_time'):
                        worked_days += 1
                        try:
                            start = datetime.fromisoformat(s['actual_start_time'])
                            end = datetime.fromisoformat(s['actual_end_time'])
                            hours = (end - start).total_seconds() / 3600
                            worked_hours += hours
                        except (ValueError, TypeError):
                            worked_hours += s.get('hours_worked', 0)
                    
                    deductions_sum += s.get('bonus_deduction', 0)
                
                for v in violations:
                    deductions_sum += v.get('penalty_amount', 0)
                
                accruals = worked_hours * hourly_rate
                bonus_after_deductions = max(0, base_bonus - deductions_sum)
                payment = accruals + bonus_after_deductions
                
                data.append({
                    'emp': emp,
                    'worked_days': worked_days,
                    'worked_hours': round(worked_hours, 2),
                    'accruals': round(accruals, 2),
                    'deductions': round(deductions_sum, 2),
                    'bonus': round(bonus_after_deductions, 2),
                    'payment': round(payment, 2),
                    'hourly_rate': hourly_rate
                })
                
                total_hours += worked_hours
                total_accruals += accruals
                total_deductions += deductions_sum
                total_bonus += bonus_after_deductions
                total_payment += payment
            
            self.table.setRowCount(len(data))
            
            for row, d in enumerate(data):
                emp = d['emp']
                
                self.table.setItem(row, 0, QTableWidgetItem(emp['fio']))
                self.table.setItem(row, 1, QTableWidgetItem(emp.get('department_name', '-')))
                self.table.setItem(row, 2, QTableWidgetItem(emp.get('position_name', '-')))
                self.table.setItem(row, 3, QTableWidgetItem(f"{d['hourly_rate']:.2f} ₽"))
                self.table.setItem(row, 4, QTableWidgetItem(str(d['worked_days'])))
                self.table.setItem(row, 5, QTableWidgetItem(f"{d['worked_hours']:.2f}"))
                
                accruals_item = QTableWidgetItem(f"{d['accruals']:.2f} ₽")
                accruals_item.setForeground(QColor(0, 128, 0))
                self.table.setItem(row, 6, accruals_item)
                
                deductions_item = QTableWidgetItem(f"{d['deductions']:.2f} ₽")
                if d['deductions'] > 0:
                    deductions_item.setForeground(QColor(255, 0, 0))
                self.table.setItem(row, 7, deductions_item)
                
                bonus_item = QTableWidgetItem(f"{d['bonus']:.2f} ₽")
                bonus_item.setForeground(QColor(255, 165, 0))
                self.table.setItem(row, 8, bonus_item)
                
                payment_item = QTableWidgetItem(f"{d['payment']:.2f} ₽")
                payment_item.setForeground(QColor(0, 0, 255))
                self.table.setItem(row, 9, payment_item)
            
            self.total_employees.setText(f"Сотрудников: {len(data)}")
            self.total_hours.setText(f"Всего часов: {total_hours:.2f}")
            self.total_accruals.setText(f"Всего начислено: {total_accruals:.2f} ₽")
            self.total_deductions.setText(f"Всего вычетов: {total_deductions:.2f} ₽")
            self.total_bonus.setText(f"Премии: {total_bonus:.2f} ₽")
            self.total_payment.setText(f"ИТОГО к выплате: {total_payment:.2f} ₽")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить данные: {str(e)}")
            import traceback
            traceback.print_exc()
    
    def export_to_excel(self):
        """Экспорт ведомости в Excel"""
        try:
            file_path, _ = QFileDialog.getSaveFileName(
                self, 
                "Сохранить ведомость", 
                f"ведомость_{self.start_date.strftime('%Y%m%d')}-{self.end_date.strftime('%Y%m%d')}.xlsx",
                "Excel Files (*.xlsx)"
            )
            
            if not file_path:
                return
            
            data = []
            for row in range(self.table.rowCount()):
                row_data = []
                for col in range(self.table.columnCount()):
                    item = self.table.item(row, col)
                    row_data.append(item.text() if item else "")
                data.append(row_data)
            
            columns = [
                "Сотрудник", "Отдел", "Должность", "Ставка",
                "Отработано дней", "Отработано часов", "Начислено за часы",
                "Вычеты из премии", "Премия", "К выплате"
            ]
            df = pd.DataFrame(data, columns=columns)
            
            total_row = pd.DataFrame({
                "Сотрудник": ["ИТОГО:"],
                "Отдел": [""],
                "Должность": [""],
                "Ставка": [""],
                "Отработано дней": [""],
                "Отработано часов": [self.total_hours.text().split(": ")[1]],
                "Начислено за часы": [self.total_accruals.text().split(": ")[1]],
                "Вычеты из премии": [self.total_deductions.text().split(": ")[1]],
                "Премия": [self.total_bonus.text().split(": ")[1]],
                "К выплате": [self.total_payment.text().split(": ")[1]]
            })
            df = pd.concat([df, total_row], ignore_index=True)
            
            df.to_excel(file_path, index=False)
            
            QMessageBox.information(self, "Успешно", f"Ведомость сохранена: {file_path}")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось экспортировать: {str(e)}")