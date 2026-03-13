# ui/day_details_dialog.py
from pathlib import Path
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QTableWidget, QTableWidgetItem, QHeaderView,
                             QPushButton, QFrame)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from datetime import datetime
from typing import Dict, Optional, List

class DayDetailsDialog(QDialog):
    """Диалог с деталями о конкретном дне"""
    
    def __init__(self, parent=None, date=None, schedules=None):
        super().__init__(parent)
        self.date = date
        self.schedules = schedules or []
        self.setWindowTitle(f"Сотрудники на {date.strftime('%d.%m.%Y')}")
        self.setModal(True)
        self.setMinimumSize(600, 400)
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Заголовок
        title = QLabel(f"Работающие сотрудники: {len(self.schedules)}")
        title.setStyleSheet("""
            font-size: 18px;
            font-weight: bold;
            color: #2c3e50;
            margin-bottom: 10px;
        """)
        layout.addWidget(title)
        
        # Таблица сотрудников
        self.table = QTableWidget()
        self.table.setColumnCount(4)  # Убрали колонку статуса
        self.table.setHorizontalHeaderLabels([
            "ФИО", "Должность", "Подразделение", "План"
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
        
        self.table.setRowCount(len(self.schedules))
        
        for row, s in enumerate(self.schedules):
            # ФИО
            self.table.setItem(row, 0, QTableWidgetItem(s.get('fio', '-')))
            
            # Должность
            self.table.setItem(row, 1, QTableWidgetItem(s.get('position_name', '-')))
            
            # Подразделение
            self.table.setItem(row, 2, QTableWidgetItem(s.get('department_name', '-')))
            
            # План
            plan = f"{s['planned_start_time']} - {s['planned_end_time']}"
            self.table.setItem(row, 3, QTableWidgetItem(plan))
        
        layout.addWidget(self.table)
        
        # Кнопка закрытия
        close_btn = QPushButton("Закрыть")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
                margin-top: 10px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        close_btn.clicked.connect(self.close)
        layout.addWidget(close_btn)