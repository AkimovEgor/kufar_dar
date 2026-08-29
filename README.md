# Kufar → Telegram нотификатор

Сервис опрашивает [Kufar](https://re.kufar.by/l/minsk/snyat/kvartiru?cur=USD&prc=r%3A0%2C550&rms=v.or%3A2%2C3) по фильтру (Минск, аренда 2–3 комн., до 550 $) и отправляет новые объявления в Telegram-группу одним сообщением.

## Настройка Telegram

1. Создайте бота через [@BotFather](https://t.me/BotFather) и получите `TELEGRAM_BOT_TOKEN`.
2. Добавьте бота в группу и дайте право писать сообщения.
3. Узнайте `chat_id` группы (для вашей группы: `-5144806128`).

## Быстрый старт (Docker)

```bash
cp .env.example .env
# отредактируйте .env — вставьте TELEGRAM_BOT_TOKEN

docker compose up -d --build
docker compose logs -f notifier
```

При первом запуске (`SEED_ON_START=true`) сервис сохранит текущие объявления без отправки в Telegram.

## Локальный запуск

```bash
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt

set TELEGRAM_BOT_TOKEN=...
set TELEGRAM_CHAT_ID=-5144806128
set DB_PATH=./data/seen_ads.db

python src/main.py
```

## Переменные окружения

| Переменная | По умолчанию | Описание |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | — | Токен бота (обязательно) |
| `TELEGRAM_CHAT_ID` | — | ID чата/группы (обязательно) |
| `POLL_MIN_SECONDS` | `300` | Мин. интервал опроса (5 мин) |
| `POLL_MAX_SECONDS` | `900` | Макс. интервал опроса (15 мин) |
| `SEED_ON_START` | `true` | При пустой БД не слать старые объявления |
| `SEND_STARTUP_MESSAGE` | `true` | При старте отправить тестовое сообщение в Telegram |
| `KUFAR_SEARCH_URL` | API URL | Endpoint поиска Kufar |
| `DB_PATH` | `/data/seen_ads.db` | Путь к SQLite |

## Как это работает

- Каждые 5–15 минут (случайный интервал) — один запрос к Kufar Search API.
- Новые `ad_id` сравниваются с SQLite.
- Все новые объявления за цикл отправляются **одним** Telegram-сообщением со ссылками.
- При ошибках 429/5xx — exponential backoff до 30 минут.

## Деплой на VPS

```bash
git clone <repo> kufar_dar && cd kufar_dar
cp .env.example .env && nano .env
docker compose up -d --build
```

Данные хранятся в `./data/seen_ads.db` (volume).
"# kufar_dar" 
