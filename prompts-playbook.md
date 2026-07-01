# Prompts Playbook — approval-service

Переиспользуемые промпты для поэтапной генерации сервиса согласования контента
(Python + FastAPI + SQLite). Каждый промпт самодостаточен, ограничен по объёму (только
целевые файлы этапа) и обязывает соблюдать соглашения проекта из `CLAUDE.md` и
`.claude/rules/` (слои common → python → fastapi).

## Как пользоваться

1. Выполняй промпты строго по порядку (P0 → P10): каждый следующий опирается на артефакты
   предыдущего.
2. Перед запуском промпта прочитай уже существующие файлы проекта и переиспользуй их —
   не дублируй код.
3. После выполнения промпта добавь запись в `AI-USAGE.md` (дата, цель, ссылка на ID
   промпта, результат, ручные доработки).
4. Каждый этап — отдельный коммит формата `<type>: <description>`.

## Общий контекст (подставляется в каждый промпт как «Контекст проекта»)

> **Контекст проекта.** Ты работаешь в репозитории `approval-service` — backend согласования
> контента. Стек: **Python 3.11+, FastAPI (async), SQLAlchemy 2.x (async), SQLite
> (aiosqlite), Alembic, pydantic v2 / pydantic-settings, pytest**. Обязательны соглашения из
> `CLAUDE.md` и `.claude/rules/`:
> - Асинхронный FastAPI; сборка приложения в `create_app()`; роутеры тонкие, бизнес-логика в
>   service/repository; сессии БД и auth — через зависимости (`Depends`).
> - Иммутабельность: не мутировать входные/чужие объекты, возвращать новые значения.
> - Типизация на всех сигнатурах; PEP 8; форматирование black/isort, линт ruff.
> - Раздельные схемы запроса/обновления/ответа; `response_model` на эндпоинтах данных.
> - Безопасность: нет захардкоженных секретов; валидация на границах; в ответы, логи и
>   события **не** попадают секреты, токены, email, storage keys, signed URLs, provider URLs
>   и сырые provider payloads.
> - Файлы ≤ 800 строк, функции ≤ 50 строк, вложенность ≤ 4, ранние возвраты.
> - **Не** генерируй код вне указанных ниже файлов и вне цели этапа.
>
> **Архитектура (целевая структура):** `src/approval_service/` с подпакетами `db/`,
> `models/`, `schemas/`, `auth/`, `repositories/`, `services/`, `api/v1/`, `events/`;
> `alembic/` для миграций; `tests/` для тестов.
>
> **Доменная модель.** Заявка (`ApprovalRequest`): `sourceType`
> (`publication|scenario|edit|external`), `sourceId`, `title`, `description`,
> `reviewerUserIds`, `status` (`pending|approved|rejected|cancelled`). Статусный автомат:
> `pending → {approved, rejected, cancelled}`; терминальные состояния неизменяемы (→ 409).
> Все данные строго изолированы по `workspace_id`.

---

## P0 — Мета-настройка проекта (этап 0)

- **ID:** P0
- **Этап:** 0 — скелет репозитория и инструменты
- **Цель:** создать каркас Python-проекта (зависимости, конфиг инструментов, `.gitignore`,
  скелет `AI-USAGE.md`), без прикладного кода.
- **Заметки по переиспользованию:** запускается один раз на пустом репозитории. Список
  зависимостей переиспользуется в Dockerfile (P9).

