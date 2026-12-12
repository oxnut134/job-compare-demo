"""CSVの読み込みとチェック。

CSVの形式:
    - 「職業名」列が必須
    - それ以外の列はすべて比較に使う数値の項目として扱う
    - 文字コードは UTF-8（BOM付き可）または Shift_JIS（Excelで保存したもの）
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

NAME_COL = "職業名"
DATA_PATH = Path(__file__).parent / "data" / "occupations.csv"


@dataclass
class CheckResult:
    df: pd.DataFrame | None  # チェックを通ったデータ（数値列は float）。エラー時は None
    errors: list[str] = field(default_factory=list)  # 表示して止めるべき問題

    @property
    def ok(self) -> bool:
        return not self.errors


def read_csv(path_or_buffer) -> pd.DataFrame:
    """文字列のまま読み込む（数値でない値を見つけるため）。"""
    for enc in ("utf-8-sig", "cp932"):
        try:
            if hasattr(path_or_buffer, "seek"):
                path_or_buffer.seek(0)
            return pd.read_csv(path_or_buffer, dtype=str, keep_default_na=False, encoding=enc)
        except UnicodeDecodeError:
            continue
    raise ValueError("CSVの文字コードを判別できません（UTF-8 か Shift_JIS で保存してください）")


def check(raw: pd.DataFrame) -> CheckResult:
    """読み込んだCSVをチェックし、問題があれば日本語のメッセージを返す。"""
    raw = raw.rename(columns=lambda c: str(c).strip())

    if NAME_COL not in raw.columns:
        return CheckResult(None, [f"「{NAME_COL}」列が見つかりません。"])

    value_cols = [c for c in raw.columns if c != NAME_COL]
    if not value_cols:
        return CheckResult(None, ["比較に使う数値の列が見つかりません（「職業名」以外の列が必要です）。"])

    if raw.empty:
        return CheckResult(None, ["データの行が1行もありません。"])

    errors: list[str] = []
    df = raw.copy()
    df[NAME_COL] = df[NAME_COL].str.strip()

    # 行番号は、Excel等で開いたときの行番号（見出しが1行目）に合わせる
    def line_no(i: int) -> int:
        return i + 2

    for i, name in df[NAME_COL].items():
        if name == "":
            errors.append(f"{line_no(i)}行目：「{NAME_COL}」が空欄です。")

    for c in value_cols:
        text = df[c].str.strip()
        nums = pd.to_numeric(text, errors="coerce")
        for i in df.index[nums.isna()]:
            if text[i] == "":
                errors.append(f"{line_no(i)}行目・「{c}」列：空欄です。")
            else:
                errors.append(f"{line_no(i)}行目・「{c}」列：数値ではありません（{text[i]}）。")
        df[c] = nums

    names = df.loc[df[NAME_COL] != "", NAME_COL]
    for name in names[names.duplicated()].unique():
        rows = "・".join(str(line_no(i)) for i in names.index[names == name])
        errors.append(f"職業名「{name}」が重複しています（{rows}行目）。")

    if errors:
        return CheckResult(None, errors)
    return CheckResult(df.reset_index(drop=True), [])


def load_and_check(path_or_buffer=DATA_PATH) -> CheckResult:
    try:
        raw = read_csv(path_or_buffer)
    except FileNotFoundError:
        return CheckResult(None, [f"データファイルが見つかりません：{path_or_buffer}"])
    except (ValueError, pd.errors.ParserError, pd.errors.EmptyDataError) as e:
        return CheckResult(None, [f"CSVを読み込めません：{e}"])
    return check(raw)


def load_data_cached(path: str = str(DATA_PATH)) -> CheckResult:
    """画面から呼ぶ読み込み関数（st.cache_data でキャッシュ）。"""
    import streamlit as st

    @st.cache_data(show_spinner="データを読み込んでいます…")
    def _load(p: str, mtime: float) -> CheckResult:  # mtime: ファイルを差し替えたら読み直す
        return load_and_check(p)

    try:
        mtime = Path(path).stat().st_mtime
    except FileNotFoundError:
        mtime = 0.0
    return _load(path, mtime)
