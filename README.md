# GarageFlow — Telegram-запись для автосервиса

GarageFlow — готовый сервис онлайн-записи клиентов в автосервис. Клиент выбирает услугу и свободное время в Telegram, указывает автомобиль, госномер и телефон. Администратор управляет услугами, расписанием и статусами работ через web-панель.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![aiogram](https://img.shields.io/badge/aiogram-3.x-26A5E4?logo=telegram&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)

## Интерфейс

### Записи клиентов

Статистика, фильтры, данные автомобиля и управление статусами работ.

![Панель записей GarageFlow](docs/screenshots/bookings-dashboard.png)

### Услуги автосервиса

Добавление услуг, длительность работ и управление доступностью.

![Каталог услуг GarageFlow](docs/screenshots/services-catalog.png)

### Расписание

Создание свободных слотов для каждой услуги и управление загрузкой сервиса.

![Расписание GarageFlow](docs/screenshots/booking-slots.png)

## Что умеет проект

### Telegram-бот для клиента

- выбор услуги, даты и свободного времени;
- ввод марки и модели автомобиля, госномера и телефона;
- проверка данных перед подтверждением;
- защита от одновременного бронирования последнего места;
- просмотр собственных активных записей;
- самостоятельная отмена записи;
- автоматическое напоминание перед посещением.

### Панель GarageFlow для администратора

- защищённый вход по логину и паролю;
- журнал записей с автомобилем, госномером и телефоном клиента;
- русские статусы: «Подтверждена», «Выполнена», «Отменена»;
- фильтры по дате и статусу;
- карточки статистики;
- добавление и отключение услуг;
- создание, открытие и закрытие временных слотов;
- адаптивный интерфейс для компьютера и телефона;
- REST API и Swagger-документация.

## Стек

- Python 3.12 и aiogram 3.x;
- FastAPI, Jinja2 и подписанные серверные сессии;
- PostgreSQL, SQLAlchemy 2 async и asyncpg;
- Alembic для версионирования схемы базы;
- APScheduler для фоновых напоминаний;
- Docker Compose для локального запуска;
- конфигурация для Railway.

## Архитектура

```text
app/
├── bot/          # Telegram-сценарии, клавиатуры и напоминания
├── core/         # настройки приложения
├── db/           # асинхронное подключение к PostgreSQL
├── services/     # бизнес-логика бронирования
├── web/          # FastAPI, admin-панель, шаблоны и стили
├── models.py     # модели SQLAlchemy
└── schemas.py    # схемы Pydantic
migrations/       # миграции Alembic
tests/            # автоматические проверки
```

Web-панель и Telegram-бот запускаются отдельными процессами и работают с общей базой. При подтверждении записи строка слота блокируется транзакцией — два клиента не смогут одновременно занять последнее место.

## Быстрый запуск

Понадобятся Docker Desktop и токен Telegram-бота от [@BotFather](https://t.me/BotFather).

```bash
git clone https://github.com/Artua-blessed/garageflow-telegram-booking.git
cd garageflow-telegram-booking
cp .env.example .env
```

Заполните `.env`:

```env
BOT_TOKEN=your_telegram_bot_token
DATABASE_URL=postgresql+asyncpg://booking:booking@db:5432/booking
ADMIN_USERNAME=admin
ADMIN_PASSWORD=change-this-password
SESSION_SECRET=replace-with-a-long-random-string
APP_TIMEZONE=Asia/Irkutsk
REMINDER_HOURS_BEFORE=24
WEB_HOST=0.0.0.0
WEB_PORT=8000
```

Запустите сервисы:

```bash
docker compose up --build
```

- Admin-панель: <http://localhost:8000/admin>
- Swagger API: <http://localhost:8000/docs>
- Health check: <http://localhost:8000/health>

Сначала создайте услугу и несколько будущих слотов в admin-панели, затем откройте бота и отправьте `/start`.

## Локальная разработка

```bash
python -m venv .venv
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.web.main:app --reload
```

Во втором терминале:

```bash
python -m app.bot.main
```

Проверки:

```bash
ruff check .
pytest
```

## Развёртывание на Railway

Создайте PostgreSQL и два сервиса из одного репозитория:

- web: `/app/docker-entrypoint.sh web`;
- bot: `/app/docker-entrypoint.sh bot`.

Передайте обоим сервисам переменные окружения. Строку Railway вида `postgresql://...` замените на `postgresql+asyncpg://...`.

## Безопасность

- `.env` исключён из Git и Docker-образа;
- токен Telegram и production-пароли нельзя публиковать;
- для production используйте HTTPS, уникальный пароль и длинный `SESSION_SECRET`.

## Возможное развитие

- уведомления мастеру о новой записи;
- несколько боксов и сотрудников;
- автоматическая генерация расписания;
- стоимость услуг и онлайн-оплата;
- история обслуживания автомобиля;
- webhook вместо polling.

## Лицензия

MIT. Проект можно использовать как основу для коммерческих решений.
