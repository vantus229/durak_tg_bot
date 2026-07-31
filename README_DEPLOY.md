# 🚀 Деплой на Render

Этот проект готов к деплою на [Render](https://render.com) через Docker.

---

## 📋 Пошаговая инструкция

### 1. Создай репозиторий на GitHub

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/durak_tg_bot.git
git push -u origin main
```

> ⚠️ **Важно:** Файл `.env` НЕ попадёт в репозиторий благодаря `.gitignore`. Токен будет задан через переменные окружения Render.

---

### 2. Зарегистрируйся на Render

1. Перейди на [render.com](https://render.com)
2. Нажми **Sign Up** → зарегистрируйся через GitHub
3. Подтверди email

---

### 3. Создай Web Service

1. В дашборде Render нажми **New +** → **Web Service**
2. Выбери свой репозиторий `durak_tg_bot`
3. Настройки:
   - **Name:** `durak-tg-bot`
   - **Runtime:** `Docker`
   - **Branch:** `main`
   - **Plan:** `Free`
4. Нажми **Create Web Service**

---

### 4. Добавь переменные окружения (Environment Variables)

В настройках сервиса перейди во вкладку **Environment** и добавь:

| Key | Value |
|-----|-------|
| `BOT_TOKEN` | `8527309803:AAF9ZMyOG6QTSefB2rEYhrrnKRu2uTDJzzA` |
| `WEBAPP_URL` | `https://durak-tg-bot-XXXX.onrender.com` (замени на свой URL) |
| `PAYMENT_TOKEN` | *(оставь пустым, если не нужны платежи)* |
| `ADMIN_ID` | *(твой Telegram ID, опционально)* |

> 💡 **WEBAPP_URL** — это URL твоего сервиса на Render. Он появится после деплоя. Скопируй его из вкладки **URL** и обнови переменную.

---

### 5. Перезапусти сервис

После добавления `WEBAPP_URL` нажми **Manual Deploy** → **Deploy latest commit**.

Дождись статуса **Live** 🟢

---

### 6. Настрой WebApp в @BotFather

1. Напиши @BotFather → `/mybots`
2. Выбери своего бота
3. **Bot Settings** → **Menu Button** → **Configure menu button**
4. Выбери **Web App**
5. Введи URL: `https://durak-tg-bot-XXXX.onrender.com/index.html`

---

### 7. Проверь работу

1. Открой бота в Telegram
2. Нажми **/start**
3. Попробуй режим **🎮 Играть с ботами**

Если WebApp открывается — всё работает! 🎉

---

## 🔄 Обновление после деплоя

Если ты внесёшь изменения в код:

```bash
git add .
git commit -m "Update"
git push origin main
```

Render автоматически пересоберёт и перезапустит сервис.

---

## 🐛 Возможные проблемы

| Проблема | Решение |
|----------|---------|
| WebApp не открывается | Проверь, что `WEBAPP_URL` совпадает с URL на Render |
| Бот не отвечает | Проверь `BOT_TOKEN` в Environment Variables |
| WebSocket не работает | Убедись, что Render не блокирует WS (Free план — всё ок) |
| Долгий запуск | Free-план "засыпает" после 15 мин бездействия. Первый запрос может занять 30–60 сек |

---

## 📁 Файлы деплоя

| Файл | Назначение |
|------|------------|
| `Dockerfile` | Сборка Docker-контейнера |
| `render.yaml` | Blueprint для Render (опционально) |
| `.gitignore` | Исключает `.env`, `__pycache__` и т.д. |
| `requirements.txt` | Python-зависимости |
