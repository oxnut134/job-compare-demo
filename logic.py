"""計算の部分。

依頼主のPythonに差し替えるときは compare() の中身を入れ替えてください。
画面（app.py）は compare() の戻り値（CompareResult）だけを使います。
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

TOP_N = 5  # 差の順位に出す件数
SAME_THRESHOLD = 0.005  # 差の絶対値がこれ未満なら「ほぼ同じ」（表示上 ±0.00 になるもの）


@dataclass
class CompareResult:
    table: pd.DataFrame  # 列: 項目, A, B, 差（A−B）  ※項目はCSVの列順
    ranking: pd.DataFrame  # 列: 順位, 項目, A, B, 差（A−B）  ※差の絶対値が大きい順に上位 TOP_N 件
    a_higher: list[str]  # Aのほうが高い項目（差が大きい順）
    b_higher: list[str]  # Bのほうが高い項目（差が大きい順）
    almost_same: list[str]  # 差がほぼ0の項目（差の絶対値が SAME_THRESHOLD 未満。CSVの列順）


def compare(df: pd.DataFrame, job_a: str, job_b: str, name_col: str = "職業名") -> CompareResult:
    """2つの職業を項目ごとに比較する。

    df: 1行が1職業。name_col 列が職業名、それ以外の列が数値の項目。
    """
    items = [c for c in df.columns if c != name_col]
    a = df.loc[df[name_col] == job_a, items].iloc[0].astype(float)
    b = df.loc[df[name_col] == job_b, items].iloc[0].astype(float)

    table = pd.DataFrame(
        {
            "項目": items,
            "A": a.values,
            "B": b.values,
            "差（A−B）": (a - b).round(3).values,
        }
    )

    order = table["差（A−B）"].abs().sort_values(ascending=False, kind="stable").index
    ranking = table.loc[order].head(TOP_N).reset_index(drop=True)
    ranking.insert(0, "順位", range(1, len(ranking) + 1))

    diff = table["差（A−B）"]
    same = diff.abs() < SAME_THRESHOLD
    by_diff = table.loc[order]
    a_higher = by_diff.loc[(by_diff["差（A−B）"] > 0) & ~same[order], "項目"].tolist()
    b_higher = by_diff.loc[(by_diff["差（A−B）"] < 0) & ~same[order], "項目"].tolist()
    almost_same = table.loc[same, "項目"].tolist()

    return CompareResult(
        table=table, ranking=ranking, a_higher=a_higher, b_higher=b_higher, almost_same=almost_same
    )
