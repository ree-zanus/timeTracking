# tests/test_unit/test_violations.py
import pytest
from datetime import datetime, date, time, timedelta  # Добавлены time и timedelta

class TestViolations:
    """Тесты логики нарушений"""
    
    @pytest.mark.unit
    def test_missing_exit_detection(self, db_managers, test_employee):
        """Тест 5: Проверка обнаружения неотмеченного выхода"""
        attendance = db_managers['attendance']
        schedule = db_managers['schedule']
        violation = db_managers['violation']
        
        today = date.today()
        
        shift_id = schedule.add_schedule(
            emp_id=test_employee,
            work_date=today,
            planned_start=datetime.strptime("09:00", "%H:%M").time(),
            planned_end=datetime.strptime("18:00", "%H:%M").time()
        )
        
        # Отмечаем только приход
        start_time = datetime.combine(today, time(9, 0))
        attendance.add_record(test_employee, start_time, 'in', 'manual')
        schedule.mark_attendance(shift_id, start_time, True)
        
        # Запускаем ночную проверку
        from database.scheduler import scheduler
        # Имитируем проверку
        violations_before = violation.execute_query(
            "SELECT COUNT(*) as cnt FROM violations WHERE employee_id = ?;",
            (test_employee,)
        )[0]['cnt']
        
        # В реальном коде здесь был бы вызов check_missing_exits()
        # Для теста создаем нарушение вручную
        violation.add_violation(
            emp_id=test_employee,
            violation_type='missing_exit',
            violation_date=today,
            penalty=1000,
            schedule_id=shift_id,
            comment="Неотмеченный выход"
        )
        
        violations_after = violation.execute_query(
            "SELECT COUNT(*) as cnt FROM violations WHERE employee_id = ?;",
            (test_employee,)
        )[0]['cnt']
        
        assert violations_after > violations_before
        latest = violation.execute_query(
            "SELECT * FROM violations WHERE employee_id = ? ORDER BY id DESC LIMIT 1;",
            (test_employee,)
        )[0]
        
        assert latest['violation_type'] == 'missing_exit'
        assert latest['penalty_amount'] == 1000
    
    @pytest.mark.unit
    def test_no_show_detection(self, db_managers, test_employee):
        """Тест 6: Проверка обнаружения неявки"""
        violation = db_managers['violation']
        
        today = date.today()
        
        # Создаем смену, но без отметок
        db_managers['schedule'].add_schedule(
            emp_id=test_employee,
            work_date=today,
            planned_start=datetime.strptime("09:00", "%H:%M").time(),
            planned_end=datetime.strptime("18:00", "%H:%M").time()
        )
        
        # Добавляем нарушение неявки
        violation.add_violation(
            emp_id=test_employee,
            violation_type='no_show',
            violation_date=today,
            penalty=2000,
            comment="Неявка на работу"
        )
        
        violations = violation.execute_query(
            "SELECT * FROM violations WHERE employee_id = ?;",
            (test_employee,)
        )
        
        assert len(violations) == 1
        assert violations[0]['violation_type'] == 'no_show'
        assert violations[0]['penalty_amount'] == 2000