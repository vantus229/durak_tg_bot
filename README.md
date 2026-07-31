# 🃏 Дурак Premium — Telegram Bot

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/vantus229/durak_tg_bot)

Игра в Дурака прямо в Telegram с красивым WebApp, онлайн-мультиплеером и магазином на Telegram Stars.

## 🎮 Возможности

- 🤖 **Игра с ботами** — тренируйся с умным ИИ
- 👥 **Онлайн-мультиплеер** — играй с друзьями через комнаты
- 🎯 **Подкидной** и **🔄 Переводной** режимы
- ⭐ **Магазин** — покупки через Telegram Stars
- 🎁 **Ежедневный бонус**
- 💬 **Чат в комнатах**
- 📊 **Рейтинг и статистика**

## 🚀 Быстрый деплой на Render

1. Нажми кнопку **Deploy to Render** выше
2. В настройках сервиса добавь переменные окружения:
   - `BOT_TOKEN` — токен от @BotFather
   - `WEBAPP_URL` — URL твоего сервиса на Render (например `https://durak-tg-bot-xxx.onrender.com`)
   - `PAYMENT_TOKEN` — опционально, для Stars-платежей
3. После деплоя зайди в @BotFather → настрой Menu Button → Web App → введи URL + `/index.html`

## 📁 Структура

```
durak_tg_bot/
├── bot.py              # Telegram бот (aiogram 3.x)
├── game_engine.py      # Игровой движок (подкидной + переводной)
├── websocket_server.py # WebSocket сервер для онлайна
├── config.py           # Конфигурация
├── requirements.txt    # Зависимости
├── Dockerfile          # Docker-контейнер
├── render.yaml         # Blueprint для Render
└── webapp/
    └── index.html      # Telegram WebApp
```

## 🧪 Тесты

```bash
pip install -r requirements.txt
python test_game.py 10   # 10 тестовых игр
python run_test.py       # 50 расширенных тестов
```

**Стабильность:** 100% (50/50 тестов пройдены)

## 📄 Лицензия

MIT
