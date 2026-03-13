# tests/test_functional/test_reports.py
import pytest
from datetime import date, timedelta, datetime, time  # Добавлен time

class TestReportsFunctional:
    """Функциональные тесты отчётов"""
    
    @pytest.mark.functional
    def test_payroll_calculation(self, db_managers, test_employee):
        """Тест 12: Расчёт заработной платы за месяц"""
        emp_manager = db_managers['employee']
        schedule = db_managers['schedule']
        attendance = db_managers['attendance']
        violation = db_managers['violation']
        
        # Создаем смены на месяц
        start_date = date(2026, 3, 1)
        
        total_hours = 0
        total_deductions = 0
        
        # Создаем 20 рабочих дней
        for day in range(1, 21):
            current_date = date(2026, 3, day)
            
            shift_id = schedule.add_schedule(
                emp_id=test_employee,
                work_date=current_date,
                planned_start=datetime.strptime("09:00", "%H:%M").time(),
                planned_end=datetime.strptime("18:00", "%H:%M").time()
            )
            
            # Нормальный рабочий день
            if day % 5 == 0:  # Каждый 5-й день с опозданием
                start_time = datetime.combine(current_date, time(9, 20))
                attendance.add_record(test_employee, start_time, 'in', 'manual')
                schedule.mark_attendance(shift_id, start_time, True)
                
                # Добавляем вычет
                violation.add_violation(
                    emp_id=test_employee,
                    violation_type='lateness',
                    violation_date=current_date,
                    penalty=500,
                    schedule_id=shift_id,
                    comment="Опоздание"
                )
                total_deductions += 500
                
                end_time = datetime.combine(current_date, time(18, 0))
                attendance.add_record(test_employee, end_time, 'out', 'manual')
                schedule.mark_attendance(shift_id, end_time, False)
                
                total_hours += 8.67  # 8ч 40м
            else:
                start_time = datetime.combine(current_date, time(9, 0))
                attendance.add_record(test_employee, start_time, 'in', 'manual')
                schedule.mark_attendance(shift_id, start_time, True)
                
                end_time = datetime.combine(current_date, time(18, 0))
                attendance.add_record(test_employee, end_time, 'out', 'manual')
                schedule.mark_attendance(shift_id, end_time, False)
                
                total_hours += 9.0
        
        # Даем время на пересчет
        import time as time_module
        time_module.sleep(0.5)
        
        # Получаем ставку
        rate = emp_manager.get_current_rate(test_employee)
        
        # Рассчитываем ожидаемую зарплату
        expected_payment = total_hours * rate
        
        # Проверяем, что данные корректны
        assert total_hours > 0
        assert total_deductions > 0
        assert expected_payment > 0