> **Промпт:**
> [Вставить «Контекст проекта».]
>
> Создай каркас Python-проекта для approval-service. Сгенерируй **только** следующие файлы:
> - `pyproject.toml`: метаданные пакета `approval-service`, `requires-python = ">=3.11"`,
>   зависимости `fastapi`, `uvicorn[standard]`, `sqlalchemy[asyncio]`, `aiosqlite`,
>   `alembic`, `pydantic`, `pydantic-settings`; dev-зависимости `pytest`, `pytest-asyncio`,
>   `httpx`, `pytest-cov`, `black`, `isort`, `ruff`, `mypy`. Настрой секции `[tool.black]`,
>   `[tool.isort]` (profile=black), `[tool.ruff]`, `[tool.mypy]`, `[tool.pytest.ini_options]`
>   (`asyncio_mode = "auto"`, `pythonpath = ["src"]`, маркеры `unit`/`integration`) и
>   `[tool.coverage]` для `src`.
> - `.gitignore`: Python (venv, `__pycache__`, `*.pyc`, `.pytest_cache`, `.mypy_ruff` кэши,
>   `.coverage`, `htmlcov`), локальные файлы SQLite (`*.db`, `*.sqlite3`), `.env`.
> - `AI-USAGE.md`: заголовок и таблица-журнал с колонками `Дата | Этап | Цель | Промпт (ID) |
>   Результат | Ручные доработки`, пока без строк.
>
> Не создавай прикладной код, модули `src/`, тесты или Docker-файлы — они в следующих этапах.

---

## P1 — Скелет приложения: config, БД-сессия, фабрика, health/ready (этап 1)

- **ID:** P1
- **Этап:** 1 — фабрика приложения и инфраструктура
- **Цель:** поднять минимальное FastAPI-приложение с настройками, async-сессией SQLite и
  эндпоинтами `/health`, `/ready`.
- **Заметки по переиспользованию:** `get_db` и `create_app` используются во всех
  последующих этапах и в тестах (переопределение зависимостей).

> **Промпт:**
> [Вставить «Контекст проекта».]
>
> Реализуй инфраструктурный слой приложения. Создай **только** эти файлы:
> - `src/approval_service/__init__.py`
> - `src/approval_service/config.py`: класс `Settings(BaseSettings)` (pydantic-settings) с
>   полями `database_url: str = "sqlite+aiosqlite:///./approval.db"`, `app_env: str =
>   "local"`; загрузка из окружения и `.env` с префиксом `APPROVAL_`. Функция
>   `get_settings()` с `lru_cache`.
> - `src/approval_service/db/__init__.py`
> - `src/approval_service/db/base.py`: `class Base(DeclarativeBase)`.
> - `src/approval_service/db/session.py`: async engine и `async_sessionmaker` из
>   `settings.database_url`; асинхронная зависимость `get_db() -> AsyncIterator[AsyncSession]`
>   (контекст-менеджер, корректное закрытие).
> - `src/approval_service/api/__init__.py`, `src/approval_service/api/v1/__init__.py`
> - `src/approval_service/api/v1/health.py`: `APIRouter` с `GET /health` (возвращает
>   `{"status": "ok"}`) и `GET /ready` (проверяет доступность БД через `SELECT 1`, при ошибке
>   → 503).
> - `src/approval_service/main.py`: `create_app() -> FastAPI`, подключающая роутер health;
>   переменная модуля `app = create_app()`.
>
> Все обращения к БД — асинхронные. Никаких моделей, схем и бизнес-логики. После генерации
> приложение должно подниматься `uvicorn approval_service.main:app` и отвечать на `/health`.

---

## P2 — ORM-модели и первая миграция Alembic (этап 2)

- **ID:** P2
- **Этап:** 2 — модель данных и миграции
- **Цель:** описать таблицы `approval_requests` и `approval_events` и начальную миграцию.
- **Заметки по переиспользованию:** `Base` из `db/base.py`; enum статусов/типов
  переиспользуются схемами (P3) и сервисом (P5).

