# tests/conftest.py
import pytest
import sqlite3
from pathlib import Path
from datetime import datetime, date, timedelta
from typing import Dict, List
import hashlib
import sys
import os
import time

# Добавляем путь к проекту
sys.path.insert(0, str(Path(__file__).parent.parent))

from database.db_manager import (
    DatabaseManager, EmployeeManager, ScheduleManager, 
    AttendanceManager, UserManager, ViolationManager,
    SwapRequestManager, SettingsManager, AuditManager,
    DepartmentManager, PositionManager
)

@pytest.fixture(scope="function")  # Меняем на function, чтобы каждый тест имел свою БД
def test_db_path():
    """Создает временную базу данных для тестов"""
    db_path = Path(__file__).parent / f"test_time_tracking_{int(time.time())}.db"
    yield db_path
    # Очистка после теста
    try:
        if db_path.exists():
            # Закрываем все соединения
            import gc
            gc.collect()
            time.sleep(0.1)
            db_path.unlink()
    except Exception as e:
        print(f"Не удалось удалить {db_path}: {e}")

@pytest.fixture
def db_connection(test_db_path):
    """Создает соединение с тестовой БД"""
    conn = sqlite3.connect(str(test_db_path))
    conn.row_factory = sqlite3.Row
    yield conn
    conn.close()

