# Диаграмма кода контроллера

Диаграмма уровня 4 модели C4. Она раскрывает компонент «Контроллер» и задаёт контракт одностраничного приложения и веб-приложения.

Тип диаграммы Mermaid — `classDiagram`. Имена классов, полей и операций — идентификаторы программы. Сигнатура операции задаёт тело успешного ответа. Стереотип класса ответа задаёт код HTTP: `http200`, `http422`, `http500`. Ошибочный ответ — объект [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457). Его класс не входит в сигнатуру операции: контроллер отдаёт его вместо успешного тела и с другим кодом.

Операции `ApplicationService` заданы на [диаграмме сервиса приложения](application-service.md). Контроллер вызывает их и сам ставит код HTTP.

```mermaid
classDiagram
direction TB

class Controller {
    deliver_page()
    generate(GenerationRequest) GenerationResult
    validate(ValidationRequest) ValidationResult
    build_schedule(ScheduleRequest) ScheduleResult
}

class ApplicationService {
    <<external>>
    generate(GenerationRequest) GenerationResult
    validate(ValidationRequest) ValidationResult
    build_schedule(ScheduleRequest) ScheduleResult
}

class InvalidStep {
    <<external>>
    detail
}

class SchedulingModel {
    <<enumeration>>
    level
    lexicographic
    critical_path
}

class Role {
    <<enumeration>>
    generator
    validator
    strategy
}

class GenerationParameters {
    vertex_count
    component_count
    has_cycle
}

class LevelGenerationParameters {
    has_structure_violation
}

class LexicographicGenerationParameters {
    has_transitive_edges
}

class CriticalPathGenerationParameters {
    min_duration
    max_duration
}

class GenerationRequest {
    team
}

class ValidationRequest {
    team
}

class ScheduleRequest {
    team
}

class LevelScheduleRequest {
    executor_count
}

class LexicographicScheduleRequest {
    transitive_edges
}

class SerializedGraph

class GenerationResult {
    <<http200>>
    image
}

class ValidationResult {
    <<http200>>
    report
    transitive_edges
}

class ScheduleResult {
    <<http200>>
    duration
    image
}

class ProblemDetails {
    <<RFC9457>>
    type
    title
    status
    detail
}

class InvalidStepRequest {
    <<http422>>
}

class ImplementationFailure {
    <<http500>>
    team
}

Controller --> ApplicationService : передаёт запрос шага
Controller ..> InvalidStep : получает отказ начать шаг
Controller ..> InvalidStepRequest : ошибочный ответ
Controller ..> ImplementationFailure : ошибочный ответ

ImplementationFailure --> Role : role

GenerationRequest --> SchedulingModel : model
ValidationRequest --> SchedulingModel : model
ScheduleRequest --> SchedulingModel : model

GenerationParameters <|-- LevelGenerationParameters
GenerationParameters <|-- LexicographicGenerationParameters
GenerationParameters <|-- CriticalPathGenerationParameters

GenerationRequest "1" --> "1" GenerationParameters : parameters
ValidationRequest "1" --> "1" SerializedGraph : graph
ScheduleRequest "1" --> "1" SerializedGraph : graph
ScheduleRequest <|-- LevelScheduleRequest
ScheduleRequest <|-- LexicographicScheduleRequest

GenerationResult "1" --> "1" SerializedGraph : graph

ProblemDetails <|-- InvalidStepRequest
ProblemDetails <|-- ImplementationFailure

note for InvalidStepRequest "type = /problems/invalid-step-request<br/>status = 422"
note for ImplementationFailure "type = /problems/implementation-failure<br/>status = 500<br/>role и team — расширения RFC 9457"
note for LevelScheduleRequest "executor_count — целое от 1 до числа вершин графа"
note for LexicographicScheduleRequest "transitive_edges — пары имён из ответа валидатора"
```

## Контракт

`deliver_page` отвечает кодом 200 и отдаёт одностраничное приложение. Класса тела у этой операции нет. В составе страницы для каждой пары задачи и роли перечислены имена команд: это имена каталогов реализаций в каталоге соответствующего компонента. Их читает импорт реализаций.

`generate`, `validate` и `build_schedule` при выполненном шаге отвечают кодом 200. Тело — класс со стереотипом `http200`, названный в сигнатуре. `SerializedGraph` не имеет полей: контроллер не разбирает его содержимое. `GenerationResult.image` и `ScheduleResult.image` — изображение, которое ответ HTTP отдаёт браузеру. Контроллер изображение не разбирает и не строит.

### Запрос

Операция называет роль: `generate` — генератор, `validate` — валидатор, `build_schedule` — стратегия. Запрос несёт одну эту реализацию: `model` — вид задачи, `team` — имя реализации. Демо-реализация именуется так же, как реализация команды. Имена остальных гнёзд в запрос не входят: шаг их не вызывает.

Класс параметров совпадает с видом задачи. Общие поля — `vertex_count`, `component_count`, `has_cycle`. Количество вершин — целое от 1 до 50 включительно. Количество компонентов связности — целое от 1 до 10 включительно и не больше количества вершин. Уровневая стратегия передаёт `LevelGenerationParameters` и признак нарушения структуры. Лексикографическая передаёт `LexicographicGenerationParameters` и признак транзитивных дуг. Метод критического пути передаёт `CriticalPathGenerationParameters`: минимальная и максимальная длительность — целые от 1 до 20 включительно, минимальная не превосходит максимальную.

На построение расписания уровневая стратегия передаёт `LevelScheduleRequest`. `executor_count` — целое от 1 до числа вершин графа в этом запросе. Лексикографическая стратегия передаёт `LexicographicScheduleRequest`. `transitive_edges` — перечень пар имён из ответа валидатора этой задачи. Метод критического пути передаёт `ScheduleRequest`, без числа исполнителей и без этого перечня.

### Заключение

`validate` при коде 200 возвращает `ValidationResult`. `report` — текст заключения. `transitive_edges` для лексикографической стратегии — перечень пар из ответа валидатора, для двух других задач перечень пуст. Контроллер текст не разбирает и не собирает. Текст и перечень собирает сервис приложения.

### Ошибочные ответы

Тело ошибочного ответа — `ProblemDetails`: `type`, `title`, `status`, `detail`. Значение `status` совпадает с кодом HTTP.

Тело запроса шага не больше 256 КБ (262144 байт). При большем теле контроллер отвечает кодом 422 и классом `InvalidStepRequest` и не вызывает сервис. Граф не восстанавливается, реализация не вызывается. `role` и `team` в этом ответе нет.

Сервис приложения отказывает начать шаг классом `InvalidStep`. Контроллер отвечает кодом 422 и классом `InvalidStepRequest`: `detail` переносится из `InvalidStep`. `role` и `team` в этом ответе нет.

Если роль завершается исключением с непустым текстом, контроллер отвечает кодом 422 и классом `InvalidStepRequest`: `detail` равен этому тексту. Трассировка остаётся в журнале процесса шага. Если процесс остановлен по пределу пяти минут или завершился без текста исключения, контроллер отвечает кодом 500 классом `ImplementationFailure`. `role` берётся из операции, `team` — из запроса. Успешное тело этого шага не отправляется. Процесс приложения продолжает принимать следующие запросы.