> **Промпт:**
> [Вставить «Контекст проекта».]
>
> Реализуй модель данных. Создай/дополни **только** эти файлы:
> - `src/approval_service/models/__init__.py`: реэкспорт моделей.
> - `src/approval_service/models/enums.py`: `str`-Enum `SourceType`
>   (`publication|scenario|edit|external`), `ApprovalStatus`
>   (`pending|approved|rejected|cancelled`), `EventType`
>   (`created|approved|rejected|cancelled`).
> - `src/approval_service/models/approval_request.py`: ORM `ApprovalRequest` (таблица
>   `approval_requests`), поля из плана: `id` (str UUID, PK), `workspace_id`, `source_type`,
>   `source_id`, `title`, `description` (nullable), `status` (default `pending`),
>   `reviewer_user_ids` (JSON), `created_by`, `decision_actor` (nullable),
>   `decision_comment` (nullable), `decision_reason` (nullable), `idempotency_key`
>   (nullable), `created_at`, `updated_at`, `decided_at` (nullable). Уникальное ограничение
>   `(workspace_id, idempotency_key)`; индекс по `(workspace_id, status)`.
> - `src/approval_service/models/approval_event.py`: ORM `ApprovalEvent` (таблица
>   `approval_events`): `id`, `workspace_id`, `request_id` (FK), `event_type`,
>   `actor_user_id`, `from_status` (nullable), `to_status`, `payload` (JSON),
>   `occurred_at`, `published_at` (nullable). Индекс `(workspace_id, request_id)`.
> - `alembic.ini` + `alembic/env.py` (async, берёт `database_url` из `Settings`, target
>   metadata = `Base.metadata`) + первая ревизия в `alembic/versions/`, создающая обе
>   таблицы, ограничения и индексы.
>
> Используй SQLAlchemy 2.x (`Mapped`, `mapped_column`). Timestamps — timezone-aware UTC.
> Не пиши репозиторий, сервис и схемы. `alembic upgrade head` должен создавать схему на
> чистом SQLite-файле.

---

## P3 — Pydantic-схемы (этап 3)

- **ID:** P3
- **Этап:** 3 — схемы запроса/ответа
- **Цель:** раздельные схемы создания, решений и ответа + общий envelope и модель ошибки.
- **Заметки по переиспользованию:** enum из `models/enums.py`; response-модель — единая
  безопасная граница вывода (без PII/секретов), переиспользуется роутерами и событиями.

> **Промпт:**
> [Вставить «Контекст проекта».]
>
> Реализуй Pydantic v2 схемы. Создай **только** эти файлы:
> - `src/approval_service/schemas/__init__.py`
> - `src/approval_service/schemas/common.py`: дженерик-envelope ответа
>   `ApiResponse[T]` (`success: bool`, `data: T | None`, `error: str | None`), модель ошибки
>   и `PageMeta` (`total`, `page`, `limit`) + `PaginatedResponse[T]`.
> - `src/approval_service/schemas/approval.py`:
>   - `CreateApprovalRequest`: `source_type: SourceType`, `source_id: str`, `title: str`,
>     `description: str | None`, `reviewer_user_ids: list[str]`. Ограничения полей через
>     Pydantic (длины, непустые значения, alias camelCase как в задании:
>     `sourceType/sourceId/reviewerUserIds`).
>   - `ApproveDecision` (`comment: str | None`), `RejectDecision` (`reason: str`),
>     `CancelDecision` (`reason: str`).
>   - `ApprovalResponse`: только безопасные публичные поля заявки (id, workspace_id,
>     source_type, source_id, title, description, status, reviewer_user_ids, created_by,
>     decision_actor, decision_comment, decision_reason, timestamps). `model_config` с
>     `from_attributes=True` и camelCase-alias на выводе. **Никаких** секретов/токенов/email.
>
> Валидация только через средства Pydantic. Не пиши роутеры, сервис и ORM.

---

## P4 — Auth-заглушка: контекст и гейт действий (этап 4)

- **ID:** P4
- **Этап:** 4 — аутентификация/авторизация (заглушка)
- **Цель:** зависимость `AuthContext` (workspace + user + actions из заголовков) и фабрика
  `require_action(...)` для ограничения эндпоинтов.
- **Заметки по переиспользованию:** `require_action` навешивается на все защищённые
  эндпоинты в P6; `AuthContext.workspace_id` используется для проверки изоляции.

