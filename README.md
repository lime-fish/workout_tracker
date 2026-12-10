# Трекер тренировок

Бэкенд: FastAPI (`backend/app`). Фронтенд: Vue 3 + Vite (`frontend`).

## Запуск в dev-режиме

Терминал 1 — бэкенд:
```powershell
cd backend
uvicorn app.main:app --reload
```

Терминал 2 — фронтенд:
```powershell
cd frontend
npm run dev
```

Фронтенд будет доступен по адресу, который покажет Vite (обычно `http://localhost:5173`). API — по `http://localhost:8000`.

## Запуск в prod-режиме

1. Собрать фронтенд:
```powershell
cd frontend
npm run build
```
2. Запустить один uvicorn (бэкенд сам раздаст собранный фронтенд из `frontend/dist`):
```powershell
cd backend
uvicorn app.main:app
```

## Seed (тестовые данные)

```powershell
cd backend
python app/seed.py
```

## Тесты

```powershell
cd backend
pytest
```
