import io

from data_check import DATA_PATH, load_and_check


def csv(text: str) -> io.BytesIO:
    return io.BytesIO(text.encode("utf-8"))


def test_正しいCSVは通る():
    r = load_and_check(csv("職業名,読解力,説明力\n職業A,1.5,2\n職業B,3,4.25\n"))
    assert r.ok
    assert r.df["説明力"].tolist() == [2.0, 4.25]


def test_職業名の列がない():
    r = load_and_check(csv("名前,読解力\n職業A,1.5\n"))
    assert r.errors == ["「職業名」列が見つかりません。"]


def test_数値の列がない():
    r = load_and_check(csv("職業名\n職業A\n"))
    assert not r.ok
    assert "数値の列が見つかりません" in r.errors[0]


def test_空欄と数値でない値の行と列を知らせる():
    r = load_and_check(csv("職業名,読解力,説明力\n職業A,1.5,\n職業B,abc,2\n"))
    assert not r.ok
    assert "3行目・「説明力」列：空欄です。" not in r.errors
    assert "2行目・「説明力」列：空欄です。" in r.errors
    assert "3行目・「読解力」列：数値ではありません（abc）。" in r.errors


def test_職業名の重複を知らせる():
    r = load_and_check(csv("職業名,読解力\n職業A,1\n職業B,2\n職業A,3\n"))
    assert r.errors == ["職業名「職業A」が重複しています（2・4行目）。"]


def test_ShiftJISのCSVも読める():
    data = "職業名,読解力\n職業A,1\n".encode("cp932")
    r = load_and_check(io.BytesIO(data))
    assert r.ok


def test_同梱のoccupations_csvがチェックを通る():
    """CSVを差し替えたら、まずこのテストが通ることを確認する。"""
    r = load_and_check(DATA_PATH)
    assert r.ok, "\n".join(r.errors[:20])
    assert len(r.df) >= 2
