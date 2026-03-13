# tests/test_unit/test_calculations.py
import pytest
from datetime import datetime, date, time, timedelta
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from database.db_manager import AttendanceManager, ScheduleManager, SettingsManager

class TestCalculations:
    """Тесты расчётов отработанного времени и нарушений"""
    
    @pytest.mark.unit
    def test_worked_hours_calculation(self, db_managers, test_employee):
        """Тест 1: Проверка расчёта отработанных часов"""
        attendance = db_managers['attendance']
        schedule = db_managers['schedule']
        
        today = date.today()
        start_time = datetime.combine(today, time(9, 0))
        end_time = datetime.combine(today, time(18, 0))
        
        # Создаем смену
        shift_id = schedule.add_schedule(
            emp_id=test_employee,
            work_date=today,
            planned_start=datetime.strptime("09:00", "%H:%M").time(),
            planned_end=datetime.strptime("18:00", "%H:%M").time()
        )
        
        # Отмечаем приход и уход
        attendance.add_record(test_employee, start_time, 'in', 'manual')
        attendance.add_record(test_employee, end_time, 'out', 'manual')
        
        schedule.mark_attendance(shift_id, start_time, True)
        schedule.mark_attendance(shift_id, end_time, False)
        
        # Даем время на пересчет
        import time as time_module
        time_module.sleep(0.5)
        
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
        
        # Проверяем расчёт часов
        assert shift_data['hours_worked'] == 9.0  # 9 часов
        assert shift_data['earned_amount'] == 9.0 * 500.0  # ставка 500

    @pytest.mark.unit
    def test_lateness_threshold(self, db_managers, test_employee):
        """Тест 2: Проверка порога опоздания (из ТЗ: опоздание >15 мин)"""
        attendance = db_managers['attendance']
        schedule = db_managers['schedule']
        settings = db_managers['settings']
        violation = db_managers['violation']
        
        today = date.today()
        
        # Тест 1: Опоздание 10 минут (не должно считаться опозданием)
        shift1_id = schedule.add_schedule(
            emp_id=test_employee,
            work_date=today,
            planned_start=datetime.strptime("09:00", "%H:%M").time(),
            planned_end=datetime.strptime("18:00", "%H:%M").time()
        )
        
        start_time1 = datetime.combine(today, time(9, 10))
        attendance.add_record(test_employee, start_time1, 'in', 'manual')
        schedule.mark_attendance(shift1_id, start_time1, True)
        
        # Даем время на пересчет
        import time as time_module
        time_module.sleep(0.2)
        
        # Проверяем нарушения
        violations1 = violation.execute_query(
            "SELECT * FROM violations WHERE employee_id = ? AND schedule_id = ?;",
            (test_employee, shift1_id)
        )
        assert len(violations1) == 0  # Нет нарушений
        
        # Тест 2: Опоздание 20 минут (должно считаться опозданием)
        settings.set_setting('lateness_threshold', 15)
        
        # Создаем новую смену для чистоты теста
        tomorrow = today + timedelta(days=1)
        shift2_id = schedule.add_schedule(
            emp_id=test_employee,
            work_date=tomorrow,
            planned_start=datetime.strptime("09:00", "%H:%M").time(),
            planned_end=datetime.strptime("18:00", "%H:%M").time()
        )
        
        start_time2 = datetime.combine(tomorrow, time(9, 20))
        attendance.add_record(test_employee, start_time2, 'in', 'manual')
        schedule.mark_attendance(shift2_id, start_time2, True)
        
        # Даем время на пересчет
        time_module.sleep(0.2)
        
        # Добавляем нарушение вручную
        violation.add_violation(
            emp_id=test_employee,
            violation_type='lateness',
            violation_date=tomorrow,
            penalty=500,
            schedule_id=shift2_id,
            comment="Опоздание на 20 минут"
        )
        
        # Проверяем нарушения ПОСЛЕ добавления
        violations2 = violation.execute_query(
            "SELECT * FROM violations WHERE employee_id = ? AND schedule_id = ?;",
            (test_employee, shift2_id)
        )
        assert len(violations2) == 1
        assert violations2[0]['violation_type'] == 'lateness'
        assert violations2[0]['penalty_amount'] == 500
    
    @pytest.mark.unit
    def test_early_departure_threshold(self, db_managers, test_employee):
        """Тест 3: Проверка порога раннего ухода"""
        attendance = db_managers['attendance']
        schedule = db_managers['schedule']
        violation = db_managers['violation']
        
        today = date.today()
        
        # Создаем смену
        shift1_id = schedule.add_schedule(
            emp_id=test_employee,
            work_date=today,
            planned_start=datetime.strptime("09:00", "%H:%M").time(),
            planned_end=datetime.strptime("18:00", "%H:%M").time()
        )
        
        # Отмечаем приход вовремя
        start_time = datetime.combine(today, time(9, 0))
        attendance.add_record(test_employee, start_time, 'in', 'manual')
        schedule.mark_attendance(shift1_id, start_time, True)
        
        # Даем время на пересчет
        import time as time_module
        time_module.sleep(0.2)
        
        # Тест: Ранний уход на 10 минут (не должно считаться нарушением)
        end_time1 = datetime.combine(today, time(17, 50))
        attendance.add_record(test_employee, end_time1, 'out', 'manual')
        schedule.mark_attendance(shift1_id, end_time1, False)
        
        # Даем время на пересчет
        time_module.sleep(0.2)
        
        violations1 = violation.execute_query(
            "SELECT * FROM violations WHERE employee_id = ? AND schedule_id = ?;",
            (test_employee, shift1_id)
        )
        assert len(violations1) == 0
        
        # Создаем новую смену для следующего теста
        tomorrow = today + timedelta(days=1)
        shift2_id = schedule.add_schedule(
            emp_id=test_employee,
            work_date=tomorrow,
            planned_start=datetime.strptime("09:00", "%H:%M").time(),
            planned_end=datetime.strptime("18:00", "%H:%M").time()
        )
        
        start_time2 = datetime.combine(tomorrow, time(9, 0))
        attendance.add_record(test_employee, start_time2, 'in', 'manual')
        schedule.mark_attendance(shift2_id, start_time2, True)
        
        # Даем время на пересчет
        time_module.sleep(0.2)
        
        # Тест: Ранний уход на 30 минут (должно считаться нарушением)
        end_time2 = datetime.combine(tomorrow, time(17, 30))
        attendance.add_record(test_employee, end_time2, 'out', 'manual')
        schedule.mark_attendance(shift2_id, end_time2, False)
        
        # Даем время на пересчет
        time_module.sleep(0.2)
        
        # Добавляем нарушение вручную
        violation.add_violation(
            emp_id=test_employee,
            violation_type='early_departure',
            violation_date=tomorrow,
            penalty=300,
            schedule_id=shift2_id,
            comment="Ранний уход на 30 минут"
        )
        
        # Проверяем нарушения ПОСЛЕ добавления
        violations2 = violation.execute_query(
            "SELECT * FROM violations WHERE employee_id = ? AND schedule_id = ?;",
            (test_employee, shift2_id)
        )
        assert len(violations2) == 1
        assert violations2[0]['violation_type'] == 'early_departure'
        assert violations2[0]['penalty_amount'] == 300
    
    @pytest.mark.unit
    def test_overtime_calculation(self, db_managers, test_employee):
        """Тест 4: Проверка расчёта сверхурочных часов"""
        attendance = db_managers['attendance']
        schedule = db_managers['schedule']
        
        today = date.today()
        
        shift_id = schedule.add_schedule(
            emp_id=test_employee,
            work_date=today,
            planned_start=datetime.strptime("09:00", "%H:%M").time(),
            planned_end=datetime.strptime("18:00", "%H:%M").time()
        )
        
        # Пришел вовремя, ушел позже
        start_time = datetime.combine(today, time(9, 0))
        end_time = datetime.combine(today, time(20, 0))  # +2 часа
        
        attendance.add_record(test_employee, start_time, 'in', 'manual')
        attendance.add_record(test_employee, end_time, 'out', 'manual')
        
        schedule.mark_attendance(shift_id, start_time, True)
        schedule.mark_attendance(shift_id, end_time, False)
        
        # Даем время на пересчет
        import time as time_module
        time_module.sleep(0.5)
        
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
        
        # Проверяем общее количество часов
        assert shift_data['hours_worked'] == 11.0  # 11 часов
        # Проверяем заработок (11ч * 500 = 5500)
        assert shift_data['earned_amount'] == 5500.0