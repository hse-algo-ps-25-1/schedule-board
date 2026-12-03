# Диаграмма последовательностей. Сгенерировать граф

Диаграмма раскрывает вариант [UC-03](../use-cases.spec.md). Страница передаёт запрос генерации, компоненты веб-приложения выполняют вызовы, страница получает результат.

Участник — одностраничное приложение или компонент веб-приложения. Сообщение — операция из контракта этого компонента либо результат этого вызова. Операции заданы на диаграммах [контроллера](../c4/code/controller.md), [сервиса приложения](../c4/code/application-service.md), [импорта](../c4/code/importer.md), [предметной области](../c4/code/domain.md) и [кодека графа](../c4/code/graph-codec.md).

Генератор уровневой стратегии, лексикографической стратегии и метода критического пути — одна операция `GraphGenerator.generate`. Класс параметров уже входит в `GenerationRequest` и совпадает с задачей.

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

Page->>Controller: generate(GenerationRequest)
alt тело запроса больше 256 КБ
  Controller-->>Page: InvalidStepRequest
else
  Controller->>Service: generate(GenerationRequest)
  alt team не передан, класс параметров не совпадает с model или границы нарушены
    Service-->>Controller: InvalidStep
    Controller-->>Page: InvalidStepRequest
  else
    Service->>Step: запрос шага
    alt пять минут истекли
      Service->>Step: SIGKILL группы процессов
      Service-->>Controller: выполнение прервано
      Controller-->>Page: ImplementationFailure
    else
      Step->>Importer: load(model, generator, team)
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
        Importer-->>Step: GraphGenerator
        Step->>Domain: generate(GenerationParameters)
        alt исключение генератора
          Domain-->>Step: исключение
          Step-->>Service: текст исключения
          Service-->>Controller: InvalidStep
          Controller-->>Page: InvalidStepRequest
        else
          Domain-->>Step: GeneratedGraph
          Step->>Codec: serialize(Graph)
          Codec-->>Step: SerializedGraph
          Step-->>Service: image и SerializedGraph
          Service-->>Controller: GenerationResult
          Controller-->>Page: GenerationResult
          Note over Page: Показывает image и сохраняет сериализованный граф.<br/>Снимает прежние заключение, длительность и диаграмму
        end
      end
    end
  end
end
```

## Ход вызовов

Страница вызывает `generate` и передаёт `GenerationRequest`: вид задачи, имя реализации и параметры этой задачи. Если тело запроса больше 256 КБ, контроллер отвечает `InvalidStepRequest` с кодом 422 и сервис не вызывает. Иначе контроллер вызывает ту же операцию сервиса приложения.

Сервис создаёт `InvalidStep`, когда `team` не передан, класс параметров не совпадает с `model` или нарушены числовые границы запроса. `detail` называет причину. Контроллер отвечает `InvalidStepRequest` с кодом 422 и переносит в него `detail`. Процесс шага не запускается.

Иначе сервис запускает дочерний процесс и передаёт ему запрос. Пять минут отсчитываются от этого запуска. Если процесс не завершился, сервис посылает `SIGKILL` его группе. Контроллер отвечает `ImplementationFailure` с кодом 500: `role` равен `generator`, `team` взят из запроса. Успешное тело не отправляется.

Внутри предела процесс один раз вызывает `load(model, generator, team)`. Если импорт не возвращает реализацию, сервис создаёт `InvalidStep`, и контроллер отвечает кодом 422. Исключение конструктора с непустым текстом даёт код 422, и `detail` равен этому тексту. Трассировка остаётся в журнале. Процесс без текста даёт код 500.

Когда `load` возвращает `GraphGenerator`, процесс вызывает `generate` и передаёт параметры запроса. Исключение генератора с непустым текстом даёт код 422, и страница показывает этот текст. Из успешного `GeneratedGraph` процесс сериализует граф кодеком и возвращает сервису изображение и сериализованный граф. Сервис отдаёт `GenerationResult`. Контроллер отдаёт этот результат с кодом 200. Страница показывает изображение, сохраняет сериализованный граф и снимает заключение, длительность и диаграмму предыдущего прогона.

Повторная генерация при уже показанном графе проходит по той же цепочке вызовов. Страница заменяет изображение и сериализованный граф результатом нового вызова.
