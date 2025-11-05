import requests
import json
import time
import sys

class PolygonAPITester:
    def __init__(self, base_url="http://localhost:8080"):
        self.base_url = base_url
        self.results = []
    
    def run_all_tests(self):
        """Запуск всех тестов"""
        print("🔬 Запуск комплексного тестирования Polygon API")
        print("=" * 60)
        
        self.test_health()
        self.test_level_a()
        self.test_level_b()  
        self.test_level_c()
        self.test_level_d()
        self.test_level_e()
        
        self.print_summary()
    
    def test_health(self):
        """Тест здоровья сервера"""
        print("\n🏥 Тестирование здоровья сервера")
        try:
            start_time = time.time()
            response = requests.get(f"{self.base_url}/health", timeout=10)
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                status = data.get('status', 'неизвестен')
                connected = data.get('polygon_connected', False)
                
                self.record_result("Здоровье", "УСПЕХ", response_time, 
                                 f"Статус: {status}, Подключение: {connected}")
                print(f"  ✅ Здоровье: {status}, Polygon: {connected} ({(response_time):.2f}с)")
            else:
                self.record_result("Здоровье", "ПРОВАЛ", response_time, 
                                 f"HTTP {response.status_code}")
                print(f"  ❌ Здоровье: HTTP {response.status_code}")
                
        except Exception as e:
            self.record_result("Здоровье", "ОШИБКА", 0, str(e))
            print(f"  💥 Здоровье: {str(e)}")
    
    def test_level_a(self):
        """Уровень A: Тестирование получения баланса одного адреса"""
        print("\n🎯 Тестирование Уровня A - Баланс одного адреса")
        
        test_address = "0x51f1774249Fc2B0C2603542Ac6184Ae1d048351d"
        
        try:
            start_time = time.time()
            response = requests.get(
                f"{self.base_url}/get_balance",
                params={"address": test_address},
                timeout=10
            )
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                balance = data.get('balance', 'Н/Д')
                self.record_result("Уровень A", "УСПЕХ", response_time, 
                                 f"Баланс: {balance}")
                print(f"  ✅ Баланс одного адреса: {balance} ({(response_time):.2f}с)")
            else:
                self.record_result("Уровень A", "ПРОВАЛ", response_time, 
                                 f"HTTP {response.status_code}: {response.text}")
                print(f"  ❌ Баланс одного адреса: HTTP {response.status_code}")
                
        except Exception as e:
            self.record_result("Уровень A", "ОШИБКА", 0, str(e))
            print(f"  💥 Баланс одного адреса: {str(e)}")
    
    def test_level_b(self):
        """Уровень B: Тестирование получения балансов нескольких адресов"""
        print("\n🎯 Тестирование Уровня B - Балансы нескольких адресов")
        
        test_addresses = [
            "0x51f1774249Fc2B0C2603542Ac6184Ae1d048351d",
            "0x4830AF4aB9cd9E381602aE50f71AE481a7727f7C"
        ]
        
        try:
            payload = {"addresses": test_addresses}
            start_time = time.time()
            response = requests.post(
                f"{self.base_url}/get_balance_batch",
                json=payload,
                timeout=15
            )
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                balances_count = len(data.get('balances', []))
                self.record_result("Уровень B", "УСПЕХ", response_time, 
                                 f"Получено {balances_count} балансов")
                print(f"  ✅ Балансы нескольких адресов: {balances_count} адресов ({(response_time):.2f}с)")
                
                # Показываем балансы
                for i, balance in enumerate(data['balances'][:3]):
                    print(f"      Адрес {i+1}: {balance.get('balance', 'Н/Д')}")
            else:
                self.record_result("Уровень B", "ПРОВАЛ", response_time, 
                                 f"HTTP {response.status_code}: {response.text}")
                print(f"  ❌ Балансы нескольких адресов: HTTP {response.status_code}")
                
        except Exception as e:
            self.record_result("Уровень B", "ОШИБКА", 0, str(e))
            print(f"  💥 Балансы нескольких адресов: {str(e)}")
    
    def test_level_c(self):
        """Уровень C: Тестирование получения топ держателей"""
        print("\n🎯 Тестирование Уровня C - Топ держатели")
        
        for n in [3, 5]:
            try:
                start_time = time.time()
                response = requests.get(
                    f"{self.base_url}/get_top",
                    params={"n": n},
                    timeout=15
                )
                response_time = time.time() - start_time
                
                if response.status_code == 200:
                    data = response.json()
                    holders_count = len(data.get('holders', []))
                    self.record_result(f"Уровень C (n={n})", "УСПЕХ", response_time, 
                                     f"Получено {holders_count} держателей")
                    print(f"  ✅ Топ {n} держателей: {holders_count} держателей ({(response_time):.2f}с)")
                    
                    # Показываем топ держателей
                    for i, holder in enumerate(data['holders'][:2]):
                        addr_short = holder['address'][:10] + '...' + holder['address'][-8:]
                        print(f"      #{i+1}: {addr_short} - {holder.get('balance', 'Н/Д')}")
                else:
                    self.record_result(f"Уровень C (n={n})", "ПРОВАЛ", response_time, 
                                     f"HTTP {response.status_code}")
                    print(f"  ❌ Топ {n} держателей: HTTP {response.status_code}")
                    
            except Exception as e:
                self.record_result(f"Уровень C (n={n})", "ОШИБКА", 0, str(e))
                print(f"  💥 Топ {n} держателей: {str(e)}")
    
    def test_level_d(self):
        """Уровень D: Тестирование получения топ держателей с транзакциями"""
        print("\n🎯 Тестирование Уровня D - Топ держатели с транзакциями")
        
        try:
            start_time = time.time()
            response = requests.get(
                f"{self.base_url}/get_top_with_transactions",
                params={"n": 2},
                timeout=15
            )
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                holders_count = len(data.get('holders', []))
                has_transactions = any(
                    holder.get('last_transaction_date') 
                    for holder in data['holders']
                )
                
                self.record_result("Уровень D", "УСПЕХ", response_time, 
                                 f"Получено {holders_count} держателей с транзакциями")
                print(f"  ✅ Топ с транзакциями: {holders_count} держателей ({(response_time):.2f}с)")
                
                for i, holder in enumerate(data['holders'][:2]):
                    tx_date = holder.get('last_transaction_date', 'Нет даты')
                    print(f"      #{i+1}: Дата TX: {tx_date}")
            else:
                self.record_result("Уровень D", "ПРОВАЛ", response_time, 
                                 f"HTTP {response.status_code}")
                print(f"  ❌ Топ с транзакциями: HTTP {response.status_code}")
                
        except Exception as e:
            self.record_result("Уровень D", "ОШИБКА", 0, str(e))
            print(f"  💥 Топ с транзакциями: {str(e)}")
    
    def test_level_e(self):
        """Уровень E: Тестирование получения информации о токене"""
        print("\n🎯 Тестирование Уровня E - Информация о токене")
        
        try:
            start_time = time.time()
            response = requests.get(
                f"{self.base_url}/get_token_info",
                timeout=10
            )
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                symbol = data.get('symbol', 'Н/Д')
                name = data.get('name', 'Н/Д')
                supply = data.get('total_supply', 'Н/Д')
                
                self.record_result("Уровень E", "УСПЕХ", response_time, 
                                 f"Токен: {symbol} - {name}")
                print(f"  ✅ Информация о токене: {symbol} - {name} ({(response_time):.2f}с)")
                print(f"      Общее предложение: {supply}, Десятичные: {data.get('decimals', 'Н/Д')}")
            else:
                self.record_result("Уровень E", "ПРОВАЛ", response_time, 
                                 f"HTTP {response.status_code}")
                print(f"  ❌ Информация о токене: HTTP {response.status_code}")
                
        except Exception as e:
            self.record_result("Уровень E", "ОШИБКА", 0, str(e))
            print(f"  💥 Информация о токене: {str(e)}")
    
    def record_result(self, test_name, status, response_time, details=""):
        self.results.append({
            "test": test_name,
            "status": status,
            "response_time": round(response_time, 2),
            "details": details
        })
    
    def print_summary(self):
        print("\n" + "=" * 60)
        print("📊 СВОДКА ТЕСТИРОВАНИЯ")
        print("=" * 60)
        
        total = len(self.results)
        passed = len([r for r in self.results if r["status"] == "УСПЕХ"])
        failed = len([r for r in self.results if r["status"] == "ПРОВАЛ"])
        errors = len([r for r in self.results if r["status"] == "ОШИБКА"])
        
        print(f"\nВсего тестов: {total}")
        print(f"✅ Пройдено: {passed}")
        print(f"❌ Провалено: {failed}") 
        print(f"💥 Ошибок: {errors}")
        
        # Среднее время ответа
        success_tests = [r for r in self.results if r["status"] == "УСПЕХ"]
        if success_tests:
            avg_time = sum(r["response_time"] for r in success_tests) / len(success_tests)
            print(f"⏱️  Среднее время ответа: {avg_time:.2f}с")
        
        # Детали неудачных тестов
        failed_tests = [r for r in self.results if r["status"] != "УСПЕХ"]
        if failed_tests:
            print(f"\nДетали неудачных тестов:")
            for test in failed_tests:
                print(f"  {test['test']}: {test['details']}")
        
        if passed == total:
            print(f"\n🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ! Ваш Polygon API работает идеально!")
        else:
            print(f"\n⚠️  Некоторые тесты не пройдены. Проверьте детали выше.")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Тестер Polygon API')
    parser.add_argument('--url', default='http://localhost:8080', 
                       help='Базовый URL API (по умолчанию: http://localhost:8080)')
    
    args = parser.parse_args()
    
    tester = PolygonAPITester(args.url)
    tester.run_all_tests()

if __name__ == "__main__":
    main()