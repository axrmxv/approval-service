# AI Usage Log — approval-service

Журнал использования ИИ при разработке сервиса. Каждая строка соответствует одному
выполненному промпту из [`prompts-playbook.md`](prompts-playbook.md).

| Дата | Этап | Цель | Промпт (ID) | Результат | Ручные доработки |
| --- | --- | --- | --- | --- | --- |
| 2026-07-01 | 0 | Каркас проекта: зависимости, конфиг инструментов, `.gitignore`, скелет журнала | [P0](prompts-playbook.md#p0--мета-настройка-проекта-этап-0) | Созданы `pyproject.toml` (fastapi/uvicorn/sqlalchemy[asyncio]/aiosqlite/alembic/pydantic/pydantic-settings + dev-инструменты; секции black/isort/ruff/mypy/pytest/coverage), `.gitignore`, `AI-USAGE.md`. Прикладной код не создавался. | Нет |
| 2026-07-01 | 1 | Инфраструктура: `Settings`, async-сессия SQLite, `create_app()`, `/health` + `/ready` | [P1](prompts-playbook.md#p1--скелет-приложения-config-бд-сессия-фабрика-healthready-этап-1) | Созданы `config.py` (pydantic-settings, префикс `APPROVAL_`), `db/base.py`, `db/session.py` (async engine + `get_db`), `api/v1/health.py` (`/health`, `/ready` через `SELECT 1`), `main.py` (`create_app`, `app`) и пакеты `__init__.py`. Smoke-тест через ASGI: `/health`→200 `{"status":"ok"}`, `/ready`→200 `{"status":"ready"}`. | Нет |
