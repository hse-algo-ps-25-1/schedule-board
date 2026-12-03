# Диаграмма кода построителя диаграммы Ганта

Диаграмма уровня 4 модели C4. Она раскрывает компонент «Построитель диаграммы Ганта».

Тип диаграммы Mermaid — `classDiagram`. Имена классов и операций — идентификаторы программы. `Schedule`, `AbstractSchedule` и `ScheduleItem` заданы на [диаграмме предметной области](domain.md).

```mermaid
classDiagram
direction TB

class GanttBuilder {
    render(Schedule)
}

class Schedule {
    <<external>>
    duration
    executor_count
    get_schedule_for_executor(executor_index)
}

class AbstractSchedule {
    <<external>>
}

class ScheduleItem {
    <<external>>
    task_name
    start
    duration
    is_downtime
}

GanttBuilder --> Schedule : читает расписание
AbstractSchedule <|-- Schedule
AbstractSchedule --> ScheduleItem : лента исполнителя
```

## Контракт

`render` принимает `Schedule`, в который сервис уже записал длительность, число исполнителей и ленты из ответа процесса шага. Метод возвращает изображение диаграммы — то значение, которое сервис записывает в `ScheduleResult.image` и которое ответ HTTP отдаёт браузеру. Длину расписания построитель не вычисляет: в ответ она попадает как `Schedule.duration`.

На изображении по одной строке на каждого исполнителя. Первая строка — исполнитель 1, последняя — исполнитель с наибольшим номером. Строка подписана «исполнитель» и номером с единицы. Элемент с `is_downtime` — простой серого цвета. Подписи диаграммы набраны шрифтом HSE Sans из файла, который поставляется вместе с приложением. Остальные элементы подписаны `task_name`, окрашены каждый своим цветом и занимают интервал от `start` длительностью `duration`.
