## Что делает:

* • Уровни A-F: балансы, топы, информация о токене
* • Веб-интерфейс + автотесты + REST API
* • Асинхронные запросы к блокчейну


## Установка

```bash
git clone <URL_репозитория>
cd DeNet
python -m venv venv
venv\Scripts\activate  
pip install -r requirements.txt
```

---

## Запуск

```bash
python polygon_token_app.py --both     # запуск API и веб-интерфейса
python polygon_token_app.py --fastapi  # только API сервер
python polygon_token_app.py --flask    # только веб-интерфейс
```

После запуска:

* Веб-интерфейс: [http://localhost:8000](http://localhost:8000)
* Документация API: [http://localhost:8080/docs](http://localhost:8080/docs)

---

## Примеры запросов
```
curl "http://localhost:8080/get_balance?address=0x51f1774249Fc2B0C2603542Ac6184Ae1d048351d"
curl -X POST "http://localhost:8080/get_balance_batch" -H "Content-Type: application/json" -d '{"addresses": ["0x51f1774249Fc2B0C2603542Ac6184Ae1d048351d", "0x4830AF4aB9cd9E381602aE50f71AE481a7727f7C"]}'
curl "http://localhost:8080/get_top?n=5"
curl "http://localhost:8080/get_top_with_transactions?n=3"
curl "http://localhost:8080/get_token_info"
curl "http://localhost:8080/health"
```

### Получение баланса

```bash
GET /get_balance?address=0x51f1774249Fc2B0C2603542Ac6184Ae1d048351d
```

### Пакетный запрос балансов

```bash
POST /get_balance_batch
{
  "addresses": [
    "0x51f1774249Fc2B0C2603542Ac6184Ae1d048351d",
    "0x4830AF4aB9cd9E381602aE50f71AE481a7727f7C"
  ]
}
```

### Информация о токене

```bash
GET /get_token_info
```

---

## Архитектура

```
┌──────────────┐       HTTP      ┌──────────────┐
│ Flask (8000) │◄───────────────►│ FastAPI(8080)│
│ Веб-интерфейс│                 │ API-сервер   │
└──────────────┘                 └───────┬──────┘
                                         │
                                     JSON-RPC
                                         │
                                 ┌───────┴────────┐
                                 │ Polygon RPC    │
                                 └────────────────┘
```

---

## Используемые технологии

* Python 3.11+
* FastAPI
* Flask
* Web3.py
* Uvicorn
* Aiohttp

---

## Тестирование

```bash
python test_polygon_api.py
```

Скрипт проверяет корректность работы всех уровней (A–F).

