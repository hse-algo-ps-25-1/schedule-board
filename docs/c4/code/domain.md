# Диаграмма кода предметной области

Диаграмма уровня 4 модели C4. Она раскрывает компонент «Предметная область».

Тип диаграммы Mermaid — `classDiagram`. Имена классов, полей и операций — идентификаторы программы. `GenerationParameters` заданы на [диаграмме контроллера](controller.md). Класс роли реализует команда или демо-заглушка. `Task` — работа, которую исполнитель выполняет в расписании.

```mermaid
classDiagram
direction TB

class GraphGenerator {
    <<interface>>
    generate(GenerationParameters) GeneratedGraph
}

class GraphValidator {
    <<interface>>
    component_count(Graph)
    cycle(Graph)
}

class LevelGraphValidator {
    <<interface>>
    has_structure_violation(Graph)
}

class LexicographicGraphValidator {
    <<interface>>
    transitive_edges(Graph)
}

class CriticalPathGraphValidator {
    <<interface>>
    critical_path(Graph)
}

class ScheduleBuilder {
    <<interface>>
    build(Graph) AbstractSchedule
}

class LexicographicScheduleBuilder {
    <<interface>>
    build(Graph, transitive_edges) AbstractSchedule
}

class LevelScheduleBuilder {
    <<interface>>
    build(Graph, executor_count) AbstractSchedule
}

class Graph

class GeneratedGraph {
    image
}

class Task {
    name
    duration
}

class ScheduleItem {
    task_name
    start
    duration
    is_downtime
}

class AbstractSchedule {
    duration
    executor_count
    get_schedule_for_executor(executor_index)
}

class Schedule

class GenerationParameters {
    <<external>>
}

GraphValidator <|-- LevelGraphValidator
GraphValidator <|-- LexicographicGraphValidator
GraphValidator <|-- CriticalPathGraphValidator

GeneratedGraph --> Graph : graph
AbstractSchedule "1" --> "*" Task : tasks
AbstractSchedule "1" --> "*" ScheduleItem : лента исполнителя
AbstractSchedule <|-- Schedule
note for Schedule "Длительность, число исполнителей и ленты записывает сервис"
```

## Контракт

`Graph` — орграф предшествования, который восстанавливает кодек. Состав вершин сервис читает у этого графа. Имя вершины — имя работы: одна латинская буква или последовательность латинских букв, имена одного графа различны. Дуга ведёт от более ранней работы к более поздней. Уровневая и лексикографическая стратегии ставят работам длительность 1. Для метода критического пути длительность вершины назначает генератор внутри переданных границ.

`generate` возвращает граф и `image` — изображение, которое ответ генерации отдаёт браузеру. `cycle` возвращает имена вершин одного цикла в порядке обхода, с возвратом к начальной. Пустой результат означает, что цикла нет. `component_count` — число компонентов, которое валидатор сообщает сам. `has_structure_violation` есть у уровневого валидатора. `transitive_edges` возвращает перечень кортежей из двух строк: имя предшествующей вершины и имя последующей. Пустой перечень означает, что таких дуг нет. `critical_path` возвращает один критический путь и его длительность. Критический путь — ориентированный путь с наибольшей суммой длительностей работ. Первая часть результата — список имён работ этого пути от его начала к концу, вторая — сумма длительностей этих работ. Длительность работы записана в атрибуте вершины `duration`. При нескольких таких путях годится любой. Если в орграфе есть цикл, критического пути нет: пустой список и число 0.

`build` возвращает `AbstractSchedule`. Уровневый `build` получает `executor_count` — целое от 1 до числа вершин графа — и строит столько лент. Лексикографический `build` получает `transitive_edges` — перечень пар имён, который назвал валидатор. Стратегия удаляет эти дуги до назначения приоритетов и сама их не ищет. `get_schedule_for_executor` возвращает ленту исполнителя: элементы с именем работы либо простой. `is_downtime` отличает простой. `duration` — длина расписания.

`Schedule` — конкретный наследник `AbstractSchedule`, который создаёт сервис в процессе приложения. Сервис записывает в него длительность, число исполнителей и ленты, возвращённые процессом шага. `get_schedule_for_executor` возвращает записанную ленту. Алгоритма задачи в `Schedule` нет.

Уровневая стратегия использует `LevelGraphValidator` и `LevelScheduleBuilder`. Лексикографическая — `LexicographicGraphValidator` и `LexicographicScheduleBuilder`. Метод критического пути — `CriticalPathGraphValidator` и `ScheduleBuilder`. Генератор всех трёх — `GraphGenerator`. Демо-реализация занимает тот же интерфейс роли и алгоритм задачи не выполняет.
