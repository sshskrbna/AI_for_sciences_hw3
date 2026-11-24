"""ssc_cv_check_mcp — инструмент MCP проекта Taraxacum: сверка CV% длины региона пластома.

Потребность проекта. В Results статьи два близких числа: коэффициент вариации длины SSC
равен 0.185 % для всех 73 записей и 0.186 % для 71 записи с парными оценками границ
(self-BLAST). Числа различаются в третьем знаке, выборки различаются на две записи,
и перепутать их в тексте очень легко. Модель сама такую подмену не замечает: оба числа
выглядят правдоподобно. Инструмент пересчитывает CV из `data/region_stats.csv` и сверяет
с сохранённым результатом парного анализа в `data/article_review_checks.txt`.

Формула: CV% = 100 × SD(ddof=1) / mean. Точность сравнения — три знака после запятой
в процентах, как в публикации.

Подключение к агенту: файл — в `src/` агента, запускающий файл `ssc-cv-check-mcp` — в `bin/`,
шесть строк — в `recipes/ai4science.yaml` (ASSIGNMENT.md, шаг 2).
Зависимости: пакет `mcp` (стоит в окружении учебного агента) и стандартная библиотека.

Проверка без агента:      python3 tool/ssc_cv_check_mcp.py --selftest
Проверка одного числа:    python3 tool/ssc_cv_check_mcp.py --check ssc self-BLAST all 73 0.185
"""
from __future__ import annotations

import csv
import json
import re
import statistics
import sys
from pathlib import Path

try:                       # пакет mcp 1.x
    from mcp.server.fastmcp import FastMCP
except ImportError:
    try:                   # пакет mcp 2.x
        from mcp.server.mcpserver import MCPServer as FastMCP
    except ImportError:    # без пакета mcp работают режимы --selftest и --check
        class FastMCP:     # type: ignore[no-redef]
            def __init__(self, name: str) -> None:
                self.name = name

            def tool(self):
                return lambda f: f

            def run(self) -> None:
                sys.exit("нет пакета mcp: запускайте интерпретатором из окружения учебного агента")

if sys.platform == "win32":  # протокол MCP — UTF-8
    for _stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass

mcp = FastMCP("tarax-tools")

def _data_dir() -> Path:
    """Папка с входными данными: TARAX_DATA_DIR, иначе ../data или ./data рядом с модулем."""
    import os
    env = os.environ.get("TARAX_DATA_DIR")
    if env:
        return Path(env).expanduser().resolve()
    here = Path(__file__).resolve().parent
    for candidate in (here.parent / "data", here / "data"):
        if (candidate / "region_stats.csv").is_file():
            return candidate
    return here.parent / "data"


DATA = _data_dir()
STATS = DATA / "region_stats.csv"
SAVED = DATA / "article_review_checks.txt"

# регион -> столбец region_stats.csv; порядок совпадает с порядком CV% в сохранённом выводе
REGIONS: dict[str, tuple[str, int]] = {
    "lsc": ("lsc_bp", 0),
    "ssc": ("ssc_bp", 1),
    "ir1": ("ir1_len", 2),
    "ir2": ("ir2_len", 3),
}
# записи без двух инвертированных повторов в аннотации GeSeq: парная подвыборка = 73 - 2
OMITTED = ("ERR5529341", "ERR5529579")
PRECISION = 3


def _rows() -> list[dict[str, str]]:
    with STATS.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _cv_percent(values: list[int]) -> float:
    """CV% = 100 × выборочное SD (ddof=1) / среднее."""
    return 100.0 * statistics.stdev(values) / statistics.mean(values)


def _saved_paired() -> dict[str, list[float]]:
    """Сохранённые CV% парной подвыборки 71 записи: метод -> [LSC, SSC, IR1, IR2]."""
    out: dict[str, list[float]] = {}
    if not SAVED.is_file():
        return out
    for line in SAVED.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(annotation|self-BLAST), paired subset (\d+) .*CV% \[([^\]]+)\]", line)
        if m:
            out[m.group(1)] = [float(x) for x in m.group(3).split()]
    return out


def _expected(region: str, method: str, sample_set: str, n_records: int) -> dict:
    """Ожидаемое значение CV% и источник. Ошибки — в поле error."""
    region = region.strip().lower()
    method = method.strip()
    sample_set = sample_set.strip().lower()
    if region not in REGIONS:
        return {"error": f"неизвестный регион «{region}»; допустимо: {', '.join(REGIONS)}"}
    if method not in ("self-BLAST", "annotation"):
        return {"error": f"неизвестный метод границ «{method}»; допустимо: self-BLAST, annotation"}
    if sample_set not in ("all", "paired"):
        return {"error": f"неизвестная выборка «{sample_set}»; допустимо: all, paired"}
    if method == "annotation" and sample_set != "paired":
        return {"error": "для метода annotation в проекте есть только парная подвыборка 71 записи"}

    column, index = REGIONS[region]
    rows = _rows()
    if sample_set == "paired":
        rows = [r for r in rows if r["sample_id"] not in OMITTED]
    used = len(rows)
    if n_records != used:
        return {"error": f"выборка «{sample_set}» содержит {used} записей, в утверждении указано {n_records}"}

    saved = _saved_paired()
    if method == "annotation":
        if "annotation" not in saved:
            return {"error": "в data/article_review_checks.txt нет строки «annotation, paired subset»"}
        raw = saved["annotation"][index]
        return {
            "expected_cv_percent": round(raw, PRECISION),
            "expected_cv_raw": raw,
            "n_records_used": used,
            "source": {
                "file": "data/article_review_checks.txt",
                "line": "annotation, paired subset 71 ... CV% [...]",
                "formula": "сохранённый результат scripts/article_review_checks.py",
            },
            "verification": "сверено с сохранённым результатом (пересчёт недоступен: нет таблицы аннотаций)",
        }

    values = [int(r[column]) for r in rows]
    raw = _cv_percent(values)
    source = {
        "file": "data/region_stats.csv",
        "column": column,
        "formula": "100 × SD(ddof=1) / mean",
        "n_values": len(values),
    }
    verification = "пересчитано"
    if sample_set == "paired" and "self-BLAST" in saved:
        saved_raw = saved["self-BLAST"][index]
        source["cross_check"] = {
            "file": "data/article_review_checks.txt",
            "line": "self-BLAST, paired subset 71 ... CV% [...]",
            "saved_cv_raw": saved_raw,
            "agrees": abs(saved_raw - raw) < 1e-6,
        }
        verification = "пересчитано + сверено с сохранённым результатом"
    return {
        "expected_cv_percent": round(raw, PRECISION),
        "expected_cv_raw": raw,
        "n_records_used": used,
        "source": source,
        "verification": verification,
    }


