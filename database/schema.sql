-- database/schema.sql
-- Полная схема базы данных для системы учёта рабочего времени

-- Включение поддержки внешних ключей
PRAGMA foreign_keys = ON;

-- 1. СПРАВОЧНИКИ
-- ===============

-- Таблица подразделений
CREATE TABLE IF NOT EXISTS departments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица должностей
CREATE TABLE IF NOT EXISTS positions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    base_hourly_rate DECIMAL(10,2) NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица сотрудников
CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fio TEXT NOT NULL,
    department_id INTEGER NOT NULL,
    position_id INTEGER NOT NULL,
    phone TEXT,
    is_active BOOLEAN DEFAULT 1,
    hire_date DATE NOT NULL,
    dismissal_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE RESTRICT,
    FOREIGN KEY (position_id) REFERENCES positions(id) ON DELETE RESTRICT
);

-- Индексы для ускорения поиска
CREATE INDEX idx_employees_department ON employees(department_id);
CREATE INDEX idx_employees_position ON employees(position_id);
CREATE INDEX idx_employees_active ON employees(is_active);

-- 2. УЧЁТ РАБОЧЕГО ВРЕМЕНИ
-- =========================

-- Таблица индивидуальных ставок сотрудников (история ставок)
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

-- Индекс для быстрого поиска действующей ставки
CREATE INDEX idx_employee_rates_dates ON employee_rates(employee_id, effective_from, effective_to);

-- ГЛАВНАЯ ТАБЛИЦА: плановый график работы
CREATE TABLE IF NOT EXISTS planned_work_schedule (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id INTEGER NOT NULL,
    work_date DATE NOT NULL,
    planned_start_time TIME NOT NULL,
    planned_end_time TIME NOT NULL,
    actual_start_time TIMESTAMP,
    actual_end_time TIMESTAMP,
    fine_amount DECIMAL(10,2) DEFAULT 0,
    earned_amount DECIMAL(10,2) DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
    UNIQUE(employee_id, work_date)
);

-- Индексы для быстрых запросов
CREATE INDEX idx_schedule_employee ON planned_work_schedule(employee_id);
CREATE INDEX idx_schedule_date ON planned_work_schedule(work_date);
CREATE INDEX idx_schedule_status ON planned_work_schedule(actual_start_time, actual_end_time);

-- Таблица отметок времени (RFID/Telegram)
CREATE TABLE IF NOT EXISTS attendance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id INTEGER NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    type TEXT CHECK(type IN ('in', 'out')) NOT NULL,
    source TEXT DEFAULT 'rfid' CHECK(source IN ('rfid', 'manual', 'telegram')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
);

-- Индексы для отметок
CREATE INDEX idx_attendance_employee ON attendance(employee_id);
CREATE INDEX idx_attendance_timestamp ON attendance(timestamp);

-- Таблица нарушений
CREATE TABLE IF NOT EXISTS violations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id INTEGER NOT NULL,
    schedule_id INTEGER,
    violation_type TEXT CHECK(violation_type IN ('lateness', 'early_departure', 'missing_exit')) NOT NULL,
    date DATE NOT NULL,
    penalty_amount DECIMAL(10,2) DEFAULT 0,
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
    FOREIGN KEY (schedule_id) REFERENCES planned_work_schedule(id) ON DELETE SET NULL
);

-- Индексы для нарушений
CREATE INDEX idx_violations_employee ON violations(employee_id);
CREATE INDEX idx_violations_date ON violations(date);

-- 3. УПРАВЛЕНИЕ ПЕРСОНАЛОМ
-- =========================

-- Таблица заявок на обмен сменами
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

-- 4. РАСЧЁТ ЗАРАБОТНОЙ ПЛАТЫ
-- ===========================

-- Таблица расчётных периодов
CREATE TABLE IF NOT EXISTS payroll_periods (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    status TEXT DEFAULT 'open' CHECK(status IN ('open', 'closed')),
    closed_at TIMESTAMP,
    closed_by INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (closed_by) REFERENCES users(id) ON DELETE SET NULL,
    UNIQUE(start_date, end_date)
);

-- 5. УВЕДОМЛЕНИЯ И АУДИТ
-- =======================

-- Таблица уведомлений
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipient_id INTEGER NOT NULL,
    type TEXT CHECK(type IN (
        'missing_exit', 'swap_request', 'violation', 'info', 
        'attendance_in', 'attendance_out', 'lateness', 
        'early_departure', 'no_show'
    )) NOT NULL,
    message TEXT NOT NULL,
    is_read BOOLEAN DEFAULT 0,
    is_sent BOOLEAN DEFAULT 0,
    sent_at TIMESTAMP,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (recipient_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 6. ПОЛЬЗОВАТЕЛИ И ДОСТУП
-- =========================

-- Таблица пользователей
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    employee_id INTEGER UNIQUE,
    role TEXT CHECK(role IN ('employee', 'hr', 'accountant', 'manager', 'admin')) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE SET NULL
);

-- Таблица журнала аудита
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

-- Индекс для аудита
CREATE INDEX idx_audit_user ON audit_log(user_id);
CREATE INDEX idx_audit_time ON audit_log(performed_at);

-- Триггер для автоматического обновления updated_at
CREATE TRIGGER update_employees_timestamp 
AFTER UPDATE ON employees
BEGIN
    UPDATE employees SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER update_schedule_timestamp 
AFTER UPDATE ON planned_work_schedule
BEGIN
    UPDATE planned_work_schedule SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;