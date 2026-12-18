# MiniWiki

[![Проверки](https://github.com/nameofmypony/MiniWiki/actions/workflows/check.yml/badge.svg)](https://github.com/nameofmypony/MiniWiki/actions/workflows/check.yml)

Учебная база знаний на Python 3.12 и FastAPI. [Стек, схема обвязки и спринты](docs/design.md).
Проверки приёмки описаны в [плане GigaCode](.gigacode/plans/api-acceptance.plan.md).
Тест `test_api_plan` сверяет маршруты из плана со схемой OpenAPI.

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
Администратор создаётся только при отсутствии роли `admin`. Повторный запуск
с другими значениями окружения не меняет существующую учётную запись.
Для локального запуска без Docker задайте переменные в терминале и выполните
`python -m uvicorn app.main:app` после установки зависимостей.

## Работа в браузере

Войдите с данными из окружения. Создайте страницу и укажите путь `/docs/nlp`.
Записывайте теги через запятую. В дереве можно раскрывать промежуточные каталоги,
по ссылке `/#/docs/nlp` – открыть страницу. В разделе «Все страницы» доступны
поиск и фильтрация. Администратор создаёт учётные записи в меню «Новый пользователь».

| Роль | Чтение и поиск | Редактирование, удаление, предпросмотр | Создание пользователей и экспорт |
|---|---|---|---|
| `reader` | Только точный тег `public` | Нет | Нет |
| `editor` | Все страницы | Да | Нет |
| `admin` | Все страницы | Да | Да |

## REST API

Тела запросов – JSON. Для страниц укажите `path`, `title` и `markdown`.
Пример: `{"path":"/docs/nlp","title":"Язык","markdown":"## Токены","tags":["public","nlp"]}`.
Путь приводится к нижнему регистру. Допустимы русские и латинские буквы,
цифры, `_` и `-`. Каждый сегмент – до 60 символов, весь путь – до 200.
Удаление и перенос страницы не затрагивают её потомков.

| Метод | Путь | Результат |
|---|---|---|
| POST | `/api/login` | JSON с `username` и `password` → cookie `session` |
| GET | `/api/me` | Текущие `username` и `role` |
| POST | `/api/logout` | Отзыв сеанса, 204 |
| POST | `/api/users` | Только admin: `username`, `password`, `role` (`editor` либо `reader`), 201 |
| GET | `/api/pages?q=токен&tag=nlp` | Список, поиск по заголовку и разметке, точный тег. Оба фильтра необязательны |
| GET | `/api/pages/{page_id}` | Исходный Markdown и очищенный HTML |
| POST | `/api/pages` | Создание, 201 |
| PUT | `/api/pages/{page_id}` | Замена страницы, 200 |
| DELETE | `/api/pages/{page_id}` | Удаление, 204 |
| POST | `/api/preview` | Предпросмотр `{"markdown":"**текст**"}` |
| GET | `/api/export` | Только admin: `miniwiki.zip` со всеми исходными `.md` в UTF-8 |

Администратор скачивает архив кнопкой «Скачать все страницы». Пример:
`/docs` → `docs.md`, `/docs/nlp` → `docs/nlp.md`. Выгружается тело Markdown
без служебных полей, паролей и токенов. Это экспорт контента, а не резервная
копия БД. Архив собирается в памяти и рассчитан на небольшие базы.

В Swagger UI сначала выполните `POST /api/login`. Срок действия cookie –
8 часов, флаги `HttpOnly`, `SameSite=Strict`. Сервис привязан к localhost;
при публикации за HTTPS-прокси задайте `COOKIE_SECURE=1`.
Ошибки: 401 – нужен вход, 403 – действие запрещено, 404 – нет доступной страницы,
409 – занятый путь или логин, 422 – неверный ввод.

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
