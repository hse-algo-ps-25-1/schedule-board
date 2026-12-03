# Диаграмма последовательностей. Построить расписание

Диаграмма раскрывает вариант [UC-05](../use-cases.spec.md). Страница передаёт сериализованный граф, компоненты веб-приложения выполняют вызовы, страница получает длительность и изображение диаграммы Ганта.

Участник — одностраничное приложение или компонент веб-приложения. Сообщение — операция из контракта этого компонента либо результат этого вызова. Операции заданы на диаграммах [контроллера](../c4/code/controller.md), [сервиса приложения](../c4/code/application-service.md), [импорта](../c4/code/importer.md), [предметной области](../c4/code/domain.md), [кодека графа](../c4/code/graph-codec.md) и [построителя диаграммы Ганта](../c4/code/gantt-builder.md).

```mermaid
sequenceDiagram
autonumber
participant Page as Одностраничное приложение
participant Controller as Контроллер
participant Service as Сервис приложения
participant Step as Дочерний процесс
participant Importer as Импорт реализаций
participant Domain as Предметная область
participant Codec as Кодек графа
participant Gantt as Построитель диаграммы Ганта

Note over Page: Для лексикографической стратегии страница сначала вызывает validate у выбранного валидатора.<br/>build_schedule уходит с перечнем из ValidationResult.<br/>Если проверка не завершилась, стратегия не вызывается.
Page->>Controller: build_schedule(ScheduleRequest)
alt тело запроса больше 256 КБ
  Controller-->>Page: InvalidStepRequest
else
  Controller->>Service: build_schedule(ScheduleRequest)
  alt team не передан, класс запроса не совпадает с model или для level executor_count не задан или меньше 1
    Service-->>Controller: InvalidStep
    Controller-->>Page: InvalidStepRequest
  else
    Service->>Codec: restore(SerializedGraph)
    alt граф не восстанавливается
      Codec-->>Service: нет графа
      Service-->>Controller: InvalidStep
      Controller-->>Page: InvalidStepRequest
    else
      Codec-->>Service: Graph
      alt для level executor_count больше числа вершин
        Service-->>Controller: InvalidStep
        Controller-->>Page: InvalidStepRequest
      else
        Service->>Step: запрос шага
        alt пять минут истекли
          Service->>Step: SIGKILL группы процессов
          Service-->>Controller: выполнение прервано
          Controller-->>Page: ImplementationFailure
        else
          Step->>Importer: load(model, strategy, team)
          alt load не возвращает реализацию
            Importer-->>Step: нет реализации
            Step-->>Service: нет реализации
            Service-->>Controller: InvalidStep
            Controller-->>Page: InvalidStepRequest
          else исключение конструктора
            Importer-->>Step: исключение
            Step-->>Service: текст исключения
            Service-->>Controller: InvalidStep
            Controller-->>Page: InvalidStepRequest
          else model = level
            Importer-->>Step: LevelScheduleBuilder
            Step->>Codec: restore(SerializedGraph)
            Codec-->>Step: Graph
            Step->>Domain: build(Graph, executor_count)
            alt исключение стратегии
              Domain-->>Step: исключение
              Step-->>Service: текст исключения
              Service-->>Controller: InvalidStep
              Controller-->>Page: InvalidStepRequest
            else
              Domain-->>Step: AbstractSchedule
              Step-->>Service: длительность, число исполнителей и ленты
              Service->>Gantt: render(Schedule)
              Gantt-->>Service: image
              Service-->>Controller: ScheduleResult
              Controller-->>Page: ScheduleResult
              Note over Page: Показывает duration и image.<br/>Изображение графа остаётся
            end
          else model = lexicographic
            Importer-->>Step: LexicographicScheduleBuilder
            Step->>Codec: restore(SerializedGraph)
            Codec-->>Step: Graph
            Step->>Domain: build(Graph, transitive_edges)
            alt исключение стратегии
              Domain-->>Step: исключение
              Step-->>Service: текст исключения
              Service-->>Controller: InvalidStep
              Controller-->>Page: InvalidStepRequest
            else
              Domain-->>Step: AbstractSchedule
              Step-->>Service: длительность, число исполнителей и ленты
              Service->>Gantt: render(Schedule)
              Gantt-->>Service: image
              Service-->>Controller: ScheduleResult
              Controller-->>Page: ScheduleResult
              Note over Page: Показывает duration и image.<br/>Изображение графа остаётся
            end
          else model = critical_path
            Importer-->>Step: ScheduleBuilder
            Step->>Codec: restore(SerializedGraph)
            Codec-->>Step: Graph
            Step->>Domain: build(Graph)
            alt исключение стратегии
              Domain-->>Step: исключение
              Step-->>Service: текст исключения
              Service-->>Controller: InvalidStep
              Controller-->>Page: InvalidStepRequest
            else
              Domain-->>Step: AbstractSchedule
              Step-->>Service: длительность, число исполнителей и ленты
              Service->>Gantt: render(Schedule)
              Gantt-->>Service: image
              Service-->>Controller: ScheduleResult
              Controller-->>Page: ScheduleResult
              Note over Page: Показывает duration и image.<br/>Изображение графа остаётся
            end
          end
        end
      end
    end
  end
end
```

