# P4-01 — Декомпозиция Фазы 5

✅ Завершено. Ответственный — @Redin666, Issue [#41](https://github.com/Redin666/project_management/issues/41).

Цель — разложить **учебные работы Фазы 5**, а не разработку продукта, на управляемые пакеты для прогнозирования методом Монте-Карло.

| Код | Issue | Работа | Исполнитель | Зависимость |
|---|---|---|---|---|
| P5-01 | [#47](https://github.com/Redin666/project_management/issues/47) | Декомпозиция реализации на 20–25 работ | @Redin666 | — |
| P5-02 | [#48](https://github.com/Redin666/project_management/issues/48) | Состав команды и типы ресурсов | @Papla2016 | P3-07 |
| P5-03 | [#49](https://github.com/Redin666/project_management/issues/49) | Ресурсные требования | @Papla2016 | P5-01, P5-02 |
| P5-04 | [#50](https://github.com/Redin666/project_management/issues/50) | Связи предшествования | @Redin666 | P5-01 |
| P5-05 | [#51](https://github.com/Redin666/project_management/issues/51) | Детерминированные эвристики | @Redin666 | P5-03, P5-04 |
| P5-06 | [#52](https://github.com/Redin666/project_management/issues/52) | Анализ эвристик | @VladPolishuk | P5-05 |
| P5-07 | [#53](https://github.com/Redin666/project_management/issues/53) | Случайные приоритеты и выбор лучшего | @Redin666 | P5-05 |
| P5-08 | [#54](https://github.com/Redin666/project_management/issues/54) | Календарь 8/40 | @Papla2016 | P5-07 |
| P5-09 | [#55](https://github.com/Redin666/project_management/issues/55) | Gantt | @VladPolishuk | P5-08 |
| P5-10 | [#56](https://github.com/Redin666/project_management/issues/56) | Итоговый анализ | @VladPolishuk | P5-06, P5-08, P5-09 |

**Итого: 10 задач, 4 / 3 / 3 основных исполнений** (Никита / Павел / Владислав). Внутренние зависимости образуют ациклическую сеть. P5-02 использует внешний вход P3-07, который завершён. Назначения соответствуют Issues и RACI. P5-06 не блокирует P5-07 или P5-08; задачи Владислава не являются предшественниками работ других участников.

Для P4-04 и P4-05 единица счёта — один пакет P5-01…P5-10, а не одна из 22 проектных работ T01…T22. Оценки P4-02 относятся к этим же десяти пакетам.

[CSV с декомпозицией](phase5-work-packages.csv) · [RACI](../../../RACI.md) · [Фаза 5](../../phase-05-planning/README.md).

[Расчётная книга Excel](P4-01_Декомпозиция_Фазы_5.xlsx)
