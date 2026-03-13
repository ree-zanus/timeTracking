# ui/admin_page.py
from pathlib import Path
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTableWidget, QTableWidgetItem,
                             QHeaderView, QComboBox, QLineEdit, QFrame,
                             QMessageBox, QGroupBox, QGridLayout, QTabWidget,
                             QSpinBox, QTimeEdit, QCheckBox, QTextEdit,
                             QFileDialog, QDialog, QDialogButtonBox, QFormLayout,
                             QDoubleSpinBox, QRadioButton, QButtonGroup)
from PyQt6.QtCore import Qt, QTime, QTimer
from PyQt6.QtGui import QFont, QColor
from datetime import datetime, time, date, timedelta
import json
import os


class SettingsDialog(QDialog):
    """Диалог для редактирования настроек"""
    
    def __init__(self, parent=None, settings=None, title="Редактирование настройки"):
        super().__init__(parent)
        self.settings = settings or {}
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(400)
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        form_layout = QFormLayout()
        
        self.widgets = {}
        for key, value in self.settings.items():
            if isinstance(value, bool):
                widget = QCheckBox()
                widget.setChecked(value)
                form_layout.addRow(f"{key}:", widget)
                self.widgets[key] = widget
            elif isinstance(value, int):
                widget = QSpinBox()
                widget.setRange(0, 9999)
                widget.setValue(value)
                form_layout.addRow(f"{key}:", widget)
                self.widgets[key] = widget
            elif isinstance(value, float):
                widget = QDoubleSpinBox()
                widget.setRange(0, 9999)
                widget.setValue(value)
                form_layout.addRow(f"{key}:", widget)
                self.widgets[key] = widget
            elif isinstance(value, str):
                widget = QLineEdit()
                widget.setText(value)
                form_layout.addRow(f"{key}:", widget)
                self.widgets[key] = widget
            else:
                widget = QLineEdit()
                widget.setText(str(value))
                form_layout.addRow(f"{key}:", widget)
                self.widgets[key] = widget
        
        layout.addLayout(form_layout)
        
        # Кнопки
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
    
    def get_values(self):
        """Получить значения из формы"""
        result = {}
        for key, widget in self.widgets.items():
            if isinstance(widget, QCheckBox):
                result[key] = widget.isChecked()
            elif isinstance(widget, QSpinBox):
                result[key] = widget.value()
            elif isinstance(widget, QDoubleSpinBox):
                result[key] = widget.value()
            else:
                result[key] = widget.text()
        return result


