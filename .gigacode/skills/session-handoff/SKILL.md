---
name: session-handoff
description: Восстанавливает состояние MiniWiki из файлов docs/ai в начале сессии и обновляет PROGRESS.md после спринта. Применяй при передаче задачи или завершении работы.
---
# Передача работы

1. В новой сессии прочитай `docs/ai/PROGRESS.md`, затем `docs/ai/PROJECT.md`.
   Запусти `python tools/skill.py session-handoff` для сверки состояния.
2. Проверь `git status`, тесты и линтер. При изменении архитектуры обнови
   PROJECT.md, при принятии решения – DECISIONS.md, при ошибке – GOTCHAS.md.
3. Заверши спринт по [шаблону](assets/progress-template.md). Вызови из корня
   `python tools/skill.py session-handoff --done "Итог" --next "Шаг" --checks "Проверки"`.
   Указывай только фактические результаты; блокеры перечисли в `--current`.
4. Проверь diff. При вызове без параметров `scripts/run.py` только читает
   данные, поэтому такой вызов подходит для демонстрации и начала сессии.
