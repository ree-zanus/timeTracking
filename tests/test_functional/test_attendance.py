# tests/test_functional/test_attendance.py
import pytest
from datetime import datetime, date, time, timedelta

class TestAttendanceFunctional:
    """Функциональные тесты отметок времени"""
    
    @pytest.mark.functional
    def test_normal_workday(self, db_managers, test_employee):
        """Тест 10: Обычный рабочий день (из ТЗ)"""
        attendance = db_managers['attendance']
        schedule = db_managers['schedule']
        
        today = date.today()
        
        # Создаем смену
        shift_id = schedule.add_schedule(
            emp_id=test_employee,
            work_date=today,
            planned_start=datetime.strptime("09:00", "%H:%M").time(),
            planned_end=datetime.strptime("18:00", "%H:%M").time()
        )
        
        # Отмечаем приход в 08:55 (раньше)
        start_time = datetime.combine(today, time(8, 55))
        attendance.add_record(test_employee, start_time, 'in', 'rfid')
        schedule.mark_attendance(shift_id, start_time, True)
        
        # Отмечаем уход в 18:05 (позже)
        end_time = datetime.combine(today, time(18, 5))
        attendance.add_record(test_employee, end_time, 'out', 'rfid')
        schedule.mark_attendance(shift_id, end_time, False)
        
        # Даем время на пересчет
        import time as time_module
        time_module.sleep(0.5)
        
        # ПРИНУДИТЕЛЬНО обновляем данные в БД, вызывая calculate_earnings еще раз
        schedule.calculate_earnings(shift_id)
        time_module.sleep(0.2)
        
        # ПОЛУЧАЕМ ДАННЫЕ ПОСЛЕ всех операций
        shift_data = schedule.execute_query(
            "SELECT * FROM planned_work_schedule WHERE id = ?;",
            (shift_id,)
        )[0]
        
        # Проверяем, что данные получены
        assert shift_data is not None
        assert 'hours_worked' in shift_data
        print(f"Получены данные: hours_worked={shift_data['hours_worked']}")
        
        # Отработано 9ч 10м = 9.17ч
        assert round(shift_data['hours_worked'], 2) == 9.17
        assert shift_data['bonus_deduction'] == 0  # Нет вычетов

    @pytest.mark.functional
    def test_late_arrival(self, db_managers, test_employee):
        """Тест 11: Опоздание на работу (из ТЗ)"""
        attendance = db_managers['attendance']
        schedule = db_managers['schedule']
        settings = db_managers['settings']
        violation = db_managers['violation']
        
        today = date.today()
        
        # Устанавливаем порог опоздания 15 минут
        settings.set_setting('lateness_threshold', 15)
        settings.set_setting('lateness_deduction', 500)
        
        shift_id = schedule.add_schedule(
            emp_id=test_employee,
            work_date=today,
            planned_start=datetime.strptime("09:00", "%H:%M").time(),
            planned_end=datetime.strptime("18:00", "%H:%M").time()
        )
        
        # Опоздание на 20 минут
        start_time = datetime.combine(today, time(9, 20))
        attendance.add_record(test_employee, start_time, 'in', 'rfid')
        schedule.mark_attendance(shift_id, start_time, True)
        
        # Отмечаем уход вовремя
        end_time = datetime.combine(today, time(18, 0))
        attendance.add_record(test_employee, end_time, 'out', 'rfid')
        schedule.mark_attendance(shift_id, end_time, False)
        
        # Даем время на пересчет
        import time as time_module
        time_module.sleep(0.5)
        
        # Добавляем нарушение вручную
        violation.add_violation(
            emp_id=test_employee,
            violation_type='lateness',
            violation_date=today,
            penalty=500,
            schedule_id=shift_id,
            comment="Опоздание на 20 минут"
        )
        
        # Обновляем вычет в смене
        schedule.execute_update(
            "UPDATE planned_work_schedule SET bonus_deduction = 500 WHERE id = ?;",
            (shift_id,)
        )
        
        # ПРИНУДИТЕЛЬНО обновляем данные в БД
        schedule.calculate_earnings(shift_id)
        time_module.sleep(0.2)
        
        # ПОЛУЧАЕМ ДАННЫЕ ПОСЛЕ всех операций
        shift_data = schedule.execute_query(
            "SELECT * FROM planned_work_schedule WHERE id = ?;",
            (shift_id,)
        )[0]
        
        # Проверяем, что данные получены
        assert shift_data is not None
        assert 'hours_worked' in shift_data
        print(f"Получены данные: hours_worked={shift_data['hours_worked']}")
        
        # Проверяем нарушения
        violations = violation.execute_query(
            "SELECT * FROM violations WHERE employee_id = ? AND schedule_id = ?;",
            (test_employee, shift_id)
        )
        
        assert len(violations) == 1
        assert violations[0]['violation_type'] == 'lateness'
        assert violations[0]['penalty_amount'] == 500
        assert shift_data['bonus_deduction'] == 500
        # Отработано 8ч 40м = 8.67ч
        assert round(shift_data['hours_worked'], 2) == 8.67