## Ход вызовов

Для лексикографической стратегии страница сначала вызывает `validate` у валидатора, который стоит в гнезде. Если проверка не завершилась, `build_schedule` не отправляется, и страница показывает отказ валидатора. После успешной проверки страница вызывает `build_schedule`. Запрос несёт вид задачи, имя реализации стратегии и сериализованный граф. Для уровневой стратегии запрос имеет класс `LevelScheduleRequest` и несёт `executor_count`. Для лексикографической запрос имеет класс `LexicographicScheduleRequest` и несёт `transitive_edges` из `ValidationResult`. Метод критического пути передаёт `ScheduleRequest`. Если тело запроса больше 256 КБ, контроллер отвечает `InvalidStepRequest` с кодом 422 и сервис не вызывает. Граф не восстанавливается. Иначе контроллер вызывает ту же операцию сервиса приложения.

Сервис создаёт `InvalidStep`, когда `team` не передан, класс запроса не совпадает с `model`, для уровневой стратегии `executor_count` не задан либо меньше одного, или для лексикографической стратегии перечень транзитивных дуг не задан либо пара не состоит из двух непустых строк. `detail` называет причину. Контроллер отвечает `InvalidStepRequest` с кодом 422 и переносит в него `detail`. Стратегия не вызывается.

Иначе сервис вызывает `restore`. Если сериализованный граф не восстановлен, сервис создаёт `InvalidStep`, и контроллер отвечает тем же кодом 422.

Если граф восстановлен, сервис читает число вершин по составу вершин. Для уровневой стратегии `executor_count` больше этого числа даёт `InvalidStep` и код 422. Стратегия не вызывается.

Иначе сервис запускает дочерний процесс. Пять минут отсчитываются от этого запуска. Если процесс не завершился, сервис посылает `SIGKILL` его группе. Контроллер отвечает `ImplementationFailure` с кодом 500: `role` равен `strategy`, `team` взят из запроса. Успешное тело не отправляется.

Внутри предела процесс один раз вызывает `load(model, strategy, team)`. Если импорт не возвращает реализацию, ответ 422. Исключение конструктора с непустым текстом даёт код 422, и `detail` равен этому тексту.

Для `level` импорт возвращает `LevelScheduleBuilder`, и процесс вызывает `build(Graph, executor_count)`. Для `lexicographic` импорт возвращает `LexicographicScheduleBuilder`, и процесс вызывает `build(Graph, transitive_edges)`. Для `critical_path` импорт возвращает `ScheduleBuilder`, и процесс вызывает `build(Graph)`. Граф процесс восстанавливает из запроса. Исключение `build` с непустым текстом даёт код 422, и страница показывает этот текст. Длительность и диаграмма этого построения не появляются.

Процесс возвращает сервису длительность, число исполнителей и ленты. Объект класса команды в процесс приложения не возвращается. Сервис записывает эти поля в `Schedule`. `executor_count` задаёт число лент: у уровневой стратегии оно равно переданному числу исполнителей, у лексикографической стратегии ленты две, у метода критического пути число лент берётся из построенного расписания. Сервис вызывает `render(Schedule)` и получает изображение диаграммы. `ScheduleResult.duration` — `Schedule.duration`, `ScheduleResult.image` — изображение, которое вернул `render`. Контроллер отдаёт `ScheduleResult` с кодом 200. Страница показывает длительность и диаграмму, изображение графа остаётся. При коде 422 и 500 длительность и диаграмма этого построения не появляются, изображение графа также остаётся.