@pytest.fixture
def setup_test_db(test_db_path):
    """Инициализирует тестовую БД со схемой"""
    conn = sqlite3.connect(str(test_db_path))
    cursor = conn.cursor()
    
    # Включаем поддержку внешних ключей
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    # Создаем таблицы вручную, чтобы избежать конфликтов
    # Таблица подразделений
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS departments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    
    # Таблица должностей
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS positions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            base_hourly_rate DECIMAL(10,2) NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    
    # Таблица сотрудников (без индексов сначала)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fio TEXT NOT NULL,
            department_id INTEGER NOT NULL,
            position_id INTEGER NOT NULL,
            phone TEXT,
            email TEXT,
            birth_date DATE,
            address TEXT,
            is_active BOOLEAN DEFAULT 1,
            hire_date DATE NOT NULL,
            dismissal_date DATE,
            manager_id INTEGER DEFAULT NULL,
            monthly_bonus DECIMAL(10,2) DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE RESTRICT,
            FOREIGN KEY (position_id) REFERENCES positions(id) ON DELETE RESTRICT,
            FOREIGN KEY (manager_id) REFERENCES employees(id) ON DELETE SET NULL
        );
    """)
    
    # Индексы
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_employees_department ON employees(department_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_employees_position ON employees(position_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_employees_active ON employees(is_active);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_employees_manager ON employees(manager_id);")
    
    # Таблица ставок
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employee_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            hourly_rate DECIMAL(10,2) NOT NULL,
            effective_from DATE NOT NULL,
            effective_to DATE,
            note TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
            CHECK (effective_to IS NULL OR effective_to > effective_from)
        );
    """)
    
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_employee_rates_dates ON employee_rates(employee_id, effective_from, effective_to);")
    
    # Таблица графика
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS planned_work_schedule (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            work_date DATE NOT NULL,
            planned_start_time TIME NOT NULL,
            planned_end_time TIME NOT NULL,
            actual_start_time TIMESTAMP,
            actual_end_time TIMESTAMP,
            bonus_deduction DECIMAL(10,2) DEFAULT 0,
            hours_worked DECIMAL(5,2) DEFAULT 0,
            earned_amount DECIMAL(10,2) DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
            UNIQUE(employee_id, work_date)
        );
    """)
    
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_schedule_employee ON planned_work_schedule(employee_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_schedule_date ON planned_work_schedule(work_date);")
    
    # Таблица отметок
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            timestamp TIMESTAMP NOT NULL,
            type TEXT CHECK(type IN ('in', 'out')) NOT NULL,
            source TEXT DEFAULT 'rfid' CHECK(source IN ('rfid', 'manual', 'telegram')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
        );
    """)
    
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_attendance_employee ON attendance(employee_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_attendance_timestamp ON attendance(timestamp);")
    
    # Таблица нарушений
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS violations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            schedule_id INTEGER,
            violation_type TEXT CHECK(violation_type IN ('lateness', 'early_departure', 'missing_exit', 'no_show', 'other')) NOT NULL,
            date DATE NOT NULL,
            penalty_amount DECIMAL(10,2) DEFAULT 0,
            comment TEXT,
            investigation_status TEXT DEFAULT 'resolved',
            resolution_comment TEXT,
            resolved_by INTEGER,
            resolved_at TIMESTAMP,
            converted_to_type TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
            FOREIGN KEY (schedule_id) REFERENCES planned_work_schedule(id) ON DELETE SET NULL,
            FOREIGN KEY (resolved_by) REFERENCES users(id) ON DELETE SET NULL
        );
    """)
    
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_violations_employee ON violations(employee_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_violations_schedule ON violations(schedule_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_violations_date ON violations(date);")
    
    # Таблица обмена сменами
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS shift_swap_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            initiator_employee_id INTEGER NOT NULL,
            target_employee_id INTEGER NOT NULL,
            initiator_shift_id INTEGER NOT NULL,
            target_shift_id INTEGER NOT NULL,
            status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'approved', 'rejected')),
            requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            responded_at TIMESTAMP,
            response_comment TEXT,
            FOREIGN KEY (initiator_employee_id) REFERENCES employees(id) ON DELETE CASCADE,
            FOREIGN KEY (target_employee_id) REFERENCES employees(id) ON DELETE CASCADE,
            FOREIGN KEY (initiator_shift_id) REFERENCES planned_work_schedule(id) ON DELETE CASCADE,
            FOREIGN KEY (target_shift_id) REFERENCES planned_work_schedule(id) ON DELETE CASCADE
        );
    """)
    
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_swap_requests_initiator ON shift_swap_requests(initiator_employee_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_swap_requests_target ON shift_swap_requests(target_employee_id);")
    
    # Таблица пользователей
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            employee_id INTEGER UNIQUE,
            role TEXT CHECK(role IN ('employee', 'hr', 'accountant', 'manager', 'admin')) NOT NULL,
            pin_code TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE SET NULL
        );
    """)
    
    # Таблица уведомлений
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipient_id INTEGER NOT NULL,
            type TEXT NOT NULL,
            message TEXT NOT NULL,
            is_read BOOLEAN DEFAULT 0,
            is_sent BOOLEAN DEFAULT 0,
            sent_at TIMESTAMP,
            error_message TEXT,
            reference_id INTEGER DEFAULT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (recipient_id) REFERENCES users(id) ON DELETE CASCADE
        );
    """)
    
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_notifications_recipient ON notifications(recipient_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_notifications_reference ON notifications(reference_id);")
    
    # Таблица аудита
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            entity_type TEXT,
            entity_id INTEGER,
            old_values TEXT,
            new_values TEXT,
            performed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
        );
    """)
    
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_audit_user ON audit_log(user_id);")
    
    # Таблица настроек
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS system_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            setting_key TEXT UNIQUE NOT NULL,
            setting_value TEXT,
            setting_type TEXT DEFAULT 'string',
            description TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    
    conn.commit()
    conn.close()
    return test_db_path

@pytest.fixture
def db_managers(setup_test_db):
    """Создает экземпляры менеджеров с тестовой БД"""
    # Подменяем путь к БД
    from database.db_config import DatabaseConfig
    original_db_path = DatabaseConfig.DB_PATH
    DatabaseConfig.DB_PATH = setup_test_db
    
    managers = {
        'employee': EmployeeManager(),
        'schedule': ScheduleManager(),
        'attendance': AttendanceManager(),
        'user': UserManager(),
        'violation': ViolationManager(),
        'swap': SwapRequestManager(),
        'settings': SettingsManager(),
        'audit': AuditManager(),
        'department': DepartmentManager(),
        'position': PositionManager()
    }
    
    yield managers
    
    # Восстанавливаем оригинальный путь
    DatabaseConfig.DB_PATH = original_db_path

@pytest.fixture
def test_department(db_managers):
    """Создает тестовое подразделение"""
    return db_managers['department'].add("IT-отдел")

@pytest.fixture
def test_position(db_managers):
    """Создает тестовую должность"""
    return db_managers['position'].add("Программист", 500.0)

@pytest.fixture
def test_employee(db_managers, test_department, test_position):
    """Создает тестового сотрудника"""
    emp_manager = db_managers['employee']
    
    # Сначала создаем сотрудника без ставки
    emp_id = emp_manager.execute_insert("""
        INSERT INTO employees (
            fio, department_id, position_id, phone, 
            hire_date, birth_date, email, address,
            is_active
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
    """, (
        'Иванов Иван Иванович',
        test_department,
        test_position,
        '+7 (999) 123-45-67',
        date.today().isoformat(),
        '1990-01-01',
        'ivanov@test.ru',
        'ул. Тестовая, д. 1',
        1
    ))
    
    # Добавляем часовую ставку
    emp_manager.set_rate(emp_id, 500.0, date.today())
    
    return emp_id

@pytest.fixture
def test_user(db_managers, test_employee):
    """Создает тестового пользователя"""
    user_manager = db_managers['user']
    password_hash = hashlib.sha256("testpass".encode()).hexdigest()
    
    return user_manager.create_user(
        username="testuser",
        password_hash=password_hash,
        role="employee",
        employee_id=test_employee,
        pin_code="123456"
    )

@pytest.fixture
def test_schedule(db_managers, test_employee):
    """Создает тестовую смену"""
    schedule_manager = db_managers['schedule']
    today = date.today()
    
    return schedule_manager.add_schedule(
        emp_id=test_employee,
        work_date=today,
        planned_start=datetime.strptime("09:00", "%H:%M").time(),
        planned_end=datetime.strptime("18:00", "%H:%M").time()
    )

@pytest.fixture
def test_admin(db_managers):
    """Создает тестового администратора"""
    emp_manager = db_managers['employee']
    user_manager = db_managers['user']
    dept_manager = db_managers['department']
    pos_manager = db_managers['position']
    
    dept_id = dept_manager.add("Администрация")
    pos_id = pos_manager.add("Администратор", 1000.0)
    
    emp_id = emp_manager.execute_insert("""
        INSERT INTO employees (
            fio, department_id, position_id, phone, 
            hire_date, birth_date, email, address,
            is_active
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
    """, (
        'Администратор Системы',
        dept_id,
        pos_id,
        '+7 (999) 999-99-99',
        date.today().isoformat(),
        '1980-01-01',
        'admin@test.ru',
        'ул. Админская, д. 1',
        1
    ))
    
    password_hash = hashlib.sha256("adminpass".encode()).hexdigest()
    user_id = user_manager.create_user(
        username="admin",
        password_hash=password_hash,
        role="admin",
        employee_id=emp_id,
        pin_code="999999"
    )
    
    return {'emp_id': emp_id, 'user_id': user_id}