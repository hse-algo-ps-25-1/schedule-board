# Диаграмма последовательностей. Проверить граф

Диаграмма раскрывает вариант [UC-04](../use-cases.spec.md). Страница передаёт сериализованный граф, компоненты веб-приложения выполняют вызовы, страница получает заключение.

Участник — одностраничное приложение или компонент веб-приложения. Сообщение — операция из контракта этого компонента либо результат этого вызова. Операции заданы на диаграммах [контроллера](../c4/code/controller.md), [сервиса приложения](../c4/code/application-service.md), [импорта](../c4/code/importer.md), [предметной области](../c4/code/domain.md) и [кодека графа](../c4/code/graph-codec.md).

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

Page->>Controller: validate(ValidationRequest)
alt тело запроса больше 256 КБ
  Controller-->>Page: InvalidStepRequest
else
  Controller->>Service: validate(ValidationRequest)
  alt team не передан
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
      Service->>Step: запрос шага
      alt пять минут истекли
        Service->>Step: SIGKILL группы процессов
        Service-->>Controller: выполнение прервано
        Controller-->>Page: ImplementationFailure
      else
        Step->>Importer: load(model, validator, team)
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
        else
          Importer-->>Step: LevelGraphValidator, LexicographicGraphValidator или CriticalPathGraphValidator
          Step->>Codec: restore(SerializedGraph)
          Codec-->>Step: Graph
          Step->>Domain: component_count(Graph)
          alt исключение валидатора
            Domain-->>Step: исключение
            Step-->>Service: текст исключения
            Service-->>Controller: InvalidStep
            Controller-->>Page: InvalidStepRequest
          else
            Domain-->>Step: число компонентов
            Step->>Domain: cycle(Graph)
            alt исключение валидатора
              Domain-->>Step: исключение
              Step-->>Service: текст исключения
              Service-->>Controller: InvalidStep
              Controller-->>Page: InvalidStepRequest
            else
              Domain-->>Step: цикл
              alt model = level
                Step->>Domain: has_structure_violation(Graph)
                alt исключение валидатора
                  Domain-->>Step: исключение
                  Step-->>Service: текст исключения
                  Service-->>Controller: InvalidStep
                  Controller-->>Page: InvalidStepRequest
                else
                  Domain-->>Step: признак нарушения структуры
                  Step-->>Service: значения методов
                  Service-->>Controller: ValidationResult
                  Controller-->>Page: ValidationResult
                  Note over Page: Показывает report.<br/>Изображение графа остаётся
                end
              else model = lexicographic
                Step->>Domain: transitive_edges(Graph)
                alt исключение валидатора
                  Domain-->>Step: исключение
                  Step-->>Service: текст исключения
                  Service-->>Controller: InvalidStep
                  Controller-->>Page: InvalidStepRequest
                else
                  Domain-->>Step: перечень пар имён
                  Step-->>Service: значения методов
                  Service-->>Controller: ValidationResult
                  Controller-->>Page: ValidationResult
                  Note over Page: Показывает report.<br/>Изображение графа остаётся
                end
              else model = critical_path
                Step->>Domain: critical_path(Graph)
                alt исключение валидатора
                  Domain-->>Step: исключение
                  Step-->>Service: текст исключения
                  Service-->>Controller: InvalidStep
                  Controller-->>Page: InvalidStepRequest
                else
                  Domain-->>Step: путь и его длительность
                  Step-->>Service: значения методов
                  Service-->>Controller: ValidationResult
                  Controller-->>Page: ValidationResult
                  Note over Page: Показывает report.<br/>Изображение графа остаётся
                end
              end
            end
          end
        end
      end
    end
  end
end
```

## Ход вызовов

Страница вызывает `validate` и передаёт `ValidationRequest`: вид задачи, имя реализации и сериализованный граф. Если тело запроса больше 256 КБ, контроллер отвечает `InvalidStepRequest` с кодом 422 и сервис не вызывает. Граф не восстанавливается. Иначе контроллер вызывает ту же операцию сервиса приложения.

Если `team` не передан, сервис создаёт `InvalidStep`. `detail` называет причину. Контроллер отвечает `InvalidStepRequest` с кодом 422 и переносит в него `detail`. Валидатор не вызывается.

Иначе сервис вызывает `restore`. Если сериализованный граф не восстановлен, сервис создаёт `InvalidStep`, и контроллер отвечает тем же кодом 422.

Иначе сервис читает число вершин по составу вершин восстановленного графа и запускает дочерний процесс. Пять минут отсчитываются от этого запуска. Если процесс не завершился, сервис посылает `SIGKILL` его группе. Контроллер отвечает `ImplementationFailure` с кодом 500: `role` равен `validator`, `team` взят из запроса. Успешное тело не отправляется.

Внутри предела процесс один раз вызывает `load(model, validator, team)`. Если импорт не возвращает реализацию, ответ 422. Исключение конструктора с непустым текстом даёт код 422, и `detail` равен этому тексту.

`load` возвращает `LevelGraphValidator`, `LexicographicGraphValidator` или `CriticalPathGraphValidator`. Процесс снова восстанавливает граф из запроса и у этого объекта вызывает `component_count` и `cycle`, затем метод задачи. Для уровневой стратегии это `has_structure_violation`. Для лексикографической — `transitive_edges`, перечень пар из имени предшественника и имени преемника. Для метода критического пути — `critical_path`, список имён одного критического пути от его начала к концу и сумма длительностей этих работ. Пустой список означает, что критического пути нет. Исключение любого из этих вызовов с непустым текстом даёт код 422, и страница показывает этот текст.

Процесс возвращает сервису значения методов. Сервис записывает текст в `ValidationResult.report`. Пустой `cycle` даёт сообщение об отсутствии цикла, без последовательности имён. Непустой список — вершины одного цикла в порядке обхода, с возвратом к начальной. Пустой перечень `transitive_edges` означает, что таких дуг нет. Контроллер отдаёт `ValidationResult` с кодом 200. `transitive_edges` для лексикографической стратегии содержит пары из ответа валидатора, для двух других задач перечень пуст. Страница показывает заключение, изображение графа остаётся. При коде 422 и 500 нового заключения нет, изображение графа также остаётся.
