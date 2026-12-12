# 職業比較アプリ（見本）

職業の公開データ（job tag）をもとに、**プルダウンで2つの職業を選ぶと比較結果を表示する** シンプルなWebアプリです。

**公開版：https://job-compare-demo-jp.streamlit.app**

※無料枠のため、12時間アクセスがないと休止します。休止中は画面のボタンを押すと起動します（数十秒）。

| PC | スマホ |
|---|---|
| <img src="docs/screenshot.png" alt="PCでの画面" width="560"> | <img src="docs/screenshot-mobile.png" alt="スマホでの画面" width="240"> |

## できること

- 職業A・職業Bをプルダウンで選ぶ（文字を入力して検索できます）
- 項目ごとにAとBの値と差を並べた表
- AとBを重ねたレーダーチャート（青とオレンジの2色＋実線と破線で区別）
- 差が大きい項目の上位5件
- 「Aのほうが高い項目」「Bのほうが高い項目」の一覧（差がほぼ0の項目は「ほぼ同じ」として別に表示）
- 結果をCSVでダウンロード（Excelで開いても文字化けしません）
- 選んだ組み合わせがURLに残るので、URLを送ると同じ比較結果を共有できます
- PCでは横並び、スマホでは縦並びで表示されます

見本では、job tag のデータから「スキル」の10項目（読解力、説明力、数学的素養など）を使っています。

## フォルダ構成

```
app.py                 画面だけ（計算はしない）
logic.py               計算の部分        ← 依頼主のPythonに差し替える場所
data_check.py          CSVの読み込みとチェック
data/occupations.csv   データ            ← 依頼主のCSVに差し替える場所
scripts/convert.py     job tag の元データを data/occupations.csv に変換
tests/                 pytest のテスト
requirements.txt
```

## 起動方法

Python 3.11 以上が必要です。

```bash
python -m venv .venv
source .venv/bin/activate        # Windows は .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

ブラウザで http://localhost:8501 が開きます。

## データの差し替え方法

1. `data/occupations.csv` を、依頼主のCSVで上書きします。
2. CSVの形式は次のとおりです。

   | 職業名 | 項目1 | 項目2 | … |
   |---|---|---|---|
   | 職業の名前 | 数値 | 数値 | … |

   - **「職業名」列が必須** です（列名は完全一致）。
   - 「職業名」以外の列は、すべて比較する数値の項目として扱います。列名がそのまま画面の項目名になります。項目数は自由です（レーダーチャートの見やすさでは 3〜12 項目程度が目安）。
   - 空欄や数値以外の値は入れないでください。
   - 職業名は重複させないでください。
   - 文字コードは UTF-8 / Shift_JIS（Excelの「CSV」保存）のどちらでも読み込めます。
3. 差し替えたら **pytest を1回実行** して確認します。

   ```bash
   pytest
   ```

   `test_同梱のoccupations_csvがチェックを通る` が失敗した場合は、どの行・どの列に問題があるかが表示されます。

CSVに問題があるままアプリを開いた場合も、画面が真っ白にはならず、「『職業名』列が見つかりません」「5行目・『読解力』列：空欄です」のように問題の場所を日本語で表示して止まります。

### job tag のデータから作り直す場合

job tag（https://shigoto.mhlw.go.jp/User/download）から「簡易版数値系ダウンロードデータ」のCSVをダウンロードして `raw/` に置き、次を実行します。

```bash
python scripts/convert.py
```

使う項目は `scripts/convert.py` の `SKILL_CODES` を編集すると変えられます。

## 計算ロジックの差し替え方法

`logic.py` の **`compare(df, job_a, job_b)` 関数の中身** を入れ替えてください。画面（`app.py`）はこの関数を呼ぶだけです。

- 受け取るもの：`df`（チェック済みのデータ。「職業名」列＋数値の列）、`job_a`・`job_b`（選ばれた職業名）
- 返すもの：`CompareResult`
  - `table`：列「項目」「A」「B」「差（A−B）」の表
  - `ranking`：列「順位」「項目」「A」「B」「差（A−B）」の表（上位5件）
  - `a_higher`：Aのほうが高い項目名のリスト
  - `b_higher`：Bのほうが高い項目名のリスト
  - `almost_same`：差がほぼ0の項目名のリスト（`a_higher`・`b_higher` のどちらにも入れない）

「ほぼ同じ」とみなすしきい値は `logic.py` の定数 `SAME_THRESHOLD`（初期値 0.005＝表示上 ±0.00 になる差）、差の順位に出す件数は `TOP_N`（初期値 5）で変えられます。

戻り値の形を保っていれば、`app.py` は変更不要です。差し替え後は `pytest` を実行し、`tests/test_logic.py` の期待値も新しいロジックに合わせて更新してください。

## 公開方法（Streamlit Community Cloud）

1. このフォルダを GitHub の公開リポジトリに push します。
2. https://share.streamlit.io に GitHub アカウントでログインします。
3. 「Create app」→「Deploy a public app from GitHub」を選び、リポジトリ・ブランチ（main）・メインファイル（`app.py`）を指定して「Deploy」を押します。
4. 数分で `https://〇〇.streamlit.app` のURLで公開されます。

更新は、GitHub に push すると自動で反映されます。

### 無料枠の注意点

- **しばらく（目安：12時間）アクセスがないとアプリが休止します。** 次に開いたときは「Wake up」ボタンが表示され、起動に数十秒かかります。
- メモリなどのリソースには上限があります（このアプリの規模なら問題ありません）。
- 公開リポジトリのコードとデータは誰でも見られます。非公開のデータは置かないでください。

## 実機での動作確認

確認日：2026年12月13日（公開版 https://job-compare-demo-jp.streamlit.app で確認）

| 端末 | OS | ブラウザ | プルダウン操作 | 結果の表示 | グラフ | 縦向き | 横向き | URL共有 | CSVダウンロード（文字化けなし） |
|---|---|---|---|---|---|---|---|---|---|
| iPhone | iOS 27.2 | Safari | OK | OK | OK | OK | OK | OK | OK |
| Galaxy A25 5G | Android 16 | Chrome | OK | OK | OK | OK | OK | OK | OK |
| Windows 11 PC | Windows 11 | Chrome | OK | OK | OK | OK | OK | OK | OK |

## 出典

独立行政法人労働政策研究・研修機構（JILPT）作成「職業情報データベース 簡易版数値系ダウンロードデータ ver.7.00」職業情報提供サイト（job tag）より2026年12月13日にダウンロード（https://shigoto.mhlw.go.jp/User/download）を加工して作成
