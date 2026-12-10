# Тетрис и TaskFlow API

Учебный проект по курсу **«Интернет технологии»**.

- Студент: **Хусаинов Адель Равилевич**
- Группа: **П-321**
- Репозиторий на GitHub: https://github.com/A11Dente/internet-tehnologii

Главное задание — **Тетрис**. Правила игры отделены от экрана, журнал настраивается переменными окружения, тесты гоняются без дисплея. Ниже, вторым блоком, лежит дополнительный REST API **TaskFlow** (проекты, задачи, участники, метки, комментарии). Для зачёта по игре API не обязателен: Тетрис запускается одной командой и не требует ни базы, ни `pip`.

Git на компьютере не нужен. В конце файла — пошаговая заливка всего проекта на GitHub **только через сайт**.

## Содержание

1. [Тетрис](#1-тетрис)
2. [Журнал](#2-журнал)
3. [TaskFlow API](#3-taskflow-api)
4. [Проверки на своём компьютере](#4-проверки-на-своём-компьютере)
5. [Как устроен CI](#5-как-устроен-ci)
6. [Как выложить проект на GitHub через сайт](#6-как-выложить-проект-на-github-через-сайт)
7. [Структура каталогов](#7-структура-каталогов)

## 1. Тетрис

### Что делает программа

- Поле 10 колонок на 20 рядов (в тестах размер можно сузить, но не меньше 4×8).
- Семь фигур: I, O, T, J, L, S, Z. Позы получаются поворотом базовой фигуры, а не ручной таблицей «на глаз».
- Поворот по часовой и против часовой. Если фигура упирается в стену или в стопку, игра пробует сдвинуть её (wall kick). У палки набор сдвигов шире: у правого края нужен шаг на три колонки.
- Мягкое падение, жёсткий сброс, гравитация.
- Снятие заполненных рядов, очки и уровни. Уровень растёт каждые 10 линий, гравитация в терминале становится быстрее.
- Конец партии, когда новой фигуре некуда встать.
- Очередь фигур — «мешок» из семи штук, поэтому подряд не выпадает десять палок. `--seed` делает очередь повторяемой.

Очки:

| Событие | Начисление |
| --- | --- |
| 1 линия | 100 × уровень |
| 2 линии | 250 × уровень |
| 3 линии | 450 × уровень |
| 4 линии | 800 × уровень |
| Мягкое падение | 1 очко за ряд |
| Жёсткий сброс | 2 очка за каждый пройденный ряд |

Четыре линии сразу ценятся выше, чем четыре одиночных.

### Как устроен код

| Файл | Зачем |
| --- | --- |
| `tetris/tetromino.py` | Фигуры, поворот, таблица выталкиваний из стены |
| `tetris/board.py` | Сетка, проверка места, снятие рядов |
| `tetris/session.py` | Партия: очки, уровень, очередь, конец игры |
| `tetris/view.py` | Текстовый кадр без curses. Его проверяют тесты |
| `tetris/tui.py` | Терминал: клавиши и отрисовка |
| `tetris/logging_setup.py` | Журнал из переменных окружения |
| `tetris/__main__.py` | Команда `python -m tetris` |

Логика не импортирует curses. Экран только вызывает методы партии и рисует снимок.

### Запуск

Нужен Python 3.12. Сторонние пакеты для самой игры не ставятся.

Откройте терминал в корне проекта (там, где лежат папки `tetris` и `app`) и выполните:

```text
python -m tetris
```

Полезные варианты:

```text
python -m tetris --seed 7
python -m tetris --preview
python -m tetris --preview --seed 1
```

`--preview` печатает один кадр и сразу выходит. Дисплей и curses не нужны — так удобно проверить, что Python видит пакет.

Управление в живой игре:

| Клавиша | Действие |
| --- | --- |
| Стрелка влево / вправо | Сдвиг на одну колонку |
| Стрелка вверх или X | Поворот по часовой |
| Z | Поворот против часовой |
| Стрелка вниз | Мягкое падение на один ряд |
| Пробел | Жёсткий сброс |
| P | Пауза |
| Q | Выход |

На Windows в стандартной поставке Python нет модуля `curses`. Тогда установите только обёртку терминала и запустите игру снова:

```text
pip install windows-curses
python -m tetris
```

Если окно терминала меньше поля, программа пишет в журнал ошибку и завершается. Увеличьте окно или уменьшите шрифт. Кадр без экрана всё равно доступен через `--preview`.

## 2. Журнал

И Тетрис, и API читают одни и те же переменные. Менять код, чтобы «включить отладку», не нужно.

| Переменная | Значения | По умолчанию | Смысл |
| --- | --- | --- | --- |
| `LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` | `INFO` | Порог. Всё более тихое отбрасывается. Регистр не важен: `debug` и `DEBUG` — одно и то же |
| `LOG_FORMAT` | `text` или `json` | `text` | Обычная строка или одна JSON-запись на событие |
| `LOG_FILE` | путь к файлу или пусто | пусто | Дополнительная копия журнала. Пустое значение — только консоль |

Неверное значение (`LOG_LEVEL=VERBOSE` или `LOG_FORMAT=yaml`) пишется в журнал как **ERROR**, и программа Тетриса завершается с кодом 2. Если каталога для `LOG_FILE` нет, это тоже **ERROR**.

Примеры переключения:

```text
LOG_LEVEL=DEBUG python -m tetris
LOG_LEVEL=WARNING python -m tetris --preview
LOG_FORMAT=json LOG_LEVEL=DEBUG python -m tetris --preview
LOG_FILE=tetris.log LOG_LEVEL=INFO python -m tetris
```

В PowerShell переменная задаётся иначе:

```text
$env:LOG_LEVEL="DEBUG"
python -m tetris --preview
```

Фрагмент JSON-строки:

```json
{"ts": "2026-12-10T10:00:00", "level": "INFO", "logger": "tetris.session", "message": "снято линий: 1, начислено 100, всего линий 1, счёт 100"}
```

Что реально пишется на каждом уровне:

| Уровень | Где в Тетрисе | Где в API |
| --- | --- | --- |
| DEBUG | Сдвиг, поворот, появление фигуры, перемешивание мешка, шаг гравитации | Входящий запрос, фильтры списков, успешный `SELECT 1` на `/health` |
| INFO | Старт партии, снятые линии, новый уровень, выход игрока, пауза | Старт и остановка процесса, удачные создание и правка, строка «запрос завершён» с временем |
| WARNING | Ход упёрся в стену или стопку, поворот заблокирован, действие после конца партии | 404, 409 и ошибка проверки полей (422) |
| ERROR | Недопустимый `LOG_LEVEL` / `LOG_FORMAT`, файл журнала не открылся, битый кадр, сбой curses, слишком маленький терминал | Необработанное исключение (ответ 500), файл журнала не открылся |
| CRITICAL | Поле меньше 4×8, конец партии (новой фигуре нет места), невосстановимый сбой процесса | База недоступна при старте и при проверке `GET /health` (ответ 503) |

Пока уровень `INFO`, строки DEBUG не видны. Поставьте `DEBUG`, если нужно смотреть каждый шаг фигуры. Поставьте `WARNING`, если интересуют только отказы.

## 3. TaskFlow API

Это вторая, необязательная часть того же репозитория. Ей нужны зависимости из `requirements.txt` и PostgreSQL, если запускать не тестами. Тесты сами поднимают SQLite и внешнюю базу не трогают.

Стек: Python 3.12, FastAPI, Pydantic 2, SQLAlchemy 2, Alembic, PostgreSQL (в Docker), pytest, ruff, mypy.

### Сущности

- **Участник** (`users`): почта, имя, роль `member` / `lead` / `guest`.
- **Проект** (`projects`): имя и описание, обязательный владелец.
- **Задача** (`tasks`): заголовок, описание, статус (`backlog`, `active`, `blocked`, `done`), срочность (`low`, `normal`, `high`, `urgent`), срок, проект, необязательный исполнитель, несколько меток.
- **Метка** (`labels`): имя и цвет `#RRGGBB`.
- **Комментарий** (`comments`): текст, задача, автор.

Три поведения внешнего ключа заданы и в моделях, и в миграции `alembic/versions/20251210_0001_initial.py`:

| Действие | Где | Что видит клиент |
| --- | --- | --- |
| `ON DELETE CASCADE` | проект → задачи, задача → комментарии, обе стороны `task_labels` | Удаление отвечает 204, зависимые строки исчезают |
| `ON DELETE SET NULL` | `tasks.assignee_id` | Участника-исполнителя можно удалить, у задачи исполнитель становится пустым |
| `ON DELETE RESTRICT` | владелец проекта и автор комментария | Удаление такого участника отвечает **409**, запись остаётся |

Другие коды: **201** при создании, **204** при удалении, **404** если записи нет, **409** если заняты почта или имя, **422** если тело или query не прошли проверку.

У каждой сущности три схемы: `XCreate`, `XUpdate` (все поля необязательны, это частичный PATCH), `XRead`. Списки отдают страницу `items / page / page_size / total`.

`GET /health` выполняет `SELECT 1`. Если база молчит, ответ **503**, в журнал пишется CRITICAL.

### Переменные окружения

Файл-образец: `.env.example`. Рабочий файл называется `.env` и в GitHub его класть не нужно.

| Переменная | Обязательна | Пример |
| --- | --- | --- |
| `LOG_LEVEL` | нет | `INFO` |
| `LOG_FORMAT` | нет | `text` |
| `LOG_FILE` | нет | пусто или `/tmp/taskflow.log` |
| `APP_NAME` | нет | `TaskFlow API` |
| `DATABASE_URL` | для API | `postgresql+psycopg://taskflow:taskflow@localhost:5432/taskflow` |

Для Docker путь журнала должен быть доступен пользователю `flow` внутри контейнера. Подойдёт пустое `LOG_FILE` или `/tmp/taskflow.log`.

### Запуск без Docker

Из корня проекта:

```text
pip install -r requirements.txt
```

Поднимите PostgreSQL и создайте базу `taskflow` с пользователем `taskflow`. Дальше:

```text
alembic upgrade head
LOG_LEVEL=INFO uvicorn app.main:app --reload
```

Документация интерактивно откроется на http://127.0.0.1:8000/docs .

Полезные команды миграций (адрес базы Alembic берёт из настроек, не из зашитой строки в `alembic.ini`):

```text
alembic upgrade head
alembic downgrade -1
alembic downgrade base
```

### Запуск в Docker

На машине должны быть Docker и Docker Compose. В каталоге проекта:

```text
docker compose up --build
```

Сервис `database` — PostgreSQL 16. У него healthcheck `pg_isready`. Сервис `api` стартует только после этого, при старте сам выполняет `alembic upgrade head` и слушает порт 8000 от пользователя `flow`, не от root. Образ собирается в два этапа: зависимости ставятся отдельно, в финальный слой копируется уже готовое окружение.

Остановка:

```text
docker compose down
```

### Примеры запросов

Создать участника (ожидается 201). В cmd ту же команду можно написать одной строкой.

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/users \
  -H "Content-Type: application/json" \
  -d '{"email":"ada@example.com","full_name":"Ада","role":"lead"}'
```

Дальше подставьте полученные `id`.

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/projects \
  -H "Content-Type: application/json" \
  -d '{"name":"Диплом","description":"Черновик","owner_id":1}'

curl -s -X POST http://127.0.0.1:8000/api/v1/labels \
  -H "Content-Type: application/json" \
  -d '{"name":"срочно","color":"#AB12EF"}'

curl -s -X POST http://127.0.0.1:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{"title":"Собрать отчёт","project_id":1,"status":"active","priority":"high","due_on":"2026-12-20","assignee_id":1,"label_ids":[1]}'

curl -s -X POST http://127.0.0.1:8000/api/v1/comments \
  -H "Content-Type: application/json" \
  -d '{"body":"Посмотрел черновик","task_id":1,"author_id":1}'
```

Списки, фильтр и страница:

```bash
curl -s "http://127.0.0.1:8000/api/v1/tasks?project_id=1&status=active&q=отч&page=1&page_size=20"
curl -s http://127.0.0.1:8000/api/v1/users/1
```

Частичное обновление (уходит только присланное поле):

```bash
curl -s -X PATCH http://127.0.0.1:8000/api/v1/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"title":"Сдать отчёт","assignee_id":null}'
```

Удаление (ожидается 204 и пустое тело):

```bash
curl -s -o /dev/null -w "%{http_code}\n" -X DELETE http://127.0.0.1:8000/api/v1/tasks/1
```

Проверка живости:

```bash
curl -s -i http://127.0.0.1:8000/health
```

Полный список маршрутов:

| Метод | Путь | Успех |
| --- | --- | --- |
| GET | `/` | 200, короткая подсказка |
| GET | `/health` | 200 или 503 |
| POST | `/api/v1/users` | 201 |
| GET | `/api/v1/users` | 200, страница. Фильтры: `role`, `q`, `page`, `page_size` |
| GET | `/api/v1/users/{id}` | 200 |
| PATCH | `/api/v1/users/{id}` | 200 |
| DELETE | `/api/v1/users/{id}` | 204 или 409 |
| POST | `/api/v1/projects` | 201 |
| GET | `/api/v1/projects` | 200. Фильтры: `owner_id`, `q` |
| GET | `/api/v1/projects/{id}` | 200 |
| PATCH | `/api/v1/projects/{id}` | 200 |
| DELETE | `/api/v1/projects/{id}` | 204, задачи и комментарии уходят каскадом |
| POST | `/api/v1/tasks` | 201 |
| GET | `/api/v1/tasks` | 200. Фильтры: `project_id`, `status`, `priority`, `assignee_id`, `label_id`, `q`, `due_before` |
| GET | `/api/v1/tasks/{id}` | 200 |
| PATCH | `/api/v1/tasks/{id}` | 200 |
| DELETE | `/api/v1/tasks/{id}` | 204 |
| POST | `/api/v1/labels` | 201 |
| GET | `/api/v1/labels` | 200. Фильтр: `q` |
| GET | `/api/v1/labels/{id}` | 200 |
| PATCH | `/api/v1/labels/{id}` | 200 |
| DELETE | `/api/v1/labels/{id}` | 204, задачи остаются, связь с меткой исчезает |
| POST | `/api/v1/comments` | 201 |
| GET | `/api/v1/comments` | 200. Фильтры: `task_id`, `author_id` |
| GET | `/api/v1/comments/{id}` | 200 |
| PATCH | `/api/v1/comments/{id}` | 200, меняется только текст |
| DELETE | `/api/v1/comments/{id}` | 204 |

Журнал API включается теми же `LOG_LEVEL`, `LOG_FORMAT` и `LOG_FILE`. Пример:

```text
LOG_LEVEL=DEBUG LOG_FORMAT=json uvicorn app.main:app --reload
```

## 4. Проверки на своём компьютере

Из корня проекта, тем же набором, что и CI:

```text
pip install -r requirements-dev.txt
ruff format --check .
ruff check .
mypy app tetris
pytest --cov=tetris --cov=app --cov-report=term-missing
```

Тесты не открывают окно и не ждут PostgreSQL. Для API они создают временный файл SQLite и включают внешние ключи. Отдельно Тетрис можно глянуть без pytest:

```text
python -m tetris --preview --seed 1
```

## 5. Как устроен CI

Файл `.github/workflows/ci.yml` описывает **ровно три** задания. Они независимы: стиль, анализатор и тесты.

| Задание | Что запускает | Зачем |
| --- | --- | --- |
| `style` | `ruff format --check .` | Единый формат, без переписывания файлов |
| `analyzer` | `ruff check .` и `mypy app tetris` | Ошибки стиля, неиспользуемые импорты и проверка типов пакетов `app` и `tetris` |
| `tests` | `pytest --cov=tetris --cov=app --cov-report=term-missing` | Логика Тетриса, журнал, CRUD, коды ответов, CASCADE / SET NULL / RESTRICT, `/health` |

Python в CI — 3.12. Зелёная галочка на вкладке Actions означает, что все три задания прошли. Если красное одно, откройте его лог: там будет команда, которая упала. Локально запускайте ту же команду из раздела выше.

Полный текст workflow, чтобы вставить его через сайт, приведён в следующем разделе.

## 6. Как выложить проект на GitHub через сайт

Репозиторий уже есть: https://github.com/A11Dente/internet-tehnologii

Ниже только веб-интерфейс. Команды `git` не нужны.

Сначала удалите старое содержимое, потом загрузите новые файлы. Скрытые имена (`.github`, `.gitignore`, `.env.example`, `.dockerignore`) проводник часто не отдаёт при перетаскивании, поэтому для них есть отдельный шаг «Create new file».

### 6.1. Удалить старые файлы

1. Откройте https://github.com/A11Dente/internet-tehnologii и убедитесь, что вы вошли в аккаунт **A11Dente**.
2. Откройте ветку `main`.
3. Нажмите на файл, который надо убрать.
4. Справа сверху нажмите значок корзины (**Delete this file** / «Удалить файл»).
5. Внизу страницы оставьте вариант **Commit directly to the `main` branch** и нажмите **Commit changes**.
6. Повторите для каждого файла. У GitHub на сайте нет кнопки «удалить непустую папку»: папка пропадает сама, когда удалён последний файл внутри неё. Заходите в папку и удаляйте файлы по одному.
7. Обновите страницу репозитория. В корне не должно остаться старых исходников. Файл-заглушку вроде старого `README.md` тоже удалите: новый README приедет вместе с проектом.

Если файл не удаляется из-за прав, проверьте, что репозиторий принадлежит аккаунту, под которым вы вошли.

### 6.2. Загрузить обычные папки и файлы

1. На странице репозитория нажмите **Add file → Upload files**.
2. Перетащите в окно браузера папки `tetris`, `app`, `alembic`, `tests`, `docker` и файлы рядом с ними: `Dockerfile`, `docker-compose.yml`, `alembic.ini`, `pyproject.toml`, `requirements.txt`, `requirements-dev.txt`, `README.md`.
3. Не перетаскивайте `.venv`, `venv`, `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.coverage` и свой локальный `.env` (в нём может быть пароль).
4. Внизу снова **Commit directly to the `main` branch** и **Commit changes**.

Папка `.github` на Linux и macOS скрыта, на Windows тоже может не попасть в выбор. Даже если проводник её показал, надёжнее создать workflow отдельным файлом, как в следующем шаге. Иначе на вкладке Actions нечего будет запускать.

### 6.3. Создать скрытые файлы через «Create new file»

Для каждого файла: **Add file → Create new file**. В поле имени введите путь целиком, в большое поле вставьте текст, затем **Commit directly to the `main` branch** и **Commit changes**.

Слэши в имени создают папки. Для CI имя должно быть ровно таким:

```text
.github/workflows/ci.yml
```

Содержимое вставьте без изменений:

```yaml
name: CI

on:
  push:
  pull_request:

jobs:
  style:
    name: style
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Установить ruff
        run: python -m pip install --upgrade pip && pip install ruff==0.14.8
      - name: Проверить формат
        run: ruff format --check .

  analyzer:
    name: analyzer
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Установить зависимости
        run: python -m pip install --upgrade pip && pip install -r requirements-dev.txt
      - name: Ruff
        run: ruff check .
      - name: Mypy
        run: mypy app tetris

  tests:
    name: tests
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Установить зависимости
        run: python -m pip install --upgrade pip && pip install -r requirements-dev.txt
      - name: Pytest
        run: pytest --cov=tetris --cov=app --cov-report=term-missing
```

Так же создайте остальные скрытые файлы, если их не оказалось после загрузки.

Имя `.gitignore`:

```gitignore
.venv/
venv/
__pycache__/
*.py[cod]
.pytest_cache/
.mypy_cache/
.ruff_cache/
.coverage
htmlcov/
.env
*.log
*.sqlite
*.db
.idea/
.vscode/
dist/
*.egg-info/
```

Имя `.env.example`:

```text
# Скопируйте этот файл в .env рядом с проектом и поправьте значения.
# .env в репозиторий не кладут: там может оказаться пароль базы.

# Тетрис и API читают одни и те же переменные журнала.
LOG_LEVEL=INFO
LOG_FORMAT=text
LOG_FILE=

# Ниже нужно только TaskFlow API. Тетрису база не требуется.
APP_NAME=TaskFlow API
DATABASE_URL=postgresql+psycopg://taskflow:taskflow@localhost:5432/taskflow
```

Имя `.dockerignore`:

```text
.git
.venv
venv
__pycache__
.pytest_cache
.mypy_cache
.ruff_cache
.coverage
htmlcov
.env
*.md
.github
tests
**/*.pyc
```

### 6.4. Проверить три зелёных задания

1. Откройте вкладку **Actions** того же репозитория.
2. Если GitHub просит разрешение, нажмите **I understand my workflows, go ahead and enable them**. Без этого задания не стартуют.
3. В списке слева выберите workflow **CI**. Откройте самый верхний запуск (его создал коммит с файлом `.github/workflows/ci.yml` или следующий коммит в `main`).
4. Внутри должны быть три строки: **style**, **analyzer**, **tests**. У каждой зелёная галочка. В заголовке запуска тоже зелёная галочка — это и есть «3/3».
5. Если задание красное, откройте его и прочитайте шаг, на котором команда завершилась с ошибкой. Поправьте файл через карандаш на сайте (**Edit this file**) и снова закоммитьте в `main`: Actions запустится ещё раз.

Пока файла `.github/workflows/ci.yml` нет, вкладка Actions будет пустой. Это ожидаемо: сначала создайте файл из пункта 6.3.

## 7. Структура каталогов

```text
.
├── tetris/                  игра: правила, кадр, терминал, журнал
│   ├── __main__.py          python -m tetris
│   ├── tetromino.py
│   ├── board.py
│   ├── session.py
│   ├── view.py
│   ├── tui.py
│   └── logging_setup.py
├── app/                     дополнительный TaskFlow API
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── logging_config.py
│   ├── models/              по файлу на сущность
│   ├── schemas/             XCreate, XUpdate, XRead
│   ├── routers/             по файлу на сущность
│   └── services/
├── alembic/                 миграции, URL читается из настроек
├── tests/                   pytest, без дисплея и без PostgreSQL
├── docker/entrypoint.sh     alembic upgrade, затем uvicorn
├── Dockerfile               два этапа, пользователь flow
├── docker-compose.yml       api + postgres с healthcheck
├── .github/workflows/ci.yml три задания: style, analyzer, tests
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml           настройки ruff и mypy
├── .env.example
└── README.md
```