> **Промпт:**
> [Вставить «Контекст проекта».]
>
> Реализуй auth-заглушку. Создай **только** эти файлы:
> - `src/approval_service/auth/__init__.py`
> - `src/approval_service/auth/context.py`: неизменяемый `@dataclass(frozen=True)`
>   `AuthContext` с `workspace_id: str`, `user_id: str`, `actions: frozenset[str]`.
>   Константы действий: `READ="approval:read"`, `CREATE="approval:create"`,
>   `DECIDE="approval:decide"`, `CANCEL="approval:cancel"`.
> - `src/approval_service/auth/dependencies.py`:
>   - зависимость `get_auth_context(...)`, читающая заголовки `X-Workspace-Id`, `X-User-Id`,
>     `X-Actions` (список через запятую). Отсутствие/пустые/битый формат → `HTTPException 401`.
>   - фабрика `require_action(action: str)`, возвращающая зависимость: берёт `AuthContext`,
>     сверяет `workspace_id` из пути (`workspace_id: str` из path) с контекстом (несовпадение
>     → 403) и наличие требуемого действия в `actions` (нет → 403). Возвращает `AuthContext`.
>
> Никаких реальных JWT/секретов. Ошибки не должны раскрывать чувствительные данные. Не пиши
> роутеры и сервис — только auth-слой.

---

## P5 — Repository + Service: ядро бизнес-логики (этап 5)

- **ID:** P5
- **Этап:** 5 — доступ к данным и бизнес-правила
- **Цель:** репозиторий с изоляцией по workspace и сервис с state machine,
  идемпотентностью и записью аудита/событий (в той же транзакции).
- **Заметки по переиспользованию:** сервис вызывается роутерами (P6); запись событий —
  через `events.publisher` (P7), пока можно писать напрямую в таблицу `approval_events`.

> **Промпт:**
> [Вставить «Контекст проекта».]
>
> Реализуй ядро. Создай **только** эти файлы:
> - `src/approval_service/repositories/__init__.py`
> - `src/approval_service/repositories/approval_repository.py`: класс `ApprovalRepository`
>   поверх `AsyncSession`. Методы: `create(entity)`, `get(workspace_id, request_id)`,
>   `list(workspace_id, page, limit)` (с total), `get_by_idempotency_key(workspace_id, key)`,
>   `add_event(event)`. **Каждый** запрос фильтруется по `workspace_id` — из репозитория
>   нельзя достать данные без него.
> - `src/approval_service/services/errors.py`: доменные исключения (`NotFoundError`,
>   `ConflictError` для терминального перехода/дубля idempotency-key,
>   `ValidationError`).
> - `src/approval_service/services/approval_service.py`: класс `ApprovalService`, зависящий
>   от `ApprovalRepository`. Методы:
>   - `create_request(auth, data, idempotency_key)` — при наличии ключа и существующей заявки
>     вернуть её (идемпотентность), иначе создать `pending`, записать событие `created`.
>   - `list_requests(auth, page, limit)`, `get_request(auth, request_id)` (404 если нет в
>     этом workspace).
>   - `approve/reject/cancel(auth, request_id, decision)` — проверить, что статус `pending`
>     (иначе `ConflictError` → 409), сменить статус, проставить `decision_actor`,
>     `decided_at`, коммент/reason, записать событие соответствующего типа с `from_status`/
>     `to_status`.
>   - Каждое изменение и событие — в одной транзакции; сущности пересоздаются иммутабельно,
>     без мутации чужого состояния. Payload события строится только из безопасных публичных
>     полей (без PII/секретов).
>
> Не пиши роутеры, HTTP-слой и Alembic. Только repository + service + доменные ошибки.

---

## P6 — Роутеры API v1 (этап 6)

- **ID:** P6
- **Этап:** 6 — HTTP-эндпоинты
- **Цель:** тонкий роутер approval-requests, связывающий схемы, auth-гейт и сервис.
- **Заметки по переиспользованию:** маппинг доменных ошибок → HTTP; `response_model` из
  P3; `require_action` из P4; `get_db`/сервис через зависимости.

