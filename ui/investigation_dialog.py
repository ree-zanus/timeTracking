# ui/investigation_dialog.py
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QTextEdit, QComboBox, QMessageBox,
                             QFrame, QDialogButtonBox)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from datetime import datetime

class InvestigationDialog(QDialog):
    """Диалог для расследования нарушений"""
    
    def __init__(self, parent=None, violation=None, user_manager=None,
                 violation_manager=None, current_user=None):
        super().__init__(parent)
        self.violation = violation
        self.user_manager = user_manager
        self.violation_manager = violation_manager
        self.current_user = current_user
        
        self.setWindowTitle("Расследование нарушения")
        self.setModal(True)
        self.setMinimumSize(600, 500)
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Информация о нарушении
        info_frame = QFrame()
        info_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 2px solid #3498db;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        info_layout = QVBoxLayout(info_frame)
        
        violation_type_names = {
            'missing_exit': '❌ Неотмеченный выход',
            'lateness': '⚠️ Опоздание',
            'early_departure': '⚠️ Ранний уход',
            'no_show': '❌ Неявка'
        }
        
        v_type = violation_type_names.get(self.violation['violation_type'], 
                                          self.violation['violation_type'])
        
        info_text = (
            f"<b>Тип нарушения:</b> {v_type}<br>"
            f"<b>Сотрудник:</b> {self.violation.get('fio', 'Неизвестно')}<br>"
            f"<b>Дата:</b> {self.violation['date']}<br>"
            f"<b>Смена:</b> {self.violation.get('work_date', '')} "
            f"{self.violation.get('planned_start_time', '')}-"
            f"{self.violation.get('planned_end_time', '')}<br>"
            f"<b>Комментарий:</b> {self.violation.get('comment', '')}"
        )
        
        info_label = QLabel(info_text)
        info_label.setWordWrap(True)
        info_label.setStyleSheet("font-size: 14px;")
        info_layout.addWidget(info_label)
        
        layout.addWidget(info_frame)
        
        # Результат расследования
        result_label = QLabel("Результат расследования:")
        result_label.setStyleSheet("font-size: 14px; font-weight: bold; margin-top: 10px;")
        layout.addWidget(result_label)
        
        self.result_combo = QComboBox()
        self.result_combo.addItem("Выберите результат...", None)
        self.result_combo.addItem("✅ Сбой системы (нарушение отменить)", "dismissed")
        self.result_combo.addItem("⚠️ Преобразовать в опоздание", "converted_lateness")
        self.result_combo.addItem("⚠️ Преобразовать в ранний уход", "converted_early")
        self.result_combo.currentIndexChanged.connect(self.on_result_changed)
        layout.addWidget(self.result_combo)
        
        # Комментарий
        comment_label = QLabel("Комментарий к решению:")
        comment_label.setStyleSheet("font-size: 14px; font-weight: bold; margin-top: 10px;")
        layout.addWidget(comment_label)
        
        self.comment_input = QTextEdit()
        self.comment_input.setPlaceholderText("Опишите результаты расследования...")
        self.comment_input.setMaximumHeight(100)
        layout.addWidget(self.comment_input)
        
        # Кнопки
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.validate_and_save)
        buttons.rejected.connect(self.reject)
        
        layout.addWidget(buttons)
    
    def on_result_changed(self, index):
        """Обработчик изменения результата"""
        result = self.result_combo.currentData()
        if result == 'dismissed':
            self.comment_input.setPlaceholderText("Укажите причину сбоя системы...")
        elif result in ['converted_lateness', 'converted_early']:
            self.comment_input.setPlaceholderText("Укажите причину преобразования...")
    
    def validate_and_save(self):
        """Проверка и сохранение результатов расследования"""
        result_data = self.result_combo.currentData()
        comment = self.comment_input.toPlainText().strip()
        
        if not result_data:
            QMessageBox.warning(self, "Ошибка", "Выберите результат расследования")
            return
        
        if not comment:
            QMessageBox.warning(self, "Ошибка", "Добавьте комментарий к решению")
            return
        
        try:
            if result_data == 'dismissed':
                # Отменить нарушение
                success = self.violation_manager.resolve_investigation(
                    violation_id=self.violation['id'],
                    resolution='dismissed',
                    comment=comment,
                    resolved_by=self.current_user['id']
                )
                message = "Нарушение отменено. Запись о сбое системы добавлена."
                
            elif result_data == 'converted_lateness':
                # Преобразовать в опоздание
                success = self.violation_manager.resolve_investigation(
                    violation_id=self.violation['id'],
                    resolution='converted',
                    comment=comment,
                    resolved_by=self.current_user['id'],
                    converted_type='lateness'
                )
                message = "Нарушение преобразовано в опоздание. Применены соответствующие вычеты."
                
            elif result_data == 'converted_early':
                # Преобразовать в ранний уход
                success = self.violation_manager.resolve_investigation(
                    violation_id=self.violation['id'],
                    resolution='converted',
                    comment=comment,
                    resolved_by=self.current_user['id'],
                    converted_type='early_departure'
                )
                message = "Нарушение преобразовано в ранний уход. Применены соответствующие вычеты."
            
            if success:
                QMessageBox.information(self, "Успешно", message)
                self.accept()
            else:
                QMessageBox.critical(self, "Ошибка", "Не удалось сохранить результаты расследования")
                
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при сохранении: {str(e)}")