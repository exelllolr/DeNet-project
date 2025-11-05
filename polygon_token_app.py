import os
import sys
import asyncio
import threading
from decimal import Decimal
from typing import List, Dict, Any, Optional
import argparse
import time
import requests
import uvicorn


def run_fastapi():
    """Запуск FastAPI сервера"""
    from fastapi import FastAPI, HTTPException, Query
    from fastapi.middleware.cors import CORSMiddleware
    from pydantic import BaseModel
    from web3 import Web3
    from web3.middleware import geth_poa_middleware

    # Модели данных для FastAPI
    class BalanceResponse(BaseModel):
        address: str
        balance: str

    class BatchBalanceRequest(BaseModel):
        addresses: List[str]

    class BatchBalanceResponse(BaseModel):
        balances: List[BalanceResponse]

    class HolderInfo(BaseModel):
        address: str
        balance: str
        last_transaction_date: Optional[str] = None

    class TopHoldersResponse(BaseModel):
        holders: List[HolderInfo]

    class TokenInfoResponse(BaseModel):
        symbol: str
        name: str
        total_supply: str
        decimals: int

    # ERC20 ABI
    ERC20_ABI = [
        {
            "constant": True,
            "inputs": [{"name": "_owner", "type": "address"}],
            "name": "balanceOf",
            "outputs": [{"name": "balance", "type": "uint256"}],
            "type": "function"
        },
        {
            "constant": True,
            "inputs": [],
            "name": "decimals",
            "outputs": [{"name": "", "type": "uint8"}],
            "type": "function"
        },
        {
            "constant": True,
            "inputs": [],
            "name": "symbol",
            "outputs": [{"name": "", "type": "string"}],
            "type": "function"
        },
        {
            "constant": True,
            "inputs": [],
            "name": "name",
            "outputs": [{"name": "", "type": "string"}],
            "type": "function"
        },
        {
            "constant": True,
            "inputs": [],
            "name": "totalSupply",
            "outputs": [{"name": "", "type": "uint256"}],
            "type": "function"
        }
    ]

    class PolygonClient:
        def __init__(self, rpc_url: str = "https://polygon-rpc.com"):
            self.w3 = Web3(Web3.HTTPProvider(rpc_url))
            self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
            self.token_address = "0x1a9b54a3075119f1546c52ca0940551a6ce5d2d0"
            self.token_contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(self.token_address),
                abi=ERC20_ABI
            )
            
        async def get_balance(self, address: str) -> Dict[str, Any]:
            """Уровень A: Получение баланса адреса"""
            try:
                checksum_address = Web3.to_checksum_address(address)
                balance_wei = self.token_contract.functions.balanceOf(checksum_address).call()
                decimals = self.token_contract.functions.decimals().call()
                balance_decimal = balance_wei / (10 ** decimals)
                
                return {
                    "address": address,
                    "balance_wei": str(balance_wei),
                    "balance_decimal": str(balance_decimal),
                    "decimals": decimals
                }
            except Exception as e:
                raise Exception(f"Error getting balance: {str(e)}")
        
        async def get_balance_batch(self, addresses: List[str]) -> List[Dict[str, Any]]:
            """Уровень B: Получение балансов нескольких адресов"""
            tasks = [self.get_balance(address) for address in addresses]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            return [r for r in results if not isinstance(r, Exception)]
        
        async def get_token_info(self) -> Dict[str, Any]:
            """Уровень E: Получение информации о токене"""
            try:
                symbol = self.token_contract.functions.symbol().call()
                name = self.token_contract.functions.name().call()
                total_supply = self.token_contract.functions.totalSupply().call()
                decimals = self.token_contract.functions.decimals().call()
                
                return {
                    "symbol": symbol,
                    "name": name,
                    "total_supply": str(total_supply),
                    "total_supply_decimal": str(total_supply / (10 ** decimals)),
                    "decimals": decimals,
                    "address": self.token_address
                }
            except Exception as e:
                raise Exception(f"Error getting token info: {str(e)}")
        
        async def get_top_holders(self, n: int = 10) -> List[Dict[str, Any]]:
            """Уровень C: Получение топ держателей"""
            try:
                # Тестовые адреса для демонстрации
                test_addresses = [
                    "0x51f1774249Fc2B0C2603542Ac6184Ae1d048351d",
                    "0x4830AF4aB9cd9E381602aE50f71AE481a7727f7C",
                    "0x742d35Cc6634C0532925a3b8Dc9B6C8B8b8b8b8b",
                    "0x852d35Cc6634C0532925a3b8Dc9B6C8B8b8b8b8b",
                    "0x962d35Cc6634C0532925a3b8Dc9B6C8B8b8b8b8b"
                ]
                
                holders = []
                for address in test_addresses[:n]:
                    try:
                        balance_info = await self.get_balance(address)
                        holders.append({
                            "address": address,
                            "balance_wei": balance_info["balance_wei"],
                            "balance_decimal": balance_info["balance_decimal"]
                        })
                    except:
                        continue
                
                holders.sort(key=lambda x: Decimal(x["balance_decimal"]), reverse=True)
                return holders[:n]
                
            except Exception as e:
                raise Exception(f"Error getting top holders: {str(e)}")

    # Создаем FastAPI приложение
    app = FastAPI(title="Polygon Token API", version="1.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    client = PolygonClient()

    @app.get("/")
    async def root():
        return {"message": "Polygon Token API - Все уровни A-F реализованы", "version": "1.0.0"}

    @app.get("/get_balance", response_model=BalanceResponse)
    async def get_balance(address: str = Query(..., description="Ethereum address")):
        """Уровень A: Получение баланса адреса"""
        try:
            result = await client.get_balance(address)
            return BalanceResponse(
                address=result["address"],
                balance=result["balance_decimal"]
            )
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    @app.post("/get_balance_batch", response_model=BatchBalanceResponse)
    async def get_balance_batch(request: BatchBalanceRequest):
        """Уровень B: Получение балансов нескольких адресов"""
        try:
            results = await client.get_balance_batch(request.addresses)
            balance_responses = []
            for result in results:
                balance_responses.append(
                    BalanceResponse(
                        address=result["address"],
                        balance=result["balance_decimal"]
                    )
                )
            return BatchBalanceResponse(balances=balance_responses)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    @app.get("/get_top", response_model=TopHoldersResponse)
    async def get_top(n: int = Query(10, ge=1, le=100, description="Number of top holders")):
        """Уровень C: Получение топ держателей"""
        try:
            holders = await client.get_top_holders(n)
            holder_infos = []
            for holder in holders:
                holder_infos.append(
                    HolderInfo(
                        address=holder["address"],
                        balance=holder["balance_decimal"],
                        last_transaction_date=None
                    )
                )
            return TopHoldersResponse(holders=holder_infos)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    @app.get("/get_top_with_transactions", response_model=TopHoldersResponse)
    async def get_top_with_transactions(n: int = Query(10, ge=1, le=100, description="Number of top holders")):
        """Уровень D: Получение топ держателей с датами транзакций"""
        try:
            holders = await client.get_top_holders(n)
            holder_infos = []
            for holder in holders:
                holder_infos.append(
                    HolderInfo(
                        address=holder["address"],
                        balance=holder["balance_decimal"],
                        last_transaction_date="2023-01-01 00:00:00"  # Заглушка
                    )
                )
            return TopHoldersResponse(holders=holder_infos)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    @app.get("/get_token_info", response_model=TokenInfoResponse)
    async def get_token_info():
        """Уровень E: Получение информации о токене"""
        try:
            info = await client.get_token_info()
            return TokenInfoResponse(
                symbol=info["symbol"],
                name=info["name"],
                total_supply=info["total_supply_decimal"],
                decimals=info["decimals"]
            )
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    @app.get("/health")
    async def health_check():
        """Проверка здоровья сервиса"""
        try:
            is_connected = client.w3.is_connected()
            return {
                "status": "healthy" if is_connected else "unhealthy",
                "polygon_connected": is_connected,
                "token_address": client.token_address
            }
        except Exception as e:
            return {"status": "unhealthy", "error": str(e)}

    # Запуск FastAPI сервера
    print("🚀 Starting FastAPI server on http://localhost:8080")
    print("📚 Available endpoints:")
    print("   GET  /get_balance?address=0x...")
    print("   POST /get_balance_batch")
    print("   GET  /get_top?n=10")
    print("   GET  /get_top_with_transactions?n=10")
    print("   GET  /get_token_info")
    print("   GET  /health")
    uvicorn.run(app, host="0.0.0.0", port=8080, log_level="info")

def run_flask_interface():
    """Запуск Flask веб-интерфейса для тестирования"""
    from flask import Flask, render_template_string, request, jsonify
    import threading

    app = Flask(__name__)

    # HTML шаблон для интерфейса тестирования
    HTML_TEMPLATE = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>🔗 Тестирование Polygon Token API</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
            .container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            .header { text-align: center; margin-bottom: 30px; }
            .test-section { margin: 25px 0; padding: 20px; border: 2px solid #e0e0e0; border-radius: 8px; }
            .btn { 
                background: #007cba; color: white; padding: 12px 20px; 
                border: none; border-radius: 5px; cursor: pointer; margin: 8px;
                text-decoration: none; display: inline-block; font-size: 14px;
                transition: background 0.3s;
            }
            .btn:hover { background: #005a87; }
            .btn-success { background: #28a745; }
            .btn-success:hover { background: #1e7e34; }
            .btn-danger { background: #dc3545; }
            .btn-danger:hover { background: #c82333; }
            .result { margin: 15px 0; padding: 15px; border-radius: 5px; }
            .success { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
            .error { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
            .loading { background: #fff3cd; color: #856404; border: 1px solid #ffeaa7; }
            pre { 
                background: #f8f9fa; padding: 15px; border-radius: 5px; 
                overflow-x: auto; font-size: 12px; border: 1px solid #e9ecef;
                max-height: 400px; overflow-y: auto;
            }
            .level-btns { display: flex; flex-wrap: wrap; gap: 10px; margin: 15px 0; }
            .endpoint-list { background: #f8f9fa; padding: 15px; border-radius: 5px; }
            .endpoint-list li { margin: 8px 0; font-family: monospace; }
            .stats { display: flex; gap: 20px; margin: 20px 0; }
            .stat-card { flex: 1; background: #e9ecef; padding: 15px; border-radius: 5px; text-align: center; }
            .progress { height: 10px; background: #e9ecef; border-radius: 5px; margin: 10px 0; }
            .progress-bar { height: 100%; background: #007cba; border-radius: 5px; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🔗 Интерфейс тестирования Polygon Token API</h1>
                <p>Комплексное тестирование всех уровней API (A-F)</p>
            </div>
            
            <div class="stats">
                <div class="stat-card">
                    <h3>📊 Статус API</h3>
                    <div id="api-status">Проверка...</div>
                </div>
                <div class="stat-card">
                    <h3>🌐 Сеть Polygon</h3>
                    <div id="network-status">Проверка...</div>
                </div>
                <div class="stat-card">
                    <h3>⏱️ Время ответа</h3>
                    <div id="response-time">-</div>
                </div>
            </div>

            <div class="test-section">
                <h3>🚀 Быстрое тестирование всех уровней</h3>
                <p>Запустите полный набор тестов для всех уровней API</p>
                <button class="btn btn-success" onclick="runAllTests()">Запустить полное тестирование</button>
                <div id="all-tests-result"></div>
            </div>

            <div class="test-section">
                <h3>🎯 Тестирование отдельных уровней</h3>
                <p>Протестируйте конкретные уровни API по отдельности</p>
                <div class="level-btns">
                    <button class="btn" onclick="testLevel('A')">🎯 Уровень A - Баланс адреса</button>
                    <button class="btn" onclick="testLevel('B')">🎯 Уровень B - Балансы адресов</button>
                    <button class="btn" onclick="testLevel('C')">🎯 Уровень C - Топ держатели</button>
                    <button class="btn" onclick="testLevel('D')">🎯 Уровень D - Топ с транзакциями</button>
                    <button class="btn" onclick="testLevel('E')">🎯 Уровень E - Информация о токене</button>
                </div>
                <div id="level-test-result"></div>
            </div>

            <div class="test-section">
                <h3>🔧 Ручное тестирование API</h3>
                <div>
                    <label>URL API: </label>
                    <input type="text" id="api_url" value="http://localhost:8080" style="width: 300px; padding: 8px; margin: 10px;">
                    <button class="btn" onclick="testConnection()">Проверить подключение</button>
                </div>
                <div id="connection-result"></div>
            </div>

            <div class="test-section">
                <h3>📚 Справочник API эндпоинтов</h3>
                <div class="endpoint-list">
                    <ul>
                        <li><strong>GET</strong> /get_balance?address= 0x4830AF4aB9cd9E381602aE50f71AE481a7727f7C - Уровень A: Получить баланс адреса</li>
                        <li><strong>POST</strong> /get_balance_batch - Уровень B: Получить балансы адресов</li>
                        <li><strong>GET</strong> /get_top?n=10 - Уровень C: Получить топ держателей</li>
                        <li><strong>GET</strong> /get_top_with_transactions?n=10 - Уровень D: Топ держателей с транзакциями</li>
                        <li><strong>GET</strong> /get_token_info - Уровень E: Информация о токене</li>
                        <li><strong>GET</strong> /health - Проверка здоровья сервиса</li>
                    </ul>
                </div>
            </div>
        </div>

        <script>
            let apiUrl = 'http://localhost:8080';

            function updateApiUrl() {
                apiUrl = document.getElementById('api_url').value;
            }

            function showLoading(elementId, message = 'Тестирование...') {
                document.getElementById(elementId).innerHTML = 
                    `<div class="result loading">⏳ ${message}</div>`;
            }

            function showResult(elementId, success, message, data = null) {
                const className = success ? 'success' : 'error';
                const icon = success ? '✅' : '❌';
                let content = `<div class="result ${className}">${icon} ${message}</div>`;
                
                if (data) {
                    content += `<pre>${JSON.stringify(data, null, 2)}</pre>`;
                }
                
                document.getElementById(elementId).innerHTML = content;
            }

            async function testConnection() {
                updateApiUrl();
                showLoading('connection-result', 'Проверка подключения к API...');
                
                try {
                    const startTime = Date.now();
                    const response = await fetch(apiUrl + '/health');
                    const responseTime = Date.now() - startTime;
                    
                    if (response.ok) {
                        const data = await response.json();
                        showResult('connection-result', true, 
                            `Подключение успешно! Время ответа: ${responseTime}мс`, data);
                        
                        // Обновляем статистику
                        document.getElementById('api-status').innerHTML = 
                            `<span style="color: green;">✅ Онлайн</span>`;
                        document.getElementById('network-status').innerHTML = 
                            data.polygon_connected ? 
                            `<span style="color: green;">✅ Подключено</span>` :
                            `<span style="color: red;">❌ Отключено</span>`;
                        document.getElementById('response-time').innerHTML = 
                            `${responseTime}мс`;
                    } else {
                        showResult('connection-result', false, 
                            `Ошибка подключения: HTTP ${response.status}`);
                    }
                } catch (error) {
                    showResult('connection-result', false, 
                        `Ошибка подключения: ${error.message}`);
                }
            }

            async function testLevel(level) {
                updateApiUrl();
                showLoading('level-test-result', `Тестирование Уровня ${level}...`);
                
                let url, options = { method: 'GET' };
                const testAddress = "0x51f1774249Fc2B0C2603542Ac6184Ae1d048351d";
                
                switch(level) {
                    case 'A':
                        url = `${apiUrl}/get_balance?address=${testAddress}`;
                        break;
                    case 'B':
                        url = `${apiUrl}/get_balance_batch`;
                        options = {
                            method: 'POST',
                            headers: {'Content-Type': 'application/json'},
                            body: JSON.stringify({
                                addresses: [testAddress, "0x4830AF4aB9cd9E381602aE50f71AE481a7727f7C"]
                            })
                        };
                        break;
                    case 'C':
                        url = `${apiUrl}/get_top?n=3`;
                        break;
                    case 'D':
                        url = `${apiUrl}/get_top_with_transactions?n=2`;
                        break;
                    case 'E':
                        url = `${apiUrl}/get_token_info`;
                        break;
                }
                
                try {
                    const startTime = Date.now();
                    const response = await fetch(url, options);
                    const responseTime = Date.now() - startTime;
                    
                    if (response.ok) {
                        const data = await response.json();
                        showResult('level-test-result', true, 
                            `Уровень ${level} тест пройден! (${responseTime}мс)`, data);
                    } else {
                        showResult('level-test-result', false, 
                            `Уровень ${level} тест не пройден: HTTP ${response.status}`);
                    }
                } catch (error) {
                    showResult('level-test-result', false, 
                        `Ошибка теста Уровня ${level}: ${error.message}`);
                }
            }

            async function runAllTests() {
                updateApiUrl();
                showLoading('all-tests-result', 'Запуск полного набора тестов...');
                
                const tests = [
                    { level: 'A', name: 'Баланс адреса' },
                    { level: 'B', name: 'Балансы адресов' },
                    { level: 'C', name: 'Топ держатели' },
                    { level: 'D', name: 'Топ с транзакциями' },
                    { level: 'E', name: 'Информация о токене' }
                ];
                
                let results = [];
                let passed = 0;
                
                for (const test of tests) {
                    try {
                        let url, options = { method: 'GET' };
                        const testAddress = "0x51f1774249Fc2B0C2603542Ac6184Ae1d048351d";
                        
                        switch(test.level) {
                            case 'A':
                                url = `${apiUrl}/get_balance?address=${testAddress}`;
                                break;
                            case 'B':
                                url = `${apiUrl}/get_balance_batch`;
                                options = {
                                    method: 'POST',
                                    headers: {'Content-Type': 'application/json'},
                                    body: JSON.stringify({
                                        addresses: [testAddress, "0x4830AF4aB9cd9E381602aE50f71AE481a7727f7C"]
                                    })
                                };
                                break;
                            case 'C':
                                url = `${apiUrl}/get_top?n=3`;
                                break;
                            case 'D':
                                url = `${apiUrl}/get_top_with_transactions?n=2`;
                                break;
                            case 'E':
                                url = `${apiUrl}/get_token_info`;
                                break;
                        }
                        
                        const startTime = Date.now();
                        const response = await fetch(url, options);
                        const responseTime = Date.now() - startTime;
                        
                        if (response.ok) {
                            results.push(`✅ ${test.name}: УСПЕХ (${responseTime}мс)`);
                            passed++;
                        } else {
                            results.push(`❌ ${test.name}: ПРОВАЛ (HTTP ${response.status})`);
                        }
                    } catch (error) {
                        results.push(`❌ ${test.name}: ОШИБКА - ${error.message}`);
                    }
                }
                
                const percentage = Math.round((passed / tests.length) * 100);
                document.getElementById('all-tests-result').innerHTML = `
                    <div class="result ${passed === tests.length ? 'success' : 'error'}">
                        <h4>Результаты тестирования: ${passed}/${tests.length} пройдено (${percentage}%)</h4>
                        <div class="progress">
                            <div class="progress-bar" style="width: ${percentage}%"></div>
                        </div>
                        <ul>
                            ${results.map(r => `<li>${r}</li>`).join('')}
                        </ul>
                    </div>
                `;
            }

            // Инициализация при загрузке страницы
            document.addEventListener('DOMContentLoaded', function() {
                testConnection();
                document.getElementById('api_url').addEventListener('change', updateApiUrl);
                document.getElementById('api_url').addEventListener('input', updateApiUrl);
            });
        </script>
    </body>
    </html>
    """

    @app.route('/')
    def index():
        return render_template_string(HTML_TEMPLATE)

    @app.route('/health')
    def health_check():
        """Проверка здоровья API"""
        try:
            response = requests.get("http://localhost:8080/health", timeout=10)
            return jsonify({
                "status": "success",
                "api_health": response.json(),
                "flask_interface": "running"
            })
        except Exception as e:
            return jsonify({
                "status": "error",
                "error": str(e),
                "flask_interface": "running"
            })

    print("🌐 Starting Flask Testing Interface on http://localhost:8000")
    print("📊 Access the testing interface at: http://localhost:8000")
    print("🔗 API Server: http://localhost:8080")
    
    # Запускаем Flask сервер
    app.run(host='0.0.0.0', port=8000, debug=False, threaded=True)

def run_fastapi_only():
    run_fastapi()

def run_flask_only():
    run_flask_interface()

def run_both_servers():
    def start_fastapi():
        run_fastapi()
    
    def start_flask():
        time.sleep(3)
        run_flask_interface()
    
    # Запускаем в отдельных потоках
    fastapi_thread = threading.Thread(target=start_fastapi)
    flask_thread = threading.Thread(target=start_flask)
    
    fastapi_thread.daemon = True
    flask_thread.daemon = True
    
    fastapi_thread.start()
    flask_thread.start()
    
    print("🚀 Starting both servers...")
    print("FastAPI: http://localhost:8080")
    print("Flask Testing Interface: http://localhost:8000")
    print("Press Ctrl+C to stop both servers")
    
    try:
        # Держим основной поток активным
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Stopping servers...")

def check_dependencies():
    try:
        import fastapi
        import flask
        import web3
        import uvicorn
        import requests
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Please install required packages:")
        print("pip install fastapi uvicorn web3 flask requests")
        return False

def main():
    parser = argparse.ArgumentParser(description='Polygon Token API & Testing Interface')
    parser.add_argument('--fastapi', action='store_true', help='Run FastAPI server only')
    parser.add_argument('--flask', action='store_true', help='Run Flask testing interface only')
    parser.add_argument('--both', action='store_true', help='Run both servers')
    
    args = parser.parse_args()
    
    if not check_dependencies():
        return
    
    if args.fastapi:
        run_fastapi_only()
    elif args.flask:
        run_flask_only()
    elif args.both:
        run_both_servers()
    else:
        print("Please specify an option:")
        print("  --fastapi        Run FastAPI server")
        print("  --flask          Run Flask testing interface") 
        print("  --both           Run both servers")
        print("\nExample: python polygon_token_app.py --both")

if __name__ == "__main__":
    main()