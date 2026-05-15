# XPulse — Быстрый старт

## Требования
- Python 3.10+ (https://python.org)
- Node.js 18+ (https://nodejs.org)

## Установка (один раз)

### 1. Backend
```bash
cd backend
python3 -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate

pip install -r requirements-minimal.txt
```

### 2. Frontend
```bash
cd frontend
npm install
```

## Запуск

### Backend (терминал 1)
```bash
cd backend
source .venv/bin/activate   # или .venv\Scripts\activate на Windows
PYTHONPATH=. uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Frontend (терминал 2)
```bash
cd frontend
npm run dev
```

Открыть в браузере: http://localhost:5173  
Логин: `admin` / Пароль: `admin`

## macOS — двойной клик
Если есть `XPulse.app` на рабочем столе — просто запустите его.
