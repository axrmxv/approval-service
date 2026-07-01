# approval-service

Backend-сервис **согласования контента**: принимает заявки на согласование материалов
перед публикацией и фиксирует итоговое решение. Внешние сущности (публикации, сценарии,
готовые материалы, пользователи, рабочие пространства) передаются как непрозрачные
идентификаторы — соседние сервисы вне области задачи.

Построен на **FastAPI (async)**, **SQLAlchemy 2.x (async)**, **SQLite (aiosqlite)**,
**Alembic** и **pydantic v2**.

## Возможности

- Создание, список и получение заявок с изоляцией по workspace.
- Согласование / отклонение / отмена заявки через явный статусный автомат.
- Строгая **изоляция workspace** — данные одного workspace недоступны из другого.
- **Идемпотентное создание** через заголовок `Idempotency-Key` (без дублей при повторе).
- **Терминальные состояния окончательны** — согласованную заявку нельзя перевести
  повторно (`409`).
- **Аудит + интеграционный outbox**: каждое изменение добавляет событие в `approval_events`.
- **Никаких чувствительных данных** в ответах, логах и событиях.

## Требования

- Python 3.11+
- (опционально) Docker + Docker Compose

## Локальный запуск

```bash
# 1. Создать и активировать виртуальное окружение
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Установить проект с dev-зависимостями
pip install -e ".[dev]"

# 3. Применить миграции БД (по умолчанию создаётся ./approval.db)
alembic upgrade head

# 4. Запустить сервис
uvicorn approval_service.main:app --reload
```

API доступен на `http://localhost:8000` (интерактивная документация — `/docs`).

### Конфигурация

Настройки читаются из окружения (префикс `APPROVAL_`) или файла `.env`:

| Переменная | По умолчанию | Описание |
| --- | --- | --- |
| `APPROVAL_DATABASE_URL` | `sqlite+aiosqlite:///./approval.db` | Async URL SQLAlchemy |
| `APPROVAL_APP_ENV` | `local` | Метка окружения |

## Запуск через Docker Compose

```bash
docker compose up --build
```

Контейнер применяет миграции при старте и слушает на `http://localhost:8000`.
Файл SQLite хранится на томе `approval-data` (`/data/approval.db`). Healthcheck
опрашивает `GET /health`.

## Демоданные

Чтобы после первого запуска сразу увидеть работу основных сценариев, есть seed-скрипт.
Он наполняет БД реалистичными связанными данными **через сервисный слой**, поэтому вместе
с заявками создаются и соответствующие аудит/outbox-события — как при обычной работе.

```bash
# Предварительно применить миграции: alembic upgrade head
python -m approval_service.seed            # загрузить демоданные (идемпотентно)
python -m approval_service.seed --reset    # очистить демоданные и загрузить заново
```

Повторный запуск не создаёт дублей — у каждой заявки стабильный `Idempotency-Key`, а
решения применяются только к ещё не решённым заявкам.

**Что будет создано** — 7 заявок в 2 workspace, покрывающих все статусы и типы источника,
плюс события в `approval_events`:

| Workspace | Заявка | sourceType | Статус |
| --- | --- | --- | --- |
| `ws_marketing` | Instagram reel - summer launch | `publication` | `pending` |
| `ws_marketing` | Q3 email drip scenario | `scenario` | `approved` |
| `ws_marketing` | Blog post edit - tone pass | `edit` | `rejected` |
| `ws_marketing` | Partner banner - external campaign | `external` | `cancelled` |
| `ws_content` | YouTube short - tutorial series | `publication` | `pending` |
| `ws_content` | Landing hero image | `publication` | `approved` |
| `ws_content` | Onboarding flow scenario | `scenario` | `pending` |

**Демо-пользователи.** Отдельной таблицы пользователей нет — это внешние идентификаторы,
передаваемые в заголовке `X-User-Id` вместе со scopes в `X-Actions`. **Паролей нет**:
аутентификация локально — заглушка на заголовках (см. раздел ниже).

| Пользователь (`X-User-Id`) | Роль | Scopes (`X-Actions`) |
| --- | --- | --- |
| `usr_creator` | Автор заявок | `approval:read,approval:create` |
| `usr_reviewer` | Ревьюер | `approval:read,approval:decide` |
| `usr_manager` | Менеджер (полный доступ) | `approval:read,approval:create,approval:decide,approval:cancel` |
| `usr_viewer` | Наблюдатель (только чтение) | `approval:read` |

Пример — посмотреть заявки маркетинга как ревьюер:

```bash
curl "http://localhost:8000/api/v1/workspaces/ws_marketing/approval-requests" \
  -H "X-Workspace-Id: ws_marketing" -H "X-User-Id: usr_reviewer" -H "X-Actions: approval:read"
```

**Очистка демоданных:**

```bash
python -m approval_service.seed --reset    # удаляет данные демо-workspace и грузит заново
```

