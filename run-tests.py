import subprocess
import sys
import pytest

def run_all_tests():
    
    
    print("\n1. модульные тесты")
    result = pytest.main(['tests/unit/', '-v', '--tb=short'])
    
    if result != 0:
        print("ошибка в модульных тестах")
        return result
    
    print("модульные тесты пройдены")
    
    
    print("\n2. интеграционные тесты")
    result = pytest.main(['tests/integration/', '-v', '--tb=short'])
    
    if result != 0:
        print("ошибка в интеграционных тестах")
        return result
    
    print("Интеграционные тесты пройдены")
    
    
    return 0

if __name__ == '__main__':
    sys.exit(run_all_tests())