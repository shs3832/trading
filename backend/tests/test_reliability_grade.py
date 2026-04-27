from quant_lab.backtest.reliability import reliability_grade


def test_reliability_grade_for_sample_and_pykrx():
    assert reliability_grade("sample").grade == "D"
    assert reliability_grade("pykrx").grade == "C"