> **Промпт:**
> [Вставить «Контекст проекта».]
>
> Реализуй HTTP-слой. Создай/дополни **только** эти файлы:
> - `src/approval_service/api/v1/dependencies.py`: зависимость `get_approval_service`,
>   собирающая `ApprovalService(ApprovalRepository(db))` из `Depends(get_db)`.
> - `src/approval_service/api/v1/approval_requests.py`: `APIRouter` с префиксом
>   `/api/v1/workspaces/{workspace_id}/approval-requests`. Эндпоинты (все `async`, тонкие):
>   - `POST ""` — создать (гейт `require_action(CREATE)`), читает заголовок
>     `Idempotency-Key`, `response_model=ApiResponse[ApprovalResponse]`, статус 201.
>   - `GET ""` — список (гейт `READ`), query `page`/`limit`, пагинированный ответ.
>   - `GET "/{request_id}"` — одна заявка (гейт `READ`).
>   - `POST "/{request_id}/approve"` и `.../reject` (гейт `DECIDE`),
>     `.../cancel` (гейт `CANCEL`) — тела `ApproveDecision`/`RejectDecision`/`CancelDecision`.
>   - Маппинг ошибок сервиса: `NotFoundError`→404, `ConflictError`→409,
>     `ValidationError`→422. Регистрируй обработчики через `create_app()` или локально.
> - Обнови `src/approval_service/main.py`: подключи этот роутер в `create_app()`.
>
> Роутеры не содержат бизнес-логики (только вызов сервиса, маппинг ошибок и сериализацию).
> Не трогай сервис/репозиторий/схемы кроме подключения. Логи не должны содержать PII/секретов.

---

## P7 — События/outbox (этап 7)

- **ID:** P7
- **Этап:** 7 — публикация событий
- **Цель:** вынести запись доменных событий за абстракцию publisher (outbox), с точкой
  замены на брокер в будущем.
- **Заметки по переиспользованию:** `ApprovalService` (P5) начинает писать события через
  publisher вместо прямой вставки; интерфейс — Protocol.

> **Промпт:**
> [Вставить «Контекст проекта».]
>
> Внедри абстракцию публикации событий. Создай/дополни **только** эти файлы:
> - `src/approval_service/events/__init__.py`
> - `src/approval_service/events/publisher.py`: `Protocol` `EventPublisher` с
>   `async def publish(event: ApprovalEvent) -> None`; реализация `OutboxEventPublisher`,
>   которая пишет событие в таблицу `approval_events` (published_at=None) через репозиторий —
>   транзакционный outbox. Добавь докстринг-заметку: замена на брокер (Kafka/NATS/…)
>   выполняется реализацией этого Protocol, читающей неопубликованные строки.
> - Обнови `src/approval_service/services/approval_service.py`: принимай `EventPublisher`
>   как зависимость и вызывай `publish(...)` вместо прямой записи события; payload —
>   только безопасные публичные поля (без PII/секретов).
> - Обнови `src/approval_service/api/v1/dependencies.py`: собери сервис с
>   `OutboxEventPublisher`.
>
> Держись минимализма (KISS): без реального брокера и фоновых воркеров. Не меняй роутеры,
> схемы и модели, кроме указанного.

---

## P8 — Тесты (этап 8)

- **ID:** P8
- **Этап:** 8 — автоматические тесты и покрытие
- **Цель:** unit + интеграционные тесты по ключевым правилам; покрытие ≥ 80%.
- **Заметки по переиспользованию:** переопределение `get_db` на in-memory/файловый SQLite;
  очистка `app.dependency_overrides` после тестов; async httpx-клиент.

> **Промпт:**
> [Вставить «Контекст проекта».]
>
> Напиши тесты (pytest, async). Создай **только** файлы под `tests/`:
> - `tests/conftest.py`: фикстуры — временная SQLite-БД (создание таблиц из
>   `Base.metadata`), переопределение зависимости `get_db` на тестовую сессию, async
>   `httpx.AsyncClient` через ASGI-транспорт `create_app()`, хелпер для auth-заголовков
>   (`X-Workspace-Id/X-User-Id/X-Actions`). После тестов очищай `app.dependency_overrides`.
> - `tests/unit/test_state_machine.py` (`@pytest.mark.unit`): переходы статусов и запрет
>   final→final (`ConflictError`).
> - `tests/unit/test_redaction.py`: событие/ответ не содержат PII/секретов.
> - `tests/integration/test_approval_flow.py` (`@pytest.mark.integration`): create → list →
>   get → approve/reject/cancel; успешные коды и тела.
> - `tests/integration/test_isolation.py`: заявка одного workspace недоступна из другого
>   (404/403); список не показывает чужие.
> - `tests/integration/test_idempotency.py`: повтор с тем же `Idempotency-Key` возвращает тот
>   же id, дубля нет.
> - `tests/integration/test_auth.py`: отсутствие заголовков → 401; недостающий scope → 403;
>   несовпадение workspace → 403.
>
> Следуй AAA (Arrange-Act-Assert) и описательным именам. Не меняй прикладной код — только
> добавляй тесты. Цель: `pytest --cov=src --cov-report=term-missing` зелёный, покрытие ≥ 80%.

