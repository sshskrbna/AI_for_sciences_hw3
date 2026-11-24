ВЕРДИКТ: принято

роль: критик
раунд: 1
проверен файл: bus/draft_1.md (строка 5; строки 1–3 — служебная шапка, не текст Results)

## Извлечённые утверждения

| № | строка | регион | метод границ | выборка | n | заявленный CV, % |
|---|--------|--------|--------------|---------|---|------------------|
| 1 | 5, предл. 1 | ssc | self-BLAST | all | 73 | 0.185 |
| 2 | 5, предл. 2 | ssc | self-BLAST | paired | 71 | 0.186 |

## Чем проверено

Команда 1:

```
python3 tool/ssc_cv_check_mcp.py --check ssc self-BLAST all 73 0.185
```

Вывод (ключевые поля):

```
"expected_cv_percent": 0.185
"expected_cv_raw": 0.18508362511752194
"n_records_used": 73
"source": {"file": "data/region_stats.csv", "column": "ssc_bp",
           "formula": "100 × SD(ddof=1) / mean", "n_values": 73}
"verification": "пересчитано"
"match": true
```

Команда 2:

```
python3 tool/ssc_cv_check_mcp.py --check ssc self-BLAST paired 71 0.186
```

Вывод (ключевые поля):

```
"expected_cv_percent": 0.186
"expected_cv_raw": 0.1864627947842522
"n_records_used": 71
"source": {"file": "data/region_stats.csv", "column": "ssc_bp",
           "formula": "100 × SD(ddof=1) / mean", "n_values": 71,
           "cross_check": {"file": "data/article_review_checks.txt",
                           "line": "self-BLAST, paired subset 71 ... CV% [...]",
                           "saved_cv_raw": 0.18646279, "agrees": true}}
"verification": "пересчитано + сверено с сохранённым результатом"
"match": true
```

Контроль дискриминирующей силы (метод границ назван верно, а не случайно совпал):

```
python3 tool/ssc_cv_check_mcp.py --check ssc annotation paired 71 0.186
→ "expected_cv_percent": 5.259, "match": false,
  "reason": "заявлено 0.186 %, ожидается 5.259 % для выборки «paired» (71 записей, annotation);
             расхождение 5.073 п.п. — проверьте, не переставлены ли выборки или метод границ"

python3 tool/ssc_cv_check_mcp.py --check ssc annotation all 73 0.185
→ "match": false, "reason": "для метода annotation в проекте есть только парная подвыборка 71 записи"
```

То есть при подмене метода на annotation число 0.186 % не подтверждается (5.259 %), а выборка
`all` для annotation в данных отсутствует — значит указание self-BLAST в черновике не избыточно,
а необходимо.

Формальные требования (проверено скриптом по тексту строки 5):

```
body lines: 1
sentences: 2
1 | Across all 73 plastome records with self-BLAST-defined region boundaries, the coefficient of variation of SSC region length was 0.185 %.
2 | For the 71 records with paired boundary estimates, the coefficient of variation of SSC region length under self-BLAST boundaries was 0.186 %.
decimals: ['0.185', '0.186']
non-ascii in body: []
```

- ровно два предложения — да (2);
- английский язык — да (не-ASCII символов в тексте нет);
- три знака после запятой — да (0.185, 0.186);
- выборка названа в каждом предложении — да (73, 71);
- метод границ назван в каждом предложении — да (self-BLAST в обоих);
- оценочных слов нет.

## Замечания

Нет. Оба числа совпали с пересчётом по `data/region_stats.csv` (второе — дополнительно с
сохранённым результатом в `data/article_review_checks.txt`), выборки не переставлены,
метод границ назван в обоих предложениях, формальные требования выполнены.

рецензия записана
