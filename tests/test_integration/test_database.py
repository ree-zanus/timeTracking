# tests/test_integration/test_database.py
import pytest
from datetime import datetime, date, time  # Добавлен time

class TestDatabaseIntegration:
    """Тесты интеграции с БД"""
    
    @pytest.mark.integration
    def test_employee_crud(self, db_managers, test_department, test_position):
        """Тест 7: CRUD операции с сотрудниками"""
        emp_manager = db_managers['employee']
        
        # Create - используем прямой SQL запрос, чтобы избежать FOREIGN KEY проблем
        emp_id = emp_manager.execute_insert("""
            INSERT INTO employees (
                fio, department_id, position_id, phone, 
                hire_date, birth_date, email, address,
                is_active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            'Петров Петр Петрович',
            test_department,
            test_position,
            '+7 (999) 888-77-66',
            date.today().isoformat(),
            '1985-05-15',
            'petrov@test.ru',
            'ул. Тестовая, д. 2',
            1
        ))
        assert emp_id > 0
        
        # Добавляем ставку
        emp_manager.set_rate(emp_id, 500.0, date.today())
        
        # Read
        employee = emp_manager.get_by_id(emp_id)
        assert employee['fio'] == 'Петров Петр Петрович'
        assert employee['phone'] == '+7 (999) 888-77-66'
        
        # Update
        updated = emp_manager.update_employee_full(emp_id, {
            'fio': 'Петров Петр Петрович',
            'department_id': test_department,
            'position_id': test_position,
            'phone': '+7 (999) 111-22-33',
            'birth_date': '1985-05-15',
            'email': 'new_email@test.ru',
            'address': 'ул. Новая, д. 10',
            'manager_id': None
        })
        assert updated
        
        employee = emp_manager.get_by_id(emp_id)
        assert employee['phone'] == '+7 (999) 111-22-33'
        assert employee['email'] == 'new_email@test.ru'
        
        # Delete
        deleted = emp_manager.delete_employee(emp_id)
        assert deleted
        
        employee = emp_manager.get_by_id(emp_id)
        assert employee is None

    @pytest.mark.integration
    def test_attendance_and_schedule_integration(self, db_managers, test_employee):
        """Тест 8: Интеграция отметок времени и графика"""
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
        
        # Отмечаем приход
        start_time = datetime.combine(today, time(9, 0))
        attendance.add_record(test_employee, start_time, 'in', 'manual')
        schedule.mark_attendance(shift_id, start_time, True)
        
        # Получаем данные после отметки прихода
        shift_data = schedule.execute_query(
            "SELECT * FROM planned_work_schedule WHERE id = ?;",
            (shift_id,)
        )[0]
        assert shift_data['actual_start_time'] == start_time.isoformat()
        
        # Отмечаем уход
        end_time = datetime.combine(today, time(18, 0))
        attendance.add_record(test_employee, end_time, 'out', 'manual')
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
        
        assert shift_data['actual_end_time'] == end_time.isoformat()
        assert round(shift_data['hours_worked'], 1) == 9.0