# CP 9: асинхронное тестирование API

## Установка и запуск

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -v
```

`main.py` содержит учебное FastAPI API, а `test_app.py` — асинхронные проверки через HTTPX. Тесты обращаются к приложению напрямую через ASGITransport, поэтому отдельный сервер запускать не нужно. После запуска внесите фактические результаты в `test_report.md`.
