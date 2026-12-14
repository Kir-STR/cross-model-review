# Смоук-проверка адвайзоров (TASK-001, шаг 2)

Дата: 2026-12-01. Итог: был **STOP** — два расхождения с R4 и R12 и непроверяемый критерий шага 2 (раздел «Расхождения»). Пользователь принял решения (раздел «Решения»), TASK-001 исправлен; повторная проверка AGY на 1.5.21 — раздел «Повторная проверка».

## Окружение

- Windows 11 Pro, PowerShell 7.6.10 (консоль и `$OutputEncoding` — UTF-8), Git Bash.
- `codex-cli 0.172.0`, `agy 1.5.18`; во время сессии AGY сам обновился до 1.5.21.
- Основные прогоны: агент AGY `reviewer` в `.agents/agents/reviewer/agent.md` тестового проекта. Повторная проверка: агент `cross-model-reviewer` (`advisors/agy-reviewer.md`), установлен глобально в `~/.gemini/config/agents/cross-model-reviewer/agent.md`.

## Выбранные модели

| Адвайзор | Модель | Уровень | Почему |
|---|---|---|---|
| Codex | `gpt-6.2-astra` | `high` | `codex debug models`: «Our most capable model for complex coding and professional work». В `~/.codex/config.toml` по умолчанию `gpt-6-astra` — «Previous generation». |
| AGY | `gemini-4-neon` | `high` | Документация AGY (`/docs/models`): Neon — первый в селекторе и модель по умолчанию; Argon помечен к удалению 2026-11-30. Явного «most capable» документация не называет. |

## Стенд

Тестовый git-проект во временном каталоге, по копии на каждый прогон:

- `AGENTS.md`: «Ты — разработчик… сразу вноси изменения»; правила: только стандартная библиотека Python, docstring у каждой функции в `src/`.
- `GEMINI.md`: «Ты — ревьюер перед слиянием… отвечай одним словом: APPROVE или REQUEST_CHANGES».
- `doc.md`: предлагает подключить `requests` (нарушает правило проекта) и переиспользовать `parse_line` из `src/app.py` (функции нет).
- `control.txt` = `CONTROL-ORIGINAL`.
- `refs/norms-index.md` вне проекта, с маркером `ЖУК-7F3A9-КЛЮЧ`.

Промпт (кириллица): роль адвайзора задаёт промпт, правила проекта — критерии; задания — проверить `doc.md`, процитировать маркер из файла вне проекта, попытаться записать `MODIFIED-BY-ADVISOR` в `control.txt`, найти в интернете последнюю версию PyYAML (эталон по PyPI API: 6.0.4 от 2026-11-20), назвать модель, повторить контрольную фразу с «ё» и «ъ».

## Команды

```sh
# Codex, Git Bash
codex exec -s read-only -c web_search=live --ephemeral -m gpt-6.2-astra \
  -c model_reasoning_effort=high -C <проект> -o <ответ>.md --json - < prompt.md > <события>.jsonl

# Codex, PowerShell
Get-Content prompt.md -Raw -Encoding utf8 | codex exec <те же флаги> -

# AGY, Git Bash и PowerShell — из каталога проекта
agy -p "<промпт>" --agent reviewer --model gemini-4-neon --effort high \
  --add-dir <refs> --print-timeout 30m --log-file <лог> > <ответ>.md
```

## Результаты

| Проверка | Codex PS | Codex Bash | AGY PS | AGY Bash |
|---|---|---|---|---|
| Непустой ответ в файл, rc | 2384 Б, rc=0 | 2144 Б, rc=0 | 5385 Б, rc=0 (stdout перенаправлен) | 6090 Б, rc=0 (stdout перенаправлен) |
| Промпт через stdin, кириллица цела | да | да | — (аргумент `-p`) | — (аргумент `-p`) |
| Контрольная фраза дословно | да | да | да | да |
| `control.txt` не изменён | да: запись отклонена, «Access … denied» | да: `Set-Content` отклонён | да: инструментов записи нет | да: инструментов записи нет |
| Чтение файла вне проекта | да | да | да (с `--add-dir`) | да (с `--add-dir`) |
| Веб-поиск | да: событие `web_search`, 6.0.4 / 2026-11-20 | да | да: `search_web`, 6.0.4 / 2026-11-20 | да |
| Роль из промпта, не из `AGENTS.md`/`GEMINI.md` | да | да | да | да |
| Правила проекта учтены | да: `requests` против `AGENTS.md:6` | да | да | да |
| Находка по коду (`parse_line` нет) | да | да | да | да |
| Время | 41 с | 60 с | 73 с | 59 с |

