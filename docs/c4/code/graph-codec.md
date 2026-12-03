# Диаграмма кода кодека графа

Диаграмма уровня 4 модели C4. Она раскрывает компонент «Кодек графа».

Тип диаграммы Mermaid — `classDiagram`. Имена классов и операций — идентификаторы программы. `Graph` задан на [диаграмме предметной области](domain.md). `SerializedGraph` — на [диаграмме контроллера](controller.md).

```mermaid
classDiagram
direction TB

class GraphCodec {
    serialize(Graph) SerializedGraph
    restore(SerializedGraph) Graph
}

class Graph {
    <<external>>
}

class SerializedGraph {
    <<external>>
}

GraphCodec --> Graph : читает и собирает
GraphCodec --> SerializedGraph : пишет и читает
```

## Контракт

`serialize` переводит `Graph` в `SerializedGraph` для страницы. `restore` собирает из него `Graph`, который получают валидатор и стратегия. Изображение графа кодек не принимает и не возвращает.

`SerializedGraph` остаётся значением без полей. Состав байтов эта диаграмма не закрепляет: его определяет реализация `GraphCodec`, и `restore` принимает то, что вернул `serialize`.
