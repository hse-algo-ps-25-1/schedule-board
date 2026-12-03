# Структура каталогов schedule-board

Каталоги и файлы репозитория. Они следуют из компонентов веб-приложения, каталогов реализаций и стека: один пакет Python, страница без сборки, каталог команды назван её именем.

```text
schedule-board/
├── pyproject.toml
├── uv.lock
├── Dockerfile
├── .dockerignore
├── .gitignore
├── README.md
├── docs/
│   ├── stack.md
│   ├── structure.md
│   ├── test-plan.md
│   ├── requirements.md
│   ├── user-stories.md
│   ├── use-cases.md
│   ├── use-cases.spec.md
│   ├── layout.md
│   ├── concept-diagram.md
│   ├── c4/
│   │   ├── context.md
│   │   ├── containers.md
│   │   ├── components.md
│   │   ├── deployment.md
│   │   └── code/
│   └── sequence/
│       ├── generate.md
│       ├── validate.md
│       └── schedule.md
├── src/
│   └── schedule_board/
│       ├── __init__.py
│       ├── controller/
│       │   ├── __init__.py
│       │   ├── app.py
│       │   ├── scheduling_model.py
│       │   ├── role.py
│       │   ├── requests/
│       │   │   ├── __init__.py
│       │   │   ├── parameters/
│       │   │   │   ├── __init__.py
│       │   │   │   ├── generation_parameters.py
│       │   │   │   ├── level_generation_parameters.py
│       │   │   │   ├── lexicographic_generation_parameters.py
│       │   │   │   └── critical_path_generation_parameters.py
│       │   │   ├── generation_request.py
│       │   │   ├── validation_request.py
│       │   │   ├── schedule_request.py
│       │   │   ├── level_schedule_request.py
│       │   │   └── serialized_graph.py
│       │   ├── results/
│       │   │   ├── __init__.py
│       │   │   ├── generation_result.py
│       │   │   ├── validation_result.py
│       │   │   └── schedule_result.py
│       │   └── problems/
│       │       ├── __init__.py
│       │       ├── problem_details.py
│       │       ├── invalid_step_request.py
│       │       └── implementation_failure.py
│       ├── application_service.py
│       ├── step_process.py
│       ├── importer.py
│       ├── domain/
│       │   ├── __init__.py
│       │   ├── roles.py
│       │   ├── graph.py
│       │   ├── task.py
│       │   ├── schedule_item.py
│       │   ├── abstract_schedule.py
│       │   └── schedule.py
│       ├── graph_codec.py
│       ├── gantt_builder.py
│       └── page/
│           ├── index.html
│           ├── app.js
│           ├── style.css
│           ├── favicon.png
│           └── fonts/
│               ├── HSESans-Regular.otf
│               └── HSESans-SemiBold.otf
├── tests/
│   ├── test_task.py
│   ├── test_schedule_item.py
│   ├── test_abstract_schedule.py
│   ├── test_schedule.py
│   ├── test_importer.py
│   ├── test_graph_codec.py
│   ├── test_application_service.py
│   ├── test_gantt_builder.py
│   └── test_endpoints.py
└── implementations/
    ├── __init__.py
    ├── level/
    │   ├── __init__.py
    │   ├── generator/
    │   │   ├── __init__.py
    │   │   └── demo/
    │   │       ├── __init__.py
    │   │       ├── generator.py
    │   │       └── test_generator.py
    │   ├── validator/
    │   │   ├── __init__.py
    │   │   └── demo/
    │   │       ├── __init__.py
    │   │       ├── validator.py
    │   │       └── test_validator.py
    │   └── strategy/
    │       ├── __init__.py
    │       └── demo/
    │           ├── __init__.py
    │           ├── strategy.py
    │           └── test_strategy.py
    ├── lexicographic/
    │   ├── __init__.py
    │   ├── generator/
    │   │   ├── __init__.py
    │   │   └── demo/
    │   │       ├── __init__.py
    │   │       ├── generator.py
    │   │       └── test_generator.py
    │   ├── validator/
    │   │   ├── __init__.py
    │   │   └── demo/
    │   │       ├── __init__.py
    │   │       ├── validator.py
    │   │       └── test_validator.py
    │   └── strategy/
    │       ├── __init__.py
    │       └── demo/
    │           ├── __init__.py
    │           ├── strategy.py
    │           └── test_strategy.py
    └── critical_path/
        ├── __init__.py
        ├── generator/
        │   ├── __init__.py
        │   └── demo/
        │       ├── __init__.py
        │       ├── generator.py
        │       └── test_generator.py
        ├── validator/
        │   ├── __init__.py
        │   └── demo/
        │       ├── __init__.py
        │       ├── validator.py
        │       └── test_validator.py
        └── strategy/
            ├── __init__.py
            └── demo/
                ├── __init__.py
                ├── strategy.py
                └── test_strategy.py
```

Каталог `implementations`, каталог задачи и каталог роли — пакеты. Полное имя заглушки различается вместе с задачей и ролью: у генератора метода критического пути это `implementations.critical_path.generator.demo`. В каждом каталоге роли есть каталог `demo`. Класс роли объявлен в файле этой роли: `generator.py`, `validator.py` или `strategy.py`. Рядом лежит минимальный тест этой роли: `test_generator.py`, `test_validator.py` или `test_strategy.py`. Каталог команды устроен так же.