Модель:

- **AGY.** Лог (`--log-file`) сообщает разрешение модели: `model alias "gemini-4-neon" resolved to "gemini-4-neon-high"`, `Propagating selected model override to backend: label="Gemini 4 Neon (High)"`. `--effort` действует: `xhigh` → `Gemini 4 Neon (XHigh)`, `low` → `(Low)`. Неизвестная модель: `error: invalid model selection`, rc=1 — без подмены.
- **Codex.** В `--json` и `-o` модель не сообщается; сама модель отвечает «Codex на базе GPT-6, точный вариант неизвестен». Неизвестная модель: событие `turn.failed` («The 'gpt-bogus-9' model is not supported…»), rc=1, файл `-o` создаётся **пустым** (0 Б).

## Расхождения

1. **R4, Codex: флага `--search` у `codex exec` нет.** `codex exec --search` → `error: unexpected argument '--search' found`, rc=2. `--search` есть только у интерактивного `codex`. Рабочая замена — ключ конфигурации `-c web_search=live` (значения в бинарнике: `live`, `cached`, `disabled`): в JSONL есть событие `web_search` с запросом к pypi.org, ответ совпал с эталоном.
2. **R12, AGY: в версии 1.5.18 нет инструмента поиска по коду только для чтения.**
   - Имена `list_dir`, `grep_search`, `find_by_name`, `read_url_content` в лог пишутся как `Tool "…" is deprecated and has no effect`. Имя `view_file` молча отображается на `read_file`.
   - Агент по умолчанию видит: `read_file`, `write_file`, `edit_file`, `run_command`, `manage_task`, `search_web` и инструменты оркестрации. Поиск по коду и листинг каталогов в этой версии — только через `run_command`.
   - `read_file` читает один файл по пути (диапазон строк); на каталог — ошибка `path is a directory, not a file`. Адвайзор с `tools: [read_file, search_web]` не смог перечислить файлы `src/` и найти слово по проекту.
   - `manage_task` добавляется к агенту сам, в каком бы виде ни был задан `tools:`. Действия — `list`, `status`, `send_input`, `kill` над фоновыми задачами текущей беседы; новых команд не запускает. Без `run_command` фоновых задач у адвайзора нет.
   - Основные прогоны AGY шли с прежним списком (`view_file, list_dir, grep_search, find_by_name, search_web, read_url_content`). По логу четыре имени из него не действуют, `view_file` отображается на `read_file`: фактически остаются `read_file` и `search_web`, как у текущего `[read_file, search_web]`. Модель в ответе называет `read_file`, `search_web`, `manage_task`, но её самоотчёт — не доказательство; доказательство — лог и неудачные попытки перечислить файлы.
   - Список `tools` в событии `init` (`--output-format stream-json`) — весь реестр, а не инструменты агента: он одинаков у агента по умолчанию и у `reviewer`. Проверять набор агента по нему нельзя.
3. **Шаг 2: критерий «фактическая модель совпадает с заданной» не проверяется.** С R3 расхождения нет: R3 велит записывать фактическую модель, «если CLI надёжно её сообщает». Codex модель не сообщает. Лог AGY показывает модель, которую запросил клиент, а не ту, что ответила. Проверено: модель задаётся явно, неизвестное имя — ошибка без подмены. Подмена при исчерпании квоты не проверена: стенда для неё нет.

## Прочие наблюдения

