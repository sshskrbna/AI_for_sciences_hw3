# Происхождение входных данных

Минимальный набор, скопированный из проекта статьи `YSDA_AI_for_sci_HW2/`
(сам проект статьи не изменялся). Оба файла — только чтение для инструмента.

| Файл здесь | Откуда скопирован | sha256 | Что содержит |
|---|---|---|---|
| `region_stats.csv` | `YSDA_AI_for_sci_HW2/results/all_plastomes/region_stats.csv` | см. `SHA256SUMS` | 73 строки: `sample_id`, границы IR, `lsc_bp`, `ssc_bp`, `ir1_len`, `ir2_len` |
| `article_review_checks.txt` | `YSDA_AI_for_sci_HW2/results/all_plastomes/article_review_checks.txt` | см. `SHA256SUMS` | сохранённый вывод `scripts/article_review_checks.py`: CV% по регионам для подвыборок |

## Как получены числа статьи

`region_stats.csv` — результат прогона `scripts/all_plastome_stats.py` по 73 пластомам;
границы регионов определены методом self-BLAST (собственные границы проекта).

`article_review_checks.txt` — сохранённый вывод `scripts/article_review_checks.py`.
Строка

```
self-BLAST, paired subset 71 length range 151040 151637 CV% [0.11064398 0.18646279 0.07325961 0.07215749]
```

даёт CV% для LSC, SSC, IR1, IR2 на парной подвыборке 71 записи. Подвыборка — все записи,
у которых в аннотации GeSeq ровно две инвертированные повторы; две записи исключены,
это видно в том же файле:

```
omit ERR5529341 number of IR annotations 0
omit ERR5529579 number of IR annotations 0
```

## Что пересчитано, а что сверено

- **73 записи, SSC, self-BLAST, CV = 0.185 %** — *пересчитано* инструментом из
  `region_stats.csv`: `100 × SD(ddof=1) / mean` по столбцу `ssc_bp`, 73 значения.
- **71 запись, SSC, self-BLAST, CV = 0.186 %** — *пересчитано* из `region_stats.csv`
  по тем же 71 строкам (исключены `ERR5529341`, `ERR5529579`) **и сверено** с сохранённой
  строкой `self-BLAST, paired subset 71` в `article_review_checks.txt`:
  пересчёт даёт `0.18646279`, сохранённый результат — `0.18646279`, совпадение до 8 знаков.

Исходная таблица с 71 строкой (`annotation_inventory_73.csv`) в проекте статьи отсутствует,
поэтому список исключённых записей берётся из сохранённого вывода, а не из аннотаций.
Это ограничение указано в отчёте.

Эталон не берётся из проверяемого текста: инструмент читает только `data/`, а не черновик.
