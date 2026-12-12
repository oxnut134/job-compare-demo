"""job tag「簡易版数値系ダウンロードデータ」(CSV) から data/occupations.csv を作るスクリプト。

使い方（プロジェクトのフォルダで）:
    python scripts/convert.py
    python scripts/convert.py raw/IPD_DL_numeric_7_00.csv data/occupations.csv

元データの形式（ver.7.00 で確認）:
    - 文字コード: Shift_JIS (cp932)
    - 1〜16行目: 説明文
    - 17行目: 日本語の項目名（「職業名」「読解力」など）
    - 18行目: IPDコード（「IPD_02_01_001」など）
    - 19行目以降: 職業ごとのデータ（末尾に空行あり）
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SRC = ROOT / "raw" / "IPD_DL_numeric_7_00.csv"
DEFAULT_DST = ROOT / "data" / "occupations.csv"

NAME_ROW = 16  # 0始まりの行番号（17行目）
CODE_ROW = 17  # 0始まりの行番号（18行目）
JOB_NAME_CODE = "IPD_02_01_001"

# 使う項目（スキル領域 IPD_04_03_01_xxx から10項目を選択）
# 変えたいときはこのリストを編集する
SKILL_CODES = {
    "IPD_04_03_01_001": "読解力",
    "IPD_04_03_01_004": "説明力",
    "IPD_04_03_01_009": "数学的素養",
    "IPD_04_03_01_010": "科学的素養",
    "IPD_04_03_01_016": "他者との調整",
    "IPD_04_03_01_018": "交渉",
    "IPD_04_03_01_019": "指導",
    "IPD_04_03_01_021": "複雑な問題解決",
    "IPD_04_03_01_031": "修理",
    "IPD_04_03_01_036": "時間管理",
}


def convert(src: Path, dst: Path) -> int:
    with open(src, encoding="cp932", newline="") as f:
        rows = list(csv.reader(f))

    names, codes = rows[NAME_ROW], rows[CODE_ROW]
    col = {code: i for i, code in enumerate(codes)}

    missing = [c for c in [JOB_NAME_CODE, *SKILL_CODES] if c not in col]
    if missing:
        raise SystemExit(f"元データに次のIPDコードが見つかりません: {missing}")
    for code, label in SKILL_CODES.items():
        if names[col[code]] != label:
            raise SystemExit(
                f"{code} の項目名が想定と違います（想定: {label} / 実際: {names[col[code]]}）"
            )

    out_rows = []
    skipped = 0
    for r in rows[CODE_ROW + 1 :]:
        if len(r) <= col[JOB_NAME_CODE] or not r[col[JOB_NAME_CODE]].strip():
            continue  # 末尾の空行
        values = [r[col[c]].strip() for c in SKILL_CODES]
        if any(v == "" for v in values):
            skipped += 1  # スキルの数値がない職業は除外
            continue
        out_rows.append([r[col[JOB_NAME_CODE]].strip(), *values])

    dst.parent.mkdir(parents=True, exist_ok=True)
    with open(dst, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["職業名", *SKILL_CODES.values()])
        w.writerows(out_rows)

    print(f"{len(out_rows)} 職業を書き出しました → {dst}（数値なしで除外: {skipped} 職業）")
    return len(out_rows)


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SRC
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_DST
    convert(src, dst)
