# AI Usage Log — approval-service

Журнал использования ИИ при разработке сервиса. Каждая строка соответствует одному
выполненному промпту из [`prompts-playbook.md`](prompts-playbook.md).

| Дата | Этап | Цель | Промпт (ID) | Результат | Ручные доработки |
| --- | --- | --- | --- | --- | --- |
| 2026-07-01 | 0 | Каркас проекта: зависимости, конфиг инструментов, `.gitignore`, скелет журнала | [P0](prompts-playbook.md#p0--мета-настройка-проекта-этап-0) | Созданы `pyproject.toml` (fastapi/uvicorn/sqlalchemy[asyncio]/aiosqlite/alembic/pydantic/pydantic-settings + dev-инструменты; секции black/isort/ruff/mypy/pytest/coverage), `.gitignore`, `AI-USAGE.md`. Прикладной код не создавался. | Нет |