## Корень

`pyproject.toml` описывает проект и настройки Ruff. `uv.lock` фиксирует версии зависимостей. Из него собираются локальное окружение `.venv` и образ Docker. Каталог `.venv` создаёт uv и в репозиторий он не входит.

`Dockerfile` собирает образ контейнера `schedule-board`. В образ входят пакет `schedule_board`, страница и каталоги `implementations`. Прокси nginx уже работает на сервере отдельным контейнером.

## Пакет приложения

Каталог `src/schedule_board` — пакет веб-приложения. Контроллер и предметная область — пакеты `controller` и `domain`, в каждом классе свой модуль. В пакете контроллера рядом с самим контроллером и перечислениями лежат три пакета контракта: `requests`, `results` и `problems`. Иерархия параметров генерации собрана в `requests/parameters`. Остальные компоненты — по одному модулю.

| Модуль | Компонент |
|---|---|
| `controller/app.py` | Класс `Controller`. Приложение ASGI, которое запускает Uvicorn. |
| `controller/scheduling_model.py` | `SchedulingModel`, вид модельной задачи. |
| `controller/role.py` | `Role`. |
| `controller/requests/parameters/generation_parameters.py` | `GenerationParameters`. |
| `controller/requests/parameters/level_generation_parameters.py` | `LevelGenerationParameters`. |
| `controller/requests/parameters/lexicographic_generation_parameters.py` | `LexicographicGenerationParameters`. |
| `controller/requests/parameters/critical_path_generation_parameters.py` | `CriticalPathGenerationParameters`. |
| `controller/requests/generation_request.py` | `GenerationRequest`. |
| `controller/requests/validation_request.py` | `ValidationRequest`. |
| `controller/requests/schedule_request.py` | `ScheduleRequest`. |
| `controller/requests/level_schedule_request.py` | `LevelScheduleRequest`. |
| `controller/requests/lexicographic_schedule_request.py` | `LexicographicScheduleRequest`. |
| `controller/requests/serialized_graph.py` | `SerializedGraph`. |
| `controller/results/generation_result.py` | `GenerationResult`. |
| `controller/results/validation_result.py` | `ValidationResult`. |
| `controller/results/schedule_result.py` | `ScheduleResult`. |
| `controller/problems/problem_details.py` | `ProblemDetails`. |
| `controller/problems/invalid_step_request.py` | `InvalidStepRequest`. |
| `controller/problems/implementation_failure.py` | `ImplementationFailure`. |
| `application_service.py` | Сервис приложения. Проверяет запрос, запускает процесс шага и собирает тело ответа. |
| `step_process.py` | Вход дочернего процесса. Один раз загружает роль и вызывает её метод. |
| `importer.py` | Импорт реализаций. Читает имена каталогов команд. Класс роли загружает по вызову процесса шага. |
| `domain/roles.py` | Интерфейсы ролей: генератор, валидаторы и построители расписания. |
| `domain/graph.py` | `GeneratedGraph`. Сам граф — `networkx.DiGraph`. |
| `domain/task.py` | `Task`, работа в расписании. |
| `domain/schedule_item.py` | `ScheduleItem`, элемент ленты исполнителя. |
| `domain/abstract_schedule.py` | `AbstractSchedule`, расписание и его ленты. |
| `domain/schedule.py` | `Schedule`. Сервис записывает в него длительность, число исполнителей и ленты из ответа процесса шага. |
| `graph_codec.py` | Кодек графа. Переводит `networkx.DiGraph` в JSON node-link и собирает граф обратно. |
| `gantt_builder.py` | Построитель диаграммы Ганта. По расписанию возвращает PNG. |

## Страница

Каталог `page` — файлы одностраничного приложения: разметка, сценарий и таблица стилей. Отдельной сборки у них нет. Контроллер при отдаче страницы вкладывает в неё имена каталогов команд.

## Тесты

Состав тестов задан [планом тестирования](test-plan.md). Каталог `tests` проверяет оболочку: модель расписания, импорт, кодек, сборку результата шага, байты PNG и эндпойнты собранного приложения. Тест роли лежит в каталоге этой реализации, рядом с её файлом.

## Реализации

Корень каталогов реализаций — `implementations`. Первый уровень — вид задачи: `level`, `lexicographic`, `critical_path`. Второй — роль: `generator`, `validator`, `strategy`. Эта пара и есть каталог компонента. В каждом таком каталоге есть `demo`. Третий уровень — каталог реализации, его имя передаётся в запросе как `team`.

`load` импортирует пакет этого каталога, берёт класс роли из файла роли и создаёт его без аргументов. Для генератора класс — `GraphGenerator`. Для валидатора уровневой стратегии — `LevelGraphValidator`, лексикографической — `LexicographicGraphValidator`, метода критического пути — `CriticalPathGraphValidator`. Для построителя расписания уровневой стратегии — `LevelScheduleBuilder`, лексикографической — `LexicographicScheduleBuilder`, метода критического пути — `ScheduleBuilder`.