@mcp.tool()
def check_ssc_cv(region: str, boundary_method: str, sample_set: str, n_records: int,
                 claimed_cv_percent: float) -> str:
    """Сверить заявленный в тексте статьи коэффициент вариации длины региона пластома
    с пересчётом по data/region_stats.csv и с сохранённым результатом парного анализа.
    Вызывать при проверке любого числа «CV%» в предложениях Results, где названы регион,
    метод границ и выборка. Возвращает JSON: ожидаемое значение в процентах, источник,
    результат сверки и причину расхождения. Только чтение, файлы не меняются.

    region — регион пластома: lsc, ssc, ir1 или ir2.
    boundary_method — метод границ: self-BLAST или annotation.
    sample_set — выборка: all (все 73 записи) или paired (71 запись с парными оценками).
    n_records — сколько записей заявлено в утверждении.
    claimed_cv_percent — заявленный CV в процентах, например 0.185.
    """
    claim = {
        "region": region,
        "boundary_method": boundary_method,
        "sample_set": sample_set,
        "n_records": n_records,
        "claimed_cv_percent": claimed_cv_percent,
    }
    exp = _expected(region, boundary_method, sample_set, n_records)
    if "error" in exp:
        return json.dumps({"claim": claim, "match": False, "reason": exp["error"]},
                          ensure_ascii=False, indent=1)

    expected = exp["expected_cv_percent"]
    claimed = round(float(claimed_cv_percent), PRECISION)
    match = abs(claimed - expected) < 10 ** -PRECISION
    if match:
        reason = (f"заявлено {claimed:.3f} %, ожидается {expected:.3f} % "
                  f"({exp['verification']}) — совпадение в пределах точности публикации")
    else:
        reason = (f"заявлено {claimed:.3f} %, ожидается {expected:.3f} % для выборки "
                  f"«{sample_set}» ({exp['n_records_used']} записей, {boundary_method}); "
                  f"расхождение {abs(claimed - expected):.3f} п.п. — проверьте, не переставлены ли "
                  f"выборки или метод границ")
    return json.dumps({
        "claim": claim,
        "expected_cv_percent": expected,
        "expected_cv_raw": exp["expected_cv_raw"],
        "n_records_used": exp["n_records_used"],
        "source": exp["source"],
        "verification": exp["verification"],
        "match": match,
        "reason": reason,
    }, ensure_ascii=False, indent=1)


def selftest() -> None:
    """Проверка без агента: два верных утверждения приняты, подмена выборок отклонена."""
    ok_all = json.loads(check_ssc_cv("ssc", "self-BLAST", "all", 73, 0.185))
    ok_paired = json.loads(check_ssc_cv("ssc", "self-BLAST", "paired", 71, 0.186))
    swap_all = json.loads(check_ssc_cv("ssc", "self-BLAST", "all", 73, 0.186))
    swap_paired = json.loads(check_ssc_cv("ssc", "self-BLAST", "paired", 71, 0.185))
    wrong_n = json.loads(check_ssc_cv("ssc", "self-BLAST", "all", 71, 0.185))

    assert ok_all["match"] is True, ok_all
    assert ok_paired["match"] is True, ok_paired
    assert ok_all["expected_cv_percent"] == 0.185, ok_all
    assert ok_paired["expected_cv_percent"] == 0.186, ok_paired
    assert ok_paired["source"]["cross_check"]["agrees"] is True, ok_paired
    assert swap_all["match"] is False, swap_all
    assert swap_paired["match"] is False, swap_paired
    assert wrong_n["match"] is False, wrong_n

    print("check_ssc_cv: проверки пройдены")
    print("  73 записи, SSC, self-BLAST, 0.185 % -> принято; ожидается",
          ok_all["expected_cv_percent"], "%;", ok_all["verification"])
    print("  71 запись, SSC, self-BLAST, 0.186 % -> принято; ожидается",
          ok_paired["expected_cv_percent"], "%;", ok_paired["verification"])
    print("  подмена (73 записи, 0.186 %) -> отклонено:", swap_all["reason"])
    print("  подмена (71 запись, 0.185 %) -> отклонено:", swap_paired["reason"])


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    elif "--check" in sys.argv:      # --check <регион> <метод> <выборка> <n> <cv%>
        i = sys.argv.index("--check")
        args = sys.argv[i + 1:i + 6]
        if len(args) != 5:
            sys.exit("использование: --check <регион> <метод> <выборка> <n> <cv%>")
        print(check_ssc_cv(args[0], args[1], args[2], int(args[3]), float(args[4])))
    else:
        mcp.run()
