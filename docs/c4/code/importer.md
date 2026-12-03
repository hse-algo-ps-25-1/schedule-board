# Диаграмма кода импорта реализаций

Диаграмма уровня 4 модели C4. Она раскрывает компонент «Импорт реализаций».

Тип диаграммы Mermaid — `classDiagram`. Имена классов, полей и операций — идентификаторы программы. `SchedulingModel` и `Role` заданы на [диаграмме контроллера](controller.md). Интерфейсы ролей — на [диаграмме предметной области](domain.md).

```mermaid
classDiagram
direction TB

class ImplementationImporter {
    load(SchedulingModel, Role, team)
}

class SchedulingModel {
    <<external>>
}

class Role {
    <<external>>
}

class GraphGenerator {
    <<external>>
}

class LevelGraphValidator {
    <<external>>
}

class LexicographicGraphValidator {
    <<external>>
}

class CriticalPathGraphValidator {
    <<external>>
}

class ScheduleBuilder {
    <<external>>
}

class LexicographicScheduleBuilder {
    <<external>>
}

class LevelScheduleBuilder {
    <<external>>
}

ImplementationImporter --> SchedulingModel : model
ImplementationImporter --> Role : role
ImplementationImporter ..> GraphGenerator : возвращает
ImplementationImporter ..> LevelGraphValidator : возвращает
ImplementationImporter ..> LexicographicGraphValidator : возвращает
ImplementationImporter ..> CriticalPathGraphValidator : возвращает
ImplementationImporter ..> ScheduleBuilder : возвращает
ImplementationImporter ..> LexicographicScheduleBuilder : возвращает
ImplementationImporter ..> LevelScheduleBuilder : возвращает
```

## Контракт

Задача и роль фиксированы заранее и задают каталог компонента. Внутри него каждая реализация лежит в собственном каталоге, и имя этого каталога — имя команды. В перечень входят каталоги, имя которых начинается с буквы или цифры. Демо-реализация лежит в том же каталоге компонента.

`load` открывает каталог с именем `team`, ищет в нём класс роли `Role` задачи `SchedulingModel` и создаёт его без аргументов. Возвращённый объект реализует интерфейс этой пары. Генератор — `GraphGenerator`. Валидатор уровневой стратегии — `LevelGraphValidator`, лексикографической — `LexicographicGraphValidator`, метода критического пути — `CriticalPathGraphValidator`. Построитель расписания уровневой стратегии — `LevelScheduleBuilder`, лексикографической — `LexicographicScheduleBuilder`, метода критического пути — `ScheduleBuilder`.

Класс обязан соответствовать этой паре. Если каталога с именем `team` нет либо класс не соответствует паре, `load` не возвращает реализацию. Вызов конструктора, который выбросил исключение, из импорта наружу не подменяется.

`load` вызывается один раз за шаг и только из процесса шага. Имена каталогов для страницы контроллер получает в процессе приложения: это чтение имён каталогов, без импорта модулей команд.
