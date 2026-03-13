# tests/test_security/test_access.py
import pytest
import hashlib
from datetime import datetime, date  # Добавлен date

class TestSecurity:
    """Тесты безопасности и прав доступа"""
    
    @pytest.mark.security
    def test_password_hashing(self, db_managers):
        """Тест 13: Хеширование паролей"""
        user_manager = db_managers['user']
        
        password = "secure_password123"
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        user_id = user_manager.create_user(
            username="security_test",
            password_hash=password_hash,
            role="employee",
            pin_code="123456"
        )
        
        user = user_manager.get_by_username("security_test")
        
        # Проверяем, что пароль хранится в хешированном виде
        assert user['password_hash'] != password
        assert user['password_hash'] == password_hash
        
        # Проверяем, что нельзя получить пароль в открытом виде
        with pytest.raises(KeyError):
            _ = user['password']
    
    @pytest.mark.security
    def test_pin_code_validation(self, db_managers, test_employee):
        """Тест 14: Проверка пин-кода"""
        user_manager = db_managers['user']
        
        # Получаем user_id для сотрудника
        user = user_manager.get_by_employee(test_employee)
        
        # Устанавливаем пин-код через update, если пользователь существует
        if user:
            user_manager.execute_update(
                "UPDATE users SET pin_code = ? WHERE id = ?;",
                ("123456", user['id'])
            )
        else:
            # Если пользователя нет, создаем
            password_hash = hashlib.sha256("testpass".encode()).hexdigest()
            user_manager.create_user(
                username="pin_test_user",
                password_hash=password_hash,
                role="employee",
                employee_id=test_employee,
                pin_code="123456"
            )
        
        # Проверяем правильный пин
        assert user_manager.verify_pin_code(test_employee, "123456") is True
        
        # Проверяем неправильный пин
        assert user_manager.verify_pin_code(test_employee, "000000") is False
        assert user_manager.verify_pin_code(test_employee, "12345") is False

    @pytest.mark.security
    def test_audit_logging(self, db_managers, test_employee, test_user):
        """Тест 15: Проверка журналирования действий"""
        audit = db_managers['audit']
        
        # Логируем действие
        log_id = audit.log_action(
            user_id=test_user,
            action='TEST_ACTION',
            entity_type='employee',
            entity_id=test_employee,
            new_values={'test': 'data'}
        )
        
        assert log_id > 0
        
        # Проверяем, что запись появилась
        logs = audit.get_recent(10)
        assert len(logs) > 0
        
        # Проверяем конкретную запись
        log = audit.execute_query(
            "SELECT * FROM audit_log WHERE id = ?;",
            (log_id,)
        )[0]
        
        assert log['user_id'] == test_user
        assert log['action'] == 'TEST_ACTION'
        assert log['entity_type'] == 'employee'
        assert log['entity_id'] == test_employee
    
    @pytest.mark.security
    def test_role_based_access(self, db_managers, test_department, test_position):
        """Тест 16: Разграничение доступа по ролям"""
        user_manager = db_managers['user']
        emp_manager = db_managers['employee']
        
        # Создаем сотрудников через прямой SQL
        emp1_id = emp_manager.execute_insert("""
            INSERT INTO employees (fio, department_id, position_id, hire_date, is_active)
            VALUES (?, ?, ?, ?, ?);
        """, ('Сотрудник 1', test_department, test_position, date.today().isoformat(), 1))
        
        emp2_id = emp_manager.execute_insert("""
            INSERT INTO employees (fio, department_id, position_id, hire_date, is_active)
            VALUES (?, ?, ?, ?, ?);
        """, ('Сотрудник 2', test_department, test_position, date.today().isoformat(), 1))
        
        # Создаем пользователей
        password_hash = hashlib.sha256("pass".encode()).hexdigest()
        
        user_employee = user_manager.create_user(
            username="emp",
            password_hash=password_hash,
            role="employee",
            employee_id=emp1_id,
            pin_code="111111"
        )
        
        user_manager.create_user(
            username="hr",
            password_hash=password_hash,
            role="hr",
            employee_id=emp2_id,
            pin_code="222222"
        )
        
        user_manager.create_user(
            username="admin",
            password_hash=password_hash,
            role="admin",
            pin_code="999999"
        )
        
        # Проверяем, что роли назначены правильно
        emp_user = user_manager.get_by_username("emp")
        assert emp_user is not None
        assert emp_user['role'] == "employee"
        
        hr_user = user_manager.get_by_username("hr")
        assert hr_user is not None
        assert hr_user['role'] == "hr"
        
        admin_user = user_manager.get_by_username("admin")
        assert admin_user is not None
        assert admin_user['role'] == "admin"