Для полной очистки локальной БД удалите файл SQLite (`rm approval.db`) или пересоздайте
схему: `alembic downgrade base && alembic upgrade head`.

## Тесты

```bash
pytest --cov=src --cov-report=term-missing
```

## Аутентификация (локальная заглушка)

Реальной аутентификации **нет** — для локального запуска клиент идентифицирует себя
через заголовки. Каждый запрос должен нести workspace, действующего пользователя и
набор разрешённых действий:

| Заголовок | Значение |
| --- | --- |
| `X-Workspace-Id` | Workspace, в котором выполняется запрос |
| `X-User-Id` | Идентификатор пользователя (пишется как актор в аудит) |
| `X-Actions` | Разрешённые scopes через запятую |

**Действия (scopes)** и где они требуются:

| Scope | Требуется для |
| --- | --- |
| `approval:read` | список / получение заявок |
| `approval:create` | создание заявки |
| `approval:decide` | согласование / отклонение |
| `approval:cancel` | отмена |

Правила:

- Отсутствующие/пустые заголовки → **401**.
- `workspace_id` из пути должен совпадать с `X-Workspace-Id`, иначе → **403**.
- Отсутствие требуемого scope → **403**.

Сообщения об ошибках намеренно общие и никогда не отражают значения заголовков.

## API

Все ответы используют JSON-envelope: `{ "success", "data", "error" }` (эндпоинты списка
также включают `meta: { total, page, limit }`). Имена полей — в camelCase.

| Метод | Путь | Scope | Примечания |
| --- | --- | --- | --- |
| `GET` | `/health` | — | Liveness |
| `GET` | `/ready` | — | Readiness (проверка БД) |
| `POST` | `/api/v1/workspaces/{workspace_id}/approval-requests` | `approval:create` | Создание (201); читает `Idempotency-Key` |
| `GET` | `/api/v1/workspaces/{workspace_id}/approval-requests` | `approval:read` | Список; query-параметры `page`, `limit` |
| `GET` | `/api/v1/workspaces/{workspace_id}/approval-requests/{request_id}` | `approval:read` | Получение одной |
| `POST` | `.../{request_id}/approve` | `approval:decide` | Тело `{ "comment": "..." }` |
| `POST` | `.../{request_id}/reject` | `approval:decide` | Тело `{ "reason": "..." }` |
| `POST` | `.../{request_id}/cancel` | `approval:cancel` | Тело `{ "reason": "..." }` |

### Примеры

Пусть `WS=ws_1` и полный набор scopes:

```bash
AUTH=(-H "X-Workspace-Id: ws_1" -H "X-User-Id: usr_1" \
      -H "X-Actions: approval:read,approval:create,approval:decide,approval:cancel")
BASE=http://localhost:8000/api/v1/workspaces/ws_1/approval-requests
```

**Создание** (идемпотентно по `Idempotency-Key`):

```bash
curl -X POST "$BASE" "${AUTH[@]}" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: create-001" \
  -d '{
        "sourceType": "publication",
        "sourceId": "pub_123",
        "title": "Instagram reel draft",
        "description": "Needs final approval",
        "reviewerUserIds": ["usr_1", "usr_2"]
      }'
```

**Список** (с пагинацией):

```bash
curl "$BASE?page=1&limit=20" "${AUTH[@]}"
```

**Получение одной:**

```bash
curl "$BASE/<request_id>" "${AUTH[@]}"
```

**Согласование / Отклонение / Отмена:**

```bash
curl -X POST "$BASE/<request_id>/approve" "${AUTH[@]}" \
  -H "Content-Type: application/json" -d '{ "comment": "Approved" }'

curl -X POST "$BASE/<request_id>/reject" "${AUTH[@]}" \
  -H "Content-Type: application/json" -d '{ "reason": "Brand tone is wrong" }'

curl -X POST "$BASE/<request_id>/cancel" "${AUTH[@]}" \
  -H "Content-Type: application/json" -d '{ "reason": "Draft was removed" }'
```

Решение по уже решённой заявке возвращает **409**.

## Структура проекта

```
src/approval_service/
  main.py            # create_app(): роутеры + обработчики ошибок
  config.py          # Settings (префикс окружения APPROVAL_)
  db/                # async engine, сессия, declarative base
  models/            # ApprovalRequest, ApprovalEvent, enum
  schemas/           # схемы запроса/ответа (camelCase)
  auth/              # AuthContext + гейт require_action
  repositories/      # доступ к данным с изоляцией по workspace
  services/          # бизнес-логика, статусный автомат, доменные ошибки
  events/            # Protocol EventPublisher + OutboxEventPublisher
  api/v1/            # тонкие роутеры + health
  utils.py           # общие хелперы (id / UTC-время)
alembic/             # миграции
tests/               # unit + integration
```

Модель данных, границы сервиса, обработка повторов, события/интеграции и известные
компромиссы описаны в [DESIGN.md](DESIGN.md).