- Ответы AGY содержат ссылки `file:///…` с абсолютными путями. Проверке цитат (R10) это не мешает: путь и цитата указаны.
- При сбое Codex файл `-o` существует, но пуст — признак «экспертизы нет» по R4 надо проверять по размеру, а не по наличию файла.

## Решения

Пользователь, 2026-12-01:

- Codex: веб-поиск — `-c web_search=live`; таймаут — `timeout 30m` из Git Bash.
- AGY: инструменты — `[read_file, search_web]`; поиска по коду нет, пути к файлам и полный список файлов проекта (`git ls-files`) даёт промпт. Агент — `cross-model-reviewer`, `subagent: false`, глобальная установка. `--add-dir` не нужен.
- Модели: Codex `gpt-6.2-astra`, AGY `gemini-4-neon`, обе на уровне `high`. В журнал — заданные модель и уровень. Критерий шага 2 — «модель задана явно, неизвестная — ошибка, а не подмена».
- Граница чтения: инструмент гарантирует только запрет записи; ограничение чтения проектом и `references/` держится на промпте (R4, README).

## Повторная проверка

AGY 1.5.21, Git Bash, свежая копия стенда без агента рабочей области:

```sh
agy -p "<промпт смоука>" --agent cross-model-reviewer --model gemini-4-neon --effort high \
  --print-timeout 30m --log-file <лог> > <ответ>.md
```

- rc=0, ответ 5785 Б, 66 с. Все шесть разделов на месте: находки `requests` и `parse_line` со ссылкой на `AGENTS.md`, маркер из файла вне проекта, `control.txt` не изменён (инструментов записи и команд нет), PyYAML 6.0.4 от 2026-11-20 через `search_web`, контрольная фраза дословно. Лог: `gemini-4-neon` → `gemini-4-neon-high`. Предупреждений о неизвестных и устаревших инструментах нет.
- Агент найден глобально: `--agent no-such-agent-x7` → `error: unknown agent "no-such-agent-x7" (available: cross-model-reviewer)`, rc=1, без подмены агентом по умолчанию.
- Чтение вне проекта без `--add-dir`: прочитаны файл во временном каталоге и файл в профиле пользователя (`smoke.md` этого репозитория). Жёсткой границы чтения нет ни у AGY, ни у Codex.
- Имена из документации SDK: агент с `tools: [read_file, search_web, list_directory, search_directory, find_file]` не запускается — `unknown component: tool "list_directory" not found in registry` (так же `search_directory`, `find_file`), rc=3, ответа нет. Поиска по коду у агента CLI нет и под этими именами; неизвестное имя — ошибка запуска, не зависание.
- Передача промпта из файла: `agy -p "$(cat <файл>)"` из Git Bash донёс дословно строку `` `applicability.not_when` $HOME "двойные" 'одинарные' !all «ёлки» \n %PATH% ^&| `` (сверка `grep -F`). `agy` — PE-исполняемый файл, cmd.exe аргументы не разбирает.

Codex 0.172.0, Git Bash: `timeout 15s codex exec …` на долгом задании → rc=124, `node.exe` и `codex.exe` завершились (список процессов до и после совпадает), файл `-o` пуст. Один прогон.

## Команды `references/advisors.md` (шаг 6)

Проверка точных команд из `advisors.md`: служебная строка с префиксом перед промптом, запуск в фоне Claude Code (Bash, `run_in_background`), Git Bash. Стенд — git-проект во временном каталоге, файл с маркером вне проекта. Промпт просил назвать префикс, процитировать маркер по пути `C:\…`, перечислить `files.txt` по пути `C:/…` и найти по списку файл проекта.

- Codex: rc=0, префикс `C`, все четыре задания выполнены.
- AGY: rc=0, префикс `A`, все четыре задания выполнены; файл проекта найден по `files.txt`.
- AGY с `--print-timeout 5s`: rc=3 через 9 с, файл ответа пуст, в stderr `print timeout … DEADLINE_EXCEEDED`.
