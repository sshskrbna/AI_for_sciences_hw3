# Вызов инструмента по описанию (без имени инструмента в запросе)

Сеанс: `ai4science run` в папке `YSDA_AI_for_sci_HW3/`, модель `deepseek-v4-flash/latest`,
новый сеанс `20261124_2`. Полный лог: `evidence/session_call_by_description.log`.

## Запрос пользователя (имя инструмента, модуля и команды не названы)

```
Проверь, правильно ли в этих предложениях сопоставлены выборки и относительная изменчивость SSC. Укажи источник каждого значения.

Предложение 1: "Across all 73 plastomes, the coefficient of variation of SSC length was 0.185% with self-BLAST boundaries."
Предложение 2: "For the 71 plastomes with paired boundary estimates, the coefficient of variation of SSC length was 0.186%."
```

## Строки вызова из сеанса

```
  ▸ check_ssc_cv ssc-cv-check-mcp
    region: ssc
    boundary_method: self-BLAST
    sample_set: all
    n_records: 73
    claimed_cv_percent: 0.185

  ▸ check_ssc_cv ssc-cv-check-mcp
    region: ssc
    boundary_method: self-BLAST
    sample_set: paired
    n_records: 71
    claimed_cv_percent: 0.186

  ▸ check_ssc_cv ssc-cv-check-mcp
    region: ssc
    boundary_method: annotation
    sample_set: paired
    n_records: 71
    claimed_cv_percent: 0.186
```

## Ответ инструмента (третий вызов, метод annotation — модель проверила и его)

```json
{
 "claim": {"region": "ssc", "boundary_method": "annotation", "sample_set": "paired",
           "n_records": 71, "claimed_cv_percent": 0.186},
 "expected_cv_percent": 5.259,
 "expected_cv_raw": 5.25854101,
 "n_records_used": 71,
 "source": {"file": "data/article_review_checks.txt",
            "line": "annotation, paired subset 71 ... CV% [...]",
            "formula": "сохранённый результат scripts/article_review_checks.py"},
 "verification": "сверено с сохранённым результатом (пересчёт недоступен: нет таблицы аннотаций)",
 "match": false,
 "reason": "заявлено 0.186 %, ожидается 5.259 % для выборки «paired» (71 записей, annotation); расхождение 5.073 п.п. — проверьте, не переставлены ли выборки или метод границ"
}
```

## Вывод модели по итогам вызовов

> **Предложение 1 — верно.** Пересчёт по `data/region_stats.csv`, колонка `ssc_bp`,
> формула `100 × SD(ddof=1)/mean`, n = 73 → 0.18508 % → 0.185 %.
>
> **Предложение 2 — число верно, но формулировка неполна.** Метод границ не указан;
> 0.186 % воспроизводится только для self-BLAST. Для той же выборки 71 записи при
> границах по аннотации сохранённый результат даёт 5.259 %.

## Что пришлось исправить в строке документации

Ничего: инструмент вызван с первого раза. Строка документации сразу содержала три
обязательных элемента — что делает («сверить заявленный CV с пересчётом и с сохранённым
результатом»), когда вызывать («при проверке любого числа CV% в предложениях Results,
где названы регион, метод границ и выборка») и что возвращает («JSON: ожидаемое значение,
источник, результат сверки и причину расхождения»). Формулировка «когда вызывать» с явным
упоминанием предложений Results и оказалась решающей: модель не пошла читать CSV вручную.

Побочный результат: инструмент нашёл дефект в собственном черновике задания — во втором
предложении не назван метод границ. Это замечание перенесено в `scenario/task.md`.
