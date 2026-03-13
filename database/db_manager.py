# database/db_manager.py
import sqlite3
from datetime import datetime, date, time, timedelta
from typing import List, Dict, Optional, Tuple, Any
from contextlib import contextmanager
from database.db_config import DatabaseConfig
import json

class DatabaseManager:
    """Базовый класс для работы с БД"""
    
    def __init__(self):
        self.db_path = DatabaseConfig.DB_PATH
    
    @contextmanager
    def get_connection(self):
        """Контекстный менеджер для соединения с БД"""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def execute_query(self, query: str, params: tuple = ()) -> List[Dict]:
        """Выполнить запрос и вернуть результат как список словарей"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def execute_insert(self, query: str, params: tuple = ()) -> int:
        """Выполнить вставку и вернуть ID последней вставленной записи"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                last_id = cursor.lastrowid
                print(f"execute_insert: lastrowid = {last_id}")
                return last_id if last_id else 0
        except Exception as e:
            print(f"Ошибка в execute_insert: {e}")
            import traceback
            traceback.print_exc()
            return 0
            
    def execute_update(self, query: str, params: tuple = ()) -> int:
        """Выполнить обновление и вернуть количество изменённых строк"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.rowcount


class DepartmentManager(DatabaseManager):
    """Управление подразделениями"""
    
    def get_all(self) -> List[Dict]:
        return self.execute_query("SELECT * FROM departments ORDER BY name;")
    
    def get_by_id(self, dept_id: int) -> Optional[Dict]:
        result = self.execute_query("SELECT * FROM departments WHERE id = ?;", (dept_id,))
        return result[0] if result else None
    
    def add(self, name: str) -> int:
        return self.execute_insert(
            "INSERT INTO departments (name) VALUES (?);",
            (name,)
        )
    
    def update(self, dept_id: int, name: str) -> bool:
        rows = self.execute_update(
            "UPDATE departments SET name = ? WHERE id = ?;",
            (name, dept_id)
        )
        return rows > 0
    
    def delete(self, dept_id: int) -> bool:
        try:
            rows = self.execute_update(
                "DELETE FROM departments WHERE id = ?;",
                (dept_id,)
            )
            return rows > 0
        except sqlite3.IntegrityError:
            return False


class PositionManager(DatabaseManager):
    """Управление должностями"""
    
    def get_all(self) -> List[Dict]:
        return self.execute_query("SELECT * FROM positions ORDER BY name;")
    
    def get_by_id(self, pos_id: int) -> Optional[Dict]:
        result = self.execute_query("SELECT * FROM positions WHERE id = ?;", (pos_id,))
        return result[0] if result else None
    
    def add(self, name: str, base_hourly_rate: float = 0) -> int:
        return self.execute_insert(
            "INSERT INTO positions (name, base_hourly_rate) VALUES (?, ?);",
            (name, base_hourly_rate)
        )
    
    def update(self, pos_id: int, name: str, base_hourly_rate: float) -> bool:
        rows = self.execute_update(
            "UPDATE positions SET name = ?, base_hourly_rate = ? WHERE id = ?;",
            (name, base_hourly_rate, pos_id)
        )
        return rows > 0
    
    def delete(self, pos_id: int) -> bool:
        try:
            rows = self.execute_update(
                "DELETE FROM positions WHERE id = ?;",
                (pos_id,)
            )
            return rows > 0
        except sqlite3.IntegrityError:
            return False


class EmployeeManager(DatabaseManager):
    """Управление сотрудниками"""
    
    def get_all(self, only_active: bool = True) -> List[Dict]:
        """Получить всех сотрудников"""
        try:
            if only_active:
                query = """
                    SELECT e.*, d.name as department_name, p.name as position_name,
                           p.base_hourly_rate
                    FROM employees e
                    LEFT JOIN departments d ON e.department_id = d.id
                    LEFT JOIN positions p ON e.position_id = p.id
                    WHERE e.is_active = 1
                    ORDER BY e.fio;
                """
            else:
                query = """
                    SELECT e.*, d.name as department_name, p.name as position_name,
                           p.base_hourly_rate
                    FROM employees e
                    LEFT JOIN departments d ON e.department_id = d.id
                    LEFT JOIN positions p ON e.position_id = p.id
                    ORDER BY e.is_active DESC, e.fio;
                """
            return self.execute_query(query)
        except Exception:
            return []
            
    def get_by_id(self, emp_id: int) -> Optional[Dict]:
        query = """
            SELECT e.*, d.name as department_name, p.name as position_name,
                   p.base_hourly_rate
            FROM employees e
            LEFT JOIN departments d ON e.department_id = d.id
            LEFT JOIN positions p ON e.position_id = p.id
            WHERE e.id = ?;
        """
        result = self.execute_query(query, (emp_id,))
        return result[0] if result else None
    
    def get_by_department(self, dept_id: int) -> List[Dict]:
        query = """
            SELECT e.*, p.name as position_name
            FROM employees e
            LEFT JOIN positions p ON e.position_id = p.id
            WHERE e.department_id = ? AND e.is_active = 1
            ORDER BY e.fio;
        """
        return self.execute_query(query, (dept_id,))
    
    def add(self, fio: str, department_id: int, position_id: int,
            hire_date: date, phone: str = "") -> int:
        return self.execute_insert("""
            INSERT INTO employees (fio, department_id, position_id, phone, hire_date, is_active)
            VALUES (?, ?, ?, ?, ?, 1);
        """, (fio, department_id, position_id, phone, hire_date.isoformat()))
    
    def update(self, emp_id: int, fio: str, department_id: int, 
               position_id: int, phone: str) -> bool:
        rows = self.execute_update("""
            UPDATE employees 
            SET fio = ?, department_id = ?, position_id = ?, phone = ?
            WHERE id = ?;
        """, (fio, department_id, position_id, phone, emp_id))
        return rows > 0
    
    def dismiss(self, emp_id: int, dismissal_date: date) -> bool:
        rows = self.execute_update("""
            UPDATE employees 
            SET is_active = 0, dismissal_date = ?
            WHERE id = ?;
        """, (dismissal_date.isoformat(), emp_id))
        return rows > 0
    
    def restore(self, emp_id: int) -> bool:
        rows = self.execute_update("""
            UPDATE employees 
            SET is_active = 1, dismissal_date = NULL
            WHERE id = ?;
        """, (emp_id,))
        return rows > 0
    
    def get_current_rate(self, emp_id: int, on_date: date = None) -> Optional[float]:
        """Получить действующую ставку сотрудника на указанную дату"""
        if on_date is None:
            on_date = date.today()
        
        print(f"Получение ставки для сотрудника {emp_id} на дату {on_date}")
        
        # Сначала ищем индивидуальную ставку
        query = """
            SELECT hourly_rate FROM employee_rates
            WHERE employee_id = ? 
              AND effective_from <= ?
              AND (effective_to IS NULL OR effective_to >= ?)
            ORDER BY effective_from DESC LIMIT 1;
        """
        result = self.execute_query(query, (emp_id, on_date.isoformat(), on_date.isoformat()))
        
        if result:
            rate = result[0]['hourly_rate']
            print(f"  Найдена индивидуальная ставка: {rate}")
            return rate
        
        # Если нет индивидуальной, берём базовую из должности
        query = """
            SELECT p.base_hourly_rate
            FROM employees e
            JOIN positions p ON e.position_id = p.id
            WHERE e.id = ?;
        """
        result = self.execute_query(query, (emp_id,))
        rate = result[0]['base_hourly_rate'] if result else None
        print(f"  Базовая ставка из должности: {rate}")
        return rate
            
    def set_rate(self, emp_id: int, hourly_rate: float, 
                 effective_from: date, effective_to: date = None, note: str = "") -> int:
        return self.execute_insert("""
            INSERT INTO employee_rates (employee_id, hourly_rate, effective_from, effective_to, note)
            VALUES (?, ?, ?, ?, ?);
        """, (emp_id, hourly_rate, effective_from.isoformat(), 
              effective_to.isoformat() if effective_to else None, note))
    
    def get_all_with_details(self) -> List[Dict]:
        """Получить всех сотрудников с полной информацией и текущей ставкой"""
        try:
            today = date.today().isoformat()
            
            query = """
                SELECT 
                    e.*,
                    d.name as department_name,
                    p.name as position_name,
                    p.base_hourly_rate,
                    m.fio as manager_name,
                    (SELECT hourly_rate FROM employee_rates er 
                     WHERE er.employee_id = e.id 
                       AND er.effective_from <= ?
                       AND (er.effective_to IS NULL OR er.effective_to >= ?)
                     ORDER BY er.effective_from DESC LIMIT 1) as current_hourly_rate,
                    COALESCE((SELECT COUNT(*) FROM violations v WHERE v.employee_id = e.id), 0) as violations_count,
                    COALESCE((SELECT SUM(penalty_amount) FROM violations v WHERE v.employee_id = e.id), 0) as total_fines,
                    COALESCE((
                        SELECT SUM(
                            CASE 
                                WHEN s.actual_start_time IS NOT NULL AND s.actual_end_time IS NOT NULL 
                                THEN (julianday(s.actual_end_time) - julianday(s.actual_start_time)) * 24
                                ELSE 0 
                            END
                        ) FROM planned_work_schedule s 
                        WHERE s.employee_id = e.id
                    ), 0) as total_hours,
                    COALESCE((
                        SELECT COUNT(*) FROM planned_work_schedule s 
                        WHERE s.employee_id = e.id AND s.actual_end_time IS NOT NULL
                    ), 0) as shifts_count
                FROM employees e
                LEFT JOIN departments d ON e.department_id = d.id
                LEFT JOIN positions p ON e.position_id = p.id
                LEFT JOIN employees m ON e.manager_id = m.id
                ORDER BY e.fio;
            """
            result = self.execute_query(query, (today, today))
            print(f"get_all_with_details: найдено {len(result)} сотрудников")
            return result
        except Exception as e:
            print(f"Ошибка в get_all_with_details: {e}")
            import traceback
            traceback.print_exc()
            return []
                
    def get_employee_details(self, emp_id: int) -> Optional[Dict]:
        """Получить детальную информацию о сотруднике с руководителем и текущей ставкой"""
        today = date.today().isoformat()
        
        query = """
            SELECT 
                e.*,
                d.name as department_name,
                p.name as position_name,
                p.base_hourly_rate,
                m.fio as manager_name,
                m.id as manager_id,
                (SELECT hourly_rate FROM employee_rates er 
                 WHERE er.employee_id = e.id 
                   AND er.effective_from <= ?
                   AND (er.effective_to IS NULL OR er.effective_to >= ?)
                 ORDER BY er.effective_from DESC LIMIT 1) as current_hourly_rate
            FROM employees e
            LEFT JOIN departments d ON e.department_id = d.id
            LEFT JOIN positions p ON e.position_id = p.id
            LEFT JOIN employees m ON e.manager_id = m.id
            WHERE e.id = ?;
        """
        result = self.execute_query(query, (today, today, emp_id))
        if result:
            return result[0]
        return None
        
    def add_employee_full(self, employee_data: Dict) -> int:
        """Добавить нового сотрудника со всеми данными"""
        query = """
            INSERT INTO employees (
                fio, department_id, position_id, phone, 
                hire_date, is_active, birth_date, email, address,
                manager_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """
        emp_id = self.execute_insert(query, (
            employee_data.get('fio'),
            employee_data.get('department_id'),
            employee_data.get('position_id'),
            employee_data.get('phone'),
            employee_data.get('hire_date', date.today().isoformat()),
            1,  # is_active
            employee_data.get('birth_date'),
            employee_data.get('email'),
            employee_data.get('address'),
            employee_data.get('manager_id')
        ))
        
        # Сохраняем начальную ставку
        if emp_id and employee_data.get('hourly_rate'):
            self.set_rate(
                emp_id=emp_id,
                hourly_rate=employee_data['hourly_rate'],
                effective_from=date.fromisoformat(employee_data.get('hire_date', date.today().isoformat()))
            )
            print(f"✅ Установлена начальная ставка {employee_data['hourly_rate']} для сотрудника {emp_id}")
        
        return emp_id
    
    def update_employee_full(self, emp_id: int, employee_data: Dict) -> bool:
        """Обновить данные сотрудника"""
        query = """
            UPDATE employees 
            SET fio = ?, department_id = ?, position_id = ?, 
                phone = ?, birth_date = ?, email = ?, address = ?,
                manager_id = ?
            WHERE id = ?;
        """
        rows = self.execute_update(query, (
            employee_data.get('fio'),
            employee_data.get('department_id'),
            employee_data.get('position_id'),
            employee_data.get('phone'),
            employee_data.get('birth_date'),
            employee_data.get('email'),
            employee_data.get('address'),
            employee_data.get('manager_id'),
            emp_id
        ))
        return rows > 0

    def delete_employee(self, emp_id: int) -> bool:
        """Удалить сотрудника"""
        try:
            self.execute_update("DELETE FROM employee_rates WHERE employee_id = ?;", (emp_id,))
            self.execute_update("DELETE FROM planned_work_schedule WHERE employee_id = ?;", (emp_id,))
            self.execute_update("DELETE FROM attendance WHERE employee_id = ?;", (emp_id,))
            self.execute_update("DELETE FROM violations WHERE employee_id = ?;", (emp_id,))
            self.execute_update("DELETE FROM users WHERE employee_id = ?;", (emp_id,))
            rows = self.execute_update("DELETE FROM employees WHERE id = ?;", (emp_id,))
            return rows > 0
        except Exception:
            return False

    def get_department_stats(self, dept_id: int) -> Dict:
        """Получить статистику по отделу"""
        query = """
            SELECT 
                COUNT(*) as total_employees,
                SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END) as active_employees,
                (SELECT COUNT(*) FROM violations v 
                JOIN employees e ON v.employee_id = e.id 
                WHERE e.department_id = ?) as total_violations
            FROM employees
            WHERE department_id = ?;
        """
        result = self.execute_query(query, (dept_id, dept_id))
        return result[0] if result else {}
    
    def get_employee_schedule(self, emp_id: int, start_date: date, end_date: date) -> List[Dict]:
        """Получить график сотрудника за период"""
        query = """
            SELECT s.*, 
                CASE 
                    WHEN s.actual_start_time IS NOT NULL AND s.actual_end_time IS NOT NULL 
                    THEN (julianday(s.actual_end_time) - julianday(s.actual_start_time)) * 24
                    ELSE 0 
                END as hours_worked
            FROM planned_work_schedule s
            WHERE s.employee_id = ? AND s.work_date BETWEEN ? AND ?
            ORDER BY s.work_date;
        """
        return self.execute_query(query, (emp_id, start_date.isoformat(), end_date.isoformat()))
        
    def get_employee_violations(self, emp_id: int, limit: int = 50) -> List[Dict]:
        """Получить нарушения сотрудника"""
        query = """
            SELECT v.*, s.work_date, s.planned_start_time, s.planned_end_time
            FROM violations v
            LEFT JOIN planned_work_schedule s ON v.schedule_id = s.id
            WHERE v.employee_id = ?
            ORDER BY v.date DESC
            LIMIT ?;
        """
        return self.execute_query(query, (emp_id, limit))


class ScheduleManager(DatabaseManager):
    """Управление графиком работы"""
    
    def get_for_employee(self, emp_id: int, start_date: date, end_date: date) -> List[Dict]:
        query = """
            SELECT s.*, 
                CASE 
                    WHEN s.actual_start_time IS NOT NULL AND s.actual_end_time IS NOT NULL 
                    THEN (julianday(s.actual_end_time) - julianday(s.actual_start_time)) * 24
                    ELSE 0 
                END as hours_worked,
                CASE
                    WHEN s.actual_start_time IS NOT NULL AND s.actual_end_time IS NOT NULL THEN 'Отработано'
                    WHEN s.actual_start_time IS NOT NULL AND s.actual_end_time IS NULL THEN 'На работе'
                    WHEN s.actual_start_time IS NULL THEN 'Не начата'
                    ELSE 'Неизвестно'
                END as status
            FROM planned_work_schedule s
            WHERE s.employee_id = ? AND s.work_date BETWEEN ? AND ?
            ORDER BY s.work_date;
        """
        return self.execute_query(query, (emp_id, start_date.isoformat(), end_date.isoformat()))
    
    def get_for_department(self, dept_id: int, start_date: date, end_date: date) -> List[Dict]:
        query = """
            SELECT s.*, e.fio, p.name as position_name
            FROM planned_work_schedule s
            JOIN employees e ON s.employee_id = e.id
            LEFT JOIN positions p ON e.position_id = p.id
            WHERE e.department_id = ? AND s.work_date BETWEEN ? AND ?
            ORDER BY s.work_date, e.fio;
        """
        return self.execute_query(query, (dept_id, start_date.isoformat(), end_date.isoformat()))
    
    def get_today_for_all(self) -> List[Dict]:
        today = date.today().isoformat()
        query = """
            SELECT s.*, e.fio, d.name as department_name, p.name as position_name
            FROM planned_work_schedule s
            JOIN employees e ON s.employee_id = e.id
            LEFT JOIN departments d ON e.department_id = d.id
            LEFT JOIN positions p ON e.position_id = p.id
            WHERE s.work_date = ? AND e.is_active = 1
            ORDER BY d.name, e.fio;
        """
        return self.execute_query(query, (today,))
    
    def add_schedule(self, emp_id: int, work_date: date,
                     planned_start: time, planned_end: time) -> int:
        return self.execute_insert("""
            INSERT INTO planned_work_schedule 
                (employee_id, work_date, planned_start_time, planned_end_time)
            VALUES (?, ?, ?, ?);
        """, (emp_id, work_date.isoformat(), 
              planned_start.strftime('%H:%M'), planned_end.strftime('%H:%M')))
    
    def update_schedule(self, schedule_id: int, planned_start: time, planned_end: time) -> bool:
        rows = self.execute_update("""
            UPDATE planned_work_schedule 
            SET planned_start_time = ?, planned_end_time = ?
            WHERE id = ?;
        """, (planned_start.strftime('%H:%M'), planned_end.strftime('%H:%M'), schedule_id))
        return rows > 0
    
    def mark_attendance(self, schedule_id: int, actual_time: datetime, 
                        is_start: bool) -> bool:
        """Отметить фактическое время прихода/ухода"""
        try:
            if is_start:
                rows = self.execute_update("""
                    UPDATE planned_work_schedule 
                    SET actual_start_time = ?
                    WHERE id = ?;
                """, (actual_time.isoformat(), schedule_id))
                print(f"Обновление времени начала: schedule_id={schedule_id}, time={actual_time}, rows={rows}")
            else:
                rows = self.execute_update("""
                    UPDATE planned_work_schedule 
                    SET actual_end_time = ?
                    WHERE id = ? AND actual_start_time IS NOT NULL;
                """, (actual_time.isoformat(), schedule_id))
                print(f"Обновление времени окончания: schedule_id={schedule_id}, time={actual_time}, rows={rows}")
            
            if rows > 0:
                print("Пересчитываем заработок...")
                self.calculate_earnings(schedule_id)
            
            return rows > 0
        except Exception as e:
            print(f"Ошибка в mark_attendance: {e}")
            return False
                
    def calculate_earnings(self, schedule_id: int) -> Optional[float]:
        """Пересчитать заработок за смену"""
        try:
            query = """
                SELECT * FROM planned_work_schedule
                WHERE id = ?;
            """
            schedule = self.execute_query(query, (schedule_id,))
            if not schedule:
                print(f"Смена {schedule_id} не найдена")
                return None
            
            s = schedule[0]
            if not s['actual_start_time'] or not s['actual_end_time']:
                print("Нет фактического времени")
                # Даже если нет фактического времени, устанавливаем hours_worked = 0
                self.execute_update("""
                    UPDATE planned_work_schedule 
                    SET hours_worked = 0
                    WHERE id = ?;
                """, (schedule_id,))
                return None
            
            emp_manager = EmployeeManager()
            hourly_rate = emp_manager.get_current_rate(
                s['employee_id'], 
                date.fromisoformat(s['work_date'])
            )
            
            if not hourly_rate:
                print("Не удалось получить ставку")
                return None
            
            start = datetime.fromisoformat(s['actual_start_time'])
            end = datetime.fromisoformat(s['actual_end_time'])
            hours_worked = (end - start).total_seconds() / 3600
            
            # Используем bonus_deduction вместо fine_amount
            bonus_deduction = s.get('bonus_deduction', 0)
            if bonus_deduction is None:
                bonus_deduction = 0
                
            earned = hours_worked * hourly_rate - bonus_deduction
            
            # Обновляем и hours_worked, и earned_amount
            self.execute_update("""
                UPDATE planned_work_schedule 
                SET hours_worked = ?,
                    earned_amount = ?
                WHERE id = ?;
            """, (hours_worked, earned, schedule_id))
            
            print(f"Заработок пересчитан: {earned:.2f} (часы: {hours_worked:.2f}, ставка: {hourly_rate}, вычет: {bonus_deduction})")
            return earned
            
        except Exception as e:
            print(f"Ошибка в calculate_earnings: {e}")
            import traceback
            traceback.print_exc()
            return None
                    
    def get_all_future_shifts(self, emp_id: int) -> List[Dict]:
        """Получить все будущие смены сотрудника"""
        today = date.today().isoformat()
        query = """
            SELECT * FROM planned_work_schedule
            WHERE employee_id = ? AND work_date >= ? AND actual_start_time IS NULL
            ORDER BY work_date;
        """
        return self.execute_query(query, (emp_id, today))
    
    def get_all_other_employees_shifts(self, current_emp_id: int) -> List[Dict]:
        """Получить смены других сотрудников"""
        today = date.today().isoformat()
        query = """
            SELECT s.*, e.fio, e.department_id, d.name as department_name,
                   p.name as position_name
            FROM planned_work_schedule s
            JOIN employees e ON s.employee_id = e.id
            LEFT JOIN departments d ON e.department_id = d.id
            LEFT JOIN positions p ON e.position_id = p.id
            WHERE s.employee_id != ? AND s.work_date >= ? AND s.actual_start_time IS NULL
            ORDER BY s.work_date, e.fio;
        """
        return self.execute_query(query, (current_emp_id, today))


class AttendanceManager(DatabaseManager):
    """Управление отметками времени"""
    
    def add_record(self, emp_id: int, timestamp: datetime, 
                   event_type: str, source: str = 'rfid') -> int:
        return self.execute_insert("""
            INSERT INTO attendance (employee_id, timestamp, type, source)
            VALUES (?, ?, ?, ?);
        """, (emp_id, timestamp.isoformat(), event_type, source))
    
    def get_today_for_employee(self, emp_id: int) -> List[Dict]:
        today_start = datetime.now().replace(hour=0, minute=0, second=0).isoformat()
        query = """
            SELECT * FROM attendance
            WHERE employee_id = ? AND timestamp >= ?
            ORDER BY timestamp;
        """
        return self.execute_query(query, (emp_id, today_start))
    
    def get_last_for_employee(self, emp_id: int) -> Optional[Dict]:
        query = """
            SELECT * FROM attendance
            WHERE employee_id = ?
            ORDER BY timestamp DESC LIMIT 1;
        """
        result = self.execute_query(query, (emp_id,))
        return result[0] if result else None
    
    def process_attendance(self, emp_id: int, source: str = 'rfid', pin_code: str = None) -> Dict:
        """Обработка отметки с проверкой пин-кода и пороговых значений"""
        from database.db_manager import UserManager, SettingsManager, ViolationManager, NotificationManager, EmployeeManager
        
        if pin_code:
            user_manager = UserManager()
            user = user_manager.get_by_employee(emp_id)
            if not user or user.get('pin_code') != pin_code:
                return {
                    'success': False,
                    'error': 'Неверный пин-код'
                }
        
        now = datetime.now()
        settings_manager = SettingsManager()
        violation_manager = ViolationManager()
        notification_manager = NotificationManager()
        emp_manager = EmployeeManager()  # ← ЭТО БЫЛО ПРОПУЩЕНО
        
        # Получаем пороговые значения
        lateness_threshold = settings_manager.get_setting('lateness_threshold', 15)
        early_threshold = settings_manager.get_setting('early_departure_threshold', 15)
        
        last = self.get_last_for_employee(emp_id)
        
        if not last or last['type'] == 'out':
            event_type = 'in'
        else:
            event_type = 'out'
        
        record_id = self.add_record(emp_id, now, event_type, source)
        
        schedule_manager = ScheduleManager()
        today = date.today()
        
        # Получаем график на сегодня
        schedules = schedule_manager.get_for_employee(emp_id, today, today)
        
        result = {
            'success': True,
            'record_id': record_id,
            'employee_id': emp_id,
            'timestamp': now.isoformat(),
            'type': event_type,
            'source': source,
            'schedule_updated': False,
            'is_late': False,
            'is_early': False,
            'diff_minutes': 0,
            'unpaid_minutes': 0,
            'bonus_deduction': 0,
            'message': ''
        }
        
        employee = emp_manager.get_by_id(emp_id)
        
        if schedules:
            schedule = schedules[0]
            planned_date = date.fromisoformat(schedule['work_date'])
            
            if event_type == 'in' and not schedule['actual_start_time']:
                # Отметка прихода
                schedule_manager.mark_attendance(schedule['id'], now, True)
                result['schedule_updated'] = True
                result['schedule_id'] = schedule['id']
                
                # Проверяем опоздание (даже если отметка после полуночи)
                planned_time = datetime.strptime(schedule['planned_start_time'], '%H:%M').time()
                planned_dt = datetime.combine(planned_date, planned_time)
                
                # Если отметка после полуночи, но смена была вчера
                if now.date() > planned_date:
                    # Считаем опоздание как разницу между отметкой и плановым временем следующего дня
                    next_day = planned_date + timedelta(days=1)
                    planned_dt = datetime.combine(next_day, planned_time)
                
                diff_minutes = int((now - planned_dt).total_seconds() / 60)
                
                result['is_late'] = diff_minutes > lateness_threshold
                result['diff_minutes'] = diff_minutes
                
                if result['is_late']:
                    # Неоплачиваемые минуты = все минуты опоздания
                    result['unpaid_minutes'] = diff_minutes
                    
                    # Вычет из бонуса за опоздание
                    bonus_deduction = settings_manager.get_setting('lateness_deduction', 500)
                    result['bonus_deduction'] = bonus_deduction
                    
                    # Создаем запись о нарушении
                    violation_manager.add_violation(
                        emp_id=emp_id,
                        violation_type='lateness',
                        violation_date=planned_date,  # Дата смены, а не дата отметки
                        penalty=bonus_deduction,
                        schedule_id=schedule['id'],
                        comment=f"Опоздание на {diff_minutes} минут (отметка {now.strftime('%d.%m.%Y %H:%M')})"
                    )
                    
                    result['message'] = f"⚠️ Опоздание на {diff_minutes} минут!"
                else:
                    result['message'] = f"✅ Приход вовремя"
                
            elif event_type == 'out' and schedule['actual_start_time'] and not schedule['actual_end_time']:
                # Отметка ухода
                start_time = datetime.fromisoformat(schedule['actual_start_time'])
                schedule_manager.mark_attendance(schedule['id'], now, False)
                result['schedule_updated'] = True
                result['schedule_id'] = schedule['id']
                
                # Рассчитываем фактически отработанные часы
                worked_seconds = (now - start_time).total_seconds()
                worked_hours = worked_seconds / 3600
                
                # Проверяем ранний уход
                planned_time = datetime.strptime(schedule['planned_end_time'], '%H:%M').time()
                planned_dt = datetime.combine(planned_date, planned_time)
                
                # Если уход после полуночи, а смена была вчера
                if now.date() > planned_date:
                    next_day = planned_date + timedelta(days=1)
                    planned_dt = datetime.combine(next_day, planned_time)
                
                diff_minutes = int((planned_dt - now).total_seconds() / 60)
                
                result['is_early'] = diff_minutes > early_threshold
                result['diff_minutes'] = diff_minutes
                
                if result['is_early']:
                    # Неоплачиваемые минуты = сколько не доработал
                    result['unpaid_minutes'] = diff_minutes
                    
                    # Вычет из бонуса за ранний уход
                    bonus_deduction = settings_manager.get_setting('early_deduction', 300)
                    result['bonus_deduction'] = bonus_deduction
                    
                    # Создаем запись о нарушении
                    violation_manager.add_violation(
                        emp_id=emp_id,
                        violation_type='early_departure',
                        violation_date=planned_date,
                        penalty=bonus_deduction,
                        schedule_id=schedule['id'],
                        comment=f"Ранний уход на {diff_minutes} минут"
                    )
                    
                    result['message'] = f"⚠️ Ранний уход на {diff_minutes} минут!"
                else:
                    result['message'] = f"✅ Уход вовремя, отработано {worked_hours:.1f} ч"
                
                # Обновляем количество отработанных часов и вычеты
                self.execute_update("""
                    UPDATE planned_work_schedule 
                    SET hours_worked = ?,
                        bonus_deduction = bonus_deduction + ?
                    WHERE id = ?;
                """, (worked_hours, result['bonus_deduction'], schedule['id']))
        else:
            # Нет смены на сегодня
            result['message'] = f"✅ Отметка {event_type} зафиксирована (нет плановой смены)"
        
        # Создаем уведомления
        try:
            notification_manager.create_attendance_notification(
                emp_id, 
                event_type, 
                now.isoformat(),
                result.get('is_late', False),
                result.get('is_early', False),
                result.get('diff_minutes', 0),
                result.get('unpaid_minutes', 0),
                result.get('bonus_deduction', 0)
            )
        except Exception as e:
            print(f"Ошибка создания уведомления: {e}")
        
        # Отладочный вывод
        print(f"\n{'='*60}")
        print(f"ОТМЕТКА {event_type.upper()} для {employee['fio'] if employee else emp_id}")
        print(f"Время: {now.strftime('%d.%m.%Y %H:%M:%S')}")
        print(f"Опоздание: {result['is_late']}, минут: {result['diff_minutes']}")
        print(f"Вычет: {result['bonus_deduction']} ₽")
        print(f"{'='*60}\n")
        
        return result
                
class ViolationManager(DatabaseManager):
    """Управление нарушениями и расследованиями"""
    
    def add_violation(self, emp_id: int, violation_type: str, 
                      violation_date: date, penalty: float = 0,
                      schedule_id: int = None, comment: str = "") -> int:
        """Добавить нарушение/вычет"""
        try:
            print(f"=== add_violation ===")
            print(f"emp_id: {emp_id}")
            print(f"violation_type: {violation_type}")
            print(f"violation_date: {violation_date}")
            print(f"penalty: {penalty}")
            print(f"schedule_id: {schedule_id}")
            print(f"comment: {comment}")
            
            # Проверяем, что сотрудник существует
            emp_check = self.execute_query("SELECT id FROM employees WHERE id = ?;", (emp_id,))
            if not emp_check:
                print(f"Ошибка: сотрудник с ID {emp_id} не существует")
                return 0
            
            # Проверяем, что смена существует, если указана
            if schedule_id:
                schedule_check = self.execute_query(
                    "SELECT id FROM planned_work_schedule WHERE id = ?;", 
                    (schedule_id,)
                )
                if not schedule_check:
                    print(f"Ошибка: смена с ID {schedule_id} не существует")
                    return 0
                else:
                    print(f"Смена найдена: {schedule_check[0]}")
            
            # Проверяем допустимость типа нарушения
            valid_types = ['lateness', 'early_departure', 'missing_exit', 'no_show', 'other']
            if violation_type not in valid_types:
                print(f"Ошибка: недопустимый тип нарушения {violation_type}")
                violation_type = 'other'
            
            # Вставляем запись
            query = """
                INSERT INTO violations 
                    (employee_id, schedule_id, violation_type, date, penalty_amount, comment,
                     investigation_status)
                VALUES (?, ?, ?, ?, ?, ?, ?);
            """
            
            params = (
                emp_id, 
                schedule_id, 
                violation_type, 
                violation_date.isoformat(), 
                penalty, 
                comment,
                'resolved'  # Для ручных вычетов сразу resolved
            )
            
            print(f"SQL: {query}")
            print(f"Params: {params}")
            
            result = self.execute_insert(query, params)
            
            print(f"Результат execute_insert: {result}")
            
            if result and result > 0:
                print(f"✅ Вычет добавлен, ID: {result}")
                return result
            else:
                print("❌ execute_insert вернул 0")
                return 0
            
        except Exception as e:
            print(f"❌ Ошибка в add_violation: {e}")
            import traceback
            traceback.print_exc()
            return 0
                    
    def get_for_employee(self, emp_id: int, start_date: date, end_date: date) -> List[Dict]:
        """Получить нарушения сотрудника за период"""
        query = """
            SELECT v.*, s.work_date, s.planned_start_time, s.planned_end_time,
                   s.actual_start_time, s.actual_end_time
            FROM violations v
            LEFT JOIN planned_work_schedule s ON v.schedule_id = s.id
            WHERE v.employee_id = ? AND v.date BETWEEN ? AND ?
            ORDER BY v.date DESC;
        """
        return self.execute_query(query, (emp_id, start_date.isoformat(), end_date.isoformat()))
    
    def get_employee_violations(self, emp_id: int, limit: int = 50) -> List[Dict]:
        """Получить нарушения сотрудника с статусом расследования"""
        query = """
            SELECT v.*, s.work_date, s.planned_start_time, s.planned_end_time,
                   u.fio as resolver_name
            FROM violations v
            LEFT JOIN planned_work_schedule s ON v.schedule_id = s.id
            LEFT JOIN users u ON v.resolved_by = u.id
            WHERE v.employee_id = ?
            ORDER BY v.date DESC
            LIMIT ?;
        """
        return self.execute_query(query, (emp_id, limit))
    
    def get_for_department(self, dept_id: int, start_date: date, end_date: date) -> List[Dict]:
        """Получить нарушения по отделу за период"""
        query = """
            SELECT v.*, e.fio, d.name as department_name,
                   s.work_date, s.planned_start_time, s.planned_end_time
            FROM violations v
            JOIN employees e ON v.employee_id = e.id
            JOIN departments d ON e.department_id = d.id
            LEFT JOIN planned_work_schedule s ON v.schedule_id = s.id
            WHERE e.department_id = ? AND v.date BETWEEN ? AND ?
            ORDER BY v.date DESC, e.fio;
        """
        return self.execute_query(query, (dept_id, start_date.isoformat(), end_date.isoformat()))
    
    def resolve_investigation(self, violation_id: int, resolution: str, 
                             comment: str, resolved_by: int, 
                             converted_type: str = None) -> bool:
        """Разрешить расследование нарушения"""
        from database.db_manager import SettingsManager
        
        if resolution == 'dismissed':
            status = 'dismissed'
            penalty = 0
        elif resolution == 'converted' and converted_type:
            status = 'converted'
            settings = SettingsManager()
            if converted_type == 'lateness':
                penalty = settings.get_setting('lateness_fine', 500)
            elif converted_type == 'early_departure':
                penalty = settings.get_setting('early_departure_fine', 300)
            else:
                penalty = 0
        else:
            return False
        
        now = datetime.now()
        
        rows = self.execute_update("""
            UPDATE violations 
            SET investigation_status = ?, 
                resolution_comment = ?,
                resolved_by = ?,
                resolved_at = ?,
                converted_to_type = ?,
                penalty_amount = ?
            WHERE id = ?;
        """, (status, comment, resolved_by, now.isoformat(), converted_type, penalty, violation_id))
        
        return rows > 0
    
    def get_pending_investigations(self) -> List[Dict]:
        """Получить все ожидающие расследования"""
        query = """
            SELECT v.*, e.fio, e.department_id, d.name as department_name,
                   s.work_date, s.planned_start_time, s.planned_end_time
            FROM violations v
            JOIN employees e ON v.employee_id = e.id
            LEFT JOIN departments d ON e.department_id = d.id
            LEFT JOIN planned_work_schedule s ON v.schedule_id = s.id
            WHERE v.investigation_status = 'pending'
            ORDER BY v.date DESC;
        """
        return self.execute_query(query)
    
class SwapRequestManager(DatabaseManager):
    """Управление заявками на обмен сменами"""
    
    def create_request(self, initiator_id: int, target_id: int,
                       initiator_shift_id: int, target_shift_id: int) -> int:
        """Создать заявку на обмен сменами с проверками"""
        try:
            shifts_query = """
                SELECT s.*, e.fio, p.base_hourly_rate,
                       d.name as department_name
                FROM planned_work_schedule s
                JOIN employees e ON s.employee_id = e.id
                LEFT JOIN positions p ON e.position_id = p.id
                LEFT JOIN departments d ON e.department_id = d.id
                WHERE s.id IN (?, ?);
            """
            shifts = self.execute_query(shifts_query, (initiator_shift_id, target_shift_id))
            
            if len(shifts) != 2:
                return 0
            
            initiator_shift = None
            target_shift = None
            
            for s in shifts:
                if s['employee_id'] == initiator_id:
                    initiator_shift = s
                elif s['employee_id'] == target_id:
                    target_shift = s
            
            if not initiator_shift or not target_shift:
                return 0
            
            today = date.today().isoformat()
            if initiator_shift['work_date'] < today or target_shift['work_date'] < today:
                return 0
            
            if initiator_shift['work_date'] == target_shift['work_date']:
                return 0
            
            if (initiator_shift['planned_start_time'] != target_shift['planned_start_time'] or
                initiator_shift['planned_end_time'] != target_shift['planned_end_time']):
                return 0
            
            conflict1 = self.execute_query("""
                SELECT id FROM planned_work_schedule 
                WHERE employee_id = ? AND work_date = ? AND id != ?;
            """, (target_id, initiator_shift['work_date'], target_shift_id))
            
            if conflict1:
                return 0
            
            conflict2 = self.execute_query("""
                SELECT id FROM planned_work_schedule 
                WHERE employee_id = ? AND work_date = ? AND id != ?;
            """, (initiator_id, target_shift['work_date'], initiator_shift_id))
            
            if conflict2:
                return 0
            
            active = self.execute_query("""
                SELECT r.id 
                FROM shift_swap_requests r
                JOIN planned_work_schedule s1 ON r.initiator_shift_id = s1.id
                JOIN planned_work_schedule s2 ON r.target_shift_id = s2.id
                WHERE r.status = 'pending'
                  AND (s1.work_date IN (?, ?) OR s2.work_date IN (?, ?));
            """, (initiator_shift['work_date'], target_shift['work_date'],
                  initiator_shift['work_date'], target_shift['work_date']))
            
            if active:
                return 0
            
            return self.execute_insert("""
                INSERT INTO shift_swap_requests 
                    (initiator_employee_id, target_employee_id, 
                     initiator_shift_id, target_shift_id, status)
                VALUES (?, ?, ?, ?, 'pending');
            """, (initiator_id, target_id, initiator_shift_id, target_shift_id))
            
        except Exception:
            return 0
    
    def respond_to_request(self, request_id: int, approve: bool, comment: str = "") -> bool:
        """Ответ на заявку об обмене"""
        try:
            check = self.execute_query(
                "SELECT status FROM shift_swap_requests WHERE id = ?;",
                (request_id,)
            )
            
            if not check or check[0]['status'] != 'pending':
                return False
            
            if approve:
                shift_check = self.execute_query("""
                    SELECT 
                        r.id,
                        s1.id as init_shift_id,
                        s2.id as target_shift_id,
                        s1.employee_id as emp1,
                        s2.employee_id as emp2,
                        s1.work_date as date1,
                        s2.work_date as date2
                    FROM shift_swap_requests r
                    JOIN planned_work_schedule s1 ON r.initiator_shift_id = s1.id
                    JOIN planned_work_schedule s2 ON r.target_shift_id = s2.id
                    WHERE r.id = ?;
                """, (request_id,))
                
                if shift_check:
                    s = shift_check[0]
                    
                    conflict1 = self.execute_query("""
                        SELECT id FROM planned_work_schedule 
                        WHERE employee_id = ? AND work_date = ? AND id != ?;
                    """, (s['emp1'], s['date2'], s['target_shift_id']))
                    
                    conflict2 = self.execute_query("""
                        SELECT id FROM planned_work_schedule 
                        WHERE employee_id = ? AND work_date = ? AND id != ?;
                    """, (s['emp2'], s['date1'], s['init_shift_id']))
                    
                    if conflict1 or conflict2:
                        return False
            
            status = 'approved' if approve else 'rejected'
            now = datetime.now()
            
            rows = self.execute_update("""
                UPDATE shift_swap_requests 
                SET status = ?, responded_at = ?, response_comment = ?
                WHERE id = ? AND status = 'pending';
            """, (status, now.isoformat(), comment, request_id))
            
            if rows > 0 and approve:
                success = self._swap_shifts(request_id)
                if not success:
                    self.execute_update("""
                        UPDATE shift_swap_requests 
                        SET status = 'pending', responded_at = NULL, response_comment = NULL
                        WHERE id = ?;
                    """, (request_id,))
                    return False
            
            return rows > 0
            
        except Exception:
            return False
        
    def _swap_shifts(self, request_id: int):
        """Выполнить обмен сменами"""
        try:
            query = """
                SELECT initiator_shift_id, target_shift_id, 
                       initiator_employee_id, target_employee_id
                FROM shift_swap_requests WHERE id = ?;
            """
            request = self.execute_query(query, (request_id,))
            if not request:
                return False
            
            r = request[0]
            
            query = "SELECT id, employee_id, work_date FROM planned_work_schedule WHERE id = ?;"
            init_shift = self.execute_query(query, (r['initiator_shift_id'],))
            target_shift = self.execute_query(query, (r['target_shift_id'],))
            
            if not init_shift or not target_shift:
                return False
            
            init_shift = init_shift[0]
            target_shift = target_shift[0]
            
            emp_check = self.execute_query(
                "SELECT id FROM employees WHERE id IN (?, ?);",
                (init_shift['employee_id'], target_shift['employee_id'])
            )
            if len(emp_check) != 2:
                return False
            
            check_init = self.execute_query("""
                SELECT id FROM planned_work_schedule 
                WHERE employee_id = ? AND work_date = ? AND id != ?;
            """, (target_shift['employee_id'], init_shift['work_date'], r['initiator_shift_id']))
            
            if check_init:
                return False
            
            check_target = self.execute_query("""
                SELECT id FROM planned_work_schedule 
                WHERE employee_id = ? AND work_date = ? AND id != ?;
            """, (init_shift['employee_id'], target_shift['work_date'], r['target_shift_id']))
            
            if check_target:
                return False
            
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                try:
                    cursor.execute("PRAGMA foreign_keys = OFF;")
                    
                    cursor.execute("""
                        UPDATE planned_work_schedule 
                        SET employee_id = ? 
                        WHERE id = ?;
                    """, (target_shift['employee_id'], r['initiator_shift_id']))
                    
                    cursor.execute("""
                        UPDATE planned_work_schedule 
                        SET employee_id = ? 
                        WHERE id = ?;
                    """, (init_shift['employee_id'], r['target_shift_id']))
                    
                    cursor.execute("PRAGMA foreign_keys = ON;")
                    conn.commit()
                    return True
                    
                except Exception:
                    conn.rollback()
                    cursor.execute("PRAGMA foreign_keys = ON;")
                    return False
            
        except Exception:
            return False
            
    def get_request_by_id(self, request_id: int) -> Optional[Dict]:
        """Получить запрос по ID"""
        query = """
            SELECT r.*, 
                   e_init.fio as initiator_name,
                   e_target.fio as target_name,
                   s_init.work_date as initiator_date,
                   s_init.planned_start_time as initiator_start,
                   s_init.planned_end_time as initiator_end,
                   s_target.work_date as target_date,
                   s_target.planned_start_time as target_start,
                   s_target.planned_end_time as target_end
            FROM shift_swap_requests r
            JOIN employees e_init ON r.initiator_employee_id = e_init.id
            JOIN employees e_target ON r.target_employee_id = e_target.id
            JOIN planned_work_schedule s_init ON r.initiator_shift_id = s_init.id
            JOIN planned_work_schedule s_target ON r.target_shift_id = s_target.id
            WHERE r.id = ?;
        """
        result = self.execute_query(query, (request_id,))
        return result[0] if result else None
    
    def get_pending_for_employee(self, emp_id: int) -> List[Dict]:
        """Получить ожидающие заявки для сотрудника"""
        query = """
            SELECT r.*, 
                   e_init.fio as initiator_name,
                   e_target.fio as target_name,
                   s_init.work_date as initiator_date,
                   s_init.planned_start_time as initiator_start,
                   s_init.planned_end_time as initiator_end,
                   s_target.work_date as target_date,
                   s_target.planned_start_time as target_start,
                   s_target.planned_end_time as target_end
            FROM shift_swap_requests r
            JOIN employees e_init ON r.initiator_employee_id = e_init.id
            JOIN employees e_target ON r.target_employee_id = e_target.id
            JOIN planned_work_schedule s_init ON r.initiator_shift_id = s_init.id
            JOIN planned_work_schedule s_target ON r.target_shift_id = s_target.id
            WHERE (r.initiator_employee_id = ? OR r.target_employee_id = ?)
              AND r.status = 'pending'
            ORDER BY r.requested_at DESC;
        """
        return self.execute_query(query, (emp_id, emp_id))
    
    def get_active_request_for_shifts(self, initiator_shift_id: int, target_shift_id: int) -> Optional[Dict]:
        """Проверить, есть ли активный запрос для указанных смен"""
        query = """
            SELECT * FROM shift_swap_requests 
            WHERE ((initiator_shift_id = ? AND target_shift_id = ?) 
                   OR (initiator_shift_id = ? AND target_shift_id = ?))
              AND status = 'pending'
            LIMIT 1;
        """
        result = self.execute_query(query, (initiator_shift_id, target_shift_id, 
                                            target_shift_id, initiator_shift_id))
        return result[0] if result else None
    
    def verify_swap_completion(self, request_id: int) -> bool:
        """Проверить, что обмен сменами действительно выполнен"""
        query = """
            SELECT r.initiator_shift_id, r.target_shift_id,
                   s1.employee_id as initiator_new_employee,
                   s2.employee_id as target_new_employee,
                   r.initiator_employee_id as original_initiator,
                   r.target_employee_id as original_target
            FROM shift_swap_requests r
            JOIN planned_work_schedule s1 ON r.initiator_shift_id = s1.id
            JOIN planned_work_schedule s2 ON r.target_shift_id = s2.id
            WHERE r.id = ?;
        """
        result = self.execute_query(query, (request_id,))
        if not result:
            return False
        
        r = result[0]
        return (r['initiator_new_employee'] == r['original_target'] and 
                r['target_new_employee'] == r['original_initiator'])
                
    def get_pending_for_user(self, user_id: int) -> List[Dict]:
        """Получить ожидающие запросы для пользователя (где он целевой)"""
        query = """
            SELECT r.*, 
                   e_init.fio as initiator_name,
                   s_init.work_date as initiator_date,
                   s_init.planned_start_time as initiator_start,
                   s_init.planned_end_time as initiator_end
            FROM shift_swap_requests r
            JOIN users u ON r.target_employee_id = u.employee_id
            JOIN employees e_init ON r.initiator_employee_id = e_init.id
            JOIN planned_work_schedule s_init ON r.initiator_shift_id = s_init.id
            WHERE u.id = ? AND r.status = 'pending'
            ORDER BY r.requested_at DESC;
        """
        return self.execute_query(query, (user_id,))
    
    def can_swap_shifts(self, request_id: int) -> bool:
        """Проверить, возможен ли обмен сменами"""
        try:
            query = """
                SELECT s1.employee_id as emp1, s1.work_date as date1,
                       s2.employee_id as emp2, s2.work_date as date2
                FROM shift_swap_requests r
                JOIN planned_work_schedule s1 ON r.initiator_shift_id = s1.id
                JOIN planned_work_schedule s2 ON r.target_shift_id = s2.id
                WHERE r.id = ?;
            """
            shifts = self.execute_query(query, (request_id,))
            
            if not shifts:
                return False
            
            s = shifts[0]
            
            conflict1 = self.execute_query("""
                SELECT id FROM planned_work_schedule 
                WHERE employee_id = ? AND work_date = ?;
            """, (s['emp2'], s['date1']))
            
            conflict2 = self.execute_query("""
                SELECT id FROM planned_work_schedule 
                WHERE employee_id = ? AND work_date = ?;
            """, (s['emp1'], s['date2']))
            
            return not (conflict1 or conflict2)
            
        except Exception:
            return False


class PayrollManager(DatabaseManager):
    """Управление расчётом зарплаты"""
    
    def create_period(self, name: str, start_date: date, end_date: date) -> int:
        return self.execute_insert("""
            INSERT INTO payroll_periods (name, start_date, end_date)
            VALUES (?, ?, ?);
        """, (name, start_date.isoformat(), end_date.isoformat()))
    
    def get_open_period(self) -> Optional[Dict]:
        query = """
            SELECT * FROM payroll_periods 
            WHERE status = 'open' 
            ORDER BY start_date DESC LIMIT 1;
        """
        result = self.execute_query(query)
        return result[0] if result else None
    
    def close_period(self, period_id: int, closed_by_user_id: int) -> bool:
        now = datetime.now()
        rows = self.execute_update("""
            UPDATE payroll_periods 
            SET status = 'closed', closed_at = ?, closed_by = ?
            WHERE id = ? AND status = 'open';
        """, (now.isoformat(), closed_by_user_id, period_id))
        return rows > 0
    
    def calculate_for_period(self, period_id: int) -> List[Dict]:
        period = self.execute_query("SELECT * FROM payroll_periods WHERE id = ?;", (period_id,))
        if not period:
            return []
        
        p = period[0]
        start = date.fromisoformat(p['start_date'])
        end = date.fromisoformat(p['end_date'])
        
        query = """
            SELECT s.*, e.fio, d.name as department_name,
                   e.department_id
            FROM planned_work_schedule s
            JOIN employees e ON s.employee_id = e.id
            JOIN departments d ON e.department_id = d.id
            WHERE s.work_date BETWEEN ? AND ?
              AND s.actual_start_time IS NOT NULL
              AND s.actual_end_time IS NOT NULL
            ORDER BY e.department_id, e.fio, s.work_date;
        """
        shifts = self.execute_query(query, (start.isoformat(), end.isoformat()))
        
        emp_total = {}
        for shift in shifts:
            emp_id = shift['employee_id']
            if emp_id not in emp_total:
                emp_total[emp_id] = {
                    'employee_id': emp_id,
                    'fio': shift['fio'],
                    'department': shift['department_name'],
                    'total_hours': 0,
                    'total_earned': 0,
                    'total_fines': 0,
                    'shifts_count': 0
                }
            
            start_time = datetime.fromisoformat(shift['actual_start_time'])
            end_time = datetime.fromisoformat(shift['actual_end_time'])
            hours = (end_time - start_time).total_seconds() / 3600
            
            emp_total[emp_id]['total_hours'] += hours
            emp_total[emp_id]['total_earned'] += shift['earned_amount'] or 0
            emp_total[emp_id]['total_fines'] += shift['fine_amount'] or 0
            emp_total[emp_id]['shifts_count'] += 1
        
        return list(emp_total.values())


class UserManager(DatabaseManager):
    """Управление пользователями системы"""
    
    def create_user(self, username: str, password_hash: str, 
                    role: str, employee_id: int = None, pin_code: str = None) -> int:
        """Создать пользователя с возможностью указания пин-кода"""
        return self.execute_insert("""
            INSERT INTO users (username, password_hash, employee_id, role, pin_code)
            VALUES (?, ?, ?, ?, ?);
        """, (username, password_hash, employee_id, role, pin_code))
    
    def get_by_username(self, username: str) -> Optional[Dict]:
        query = """
            SELECT u.*, e.fio 
            FROM users u
            LEFT JOIN employees e ON u.employee_id = e.id
            WHERE u.username = ?;
        """
        result = self.execute_query(query, (username,))
        return result[0] if result else None
    
    def get_by_employee(self, employee_id: int) -> Optional[Dict]:
        query = """
            SELECT u.*, e.fio 
            FROM users u
            JOIN employees e ON u.employee_id = e.id
            WHERE u.employee_id = ?;
        """
        result = self.execute_query(query, (employee_id,))
        return result[0] if result else None
    
    def update_role(self, user_id: int, new_role: str) -> bool:
        rows = self.execute_update("""
            UPDATE users SET role = ? WHERE id = ?;
        """, (new_role, user_id))
        return rows > 0
    
    def change_password(self, user_id: int, new_password_hash: str) -> bool:
        rows = self.execute_update("""
            UPDATE users SET password_hash = ? WHERE id = ?;
        """, (new_password_hash, user_id))
        return rows > 0
    
    def set_pin_code(self, user_id: int, pin_code: str) -> bool:
        """Установить пин-код для пользователя"""
        rows = self.execute_update("""
            UPDATE users SET pin_code = ? WHERE id = ?;
        """, (pin_code, user_id))
        return rows > 0
    
    def verify_pin_code(self, employee_id: int, pin_code: str) -> bool:
        """Проверить пин-код сотрудника"""
        query = """
            SELECT pin_code FROM users WHERE employee_id = ?;
        """
        result = self.execute_query(query, (employee_id,))
        return result and result[0]['pin_code'] == pin_code


class NotificationManager(DatabaseManager):
    """Управление уведомлениями"""
    
    def add_notification(self, recipient_user_id: int, notif_type: str, message: str) -> int:
        """Добавить уведомление для пользователя"""
        return self.execute_insert("""
            INSERT INTO notifications (recipient_id, type, message, is_read, created_at)
            VALUES (?, ?, ?, 0, CURRENT_TIMESTAMP);
        """, (recipient_user_id, notif_type, message))
    
    def create_attendance_notification(self, employee_id, event_type, timestamp,
                                       is_late=False, is_early=False, diff_minutes=0,
                                       unpaid_minutes=0, bonus_deduction=0):
        """Создать уведомление об отметке прихода/ухода"""
        from database.db_manager import EmployeeManager, UserManager, SettingsManager
        
        emp_manager = EmployeeManager()
        user_manager = UserManager()
        settings_manager = SettingsManager()
        
        employee = emp_manager.get_by_id(employee_id)
        if not employee:
            return None
        
        notify_managers = settings_manager.get_setting('notify_managers', True)
        notify_hr = settings_manager.get_setting('notify_hr', True)
        
        from database.db_manager import ScheduleManager
        schedule_manager = ScheduleManager()
        today = date.today()
        schedules = schedule_manager.get_for_employee(employee_id, today, today)
        
        planned_time = None
        time_str = datetime.fromisoformat(timestamp).strftime('%H:%M')
        date_str = datetime.fromisoformat(timestamp).strftime('%d.%m.%Y')
        
        if schedules:
            schedule = schedules[0]
            if event_type == 'in':
                planned_time = schedule['planned_start_time']
            else:
                planned_time = schedule['planned_end_time']
        
        # Формируем сообщение для сотрудника
        if event_type == 'in':
            if planned_time:
                if is_late:
                    message = (f"✅ Зафиксирована отметка прихода. "
                              f"📅 Дата: {date_str}\n"
                              f"🕐 Время прихода: {time_str}\n"
                              f"📅 План: {planned_time}\n"
                              f"⚠️ Опоздание: {diff_minutes} мин\n"
                              f"💰 Вычет из премии: {bonus_deduction} ₽")
                    notif_type = 'lateness'
                else:
                    message = (f"✅ Зафиксирована отметка прихода. "
                              f"📅 Дата: {date_str}\n"
                              f"🕐 Время прихода: {time_str}\n"
                              f"📅 План: {planned_time}\n"
                              f"✅ Опоздание не зафиксировано")
                    notif_type = 'attendance_in'
            else:
                message = (f"✅ Зафиксирована отметка прихода. "
                          f"📅 Дата: {date_str}\n"
                          f"🕐 Время: {time_str}")
                notif_type = 'attendance_in'
        else:
            if planned_time:
                if is_early:
                    message = (f"✅ Зафиксирована отметка ухода. "
                              f"📅 Дата: {date_str}\n"
                              f"🕐 Время ухода: {time_str}\n"
                              f"📅 План: {planned_time}\n"
                              f"⚠️ Ранний уход: {diff_minutes} мин\n"
                              f"💰 Вычет из премии: {bonus_deduction} ₽")
                    notif_type = 'early_departure'
                else:
                    message = (f"✅ Зафиксирована отметка ухода. "
                              f"📅 Дата: {date_str}\n"
                              f"🕐 Время ухода: {time_str}\n"
                              f"📅 План: {planned_time}")
                    notif_type = 'attendance_out'
            else:
                message = (f"✅ Зафиксирована отметка ухода. "
                          f"📅 Дата: {date_str}\n"
                          f"🕐 Время: {time_str}")
                notif_type = 'attendance_out'
        
        # Отправка уведомлений
        sent_to = set()
        
        # 1. Уведомление самому сотруднику
        user = user_manager.get_by_employee(employee_id)
        if user:
            self.add_notification(user['id'], notif_type, message)
            sent_to.add(user['id'])
            print(f"✅ Уведомление отправлено сотруднику {employee['fio']}")
        
        # Формируем сообщение для руководителей
        if is_late or is_early:
            manager_message = (f"⚠️ Нарушение: {'Опоздание' if is_late else 'Ранний уход'}\n"
                             f"👤 Сотрудник: {employee['fio']}\n"
                             f"📅 Дата смены: {date_str}\n"
                             f"🕐 План: {planned_time}\n"
                             f"🕐 Факт: {time_str}\n"
                             f"⏱ Отклонение: {diff_minutes} мин\n"
                             f"💰 Вычет: {bonus_deduction} ₽")
        else:
            manager_message = (f"✅ Отметка {'прихода' if event_type=='in' else 'ухода'}\n"
                             f"👤 Сотрудник: {employee['fio']}\n"
                             f"🕐 Время: {time_str}")
        
        # 2. Руководителю отдела
        if notify_managers and employee.get('department_id'):
            managers = user_manager.execute_query("""
                SELECT u.* FROM users u
                JOIN employees e ON u.employee_id = e.id
                WHERE e.department_id = ? AND u.role = 'manager'
            """, (employee['department_id'],))
            
            for manager in managers:
                if manager['id'] not in sent_to:
                    self.add_notification(manager['id'], notif_type, manager_message)
                    sent_to.add(manager['id'])
                    print(f"✅ Уведомление отправлено руководителю")
        
        # 3. HR и администраторам
        if notify_hr:
            hr_admins = user_manager.execute_query("""
                SELECT * FROM users WHERE role IN ('hr', 'admin')
            """)
            
            for hr_admin in hr_admins:
                if hr_admin['id'] not in sent_to:
                    self.add_notification(hr_admin['id'], notif_type, manager_message)
                    sent_to.add(hr_admin['id'])
                    print(f"✅ Уведомление отправлено HR/Admin")
        
        return True
        
    def create_swap_request_notification(self, request_id: int, initiator_id: int, 
                                         target_id: int, initiator_shift, target_shift):
        """Создать уведомление о запросе на обмен сменами"""
        from database.db_manager import EmployeeManager, UserManager
        
        emp_manager = EmployeeManager()
        user_manager = UserManager()
        
        initiator = emp_manager.get_by_id(initiator_id)
        target = emp_manager.get_by_id(target_id)
        
        if not initiator or not target:
            return None
        
        target_user = user_manager.get_by_employee(target_id)
        if target_user:
            initiator_shift_str = (f"{initiator_shift['work_date']} "
                                   f"{initiator_shift['planned_start_time']}-{initiator_shift['planned_end_time']}")
            target_shift_str = (f"{target_shift['work_date']} "
                                f"{target_shift['planned_start_time']}-{target_shift['planned_end_time']}")
            
            message = (f"🔄 Сотрудник {initiator['fio']} запрашивает обмен сменами.\n"
                      f"📅 Ваша смена: {target_shift_str}\n"
                      f"🔄 Смена на обмен: {initiator_shift_str}")
            
            self.add_notification(target_user['id'], 'swap_request', message)
        
        return True
    
    def create_swap_completion_notification(self, request_id: int):
        """Создать уведомление о завершении обмена сменами"""
        from database.db_manager import SwapRequestManager, EmployeeManager, UserManager
        
        swap_manager = SwapRequestManager()
        emp_manager = EmployeeManager()
        user_manager = UserManager()
        
        request = swap_manager.get_request_by_id(request_id)
        if not request:
            return
        
        initiator_user = user_manager.get_by_employee(request['initiator_employee_id'])
        if initiator_user:
            message = (f"Обмен сменами утвержден. "
                      f"Ваша новая смена: {request['target_date']} {request['target_start']}-{request['target_end']}")
            self.add_notification_with_reference(
                initiator_user['id'],
                'swap_completed',
                message,
                request_id
            )
        
        target_user = user_manager.get_by_employee(request['target_employee_id'])
        if target_user:
            message = (f"Обмен сменами утвержден. "
                      f"Ваша новая смена: {request['initiator_date']} {request['initiator_start']}-{request['initiator_end']}")
            self.add_notification_with_reference(
                target_user['id'],
                'swap_completed',
                message,
                request_id
            )
    
    def create_missing_exit_notification(self, employee_id, schedule):
        """Создать уведомление о неотмеченном выходе"""
        from database.db_manager import EmployeeManager, UserManager, SettingsManager
        
        emp_manager = EmployeeManager()
        user_manager = UserManager()
        settings_manager = SettingsManager()
        
        employee = emp_manager.get_by_id(employee_id)
        if not employee:
            return None
        
        notify_managers = settings_manager.get_setting('notify_managers', True)
        notify_hr = settings_manager.get_setting('notify_hr', True)
        
        user = user_manager.get_by_employee(employee_id)
        if user:
            message = ("⚠️ Неотмеченный выход. Нарушение.\n"
                      "Будет проведена проверка фактического времени окончания смены.")
            self.add_notification(user['id'], 'missing_exit', message)
        
        manager_message = (f"⚠️ Неотмеченный выход. Нарушение отметки выхода у сотрудника "
                          f"👤 {employee['fio']} из отдела {employee.get('department_name', 'Неизвестно')}.\n"
                          f"📅 Смена: {schedule['work_date']} "
                          f"{schedule['planned_start_time']}-{schedule['planned_end_time']}\n"
                          f"Необходимо проведение проверки фактического окончания смены.")
        
        if notify_managers and employee.get('department_id'):
            managers = user_manager.execute_query("""
                SELECT u.* FROM users u
                JOIN employees e ON u.employee_id = e.id
                WHERE e.department_id = ? AND u.role = 'manager'
            """, (employee['department_id'],))
            
            for manager in managers:
                if manager['employee_id'] != employee_id:
                    self.add_notification(manager['id'], 'missing_exit', manager_message)
        
        if notify_hr:
            hr_admins = user_manager.execute_query("""
                SELECT * FROM users WHERE role IN ('hr', 'admin')
            """)
            
            for hr_admin in hr_admins:
                if hr_admin['employee_id'] != employee_id:
                    self.add_notification(hr_admin['id'], 'missing_exit', manager_message)
        
        return True
    
    def create_no_show_notification(self, employee_id, schedule):
        """Создать уведомление о неявке на работу"""
        from database.db_manager import EmployeeManager, UserManager, SettingsManager
        
        emp_manager = EmployeeManager()
        user_manager = UserManager()
        settings_manager = SettingsManager()
        
        employee = emp_manager.get_by_id(employee_id)
        if not employee:
            return None
        
        notify_managers = settings_manager.get_setting('notify_managers', True)
        notify_hr = settings_manager.get_setting('notify_hr', True)
        
        user = user_manager.get_by_employee(employee_id)
        if user:
            message = ("⚠️ Неявка на работу. Нарушение.\n"
                      "Запланированная смена не была отмечена.")
            self.add_notification(user['id'], 'no_show', message)
        
        manager_message = (f"⚠️ Неявка на работу. Нарушение у сотрудника "
                          f"👤 {employee['fio']} из отдела {employee.get('department_name', 'Неизвестно')}.\n"
                          f"📅 Запланированная смена: {schedule['work_date']} "
                          f"{schedule['planned_start_time']}-{schedule['planned_end_time']}")
        
        if notify_managers and employee.get('department_id'):
            managers = user_manager.execute_query("""
                SELECT u.* FROM users u
                JOIN employees e ON u.employee_id = e.id
                WHERE e.department_id = ? AND u.role = 'manager'
            """, (employee['department_id'],))
            
            for manager in managers:
                if manager['employee_id'] != employee_id:
                    self.add_notification(manager['id'], 'no_show', manager_message)
        
        if notify_hr:
            hr_admins = user_manager.execute_query("""
                SELECT * FROM users WHERE role IN ('hr', 'admin')
            """)
            
            for hr_admin in hr_admins:
                if hr_admin['employee_id'] != employee_id:
                    self.add_notification(hr_admin['id'], 'no_show', manager_message)
        
        return True
    
    def check_morning_attendance(self):
        """Проверка опозданий за текущий день"""
        from database.db_manager import EmployeeManager, ScheduleManager, SettingsManager
        from datetime import datetime, date, timedelta
        
        emp_manager = EmployeeManager()
        schedule_manager = ScheduleManager()
        settings_manager = SettingsManager()
        
        lateness_threshold = settings_manager.get_setting('lateness_threshold', 15)
        notify_on_lateness = settings_manager.get_setting('notify_on_lateness', True)
        
        if not notify_on_lateness:
            return 0
        
        today = date.today()
        all_employees = emp_manager.get_all(only_active=True)
        notifications_created = 0
        
        for emp in all_employees:
            try:
                schedules = schedule_manager.get_for_employee(emp['id'], today, today)
                
                if not schedules:
                    continue
                    
                schedule = schedules[0]
                
                if schedule.get('actual_start_time'):
                    actual_start = datetime.fromisoformat(schedule['actual_start_time'])
                    planned_time = datetime.strptime(schedule['planned_start_time'], '%H:%M').time()
                    planned_start = datetime.combine(today, planned_time)
                    
                    diff_minutes = int((actual_start - planned_start).total_seconds() / 60)
                    
                    if diff_minutes > lateness_threshold:
                        existing = self.execute_query("""
                            SELECT id FROM notifications 
                            WHERE type = 'lateness' AND reference_id = ? AND date(created_at) = date('now');
                        """, (schedule['id'],))
                        
                        if not existing:
                            self.create_violation_notification(
                                emp['id'],
                                'lateness',
                                f"Опоздание на работу: {diff_minutes} минут (плановое время: {schedule['planned_start_time']})"
                            )
                            notifications_created += 1
            except Exception:
                continue
        
        return notifications_created
    
    def check_evening_attendance(self):
        """Проверка ранних уходов"""
        from database.db_manager import EmployeeManager, ScheduleManager, SettingsManager
        from datetime import datetime, date, timedelta
        
        emp_manager = EmployeeManager()
        schedule_manager = ScheduleManager()
        settings_manager = SettingsManager()
        
        early_threshold = settings_manager.get_setting('early_departure_threshold', 15)
        notify_on_early = settings_manager.get_setting('notify_on_early_departure', True)
        
        if not notify_on_early:
            return 0
        
        today = date.today()
        all_employees = emp_manager.get_all(only_active=True)
        notifications_created = 0
        
        for emp in all_employees:
            try:
                schedules = schedule_manager.get_for_employee(emp['id'], today, today)
                
                if not schedules:
                    continue
                    
                schedule = schedules[0]
                
                if schedule['actual_start_time'] and not schedule['actual_end_time']:
                    planned_end = datetime.strptime(schedule['planned_end_time'], '%H:%M').time()
                    planned_end_datetime = datetime.combine(today, planned_end)
                    now_datetime = datetime.now()
                    
                    if now_datetime < planned_end_datetime - timedelta(minutes=early_threshold):
                        self.create_violation_notification(
                            emp['id'],
                            'early_departure',
                            f"Ранний уход (плановое время: {schedule['planned_end_time']})"
                        )
                        notifications_created += 1
            except Exception:
                continue
        
        return notifications_created
    
    def check_missing_exits(self):
        """Ночная проверка неотмеченных выходов и неявок (в 23:00)"""
        from database.db_manager import EmployeeManager, ScheduleManager, SettingsManager
        from datetime import datetime, date
        
        emp_manager = EmployeeManager()
        schedule_manager = ScheduleManager()
        settings_manager = SettingsManager()
        
        notify_missing = settings_manager.get_setting('notify_on_missing_exit', True)
        notify_noshow = settings_manager.get_setting('notify_on_no_show', True)
        enable_night = settings_manager.get_setting('enable_night_check', True)
        
        if not enable_night:
            return 0
        
        today = date.today()
        all_employees = emp_manager.get_all(only_active=True)
        notifications_created = 0
        
        print(f"🌙 Ночная проверка {today}")
        
        for emp in all_employees:
            try:
                schedules = schedule_manager.get_for_employee(emp['id'], today, today)
                
                if not schedules:
                    continue
                    
                schedule = schedules[0]
                
                # Проверка на неотмеченный выход (пришел, но не отметил уход)
                if schedule['actual_start_time'] and not schedule['actual_end_time'] and notify_missing:
                    self.create_missing_exit_notification(emp['id'], schedule)
                    notifications_created += 1
                    print(f"  ⚠️ Неотмеченный выход: {emp['fio']}")
                
                # Проверка на неявку (не пришел совсем)
                elif not schedule['actual_start_time'] and notify_noshow:
                    self.create_no_show_notification(emp['id'], schedule)
                    notifications_created += 1
                    print(f"  ❌ Неявка: {emp['fio']}")
                    
            except Exception as e:
                print(f"  Ошибка при проверке {emp.get('fio')}: {e}")
                continue
        
        print(f"  Всего создано уведомлений: {notifications_created}")
        return notifications_created
        
    def create_violation_notification(self, employee_id, violation_type, message, is_critical=False):
        """Создать уведомление о нарушении с учетом получателей"""
        from database.db_manager import EmployeeManager, UserManager, SettingsManager
        
        emp_manager = EmployeeManager()
        user_manager = UserManager()
        settings_manager = SettingsManager()
        
        employee = emp_manager.get_by_id(employee_id)
        if not employee:
            return None
        
        notify_managers = settings_manager.get_setting('notify_managers', True)
        notify_hr = settings_manager.get_setting('notify_hr', True)
        
        sent_to = set()
        
        user = user_manager.get_by_employee(employee_id)
        if user:
            self.add_notification(
                user['id'], 
                violation_type, 
                f"⚠️ {message}"
            )
            sent_to.add(user['id'])
        
        if notify_managers and employee.get('department_id'):
            managers = user_manager.execute_query("""
                SELECT u.* FROM users u
                JOIN employees e ON u.employee_id = e.id
                WHERE e.department_id = ? AND u.role = 'manager'
            """, (employee['department_id'],))
            
            for manager in managers:
                if manager['id'] not in sent_to:
                    manager_message = (f"⚠️ Нарушение в отделе {employee.get('department_name', '')}\n"
                                      f"Сотрудник: {employee['fio']}\n"
                                      f"{message}")
                    self.add_notification(
                        manager['id'], 
                        violation_type, 
                        manager_message
                    )
                    sent_to.add(manager['id'])
        
        if notify_hr:
            hr_admins = user_manager.execute_query("""
                SELECT * FROM users WHERE role IN ('hr', 'admin')
            """)
            
            for hr_admin in hr_admins:
                if hr_admin['id'] not in sent_to:
                    hr_message = (f"⚠️ Нарушение\n"
                                 f"Отдел: {employee.get('department_name', 'Без отдела')}\n"
                                 f"Сотрудник: {employee['fio']}\n"
                                 f"{message}")
                    self.add_notification(
                        hr_admin['id'], 
                        violation_type, 
                        hr_message
                    )
                    sent_to.add(hr_admin['id'])
        
        return True
    
    def get_for_user(self, user_id: int, limit: int = 50) -> List[Dict]:
        """Получить уведомления для конкретного пользователя"""
        return self.execute_query("""
            SELECT * FROM notifications 
            WHERE recipient_id = ?
            ORDER BY created_at DESC
            LIMIT ?;
        """, (user_id, limit))
    
    def get_pending(self) -> List[Dict]:
        query = """
            SELECT n.*, e.fio, u.employee_id
            FROM notifications n
            JOIN users u ON n.recipient_id = u.id
            LEFT JOIN employees e ON u.employee_id = e.id
            WHERE n.is_sent = 0
            ORDER BY n.created_at;
        """
        return self.execute_query(query)
    
    def mark_sent(self, notif_id: int, error: str = None) -> bool:
        now = datetime.now()
        if error:
            rows = self.execute_update("""
                UPDATE notifications 
                SET is_sent = 0, sent_at = ?, error_message = ?
                WHERE id = ?;
            """, (now.isoformat(), error, notif_id))
        else:
            rows = self.execute_update("""
                UPDATE notifications 
                SET is_sent = 1, sent_at = ?
                WHERE id = ?;
            """, (now.isoformat(), notif_id))
        return rows > 0
    
    def get_last_for_employee(self, emp_id):
        """Получить последнюю отметку сотрудника"""
        from database.db_manager import AttendanceManager
        attendance_manager = AttendanceManager()
        return attendance_manager.get_last_for_employee(emp_id)
    
    def add_notification_with_reference(self, recipient_user_id: int, notif_type: str, 
                                         message: str, reference_id: int = None) -> int:
        """Добавить уведомление с ссылкой на связанную запись"""
        valid_types = [
            'missing_exit', 'swap_request', 'violation', 'info', 
            'attendance_in', 'attendance_out', 'lateness', 
            'early_departure', 'no_show',
            'swap_request_sent', 'swap_request_accepted', 'swap_request_rejected',
            'swap_approval_required', 'swap_completed', 'swap_approved', 'swap_rejected'
        ]
        
        if notif_type not in valid_types:
            return 0
        
        return self.execute_insert("""
            INSERT INTO notifications (recipient_id, type, message, reference_id, is_read, created_at)
            VALUES (?, ?, ?, ?, 0, CURRENT_TIMESTAMP);
        """, (recipient_user_id, notif_type, message, reference_id))
        
    def get_notifications_with_requests(self, user_id: int) -> List[Dict]:
        """Получить уведомления с данными о запросах на обмен"""
        query = """
            SELECT n.*, 
                   sr.initiator_employee_id,
                   sr.target_employee_id,
                   sr.status as request_status,
                   e.fio as employee_fio
            FROM notifications n
            LEFT JOIN shift_swap_requests sr ON n.reference_id = sr.id
            LEFT JOIN employees e ON sr.initiator_employee_id = e.id
            WHERE n.recipient_id = ?
            ORDER BY n.created_at DESC;
        """
        return self.execute_query(query, (user_id,))
    
    def mark_request_notification_handled(self, request_id: int):
        """Пометить все уведомления для запроса как обработанные"""
        self.execute_update(
            "UPDATE notifications SET is_read = 1 WHERE reference_id = ?;",
            (request_id,)
        )


class AuditManager(DatabaseManager):
    """Журнал аудита"""
    
    def log_action(self, user_id: int, action: str, entity_type: str = None,
                   entity_id: int = None, old_values: dict = None, 
                   new_values: dict = None) -> int:
        return self.execute_insert("""
            INSERT INTO audit_log 
                (user_id, action, entity_type, entity_id, old_values, new_values)
            VALUES (?, ?, ?, ?, ?, ?);
        """, (user_id, action, entity_type, entity_id,
              str(old_values) if old_values else None,
              str(new_values) if new_values else None))
    
    def get_for_user(self, user_id: int, limit: int = 50) -> List[Dict]:
        query = """
            SELECT * FROM audit_log
            WHERE user_id = ?
            ORDER BY performed_at DESC
            LIMIT ?;
        """
        return self.execute_query(query, (user_id, limit))
    
    def get_recent(self, limit: int = 100) -> List[Dict]:
        query = """
            SELECT a.*, u.username
            FROM audit_log a
            LEFT JOIN users u ON a.user_id = u.id
            ORDER BY a.performed_at DESC
            LIMIT ?;
        """
        return self.execute_query(query, (limit,))
    
    def log_employee_action(self, user_id, action, employee_id, old_data=None, new_data=None):
        """Удобный метод для логирования действий с сотрудниками"""
        return self.log_action(
            user_id=user_id,
            action=action,
            entity_type='employee',
            entity_id=employee_id,
            old_values=old_data,
            new_values=new_data
        )
    
    def log_attendance_action(self, user_id, action, attendance_id, employee_id, old_data=None, new_data=None):
        """Логирование действий с отметками"""
        return self.log_action(
            user_id=user_id,
            action=action,
            entity_type='attendance',
            entity_id=attendance_id,
            old_values=old_data,
            new_values={**(new_data or {}), 'employee_id': employee_id}
        )
    
    def log_schedule_action(self, user_id, action, schedule_id, employee_id, old_data=None, new_data=None):
        """Логирование действий с графиком"""
        return self.log_action(
            user_id=user_id,
            action=action,
            entity_type='schedule',
            entity_id=schedule_id,
            old_values=old_data,
            new_values={**(new_data or {}), 'employee_id': employee_id}
        )
    
    def log_violation_action(self, user_id, action, violation_id, employee_id, old_data=None, new_data=None):
        """Логирование действий с нарушениями"""
        return self.log_action(
            user_id=user_id,
            action=action,
            entity_type='violation',
            entity_id=violation_id,
            old_values=old_data,
            new_values={**(new_data or {}), 'employee_id': employee_id}
        )
    
    def log_swap_request_action(self, user_id, action, request_id, initiator_id, target_id, old_data=None, new_data=None):
        """Логирование действий с запросами на обмен"""
        return self.log_action(
            user_id=user_id,
            action=action,
            entity_type='swap_request',
            entity_id=request_id,
            old_values=old_data,
            new_values={**(new_data or {}), 'initiator_id': initiator_id, 'target_id': target_id}
        )
    
    def get_logs_for_employee(self, employee_id, limit=50):
        """Получить все логи для конкретного сотрудника"""
        query = """
            SELECT a.*, u.username 
            FROM audit_log a
            LEFT JOIN users u ON a.user_id = u.id
            WHERE a.entity_type = 'employee' AND a.entity_id = ?
               OR (a.entity_type = 'attendance' AND json_extract(a.new_values, '$.employee_id') = ?)
               OR (a.entity_type = 'schedule' AND json_extract(a.new_values, '$.employee_id') = ?)
               OR (a.entity_type = 'violation' AND json_extract(a.new_values, '$.employee_id') = ?)
            ORDER BY a.performed_at DESC
            LIMIT ?;
        """
        return self.execute_query(query, (employee_id, employee_id, employee_id, employee_id, limit))


class SettingsManager(DatabaseManager):
    """Управление системными настройками"""
    
    def get_setting(self, key: str, default=None):
        """Получить значение настройки"""
        try:
            result = self.execute_query(
                "SELECT setting_value, setting_type FROM system_settings WHERE setting_key = ?;",
                (key,)
            )
            
            if not result:
                return default
            
            value = result[0]['setting_value']
            value_type = result[0]['setting_type']
            
            if value_type == 'int':
                return int(value)
            elif value_type == 'bool':
                return value.lower() == 'true'
            elif value_type == 'float':
                return float(value)
            elif value_type == 'json':
                try:
                    return json.loads(value)
                except:
                    return value
            else:
                return value
                
        except Exception:
            return default
    
    def set_setting(self, key: str, value, value_type: str = None):
        """Установить значение настройки"""
        try:
            if value_type is None:
                if isinstance(value, bool):
                    value_type = 'bool'
                    value = 'true' if value else 'false'
                elif isinstance(value, int):
                    value_type = 'int'
                    value = str(value)
                elif isinstance(value, float):
                    value_type = 'float'
                    value = str(value)
                elif isinstance(value, (dict, list)):
                    value_type = 'json'
                    value = json.dumps(value, ensure_ascii=False)
                else:
                    value_type = 'string'
                    value = str(value)
            
            self.execute_update("""
                INSERT OR REPLACE INTO system_settings (setting_key, setting_value, setting_type, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP);
            """, (key, value, value_type))
            
            return True
            
        except Exception:
            return False
    
    def get_all_settings(self) -> Dict:
        """Получить все настройки в виде словаря"""
        results = self.execute_query("SELECT setting_key, setting_value, setting_type FROM system_settings;")
        
        settings = {}
        for row in results:
            key = row['setting_key']
            value = row['setting_value']
            value_type = row['setting_type']
            
            if value_type == 'int':
                settings[key] = int(value)
            elif value_type == 'bool':
                settings[key] = value.lower() == 'true'
            elif value_type == 'float':
                settings[key] = float(value)
            elif value_type == 'json':
                try:
                    settings[key] = json.loads(value)
                except:
                    settings[key] = value
            else:
                settings[key] = value
        
        return settings
    
    def get_swap_approvers(self) -> List[str]:
        """Получить список ролей, утверждающих обмен сменами"""
        approvers_str = self.get_setting('swap_approvers', 'manager,hr')
        return [role.strip() for role in approvers_str.split(',')]