class AdminPage(QWidget):
    """Страница администрирования системы"""
    
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.emp_manager = main_window.emp_manager
        self.user_manager = main_window.user_manager
        self.dept_manager = main_window.dept_manager
        self.pos_manager = main_window.pos_manager
        self.notif_manager = main_window.notif_manager
        self.settings_manager = main_window.settings_manager
        
        # Файл для хранения настроек (оставляем для совместимости, но используем БД)
        self.settings_file = Path(__file__).parent.parent / "config" / "settings.json"
        
        self.init_ui()
        self.load_data()
        self.load_settings_from_db()
    
    def load_settings_from_db(self):
        """Загрузка настроек из БД в UI"""
        try:
            print("=" * 60)
            print("ЗАГРУЗКА НАСТРОЕК ИЗ БАЗЫ ДАННЫХ")
            print("=" * 60)
            
            # Получаем все настройки
            all_settings = self.settings_manager.get_all_settings()
            print("Все настройки из БД:")
            for key, value in all_settings.items():
                print(f"  {key} = {value}")
            
            # Ночная проверка
            enable_night = self.settings_manager.get_setting('enable_night_check', True)
            print(f"enable_night_check = {enable_night}")
            if hasattr(self, 'enable_night_check'):
                self.enable_night_check.setChecked(bool(enable_night))
            
            # Пороговые значения
            lateness = self.settings_manager.get_setting('lateness_threshold', 15)
            print(f"lateness_threshold = {lateness}")
            if hasattr(self, 'lateness_threshold'):
                self.lateness_threshold.setValue(int(lateness))
            
            early = self.settings_manager.get_setting('early_departure_threshold', 15)
            print(f"early_departure_threshold = {early}")
            if hasattr(self, 'early_threshold'):
                self.early_threshold.setValue(int(early))
            
            # Настройки уведомлений
            notify_lateness = self.settings_manager.get_setting('notify_on_lateness', True)
            print(f"notify_on_lateness = {notify_lateness}")
            if hasattr(self, 'notify_lateness'):
                self.notify_lateness.setChecked(bool(notify_lateness))
            
            notify_early = self.settings_manager.get_setting('notify_on_early_departure', True)
            print(f"notify_on_early_departure = {notify_early}")
            if hasattr(self, 'notify_early'):
                self.notify_early.setChecked(bool(notify_early))
            
            notify_missing = self.settings_manager.get_setting('notify_on_missing_exit', True)
            print(f"notify_on_missing_exit = {notify_missing}")
            if hasattr(self, 'notify_missing'):
                self.notify_missing.setChecked(bool(notify_missing))
            
            notify_noshow = self.settings_manager.get_setting('notify_on_no_show', True)
            print(f"notify_on_no_show = {notify_noshow}")
            if hasattr(self, 'notify_noshow'):
                self.notify_noshow.setChecked(bool(notify_noshow))
            
            notify_managers = self.settings_manager.get_setting('notify_managers', True)
            print(f"notify_managers = {notify_managers}")
            if hasattr(self, 'notify_managers'):
                self.notify_managers.setChecked(bool(notify_managers))
            
            notify_hr = self.settings_manager.get_setting('notify_hr', True)
            print(f"notify_hr = {notify_hr}")
            if hasattr(self, 'notify_hr'):
                self.notify_hr.setChecked(bool(notify_hr))
            
            # Получатели уведомлений об обмене
            approvers = self.settings_manager.get_setting('swap_approvers', 'manager,hr')
            print(f"swap_approvers = {approvers}")
            approver_roles = [r.strip() for r in approvers.split(',')]
            
            if hasattr(self, 'approve_managers'):
                self.approve_managers.setChecked(False)
                self.approve_hr.setChecked(False)
                self.approve_admin.setChecked(False)
                
                for role in approver_roles:
                    if role == 'manager':
                        self.approve_managers.setChecked(True)
                    elif role == 'hr':
                        self.approve_hr.setChecked(True)
                    elif role == 'admin':
                        self.approve_admin.setChecked(True)
            
            # Размеры вычетов
            lateness_deduction = self.settings_manager.get_setting('lateness_deduction', 500)
            print(f"lateness_deduction = {lateness_deduction}")
            if hasattr(self, 'lateness_deduction'):
                self.lateness_deduction.setValue(int(lateness_deduction))
            
            lateness_name = self.settings_manager.get_setting('lateness_deduction_name', 'Вычет за опоздание')
            print(f"lateness_deduction_name = {lateness_name}")
            if hasattr(self, 'lateness_deduction_name'):
                self.lateness_deduction_name.setText(str(lateness_name))
            
            early_deduction = self.settings_manager.get_setting('early_deduction', 300)
            print(f"early_deduction = {early_deduction}")
            if hasattr(self, 'early_deduction'):
                self.early_deduction.setValue(int(early_deduction))
            
            early_name = self.settings_manager.get_setting('early_deduction_name', 'Вычет за ранний уход')
            print(f"early_deduction_name = {early_name}")
            if hasattr(self, 'early_deduction_name'):
                self.early_deduction_name.setText(str(early_name))
            
            missing_deduction = self.settings_manager.get_setting('missing_deduction', 1000)
            print(f"missing_deduction = {missing_deduction}")
            if hasattr(self, 'missing_deduction'):
                self.missing_deduction.setValue(int(missing_deduction))
            
            missing_name = self.settings_manager.get_setting('missing_deduction_name', 'Вычет за неотмеченный выход')
            print(f"missing_deduction_name = {missing_name}")
            if hasattr(self, 'missing_deduction_name'):
                self.missing_deduction_name.setText(str(missing_name))
            
            noshow_deduction = self.settings_manager.get_setting('noshow_deduction', 2000)
            print(f"noshow_deduction = {noshow_deduction}")
            if hasattr(self, 'noshow_deduction'):
                self.noshow_deduction.setValue(int(noshow_deduction))
            
            noshow_name = self.settings_manager.get_setting('noshow_deduction_name', 'Вычет за неявку')
            print(f"noshow_deduction_name = {noshow_name}")
            if hasattr(self, 'noshow_deduction_name'):
                self.noshow_deduction_name.setText(str(noshow_name))
            
            # Базовая премия
            base_bonus = self.settings_manager.get_setting('base_monthly_bonus', 5000)
            print(f"base_monthly_bonus = {base_bonus}")
            if hasattr(self, 'base_bonus'):
                self.base_bonus.setValue(int(base_bonus))
            
            # Настройки бэкапа
            backup_enabled = self.settings_manager.get_setting('backup_enabled', True)
            print(f"backup_enabled = {backup_enabled}")
            if hasattr(self, 'backup_enabled'):
                self.backup_enabled.setChecked(bool(backup_enabled))
            
            backup_time = self.settings_manager.get_setting('backup_time', '02:00')
            print(f"backup_time = {backup_time}")
            if hasattr(self, 'backup_time') and backup_time:
                self.backup_time.setTime(QTime.fromString(backup_time, "HH:mm"))
            
            backup_retention = self.settings_manager.get_setting('backup_retention_days', 7)
            print(f"backup_retention_days = {backup_retention}")
            if hasattr(self, 'backup_retention'):
                self.backup_retention.setValue(int(backup_retention))
            
            print("=" * 60)
            print("✅ НАСТРОЙКИ УСПЕШНО ЗАГРУЖЕНЫ")
            print("=" * 60)
            
        except Exception as e:
            print(f"❌ Ошибка загрузки настроек из БД: {e}")
            import traceback
            traceback.print_exc()
                
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # Заголовок
        title = QLabel("Администрирование системы")
        title.setStyleSheet("""
            font-size: 28px;
            font-weight: bold;
            color: #2c3e50;
            margin-bottom: 20px;
        """)
        layout.addWidget(title)
        
        # Создаем вкладки
        tabs = QTabWidget()
        tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 10px;
            }
            QTabBar::tab {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                padding: 10px 20px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #3498db;
                color: white;
            }
        """)
        
        # Вкладка с настройками времени
        self.time_tab = self.create_time_settings_tab()
        tabs.addTab(self.time_tab, "Настройки времени")
        
        # Вкладка с настройками уведомлений
        self.notify_tab = self.create_notification_settings_tab()
        tabs.addTab(self.notify_tab, "Уведомления")
        
        # Вкладка с настройками штрафов
        self.fines_tab = self.create_fines_settings_tab()
        tabs.addTab(self.fines_tab, "Штрафы")
        
        # Вкладка с управлением пользователями
        self.users_tab = self.create_users_tab()
        tabs.addTab(self.users_tab, "Пользователи")
        
        # Вкладка с резервным копированием
        self.backup_tab = self.create_backup_tab()
        tabs.addTab(self.backup_tab, "Резервное копирование")
        
        # Вкладка с журналом аудита
        self.audit_tab = self.create_audit_tab()
        tabs.addTab(self.audit_tab, "Журнал аудита")
        
        layout.addWidget(tabs)
    
    def create_time_settings_tab(self):
        """Вкладка с настройками времени проверок"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Группа ночной проверки (только ее оставляем)
        night_group = QGroupBox("Ночная проверка (23:00)")
        night_layout = QVBoxLayout(night_group)
        
        self.enable_night_check = QCheckBox("Включить ночную проверку неотмеченных выходов и неявок")
        self.enable_night_check.setChecked(True)
        night_layout.addWidget(self.enable_night_check)
        
        layout.addWidget(night_group)
        
        # Информация для пользователя
        info_label = QLabel(
            "ℹ️ Опоздания и ранние уходы проверяются автоматически при отметках сотрудников.\n"
            "Ночная проверка в 23:00 ищет сотрудников, которые не отметили уход или не пришли на смену."
        )
        info_label.setStyleSheet("color: #3498db; padding: 10px; background-color: #e8f4fd; border-radius: 5px;")
        info_label.setWordWrap(True)
        layout.addWidget(info_label)
        
        # Группа пороговых значений
        threshold_group = QGroupBox("Пороговые значения")
        threshold_layout = QGridLayout(threshold_group)
        
        # Порог опоздания
        threshold_layout.addWidget(QLabel("Порог опоздания (мин):"), 0, 0)
        self.lateness_threshold = QSpinBox()
        self.lateness_threshold.setRange(1, 120)
        self.lateness_threshold.setValue(15)
        self.lateness_threshold.setToolTip("Если сотрудник опоздал меньше этого значения - опоздание не фиксируется")
        threshold_layout.addWidget(self.lateness_threshold, 0, 1)
        
        # Порог раннего ухода
        threshold_layout.addWidget(QLabel("Порог раннего ухода (мин):"), 1, 0)
        self.early_threshold = QSpinBox()
        self.early_threshold.setRange(1, 120)
        self.early_threshold.setValue(15)
        self.early_threshold.setToolTip("Если сотрудник ушел раньше меньше этого значения - ранний уход не фиксируется")
        threshold_layout.addWidget(self.early_threshold, 1, 1)
        
        layout.addWidget(threshold_group)
        
        # Кнопка сохранения
        save_btn = QPushButton("Сохранить настройки времени")
        save_btn.setStyleSheet("""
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
        save_btn.clicked.connect(self.save_time_settings)
        layout.addWidget(save_btn)
        
        layout.addStretch()
        
        return tab
    
    def create_notification_settings_tab(self):
        """Вкладка с настройками уведомлений"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Группа типов уведомлений
        types_group = QGroupBox("Типы уведомлений")
        types_layout = QVBoxLayout(types_group)
        
        self.notify_lateness = QCheckBox("Уведомлять об опозданиях")
        self.notify_lateness.setChecked(True)
        types_layout.addWidget(self.notify_lateness)
        
        self.notify_early = QCheckBox("Уведомлять о ранних уходах")
        self.notify_early.setChecked(True)
        types_layout.addWidget(self.notify_early)
        
        self.notify_missing = QCheckBox("Уведомлять о неотмеченных выходах")
        self.notify_missing.setChecked(True)
        types_layout.addWidget(self.notify_missing)
        
        self.notify_noshow = QCheckBox("Уведомлять о неявках")
        self.notify_noshow.setChecked(True)
        types_layout.addWidget(self.notify_noshow)
        
        layout.addWidget(types_group)
        
        # Группа получателей уведомлений
        recipients_group = QGroupBox("Получатели уведомлений")
        recipients_layout = QVBoxLayout(recipients_group)
        
        self.notify_managers = QCheckBox("Уведомлять руководителей")
        self.notify_managers.setChecked(True)
        recipients_layout.addWidget(self.notify_managers)
        
        self.notify_hr = QCheckBox("Уведомлять HR")
        self.notify_hr.setChecked(True)
        recipients_layout.addWidget(self.notify_hr)
        
        layout.addWidget(recipients_group)
        
        # Группа получателей уведомлений об обмене сменами
        approvers_group = QGroupBox("Кто утверждает обмен сменами")
        self.approvers_layout = QVBoxLayout(approvers_group)
        
        self.approve_managers = QCheckBox("Руководители")
        self.approve_managers.setProperty('role', 'manager')
        self.approve_managers.setChecked(True)
        self.approvers_layout.addWidget(self.approve_managers)
        
        self.approve_hr = QCheckBox("HR-менеджеры")
        self.approve_hr.setProperty('role', 'hr')
        self.approve_hr.setChecked(True)
        self.approvers_layout.addWidget(self.approve_hr)
        
        self.approve_admin = QCheckBox("Администраторы")
        self.approve_admin.setProperty('role', 'admin')
        self.approve_admin.setChecked(True)
        self.approvers_layout.addWidget(self.approve_admin)
        
        layout.addWidget(approvers_group)
        
        # Кнопка сохранения
        save_btn = QPushButton("Сохранить настройки уведомлений")
        save_btn.setStyleSheet("""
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
        save_btn.clicked.connect(self.save_notification_settings)
        layout.addWidget(save_btn)
        
        layout.addStretch()
        
        return tab
    
# ui/admin_page.py - обновленная вкладка вычетов

    def create_fines_settings_tab(self):
        """Вкладка с настройками вычетов из премии"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Информация о системе
        info_label = QLabel(
            "💰 Система мотивации:\n"
            "• Оплата только за фактически отработанные часы\n"
            "• Ежемесячная премия за выполнение KPI\n"
            "• За нарушения производится вычет из премии"
        )
        info_label.setStyleSheet("color: #27ae60; padding: 10px; background-color: #e8f8e8; border-radius: 5px;")
        info_label.setWordWrap(True)
        layout.addWidget(info_label)
        
        # Группа вычетов
        deductions_group = QGroupBox("Размеры вычетов из премии")
        deductions_layout = QGridLayout(deductions_group)
        
        # Вычет за опоздание
        deductions_layout.addWidget(QLabel("Опоздание:"), 0, 0)
        deductions_layout.addWidget(QLabel("Название:"), 0, 1)
        self.lateness_deduction_name = QLineEdit()
        self.lateness_deduction_name.setText("Вычет за опоздание")
        deductions_layout.addWidget(self.lateness_deduction_name, 0, 2)
        
        deductions_layout.addWidget(QLabel("Размер (руб):"), 0, 3)
        self.lateness_deduction = QSpinBox()
        self.lateness_deduction.setRange(0, 10000)
        self.lateness_deduction.setValue(500)
        deductions_layout.addWidget(self.lateness_deduction, 0, 4)
        
        # Вычет за ранний уход
        deductions_layout.addWidget(QLabel("Ранний уход:"), 1, 0)
        deductions_layout.addWidget(QLabel("Название:"), 1, 1)
        self.early_deduction_name = QLineEdit()
        self.early_deduction_name.setText("Вычет за ранний уход")
        deductions_layout.addWidget(self.early_deduction_name, 1, 2)
        
        deductions_layout.addWidget(QLabel("Размер (руб):"), 1, 3)
        self.early_deduction = QSpinBox()
        self.early_deduction.setRange(0, 10000)
        self.early_deduction.setValue(300)
        deductions_layout.addWidget(self.early_deduction, 1, 4)
        
        # Вычет за неотмеченный выход
        deductions_layout.addWidget(QLabel("Неотмеченный выход:"), 2, 0)
        deductions_layout.addWidget(QLabel("Название:"), 2, 1)
        self.missing_deduction_name = QLineEdit()
        self.missing_deduction_name.setText("Вычет за неотмеченный выход")
        deductions_layout.addWidget(self.missing_deduction_name, 2, 2)
        
        deductions_layout.addWidget(QLabel("Размер (руб):"), 2, 3)
        self.missing_deduction = QSpinBox()
        self.missing_deduction.setRange(0, 10000)
        self.missing_deduction.setValue(1000)
        deductions_layout.addWidget(self.missing_deduction, 2, 4)
        
        # Вычет за неявку
        deductions_layout.addWidget(QLabel("Неявка:"), 3, 0)
        deductions_layout.addWidget(QLabel("Название:"), 3, 1)
        self.noshow_deduction_name = QLineEdit()
        self.noshow_deduction_name.setText("Вычет за неявку")
        deductions_layout.addWidget(self.noshow_deduction_name, 3, 2)
        
        deductions_layout.addWidget(QLabel("Размер (руб):"), 3, 3)
        self.noshow_deduction = QSpinBox()
        self.noshow_deduction.setRange(0, 20000)
        self.noshow_deduction.setValue(2000)
        deductions_layout.addWidget(self.noshow_deduction, 3, 4)
        
        layout.addWidget(deductions_group)
        
        # Информация о базовой премии
        bonus_group = QGroupBox("Базовая премия")
        bonus_layout = QHBoxLayout(bonus_group)
        
        bonus_layout.addWidget(QLabel("Базовая ежемесячная премия (руб):"))
        self.base_bonus = QSpinBox()
        self.base_bonus.setRange(0, 100000)
        self.base_bonus.setValue(5000)
        self.base_bonus.setSuffix(" ₽")
        bonus_layout.addWidget(self.base_bonus)
        bonus_layout.addStretch()
        
        layout.addWidget(bonus_group)
        
        # Кнопка сохранения
        save_btn = QPushButton("Сохранить настройки вычетов")
        save_btn.setStyleSheet("""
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
        save_btn.clicked.connect(self.save_deduction_settings)
        layout.addWidget(save_btn)
        
        layout.addStretch()
        
        return tab

    def save_deduction_settings(self):
        """Сохранение настроек вычетов"""
        self.settings_manager.set_setting('lateness_deduction_name', self.lateness_deduction_name.text())
        self.settings_manager.set_setting('lateness_deduction', self.lateness_deduction.value())
        
        self.settings_manager.set_setting('early_deduction_name', self.early_deduction_name.text())
        self.settings_manager.set_setting('early_deduction', self.early_deduction.value())
        
        self.settings_manager.set_setting('missing_deduction_name', self.missing_deduction_name.text())
        self.settings_manager.set_setting('missing_deduction', self.missing_deduction.value())
        
        self.settings_manager.set_setting('noshow_deduction_name', self.noshow_deduction_name.text())
        self.settings_manager.set_setting('noshow_deduction', self.noshow_deduction.value())
        
        self.settings_manager.set_setting('base_monthly_bonus', self.base_bonus.value())
        
        QMessageBox.information(self, "Успешно", "Настройки вычетов сохранены")

    def create_users_tab(self):
        """Вкладка с управлением пользователями"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Таблица пользователей
        self.users_table = QTableWidget()
        self.users_table.setColumnCount(7)
        self.users_table.setHorizontalHeaderLabels([
            "ID", "Логин", "Сотрудник", "Роль", "Пин-код", "Дата создания", "Действия"
        ])
        self.users_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.users_table.setStyleSheet("""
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
        layout.addWidget(self.users_table)
        
        # Кнопка добавления пользователя
        add_btn = QPushButton("Добавить пользователя")
        add_btn.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
                max-width: 200px;
            }
            QPushButton:hover {
                background-color: #2ecc71;
            }
        """)
        add_btn.clicked.connect(self.add_user)
        layout.addWidget(add_btn)
        
        return tab
    
    def create_backup_tab(self):
        """Вкладка с резервным копированием"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Группа настроек бэкапа
        backup_group = QGroupBox("Настройки резервного копирования")
        backup_layout = QGridLayout(backup_group)
        
        # Включить бэкап
        self.backup_enabled = QCheckBox("Включить автоматическое резервное копирование")
        self.backup_enabled.setChecked(True)
        backup_layout.addWidget(self.backup_enabled, 0, 0, 1, 2)
        
        # Время бэкапа
        backup_layout.addWidget(QLabel("Время создания бэкапа:"), 1, 0)
        self.backup_time = QTimeEdit()
        self.backup_time.setTime(QTime(2, 0))
        backup_layout.addWidget(self.backup_time, 1, 1)
        
        # Хранение
        backup_layout.addWidget(QLabel("Хранить бэкапов (дней):"), 2, 0)
        self.backup_retention = QSpinBox()
        self.backup_retention.setRange(1, 365)
        self.backup_retention.setValue(7)
        backup_layout.addWidget(self.backup_retention, 2, 1)
        
        layout.addWidget(backup_group)
        
        # Кнопки действий
        actions_group = QGroupBox("Действия")
        actions_layout = QVBoxLayout(actions_group)
        
        create_backup_btn = QPushButton("Создать резервную копию сейчас")
        create_backup_btn.setStyleSheet("""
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
        create_backup_btn.clicked.connect(self.create_backup)
        actions_layout.addWidget(create_backup_btn)
        
        restore_backup_btn = QPushButton("Восстановить из резервной копии")
        restore_backup_btn.setStyleSheet("""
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
        restore_backup_btn.clicked.connect(self.restore_backup)
        actions_layout.addWidget(restore_backup_btn)
        
        layout.addWidget(actions_group)
        
        # Список существующих бэкапов
        backups_group = QGroupBox("Существующие резервные копии")
        backups_layout = QVBoxLayout(backups_group)
        
        self.backups_list = QTableWidget()
        self.backups_list.setColumnCount(3)
        self.backups_list.setHorizontalHeaderLabels(["Дата", "Размер", "Действия"])
        self.backups_list.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        backups_layout.addWidget(self.backups_list)
        
        layout.addWidget(backups_group)
        
        # Загружаем список бэкапов
        self.load_backups_list()
        
        return tab
    
    def create_audit_tab(self):
        """Вкладка с журналом аудита"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Фильтры
        filter_layout = QHBoxLayout()
        
        filter_layout.addWidget(QLabel("Пользователь:"))
        self.audit_user_filter = QComboBox()
        self.audit_user_filter.addItem("Все", None)
        filter_layout.addWidget(self.audit_user_filter)
        
        filter_layout.addWidget(QLabel("Действие:"))
        self.audit_action_filter = QComboBox()
        self.audit_action_filter.addItem("Все", None)
        filter_layout.addWidget(self.audit_action_filter)
        
        refresh_btn = QPushButton("Обновить")
        refresh_btn.clicked.connect(self.load_audit_log)
        filter_layout.addWidget(refresh_btn)
        
        filter_layout.addStretch()
        layout.addLayout(filter_layout)
        
        # Таблица аудита
        self.audit_table = QTableWidget()
        self.audit_table.setColumnCount(5)
        self.audit_table.setHorizontalHeaderLabels([
            "Время", "Пользователь", "Действие", "Объект", "Детали"
        ])
        self.audit_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.audit_table.setStyleSheet("""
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
        layout.addWidget(self.audit_table)
        
        return tab
    
    def load_data(self):
        """Загрузка данных для вкладок"""
        self.load_users()
        self.load_audit_filters()
        self.load_audit_log()
    
    def load_users(self):
        """Загрузка списка пользователей"""
        try:
            users = self.user_manager.execute_query("""
                SELECT u.*, e.fio 
                FROM users u
                LEFT JOIN employees e ON u.employee_id = e.id
                ORDER BY u.id;
            """)
            
            self.users_table.setRowCount(len(users))
            
            for row, user in enumerate(users):
                self.users_table.setItem(row, 0, QTableWidgetItem(str(user['id'])))
                self.users_table.setItem(row, 1, QTableWidgetItem(user['username']))
                self.users_table.setItem(row, 2, QTableWidgetItem(user.get('fio', '-')))
                
                role_text = {
                    'admin': 'Администратор',
                    'hr': 'HR-менеджер',
                    'accountant': 'Бухгалтер',
                    'manager': 'Руководитель',
                    'employee': 'Сотрудник'
                }.get(user['role'], user['role'])
                self.users_table.setItem(row, 3, QTableWidgetItem(role_text))
                
                pin = user.get('pin_code', '')
                pin_display = "✓" if pin and len(pin) == 6 else "✗"
                pin_item = QTableWidgetItem(pin_display)
                if pin and len(pin) == 6:
                    pin_item.setForeground(QColor(0, 128, 0))
                else:
                    pin_item.setForeground(QColor(255, 0, 0))
                self.users_table.setItem(row, 4, pin_item)
                
                created = datetime.fromisoformat(user['created_at']).strftime('%d.%m.%Y %H:%M')
                self.users_table.setItem(row, 5, QTableWidgetItem(created))
                
                # Кнопки действий
                actions_widget = QWidget()
                actions_layout = QHBoxLayout(actions_widget)
                actions_layout.setContentsMargins(0, 0, 0, 0)
                
                edit_btn = QPushButton("✏")
                edit_btn.setFixedSize(30, 30)
                edit_btn.clicked.connect(lambda checked, u=user: self.edit_user(u))
                actions_layout.addWidget(edit_btn)
                
                if user['username'] != 'admin':  # Не даем удалять админа
                    delete_btn = QPushButton("🗑")
                    delete_btn.setFixedSize(30, 30)
                    delete_btn.clicked.connect(lambda checked, u=user: self.delete_user(u))
                    actions_layout.addWidget(delete_btn)
                
                self.users_table.setCellWidget(row, 6, actions_widget)
                
        except Exception as e:
            print(f"Ошибка загрузки пользователей: {e}")
    
    def load_audit_filters(self):
        """Загрузка фильтров для аудита"""
        try:
            # Загружаем пользователей
            users = self.user_manager.execute_query("SELECT id, username FROM users;")
            self.audit_user_filter.addItem("Все", None)
            for user in users:
                self.audit_user_filter.addItem(user['username'], user['id'])
            
            # Загружаем типы действий
            actions = self.user_manager.execute_query("""
                SELECT DISTINCT action FROM audit_log ORDER BY action;
            """)
            self.audit_action_filter.addItem("Все", None)
            for action in actions:
                self.audit_action_filter.addItem(action['action'], action['action'])
                
        except Exception as e:
            print(f"Ошибка загрузки фильтров аудита: {e}")
    
    def load_audit_log(self):
        """Загрузка журнала аудита"""
        try:
            user_id = self.audit_user_filter.currentData()
            action = self.audit_action_filter.currentData()
            
            query = "SELECT a.*, u.username FROM audit_log a LEFT JOIN users u ON a.user_id = u.id"
            params = []
            
            where_clauses = []
            if user_id:
                where_clauses.append("a.user_id = ?")
                params.append(user_id)
            if action:
                where_clauses.append("a.action = ?")
                params.append(action)
            
            if where_clauses:
                query += " WHERE " + " AND ".join(where_clauses)
            
            query += " ORDER BY a.performed_at DESC LIMIT 1000;"
            
            logs = self.user_manager.execute_query(query, tuple(params) if params else ())
            
            self.audit_table.setRowCount(len(logs))
            
            for row, log in enumerate(logs):
                performed = datetime.fromisoformat(log['performed_at']).strftime('%d.%m.%Y %H:%M:%S')
                self.audit_table.setItem(row, 0, QTableWidgetItem(performed))
                self.audit_table.setItem(row, 1, QTableWidgetItem(log.get('username', '-')))
                self.audit_table.setItem(row, 2, QTableWidgetItem(log['action']))
                self.audit_table.setItem(row, 3, QTableWidgetItem(f"{log.get('entity_type', '')} #{log.get('entity_id', '')}"))
                
                details = []
                if log.get('old_values'):
                    details.append(f"Было: {log['old_values']}")
                if log.get('new_values'):
                    details.append(f"Стало: {log['new_values']}")
                
                self.audit_table.setItem(row, 4, QTableWidgetItem("\n".join(details)))
                
        except Exception as e:
            print(f"Ошибка загрузки аудита: {e}")
    
    def load_backups_list(self):
        """Загрузка списка резервных копий"""
        backup_dir = Path(__file__).parent.parent / "backups"
        
        try:
            if not os.path.exists(backup_dir):
                os.makedirs(backup_dir)
            
            backups = []
            for file in os.listdir(backup_dir):
                if file.endswith('.db') or file.endswith('.sqlite'):
                    file_path = backup_dir / file
                    size = file_path.stat().st_size
                    modified = datetime.fromtimestamp(file_path.stat().st_mtime)
                    backups.append({
                        'name': file,
                        'size': size,
                        'modified': modified,
                        'path': file_path
                    })
            
            # Сортируем по дате (новые сверху)
            backups.sort(key=lambda x: x['modified'], reverse=True)
            
            self.backups_list.setRowCount(len(backups))
            
            for row, backup in enumerate(backups):
                self.backups_list.setItem(row, 0, QTableWidgetItem(
                    backup['modified'].strftime('%d.%m.%Y %H:%M:%S')
                ))
                
                size_str = self.format_size(backup['size'])
                self.backups_list.setItem(row, 1, QTableWidgetItem(size_str))
                
                # Кнопки действий
                actions_widget = QWidget()
                actions_layout = QHBoxLayout(actions_widget)
                actions_layout.setContentsMargins(0, 0, 0, 0)
                
                restore_btn = QPushButton("Восстановить")
                restore_btn.setFixedSize(100, 30)
                restore_btn.clicked.connect(lambda checked, b=backup: self.restore_from_backup(b))
                actions_layout.addWidget(restore_btn)
                
                delete_btn = QPushButton("Удалить")
                delete_btn.setFixedSize(80, 30)
                delete_btn.clicked.connect(lambda checked, b=backup: self.delete_backup(b))
                actions_layout.addWidget(delete_btn)
                
                self.backups_list.setCellWidget(row, 2, actions_widget)
                
        except Exception as e:
            print(f"Ошибка загрузки списка бэкапов: {e}")
    
    def format_size(self, size):
        """Форматирование размера файла"""
        for unit in ['Б', 'КБ', 'МБ', 'ГБ']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} ТБ"
    
    def save_time_settings(self):
        """Сохранение настроек времени"""
        # Сохраняем только нужные настройки
        self.settings_manager.set_setting('enable_night_check', self.enable_night_check.isChecked())
        self.settings_manager.set_setting('lateness_threshold', self.lateness_threshold.value())
        self.settings_manager.set_setting('early_departure_threshold', self.early_threshold.value())
        
        QMessageBox.information(self, "Успешно", "Настройки времени сохранены")

    def save_notification_settings(self):
        """Сохранение настроек уведомлений"""
        self.settings_manager.set_setting('notify_on_lateness', self.notify_lateness.isChecked())
        self.settings_manager.set_setting('notify_on_early_departure', self.notify_early.isChecked())
        self.settings_manager.set_setting('notify_on_missing_exit', self.notify_missing.isChecked())
        self.settings_manager.set_setting('notify_on_no_show', self.notify_noshow.isChecked())
        self.settings_manager.set_setting('notify_managers', self.notify_managers.isChecked())
        self.settings_manager.set_setting('notify_hr', self.notify_hr.isChecked())
        
        # Сохраняем получателей для обмена сменами
        approvers = []
        if self.approve_managers.isChecked():
            approvers.append('manager')
        if self.approve_hr.isChecked():
            approvers.append('hr')
        if self.approve_admin.isChecked():
            approvers.append('admin')
        
        self.settings_manager.set_setting('swap_approvers', ','.join(approvers))
        
        QMessageBox.information(self, "Успешно", "Настройки уведомлений сохранены")
    
    def save_fines_settings(self):
        """Сохранение настроек штрафов"""
        self.settings_manager.set_setting('lateness_fine_name', self.lateness_fine_name.text())
        self.settings_manager.set_setting('lateness_fine', self.lateness_fine.value())
        
        self.settings_manager.set_setting('early_departure_fine_name', self.early_fine_name.text())
        self.settings_manager.set_setting('early_departure_fine', self.early_fine.value())
        
        self.settings_manager.set_setting('missing_exit_fine_name', self.missing_fine_name.text())
        self.settings_manager.set_setting('missing_exit_fine', self.missing_fine.value())
        
        self.settings_manager.set_setting('no_show_fine_name', self.noshow_fine_name.text())
        self.settings_manager.set_setting('no_show_fine', self.noshow_fine.value())
        
        QMessageBox.information(self, "Успешно", "Настройки штрафов сохранены")
    
    def add_user(self):
        """Добавление нового пользователя"""
        from ui.employee_dialogs import EmployeeDialog
        
        departments = self.dept_manager.get_all()
        positions = self.pos_manager.get_all()
        all_employees = self.emp_manager.get_all(only_active=True)
        
        dialog = EmployeeDialog(
            self, 
            None, 
            departments, 
            positions, 
            self.emp_manager,
            self.user_manager,
            all_employees
        )
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_users()
    
    def edit_user(self, user):
        """Редактирование пользователя"""
        # Находим сотрудника
        if user['employee_id']:
            employee = self.emp_manager.get_employee_details(user['employee_id'])
            if employee:
                from ui.employee_dialogs import EmployeeDialog
                
                departments = self.dept_manager.get_all()
                positions = self.pos_manager.get_all()
                all_employees = self.emp_manager.get_all(only_active=True)
                
                dialog = EmployeeDialog(
                    self, 
                    employee, 
                    departments, 
                    positions, 
                    self.emp_manager,
                    self.user_manager,
                    all_employees
                )
                
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    self.load_users()
    
    def delete_user(self, user):
        """Удаление пользователя"""
        if user['username'] == 'admin':
            QMessageBox.warning(self, "Ошибка", "Нельзя удалить администратора")
            return
        
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Вы действительно хотите удалить пользователя {user['username']}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.user_manager.execute_update("DELETE FROM users WHERE id = ?;", (user['id'],))
                QMessageBox.information(self, "Успешно", "Пользователь удален")
                self.load_users()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить пользователя: {str(e)}")
    
    def create_backup(self):
        """Создание резервной копии"""
        try:
            import shutil
            from datetime import datetime
            
            # Создаем папку для бэкапов
            backup_dir = Path(__file__).parent.parent / "backups"
            os.makedirs(backup_dir, exist_ok=True)
            
            # Имя файла бэкапа
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_file = backup_dir / f"backup_{timestamp}.db"
            
            # Копируем файл БД
            db_path = Path(__file__).parent.parent / "database" / "time_tracking.db"
            shutil.copy2(db_path, backup_file)
            
            QMessageBox.information(self, "Успешно", f"Резервная копия создана: {backup_file.name}")
            self.load_backups_list()
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось создать резервную копию: {str(e)}")
    
    def restore_backup(self):
        """Восстановление из резервной копии"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите файл резервной копии",
            str(Path(__file__).parent.parent / "backups"),
            "Database Files (*.db *.sqlite)"
        )
        
        if file_path:
            self.restore_from_backup({'path': Path(file_path)})
    
    def restore_from_backup(self, backup):
        """Восстановление из конкретного бэкапа"""
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            "Восстановление из резервной копии приведет к потере всех текущих данных.\n"
            "Продолжить?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                import shutil
                
                db_path = Path(__file__).parent.parent / "database" / "time_tracking.db"
                
                # Создаем бэкап текущей БД на всякий случай
                backup_dir = Path(__file__).parent.parent / "backups"
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                auto_backup = backup_dir / f"auto_before_restore_{timestamp}.db"
                shutil.copy2(db_path, auto_backup)
                
                # Восстанавливаем
                shutil.copy2(backup['path'], db_path)
                
                QMessageBox.information(
                    self, 
                    "Успешно", 
                    "База данных восстановлена. Приложение будет перезапущено."
                )
                
                # Перезапускаем приложение
                import sys
                import os
                os.execl(sys.executable, sys.executable, *sys.argv)
                
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось восстановить: {str(e)}")
    
    def delete_backup(self, backup):
        """Удаление резервной копии"""
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Удалить резервную копию {backup['name']}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                os.remove(backup['path'])
                QMessageBox.information(self, "Успешно", "Резервная копия удалена")
                self.load_backups_list()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить: {str(e)}")