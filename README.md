# MiniWiki

[![Проверки](https://github.com/nameofmypony/MiniWiki/actions/workflows/check.yml/badge.svg)](https://github.com/nameofmypony/MiniWiki/actions/workflows/check.yml)

Учебная база знаний на Python 3.12 и FastAPI. [Стек, схема обвязки и план](docs/design.md).

## Запуск

Нужны Docker с Compose v2 и переменные окружения. Для первой настройки скопируйте
`.env.example` в `.env` и задайте собственный `ADMIN_PASSWORD` (12–128 символов).
Логин `ADMIN_USERNAME` по умолчанию – `admin`. Секреты в репозиторий не добавляйте.
Из каталога с `compose.yaml` выполните одну команду:

```sh
docker compose up --build
```

Адрес: <http://localhost:8000>. Проверка: [GET /health](http://localhost:8000/health)
возвращает `{"status":"ok"}`. [Swagger UI](http://localhost:8000/docs) и
[схема OpenAPI](http://localhost:8000/openapi.json). Порт задаётся через `WIKI_PORT`.
`docker compose down` останавливает сервис с сохранением тома `wiki-data`.

## Разработка

Откройте корень проекта в GigaIDE. Для локальной работы создайте виртуальное
окружение Python 3.12, активируйте его и установите зависимости:

```sh
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest
ruff check .
ruff format --check .
```

## Обвязка GigaCode

В начале новой сессии прочитайте [PROGRESS.md](docs/ai/PROGRESS.md) и
[PROJECT.md](docs/ai/PROJECT.md). В настройках плагина GigaCode проверьте
Project Rules и Project Skills. Файлы хранятся в `.gigacode/rules/` и
`.gigacode/skills/`. Перед изменениями согласуйте план.

Пример запроса: «Примени навык add-wiki-endpoint, проверь GET /health по
OpenAPI и запусти сценарий из SKILL.md». Те же сценарии можно воспроизвести
в терминале из корня проекта:

```sh
python tools/skill.py add-wiki-endpoint GET /health
python tools/skill.py security-review
python tools/skill.py session-handoff
```

Первая команда проверяет контракт, вторая – SQL и тесты безопасности, третья
выводит состояние проекта. Параметры записи прогресса описаны в
[session-handoff](.gigacode/skills/session-handoff/SKILL.md).
