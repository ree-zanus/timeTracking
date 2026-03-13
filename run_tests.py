#!/usr/bin/env python
# run_tests.py
import pytest
import sys
from pathlib import Path

def run_all_tests():
    """Запускает все тесты с отчётом о покрытии"""
    print("=" * 60)
    print("ЗАПУСК АВТОМАТИЗИРОВАННЫХ ТЕСТОВ")
    print("=" * 60)
    
    args = [
        "tests",
        "-v",
        "--cov=.",
        "--cov-report=html",
        "--cov-report=term-missing",
        "--tb=short"
    ]
    
    return pytest.main(args)

def run_unit_tests():
    """Запускает только модульные тесты"""
    return pytest.main(["tests/test_unit", "-v", "-m unit"])

def run_integration_tests():
    """Запускает только интеграционные тесты"""
    return pytest.main(["tests/test_integration", "-v", "-m integration"])

def run_functional_tests():
    """Запускает только функциональные тесты"""
    return pytest.main(["tests/test_functional", "-v", "-m functional"])

def run_security_tests():
    """Запускает только тесты безопасности"""
    return pytest.main(["tests/test_security", "-v", "-m security"])

def generate_coverage_report():
    """Генерирует HTML-отчёт о покрытии кода тестами"""
    import coverage
    cov = coverage.Coverage()
    cov.load()
    cov.html_report(directory='coverage_report')
    print(f"Отчёт о покрытии сохранён в папке coverage_report/")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Запуск тестов TimeTrack')
    parser.add_argument('--type', choices=['all', 'unit', 'integration', 'functional', 'security'],
                       default='all', help='Тип тестов для запуска')
    parser.add_argument('--coverage', action='store_true', help='Сгенерировать отчёт о покрытии')
    
    args = parser.parse_args()
    
    if args.type == 'unit':
        result = run_unit_tests()
    elif args.type == 'integration':
        result = run_integration_tests()
    elif args.type == 'functional':
        result = run_functional_tests()
    elif args.type == 'security':
        result = run_security_tests()
    else:
        result = run_all_tests()
    
    if args.coverage:
        generate_coverage_report()
    
    sys.exit(result)