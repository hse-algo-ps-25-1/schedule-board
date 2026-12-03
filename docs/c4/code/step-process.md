# Диаграмма кода процесса шага

Диаграмма уровня 4 модели C4. Она раскрывает компонент «Процесс шага».

Тип диаграммы Mermaid — `classDiagram`. Имена классов, полей и операций — идентификаторы программы. `ImplementationImporter` задан на [диаграмме импорта](importer.md). Интерфейсы ролей — на [диаграмме предметной области](domain.md). `GraphCodec` — на [диаграмме кодека](graph-codec.md).

Процесс запускает сервис приложения. В нём один раз выполняется `load`, затем метод роли. Предел жизни процесса — пять минут, его останавливает родитель.

```mermaid
classDiagram
direction TB

class StepProcess {
    run()
}

class ImplementationImporter {
    <<external>>
    load(SchedulingModel, Role, team)
}

class GraphCodec {
    <<external>>
    serialize(Graph) SerializedGraph
    restore(SerializedGraph) Graph
}

class GraphGenerator {
    <<external>>
    generate(GenerationParameters) GeneratedGraph
}

class GraphValidator {
    <<external>>
    component_count(Graph)
    cycle(Graph)
}

class LevelGraphValidator {
    <<external>>
    has_structure_violation(Graph)
}

class LexicographicGraphValidator {
    <<external>>
    transitive_edges(Graph)
}

class CriticalPathGraphValidator {
    <<external>>
    critical_path(Graph)
}

class ScheduleBuilder {
    <<external>>
    build(Graph) AbstractSchedule
}

class LexicographicScheduleBuilder {
    <<external>>
    build(Graph, transitive_edges) AbstractSchedule
}

class LevelScheduleBuilder {
    <<external>>
    build(Graph, executor_count) AbstractSchedule
}

StepProcess --> ImplementationImporter : загружает реализацию
StepProcess --> GraphCodec : сериализует граф генерации и восстанавливает граф запроса
StepProcess --> GraphGenerator : генерирует граф
StepProcess --> LevelGraphValidator : проверяет граф
StepProcess --> LexicographicGraphValidator : проверяет граф
StepProcess --> CriticalPathGraphValidator : проверяет граф
GraphValidator <|-- LevelGraphValidator
GraphValidator <|-- LexicographicGraphValidator
GraphValidator <|-- CriticalPathGraphValidator
StepProcess --> ScheduleBuilder : строит расписание
StepProcess --> LexicographicScheduleBuilder : строит расписание
StepProcess --> LevelScheduleBuilder : строит расписание
```

## Контракт

`run` получает проверенный запрос. Процесс вызывает `load(model, роль шага, team)` один раз. Если каталога нет или класс не соответствует паре, `load` не возвращает реализацию, и процесс завершается с этим исходом. Если конструктор или метод роли выбрасывает исключение, процесс возвращает его текст. Трассировка остаётся в журнале процесса шага.

Дальше процесс вызывает метод полученного объекта. Генерация: `GraphGenerator.generate`, затем кодек сериализует граф. Наружу уходят изображение и сериализованный граф. Проверка: кодек восстанавливает граф запроса, затем `component_count`, `cycle` и метод модели. Наружу уходят их значения. Построение: `build`. Наружу уходят длительность, число исполнителей и ленты.

Объект класса команды наружу не отдаётся.
