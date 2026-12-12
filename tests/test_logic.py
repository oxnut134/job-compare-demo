import pandas as pd
import pytest

from logic import compare


@pytest.fixture
def df():
    return pd.DataFrame(
        {
            "職業名": ["職業X", "職業Y"],
            "項目1": [3.0, 1.0],  # 差 +2.0
            "項目2": [1.0, 4.0],  # 差 -3.0
            "項目3": [2.0, 2.0],  # 差  0
            "項目4": [5.0, 4.5],  # 差 +0.5
            "項目5": [1.0, 2.0],  # 差 -1.0
            "項目6": [2.2, 1.0],  # 差 +1.2
        }
    )


def test_差が正しい(df):
    r = compare(df, "職業X", "職業Y")
    assert r.table["項目"].tolist() == ["項目1", "項目2", "項目3", "項目4", "項目5", "項目6"]
    assert r.table["差（A−B）"].tolist() == pytest.approx([2.0, -3.0, 0.0, 0.5, -1.0, 1.2])


def test_順位は差の絶対値が大きい順に上位5件(df):
    r = compare(df, "職業X", "職業Y")
    assert r.ranking["項目"].tolist() == ["項目2", "項目1", "項目6", "項目5", "項目4"]
    assert r.ranking["順位"].tolist() == [1, 2, 3, 4, 5]


def test_それぞれが高い項目(df):
    r = compare(df, "職業X", "職業Y")
    assert r.a_higher == ["項目1", "項目6", "項目4"]
    assert r.b_higher == ["項目2", "項目5"]  # 差0の項目3はどちらにも入らない
    assert r.almost_same == ["項目3"]


def test_AとBを入れ替えると差の符号が逆になる(df):
    r = compare(df, "職業Y", "職業X")
    assert r.table["差（A−B）"].tolist() == pytest.approx([-2.0, 3.0, 0.0, -0.5, 1.0, -1.2])
    assert r.a_higher == ["項目2", "項目5"]


def test_差がほぼ0の項目はどちらの一覧にも入らない():
    df = pd.DataFrame(
        {
            "職業名": ["職業X", "職業Y"],
            "項目1": [3.0, 1.0],  # 差 +2.0   → Aのほうが高い
            "項目2": [2.727, 2.725],  # 差 +0.002 → ほぼ同じ（表示上 +0.00）
            "項目3": [1.000, 1.004],  # 差 -0.004 → ほぼ同じ（表示上 -0.00）
            "項目4": [1.0, 1.005],  # 差 -0.005 → しきい値ちょうどは「ほぼ同じ」に入らない
            "項目5": [1.0, 2.0],  # 差 -1.0   → Bのほうが高い
        }
    )
    r = compare(df, "職業X", "職業Y")
    assert r.a_higher == ["項目1"]
    assert r.b_higher == ["項目5", "項目4"]
    assert r.almost_same == ["項目2", "項目3"]
