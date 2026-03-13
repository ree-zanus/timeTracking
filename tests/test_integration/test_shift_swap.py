# tests/test_integration/test_shift_swap.py
import pytest
from datetime import date, timedelta, datetime

class TestShiftSwap:
    """Тесты обмена сменами"""
    
    @pytest.mark.integration
    def test_swap_request_workflow(self, db_managers, test_employee):
        """Тест 9: Полный цикл обмена сменами"""
        # Создаем второго сотрудника
        emp_manager = db_managers['employee']
        schedule = db_managers['schedule']
        swap = db_managers['swap']
        
        emp2_id = emp_manager.add_employee_full({
            'fio': 'Сидоров Сидор Сидорович',
            'department_id': 1,
            'position_id': 1,
            'phone': '+7 (999) 555-44-33',
            'hire_date': date.today().isoformat(),
            'birth_date': '1988-08-08',
            'email': 'sidorov@test.ru',
            'address': 'ул. Сидорова, д. 8'
        })
        
        # Создаем смены на разные даты
        today = date.today()
        shift1_id = schedule.add_schedule(
            emp_id=test_employee,
            work_date=today + timedelta(days=5),
            planned_start=datetime.strptime("09:00", "%H:%M").time(),
            planned_end=datetime.strptime("18:00", "%H:%M").time()
        )
        
        shift2_id = schedule.add_schedule(
            emp_id=emp2_id,
            work_date=today + timedelta(days=6),
            planned_start=datetime.strptime("09:00", "%H:%M").time(),
            planned_end=datetime.strptime("18:00", "%H:%M").time()
        )
        
        # Создаем запрос на обмен
        request_id = swap.create_request(
            initiator_id=test_employee,
            target_id=emp2_id,
            initiator_shift_id=shift1_id,
            target_shift_id=shift2_id
        )
        
        assert request_id > 0
        
        # Проверяем статус
        request = swap.get_request_by_id(request_id)
        assert request['status'] == 'pending'
        
        # Отвечаем на запрос (принимаем)
        success = swap.respond_to_request(request_id, True, "Согласен")
        assert success
        
        # Проверяем, что смены поменялись
        shift1_after = schedule.execute_query(
            "SELECT * FROM planned_work_schedule WHERE id = ?;",
            (shift1_id,)
        )[0]
        
        shift2_after = schedule.execute_query(
            "SELECT * FROM planned_work_schedule WHERE id = ?;",
            (shift2_id,)
        )[0]
        
        assert shift1_after['employee_id'] == emp2_id
        assert shift2_after['employee_id'] == test_employee
        
        # Проверяем статус запроса
        request = swap.get_request_by_id(request_id)
        assert request['status'] == 'approved'