---

## P9 — Docker и docker-compose (этап 9)

- **ID:** P9
- **Этап:** 9 — контейнеризация
- **Цель:** Dockerfile для сервиса и docker-compose с запуском на SQLite-томе (без отдельной
  БД).
- **Заметки по переиспользованию:** зависимости из `pyproject.toml` (P0); запуск миграций
  `alembic upgrade head` при старте.

> **Промпт:**
> [Вставить «Контекст проекта».]
>
> Добавь контейнеризацию. Создай **только** эти файлы:
> - `Dockerfile`: multi-stage, база `python:3.11-slim`, установка проекта из
>   `pyproject.toml`, непривилегированный пользователь, `EXPOSE 8000`, entrypoint,
>   выполняющий `alembic upgrade head` и затем `uvicorn approval_service.main:app
>   --host 0.0.0.0 --port 8000`.
> - `.dockerignore`: `.git`, `__pycache__`, `tests`, `*.db`, `.venv`, кэши.
> - `docker-compose.yml`: один сервис `app` (build из Dockerfile), проброс порта `8000`,
>   том для файла SQLite, переменные окружения `APPROVAL_DATABASE_URL`/`APPROVAL_APP_ENV`,
>   healthcheck на `GET /health`.
>
> Отдельный сервис БД не добавляй (используется SQLite). Секреты не хардкодь. Не меняй код
> приложения.

---

## P10 — Документация: README и DESIGN (этап 10)

- **ID:** P10
- **Этап:** 10 — документация
- **Цель:** README (запуск, тесты, формат auth, примеры запросов) и короткий DESIGN.
- **Заметки по переиспользованию:** отражает реальные эндпоинты (P6), формат auth (P4),
  модель данных (P2), обработку повторов (P5) и события (P7).

> **Промпт:**
> [Вставить «Контекст проекта».]
>
> Напиши документацию по фактической реализации. Создай **только** эти файлы:
> - `README.md`: назначение сервиса; требования; локальный запуск (venv, установка,
>   `alembic upgrade head`, `uvicorn`); запуск через docker-compose; запуск тестов и
>   покрытия; **формат auth-заглушки** (заголовки `X-Workspace-Id`, `X-User-Id`, `X-Actions`
>   и действия `approval:read|create|decide|cancel`); таблица эндпоинтов; примеры `curl`
>   для create/list/get/approve/reject/cancel, включая заголовок `Idempotency-Key`.
> - `DESIGN.md` (кратко): модель данных (таблицы и связи), границы сервиса (что снаружи как
>   ID), обработка повторов (idempotency-key + уникальное ограничение), события/интеграции
>   (outbox `approval_events`, точка замены на брокер), известные компромиссы (SQLite,
>   in-process publisher, отсутствие фонового релея).
>
> Пиши по реальному коду (сверься с эндпоинтами и заголовками). Не меняй исходный код.

---

## Соответствие ограничениям задания

- **Изоляция workspace** — P4 (сверка path/context), P5 (фильтр по `workspace_id`), тесты P8.
- **Идемпотентность** — P2 (уникальное ограничение), P5 (логика), тесты P8.
- **Нет final→final** — P5 (state machine → 409), тесты P8.
- **Аудит** — P2/P5/P7 (`approval_events` с актором и переходом статуса).
- **Готовность к событиям** — P7 (outbox + Protocol publisher).
- **Без секретов/PII** — P3 (безопасная response-модель), P5/P7 (безопасный payload),
  тесты P8.
