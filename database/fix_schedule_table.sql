-- fix_schedule_table.sql
-- Проверяем и исправляем структуру таблицы planned_work_schedule

-- Временно отключаем проверку внешних ключей
PRAGMA foreign_keys = OFF;

-- Создаем временную таблицу с правильной структурой
CREATE TABLE planned_work_schedule_new (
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

-- Копируем данные из старой таблицы
INSERT INTO planned_work_schedule_new (
    id, employee_id, work_date, planned_start_time, planned_end_time,
    actual_start_time, actual_end_time, earned_amount,
    created_at, updated_at
)
SELECT 
    id, employee_id, work_date, planned_start_time, planned_end_time,
    actual_start_time, actual_end_time, earned_amount,
    created_at, updated_at
FROM planned_work_schedule;

-- Переносим значения из fine_amount в bonus_deduction если есть
UPDATE planned_work_schedule_new 
SET bonus_deduction = COALESCE(
    (SELECT fine_amount FROM planned_work_schedule WHERE planned_work_schedule.id = planned_work_schedule_new.id),
    0
);

-- Удаляем старую таблицу
DROP TABLE planned_work_schedule;

-- Переименовываем новую
ALTER TABLE planned_work_schedule_new RENAME TO planned_work_schedule;

-- Создаем индексы
CREATE INDEX idx_schedule_employee ON planned_work_schedule(employee_id);
CREATE INDEX idx_schedule_date ON planned_work_schedule(work_date);

-- Включаем обратно проверку внешних ключей
PRAGMA foreign_keys = ON;