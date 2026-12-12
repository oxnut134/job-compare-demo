"""画面だけ（計算は logic.compare、読み込みとチェックは data_check に任せる）。"""

import math

import plotly.graph_objects as go
import streamlit as st

from data_check import NAME_COL, load_data_cached
from logic import compare

COLOR_A = "#0072B2"  # 青（色覚の多様性に配慮した Okabe-Ito 配色）
COLOR_B = "#E69F00"  # オレンジ

# 最初に表示する2つの職業（CSVに無い場合は1番目・2番目の職業を表示）
DEFAULT_JOB_A = "総務事務"
DEFAULT_JOB_B = "自動車整備士"

SOURCE = (
    "出典：独立行政法人労働政策研究・研修機構（JILPT）作成"
    "「職業情報データベース 簡易版数値系ダウンロードデータ ver.7.00」"
    "職業情報提供サイト（job tag）より2026年12月13日にダウンロード"
    "（https://shigoto.mhlw.go.jp/User/download）を加工して作成"
)

st.set_page_config(page_title="職業比較", page_icon="📊", layout="wide")

# スマホでも読みやすい文字サイズに
st.markdown(
    """
    <style>
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li { font-size: 17px; }
    table { font-size: 16px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# 1. タイトルと説明
st.title("職業比較")
st.write("2つの職業を選ぶと、スキルの数値を項目ごとに比べて表示します。")

# データの読み込みとチェック
result = load_data_cached()
if not result.ok:
    st.error("データ（CSV）に問題があるため表示できません。")
    for msg in result.errors[:50]:
        st.write("・" + msg)
    if len(result.errors) > 50:
        st.write(f"ほか {len(result.errors) - 50} 件")
    st.stop()

df = result.df
jobs = df[NAME_COL].tolist()
if len(jobs) < 2:
    st.error("比較には2つ以上の職業が必要です。")
    st.stop()


def wrap_label(label: str, max_len: int = 4) -> str:
    """グラフの項目名が長いとき2行に折り返す（スマホ幅で切れないように）。

    「的」「の」「な」「と」「・」の後ろで区切り、無ければ真ん中で区切る。
    """
    if len(label) <= max_len:
        return label
    for i in range(len(label) - 2, 0, -1):
        if label[i] in "的のなと・":
            return label[: i + 1] + "<br>" + label[i + 1 :]
    mid = (len(label) + 1) // 2
    return label[:mid] + "<br>" + label[mid:]


# 2. プルダウン2つ（URLの ?a=...&b=... から初期値を復元）
def initial_index(key: str, default: int) -> int:
    name = st.query_params.get(key)
    if name is None:
        return default
    if name in jobs:
        return jobs.index(name)
    st.warning(f"URLで指定された職業「{name}」が見つからないため、別の職業を表示しています。")
    return default


def default_index(name: str, fallback: int) -> int:
    """最初に表示する職業。CSVに無ければ fallback 番目の職業にする。"""
    return jobs.index(name) if name in jobs else fallback


default_a = default_index(DEFAULT_JOB_A, 0)
default_b = default_index(DEFAULT_JOB_B, 1 if default_a != 1 else 0)

col_a, col_b = st.columns(2)
with col_a:
    job_a = st.selectbox("職業A", jobs, index=initial_index("a", default_a), placeholder="職業名を入力して検索")
with col_b:
    job_b = st.selectbox("職業B", jobs, index=initial_index("b", default_b), placeholder="職業名を入力して検索")

# 選んだ組み合わせをURLに残す
st.query_params["a"] = job_a
st.query_params["b"] = job_b

if job_a == job_b:
    st.info("同じ職業が選ばれています。別の職業を選ぶと違いが表示されます。")

res = compare(df, job_a, job_b)
st.caption(f"A：{job_a}　／　B：{job_b}")

# 3. 数値の比較表 ／ 4. レーダーチャート（PCは横並び、スマホは縦並び）
col_table, col_chart = st.columns(2)

with col_table:
    st.subheader("数値の比較")
    st.table(
        res.table.style.format({"A": "{:.2f}", "B": "{:.2f}", "差（A−B）": "{:+.2f}"}).hide(axis="index")
    )

with col_chart:
    st.subheader("レーダーチャート")
    items = [wrap_label(x) for x in res.table["項目"]]
    value_max = math.ceil(df.drop(columns=[NAME_COL]).max().max())
    fig = go.Figure()
    for label, name, values, color, dash, marker in [
        ("A", job_a, res.table["A"], COLOR_A, "solid", "circle"),
        ("B", job_b, res.table["B"], COLOR_B, "dash", "square"),
    ]:
        fig.add_trace(
            go.Scatterpolar(
                r=list(values) + [values.iloc[0]],
                theta=items + [items[0]],
                name=f"{label}：{name}",
                line=dict(color=color, width=3, dash=dash),
                marker=dict(symbol=marker, size=7),
                fill="toself",
                opacity=0.75,
            )
        )
    fig.update_layout(
        polar=dict(
            radialaxis=dict(range=[0, value_max], tickfont=dict(size=11)),
            angularaxis=dict(rotation=90, direction="clockwise", tickfont=dict(size=13)),
        ),
        legend=dict(orientation="h", x=0, y=-0.08, yanchor="top", font=dict(size=14)),
        # 左右の余白は項目名（最大4〜5文字×2行）が切れない幅。スマホ幅でもはみ出さない
        margin=dict(l=56, r=56, t=36, b=10),
        font=dict(size=13),
        height=520,
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

# 5. 差が大きい項目の順位
st.subheader("差が大きい項目（上位5件）")
st.table(
    res.ranking.style.format({"A": "{:.2f}", "B": "{:.2f}", "差（A−B）": "{:+.2f}"})
    .hide(axis="index")
    # width:1% + nowrap で、列を中身の幅まで細くする
    .set_properties(subset=["順位"], **{"width": "1%", "min-width": "3.5em", "white-space": "nowrap", "text-align": "center"})
)

# 6. それぞれが高い項目
col_ah, col_bh = st.columns(2)
with col_ah:
    st.subheader("Aのほうが高い項目")
    st.write(f"（{job_a}）")
    st.markdown("\n".join(f"- {x}" for x in res.a_higher) or "なし")
with col_bh:
    st.subheader("Bのほうが高い項目")
    st.write(f"（{job_b}）")
    st.markdown("\n".join(f"- {x}" for x in res.b_higher) or "なし")
if res.almost_same:
    st.write("ほぼ同じ：" + "、".join(res.almost_same))

# 7. CSVダウンロード
download = res.table.rename(columns={"A": f"A：{job_a}", "B": f"B：{job_b}"})
st.download_button(
    "結果をCSVでダウンロード",
    data=download.to_csv(index=False).encode("utf-8-sig"),  # Excelで文字化けしないようBOM付き
    file_name="職業比較.csv",
    mime="text/csv",
)

# 8. 出典
st.divider()
st.caption(SOURCE)
